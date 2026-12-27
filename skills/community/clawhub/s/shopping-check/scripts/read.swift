import Foundation
import Vision

struct Segment: Encodable {
    let text: String
    let box: CGRect
}

// Only pass cropped, de-identified receipt images. Recognition stays on device.
for f in CommandLine.arguments.dropFirst() {
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.recognitionLanguages = ["zh-Hans", "en-US"]
    req.usesLanguageCorrection = false
    do {
        let handler = f == "-"
            ? VNImageRequestHandler(data: FileHandle.standardInput.readDataToEndOfFile(), options: [:])
            : VNImageRequestHandler(url: URL(fileURLWithPath: f), options: [:])
        try handler.perform([req])
        let lines = (req.results ?? []).compactMap { observation -> Segment? in
            guard let text = observation.topCandidates(1).first?.string else { return nil }
            return Segment(text: text, box: observation.boundingBox)
        }
        print(String(data: try JSONEncoder().encode(lines), encoding: .utf8)!)
    } catch {
        FileHandle.standardError.write(Data("OCR failed: \(error)\n".utf8))
        exit(1)
    }
}
