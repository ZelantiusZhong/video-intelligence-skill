import Foundation
import Vision

// Newline-delimited JSON, one result per image. File contents stay on device.
for name in CommandLine.arguments.dropFirst() {
    autoreleasepool {
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.usesLanguageCorrection = false
        if #available(macOS 13, *) { request.automaticallyDetectsLanguage = true }
        do {
            let supported = try request.supportedRecognitionLanguages()
            request.recognitionLanguages = ["en-US","zh-Hans","zh-Hant","ja-JP","fr-FR"].filter { supported.contains($0) }
            try VNImageRequestHandler(url: URL(fileURLWithPath: name)).perform([request])
            let lines = (request.results ?? []).compactMap { $0.topCandidates(1).first }.map {
                ["text": $0.string, "confidence": $0.confidence] as [String: Any]
            }
            let data = try JSONSerialization.data(withJSONObject: lines)
            print(String(decoding: data, as: UTF8.self))
        } catch {
            print("null")
        }
    }
}
