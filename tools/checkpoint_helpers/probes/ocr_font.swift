import Foundation
import AppKit
import Vision
import CoreImage

// Investigation only: OCR candidates must be checked against the source glyphs.
let args = CommandLine.arguments
guard args.count == 4 else {
    fputs("usage: ocr_font.swift atlas.png glyph-manifest.json output.json\n", stderr)
    exit(2)
}
let atlasURL = URL(fileURLWithPath: args[1])
let manifestURL = URL(fileURLWithPath: args[2])
let outputURL = URL(fileURLWithPath: args[3])
let manifest = try JSONSerialization.jsonObject(with: Data(contentsOf: manifestURL)) as! [String: Any]
let ids = manifest["glyph_ids"] as! [Int]
let source = NSImage(contentsOf: atlasURL)!
var proposed = CGRect(origin: .zero, size: source.size)
let atlas = source.cgImage(forProposedRect: &proposed, context: nil, hints: nil)!
let columns = atlas.width / 32
let context = CIContext()
var rows: [[String: Any]] = []
for (index, glyph) in ids.enumerated() {
    let row: [String: Any] = try autoreleasepool {
        let crop = atlas.cropping(to: CGRect(x: (glyph % columns) * 32,
                                             y: (glyph / columns) * 32,
                                             width: 32, height: 32))!
        let inverted = CIImage(cgImage: crop).applyingFilter("CIColorInvert")
            .transformed(by: CGAffineTransform(scaleX: 4, y: 4))
        let scaled = context.createCGImage(inverted, from: inverted.extent)!
        let bitmap = CGContext(data: nil, width: 176, height: 176, bitsPerComponent: 8,
                               bytesPerRow: 176 * 4, space: CGColorSpaceCreateDeviceRGB(),
                               bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        bitmap.setFillColor(CGColor(gray: 1, alpha: 1))
        bitmap.fill(CGRect(x: 0, y: 0, width: 176, height: 176))
        bitmap.interpolationQuality = .none
        bitmap.draw(scaled, in: CGRect(x: 24, y: 24, width: 128, height: 128))
        let input = bitmap.makeImage()!
        var result: [String: Any] = ["glyph_id": glyph]
        for language in ["ja-JP", "zh-Hant"] {
            let request = VNRecognizeTextRequest()
            request.recognitionLevel = .accurate
            request.recognitionLanguages = [language]
            request.usesLanguageCorrection = false
            let handler = VNImageRequestHandler(cgImage: input, options: [:])
            try handler.perform([request])
            result[language] = (request.results ?? []).map { observation in
                observation.topCandidates(3).map { candidate in
                    ["text": candidate.string, "confidence": candidate.confidence] as [String: Any]
                }
            }
        }
        return result
    }
    rows.append(row)
    if (index + 1) % 32 == 0 {
        fputs("OCR \(index + 1)/\(ids.count)\n", stderr)
    }
}
let record: [String: Any] = ["kind": "unreviewed-glyph-ocr-candidates",
                            "source": args[1],
                            "vision_revision": VNRecognizeTextRequest.currentRevision,
                            "os": ProcessInfo.processInfo.operatingSystemVersionString,
                            "glyphs": rows]
let data = try JSONSerialization.data(withJSONObject: record, options: [.prettyPrinted, .sortedKeys])
try data.write(to: outputURL, options: .atomic)
fputs("wrote \(rows.count) glyph candidates\n", stderr)
