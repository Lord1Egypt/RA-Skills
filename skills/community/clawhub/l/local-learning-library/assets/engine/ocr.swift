import Foundation
import Vision
import ImageIO
while let line = readLine() {
    do {
        guard let data = line.data(using: .utf8), let obj = try JSONSerialization.jsonObject(with: data) as? [String:String], let path = obj["path"] else { throw NSError(domain:"input",code:1) }
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.recognitionLanguages = ["zh-Hans", "en-US"]
        request.usesLanguageCorrection = false
        let handler = VNImageRequestHandler(url: URL(fileURLWithPath:path), options:[:])
        try handler.perform([request])
        let lines = (request.results ?? []).compactMap { item -> [String:Any]? in
            guard let candidate = item.topCandidates(1).first else { return nil }
            return ["text":candidate.string,"confidence":candidate.confidence,"x":item.boundingBox.minX,"y":item.boundingBox.minY,"w":item.boundingBox.width,"h":item.boundingBox.height]
        }
        let out = try JSONSerialization.data(withJSONObject:["lines":lines],options:[.sortedKeys])
        print(String(data:out,encoding:.utf8)!)
    } catch {
        let out = try! JSONSerialization.data(withJSONObject:["error":String(describing:error)])
        print(String(data:out,encoding:.utf8)!)
    }
    fflush(stdout)
}
