import Foundation
import Vision

// Discovery candidates only. Coordinates use Vision's normalized bottom-left basis.
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.recognitionLanguages = ["ja-JP", "en-US"]
request.usesLanguageCorrection = false

for path in CommandLine.arguments.dropFirst() {
    autoreleasepool {
        var record: [String: Any] = ["path": path]
        do {
            let handler = VNImageRequestHandler(url: URL(fileURLWithPath: path), options: [:])
            try handler.perform([request])
            record["candidates"] = (request.results ?? []).compactMap { observation -> [String: Any]? in
                guard let candidate = observation.topCandidates(1).first else { return nil }
                let box = observation.boundingBox
                return ["text": candidate.string, "confidence": candidate.confidence,
                        "bbox": [box.minX, box.minY, box.width, box.height]]
            }
        } catch {
            record["error"] = String(describing: error)
        }
        do {
            let bytes = try JSONSerialization.data(withJSONObject: record, options: [.sortedKeys])
            print(String(data: bytes, encoding: .utf8)!)
        } catch {
            fputs("OCR JSON serialization failed\n", stderr)
            exit(1)
        }
    }
}
