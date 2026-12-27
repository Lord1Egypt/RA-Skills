import Foundation
import Vision
import AppKit

// 本地离线 OCR（macOS Vision，零联网、零 token）·省Token图片程序组件
// 用法：ocr_local <image_path>  输出 JSON 数组 [{text, conf, box:[x,y,w,h]}]
let args = CommandLine.arguments
guard args.count > 1 else {
    fputs("usage: ocr_local <image>\n", stderr); exit(1)
}
let url = URL(fileURLWithPath: args[1])
guard let img = NSImage(contentsOf: url),
      let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    fputs("ERR load image\n", stderr); exit(2)
}
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.recognitionLanguages = ["zh-Hans", "en-US"]
req.usesLanguageCorrection = true
let handler = VNImageRequestHandler(cgImage: cg, options: [:])
do {
    try handler.perform([req])
    var out: [[String: Any]] = []
    for obs in req.results ?? [] {
        if let top = obs.topCandidates(1).first {
            out.append([
                "text": top.string,
                "conf": top.confidence,
                "box": [obs.boundingBox.origin.x, obs.boundingBox.origin.y,
                        obs.boundingBox.width, obs.boundingBox.height]
            ])
        }
    }
    let data = try JSONSerialization.data(withJSONObject: out, options: [])
    print(String(data: data, encoding: .utf8) ?? "[]")
} catch {
    fputs("ERR ocr: \(error)\n", stderr); exit(3)
}
