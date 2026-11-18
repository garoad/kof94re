import Foundation
import Vision
import ImageIO
let paths = CommandLine.arguments.dropFirst()
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.recognitionLanguages = ["ja-JP", "en-US"]
req.usesLanguageCorrection = false
for path in paths {
    autoreleasepool {
        do {
            let handler = VNImageRequestHandler(url: URL(fileURLWithPath:path), options: [:])
            try handler.perform([req])
            let items = (req.results ?? []).compactMap { r -> [String:Any]? in
                guard let c = r.topCandidates(1).first else { return nil }
                return ["text":c.string,"confidence":c.confidence,"bbox":[r.boundingBox.minX,r.boundingBox.minY,r.boundingBox.width,r.boundingBox.height]]
            }
            let obj:[String:Any] = ["path":path,"candidates":items]
            let bytes = try JSONSerialization.data(withJSONObject:obj,options:[.sortedKeys])
            print(String(data:bytes,encoding:.utf8)!)
        } catch {
            let obj:[String:Any] = ["path":path,"error":String(describing:error)]
            if let bytes = try? JSONSerialization.data(withJSONObject:obj,options:[.sortedKeys]) { print(String(data:bytes,encoding:.utf8)!) }
        }
    }
}
