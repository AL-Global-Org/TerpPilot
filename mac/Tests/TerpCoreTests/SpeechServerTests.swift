import Foundation
import Testing
@testable import TerpCore

@Suite struct SpeechServerTests {

    @Test func encodesValid16kMonoWAVHeaderAndSamples() {
        let samples: [Float] = [0.0, 0.5, -0.5, 1.0, -1.0]
        let wav = SpeechServer.encodeWAV(samples: samples, sampleRate: 16_000)
        #expect(wav.count == 44 + samples.count * 2)
        #expect(String(decoding: wav[0..<4], as: UTF8.self) == "RIFF")
        #expect(String(decoding: wav[8..<12], as: UTF8.self) == "WAVE")
        #expect(String(decoding: wav[36..<40], as: UTF8.self) == "data")
    }

    @Test func resamples48kTo16kMono() {
        let input = (0..<480).map { sin(Float($0) * 0.1) }
        let out = SpeechServer.resampleTo16k(input, from: 48_000)
        #expect(out.count == 160)
    }

    @Test func validatesLocalHTTPAndBlocksCleartextInternet() throws {
        _ = try SpeechServer.validatedBaseURL("http://127.0.0.1:8000/v1")
        _ = try SpeechServer.validatedBaseURL("http://192.168.1.25:8000/v1")
        _ = try SpeechServer.validatedBaseURL("https://asr.example.com/v1")
        #expect(throws: Down.self) {
            _ = try SpeechServer.validatedBaseURL("http://asr.example.com/v1")
        }
    }

    @Test func discoversASRModelsBeforeChatAndTTSModels() async throws {
        let ok = HTTPURLResponse(url: URL(string: "http://127.0.0.1:8000/v1/models")!, statusCode: 200, httpVersion: nil, headerFields: nil)!
        let payload = #"{"data":[{"id":"llama-3-8b"},{"id":"kokoro-tts"},{"id":"nvidia/parakeet-tdt-0.6b-v3"},{"id":"Systran/faster-whisper-small"}]}"#
        let found = try await SpeechServer.discoverModels(address: "http://127.0.0.1:8000/v1") { req in
            #expect(req.url?.path.hasSuffix("/v1/models") == true)
            return (Data(payload.utf8), ok)
        }
        #expect(found == ["nvidia/parakeet-tdt-0.6b-v3", "Systran/faster-whisper-small"])
    }

    @Test func transcribesMultipartRequestAndParsesJSON() async throws {
        let cfg = SpeechServerConfig(enabled: true, address: "http://127.0.0.1:8000/v1", model: "parakeet-tdt-0.6b-v3")
        let ok = HTTPURLResponse(url: URL(string: "http://127.0.0.1:8000/v1/audio/transcriptions")!, statusCode: 200, httpVersion: nil, headerFields: nil)!
        var seenContentType = ""
        var seenAuth = ""
        var seenBody = ""

        let text = try await SpeechServer.transcribe(
            samples: [0.1, -0.1, 0.2, -0.2],
            config: cfg,
            apiKey: "test-key",
            prompt: "Safari, Xcode"
        ) { req in
            seenContentType = req.value(forHTTPHeaderField: "Content-Type") ?? ""
            seenAuth = req.value(forHTTPHeaderField: "Authorization") ?? ""
            seenBody = String(decoding: req.httpBody ?? Data(), as: UTF8.self)
            return (Data(#"{"text":"  open Safari  "}"#.utf8), ok)
        }

        #expect(text == "open Safari")
        #expect(seenContentType.hasPrefix("multipart/form-data; boundary="))
        #expect(seenAuth == "Bearer test-key")
        #expect(seenBody.contains("name=\"model\"\r\n\r\nparakeet-tdt-0.6b-v3"))
        #expect(seenBody.contains("filename=\"speech.wav\""))
        #expect(seenBody.contains("Safari, Xcode"))
    }

    @Test func speechBufferPreRollsFlushesOnSilenceAndTracksCooldown() {
        let buf = ServerSpeechBuffer(speechThreshold: 0.05, silenceSeconds: 0.2, preRollSeconds: 0.05, minSpeechSeconds: 0.05, maxUtteranceSeconds: 5.0)
        let quiet = [Float](repeating: 0.001, count: 1600) // 100ms
        let loud = [Float](repeating: 0.2, count: 1600)    // 100ms

        #expect(buf.append(quiet) == nil)
        #expect(buf.append(loud) == nil)
        #expect(buf.append(quiet) == nil) // 100ms trailing quiet (< 200ms)
        let emitted = buf.append(quiet)   // 200ms trailing quiet -> flushes!
        #expect(emitted != nil)
        #expect((emitted?.count ?? 0) >= 4800)

        let t0 = Date(timeIntervalSince1970: 1_700_000_000)
        #expect(!buf.inCooldown(at: t0))
        buf.markFailed(cooldown: 20, now: t0)
        #expect(buf.inCooldown(at: t0.addingTimeInterval(10)))
        #expect(!buf.inCooldown(at: t0.addingTimeInterval(21)))
        buf.markHealthy()
        #expect(!buf.inCooldown(at: t0))
    }

    @Test func speechServerConfigDefaultsToAppleBuiltIn() throws {
        let decoded = try JSONDecoder().decode(SpeechServerConfig.self, from: Data("{}".utf8))
        #expect(decoded.enabled == false)
        #expect(decoded.address == "http://127.0.0.1:8000/v1")
        #expect(decoded.model == "")
    }

    @Test func testProbeSendsWAVAndMeasuresLatency() async throws {
        let cfg = SpeechServerConfig(enabled: true, address: "http://127.0.0.1:8000/v1", model: "whisper-1")
        let ok = HTTPURLResponse(url: URL(string: "http://127.0.0.1:8000/v1/audio/transcriptions")!, statusCode: 200, httpVersion: nil, headerFields: nil)!
        var gotBytes = 0
        let ms = try await SpeechServer.test(config: cfg) { req in
            gotBytes = req.httpBody?.count ?? 0
            return (Data(#"{"text":""}"#.utf8), ok)
        }
        #expect(ms >= 1)
        #expect(gotBytes > 16_000)
    }
}
