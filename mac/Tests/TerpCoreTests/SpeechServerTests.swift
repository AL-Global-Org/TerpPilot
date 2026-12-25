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
        let text = try await SpeechServer.transcribe(
            samples: [0.1, -0.1, 0.2, -0.2],
            config: cfg,
            apiKey: "test-key"
        ) { req in
            let body = String(decoding: req.httpBody ?? Data(), as: UTF8.self)
            #expect(req.value(forHTTPHeaderField: "Content-Type")?.hasPrefix("multipart/form-data; boundary=") == true)
            #expect(req.value(forHTTPHeaderField: "Authorization") == "Bearer test-key")
            #expect(body.contains("name=\"model\"\r\n\r\nparakeet-tdt-0.6b-v3"))
            #expect(body.contains("filename=\"speech.wav\""))
            #expect(!body.contains("name=\"prompt\""))
            return (Data(#"{"text":"  open Safari  "}"#.utf8), ok)
        }

        #expect(text == "open Safari")
    }

    @Test func badResponseIsNotACommand() throws {
        #expect(throws: Down.self) { try SpeechServer.parseTranscript(Data(#"{"error":"yes"}"#.utf8)) }
        #expect(throws: Down.self) { try SpeechServer.parseTranscript(Data("<html>yes</html>".utf8)) }
        #expect(try SpeechServer.parseTranscript(Data("hello ".utf8)) == "hello")
        #expect(throws: Down.self) { try SpeechServer.validatedBaseURL("https://server.example/v1?key=example") }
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
        let ms = try await SpeechServer.test(config: cfg) { req in
            #expect((req.httpBody?.count ?? 0) > 16_000)
            return (Data(#"{"text":""}"#.utf8), ok)
        }
        #expect(ms >= 1)
    }

    /// Inject recognition at the network and local model boundaries. No microphone, model or server.
    private final class Events: @unchecked Sendable {
        private let lock = NSLock()
        private var entries: [String] = []
        var log: [String] { lock.withLock { entries } }
        func add(_ entry: String) { lock.withLock { entries.append(entry) } }
        weak var ears: Ears?
    }

    @Test func listeningForTheWakePhraseIsAlwaysLocal() {
        let ears = Ears(sieve: WakeSieve())
        ears.configureSpeechServer(SpeechServerConfig(enabled: true), key: "")
        #expect(!ears.beginBatch())
    }

    @Test func failedSpeechAndFollowingPhraseStayInOrder() async {
        let events = Events()
        let ears = Ears(recognize: { _, _, _ in
            events.add("remote")
            // A second utterance has begun when the first request fails.
            if let e = events.ears { e.capture([Float](repeating: 0.3, count: 4000), age: e.age) }
            throw Down("offline")
        }, local: { samples in samples.first == Float(0.2) ? "first" : "second" })
        events.ears = ears
        ears.heard = { text, _ in events.add(text) }
        ears.configureSpeechServer(SpeechServerConfig(enabled: true), key: "")
        #expect(ears.beginBatch())
        ears.capture([Float](repeating: 0.2, count: 4000), age: ears.age)
        await ears.flush()
        #expect(ears.transcribing)
        await ears.flush()
        #expect(events.log == ["remote", "first", "first second"])
        #expect(!ears.transcribing)
    }

    @Test(arguments: ["stop", "cut", "mute", "newAddress", "disable"])
    func staleFailureCannotReplayAudio(_ action: String) async {
        let events = Events()
        let ears = Ears(recognize: { _, _, _ in
            guard let e = events.ears else { throw Down("no ears") }
            events.add("remote")
            switch action {
            case "stop": await e.stop()
            case "cut": e.cut(question: true)
            case "mute": e.muted = true
            case "newAddress": e.configureSpeechServer(SpeechServerConfig(enabled: true, address: "https://other.example"), key: "")
            default: e.configureSpeechServer(SpeechServerConfig(), key: "")
            }
            throw Down("late failure")
        }, local: { _ in events.add("local"); return "next" })
        events.ears = ears
        ears.heard = { text, _ in events.add(text) }
        ears.onServerNotice = { _, _ in events.add("notice") }
        ears.configureSpeechServer(SpeechServerConfig(enabled: true), key: "")
        #expect(ears.beginBatch())
        let old = ears.age, samples = [Float](repeating: 0.2, count: 4000)
        ears.capture(samples, age: old)
        await ears.flush()
        #expect(ears.age != old)
        ears.capture(samples, age: old)
        await ears.flush()
        #expect(events.log == ["remote"])
        if action == "disable" || action == "newAddress" {
            ears.capture(samples, age: ears.age)
            await ears.flush()
            #expect(events.log == ["remote", "local", "next"])
        }
    }

    @Test(arguments: ["answer", "reconfigure", "localFailure"])
    func confirmationCannotComeFromTheServer(_ action: String) async {
        let events = Events()
        let ears = Ears(recognize: { _, _, _ in events.add("remote"); return "yes" }, local: { _ in
            events.add("local")
            if action == "localFailure" { throw Down("unavailable") }
            return "no"
        })
        ears.heard = { text, _ in events.add(text) }
        ears.onServerNotice = { _, _ in events.add("notice") }
        ears.configureSpeechServer(SpeechServerConfig(enabled: true), key: "")
        #expect(ears.beginBatch())
        let sound = [Float](repeating: 0.2, count: 4000)
        let before = ears.age
        ears.cut(question: true)
        ears.cut() // Discard the sound of the question itself.
        ears.capture(sound, age: before)
        ears.capture(sound, age: ears.age)
        await ears.flush()
        if action == "localFailure" {
            #expect(events.log == ["local", "notice"])
            ears.capture(sound, age: ears.age)
            await ears.flush()
            #expect(events.log == ["local", "notice", "local", "notice"])
            return
        }
        #expect(events.log == ["local", "no"])
        if action == "reconfigure" { ears.configureSpeechServer(SpeechServerConfig(), key: "") }
        let during = ears.age
        ears.capture(sound, age: during) // A button beats an unfinished utterance.
        ears.answered()
        ears.capture(sound, age: during)
        await ears.flush()
        #expect(events.log == ["local", "no"])
        ears.capture(sound, age: ears.age)
        await ears.flush()
        if action == "reconfigure" { #expect(events.log == ["local", "no", "local", "no"]) }
        else { #expect(events.log == ["local", "no", "remote", "yes"]) }
    }

    @Test func previousYesIsDiscardedEvenWhenServerIgnoresCancellation() async {
        let events = Events()
        let ears = Ears(recognize: { _, _, _ in
            events.add("remote")
            events.ears?.cut(question: true)
            return "yes"
        }, local: { _ in events.add("local"); return "yes" })
        events.ears = ears
        ears.heard = { text, _ in events.add(text) }
        ears.configureSpeechServer(SpeechServerConfig(enabled: true), key: "")
        #expect(ears.beginBatch())
        ears.capture([Float](repeating: 0.2, count: 4000), age: ears.age)
        await ears.flush()
        #expect(events.log == ["remote"])
    }
}
