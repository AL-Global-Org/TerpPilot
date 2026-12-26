import Accelerate
import Foundation

/// Settings for an optional local or LAN speech-to-text server speaking OpenAI's `/v1/audio/transcriptions`.
/// Apple's on-device speech recognition stays the default (`enabled == false`) and takes over automatically if the server is off.
public struct SpeechServerConfig: Codable, Equatable, Sendable {
    public var enabled = false
    public var address = "http://127.0.0.1:8000/v1" {
        didSet { if address != oldValue { model = "" } }    // a model belongs to the previous endpoint
    }
    public var model = ""

    public init(enabled: Bool = false, address: String = "http://127.0.0.1:8000/v1", model: String = "") {
        self.enabled = enabled
        self.address = address
        self.model = model
    }

    public init(from d: Decoder) throws {
        self.init()
        let c = try d.container(keyedBy: CodingKeys.self)
        if let v = try? c.decode(Bool.self, forKey: .enabled) { enabled = v }
        if let v = try? c.decode(String.self, forKey: .address) { address = v }
        if let v = try? c.decode(String.self, forKey: .model) { model = v }
    }
}

/// Client and WAV/multipart helpers for OpenAI-compatible speech recognition servers (Whisper, Parakeet, Speaches, KoboldCpp, whisper.cpp, LocalAI).
public enum SpeechServer {
    public static let sampleRate = 16_000
    public static let retryCooldown: TimeInterval = 20

    private static let asrModelPattern = Rule(
        #"whisper|parakeet|canary|transcri|\basr\b|\bstt\b|moonshine|sensevoice|paraformer|voxtral"#,
        .caseInsensitive
    )
    private static let ttsModelPattern = Rule(
        #"tts|kokoro|piper|orpheus|chatterbox|\bbark\b|\bdia\b|\bcsm\b|text-to-speech|embed|rerank"#,
        .caseInsensitive
    )

    public typealias Sender = @Sendable (URLRequest) async throws -> (Data, URLResponse)

    /// Only canonical loopback literals and the exact localhost name. A LAN address,
    /// host prefix, or name that happens to resolve to loopback is not a credential boundary.
    private static func loopback(_ url: URL, raw: String) -> Bool {
        guard let host = url.host?.lowercased(), let start = raw.range(of: "://")?.upperBound else { return false }
        let authority = raw[start...].prefix { $0 != "/" }.lowercased()
        let literal = host == "::1" ? "[::1]" : host
        guard authority == literal + (url.port.map { ":\($0)" } ?? "") else { return false }
        if literal == "localhost" || literal == "[::1]" { return true }
        let parts = literal.split(separator: ".", omittingEmptySubsequences: false)
        return parts.count == 4 && parts.first == "127" && parts.allSatisfy { part in
            guard let octet = UInt8(part) else { return false }
            return String(octet) == String(part)
        }
    }

    /// Validates the server base URL, allowing plain HTTP only on this Mac or a private network (`WebBrain.isHome`),
    /// and rejecting names that resolve to public addresses (`WebBrain.leadsAway`).
    public static func validatedBaseURL(_ raw: String, resolveHost: Bool = true, apiKey: String = "") throws -> URL {
        let trimmed = raw.trimmingCharacters(in: CharacterSet(charactersIn: " /\n\t"))
        guard !trimmed.isEmpty, let url = URL(string: trimmed),
              let scheme = url.scheme?.lowercased(), (scheme == "http" || scheme == "https"),
              let host = url.host, !host.isEmpty, url.user == nil, url.password == nil,
              url.query == nil, url.fragment == nil else {
            throw Down("Give the server's address, such as http://127.0.0.1:8000/v1.")
        }
        if scheme == "http", !loopback(url, raw: trimmed) {
            guard apiKey.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                throw Down("Use HTTPS to send a speech server key to another machine.")
            }
            if !WebBrain.isHome(trimmed) {
                throw Down("Use https for a speech server outside your network.")
            }
            if resolveHost, !WebBrain.isPrivate(host), host.lowercased() != "localhost" {
                let addrs = WebBrain.stands(for: host)
                if !addrs.isEmpty && WebBrain.leadsAway(addrs) {
                    throw Down("Use https for a speech server outside your network.")
                }
            }
        }
        return url
    }

    private static func request(_ address: String, path: String, key: String, timeout: TimeInterval) throws -> URLRequest {
        let token = key.trimmingCharacters(in: .whitespacesAndNewlines)
        let base = try validatedBaseURL(address, apiKey: token)
        var req = URLRequest(url: base.appendingPathComponent(path), timeoutInterval: timeout)
        if !token.isEmpty { req.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization") }
        return req
    }

    /// Resamples mono Float32 PCM from `sourceRate` to 16 kHz mono using linear interpolation.
    public static func resampleTo16k(_ samples: [Float], from sourceRate: Double) -> [Float] {
        guard !samples.isEmpty, sourceRate > 0 else { return [] }
        if abs(sourceRate - Double(sampleRate)) < 1.0 { return samples }
        let ratio = sourceRate / Double(sampleRate)
        let outCount = max(1, Int((Double(samples.count) / ratio).rounded()))
        var out = [Float](repeating: 0, count: outCount)
        let last = samples.count - 1
        for i in 0..<outCount {
            let pos = Double(i) * ratio
            let idx = min(last, Int(pos))
            let next = min(last, idx + 1)
            let frac = Float(pos - Double(idx))
            out[i] = samples[idx] + (samples[next] - samples[idx]) * frac
        }
        return out
    }

    /// Encodes 16 kHz mono Float32 samples (`-1.0...1.0`) into a standard 16-bit signed PCM RIFF/WAV file.
    public static func encodeWAV(samples: [Float], sampleRate: Int = SpeechServer.sampleRate) -> Data {
        let dataSize = UInt32(samples.count * 2)
        let chunkSize = 36 + dataSize
        let byteRate = UInt32(sampleRate * 2)
        var out = Data(capacity: Int(44 + dataSize))
        func appendLE<T: FixedWidthInteger>(_ v: T) {
            var le = v.littleEndian
            withUnsafeBytes(of: &le) { out.append(contentsOf: $0) }
        }
        out.append(contentsOf: "RIFF".utf8)
        appendLE(chunkSize)
        out.append(contentsOf: "WAVE".utf8)
        out.append(contentsOf: "fmt ".utf8)
        appendLE(UInt32(16))             // PCM subchunk size
        appendLE(UInt16(1))              // PCM format
        appendLE(UInt16(1))              // mono
        appendLE(UInt32(sampleRate))
        appendLE(byteRate)
        appendLE(UInt16(2))              // block align
        appendLE(UInt16(16))             // bits per sample
        out.append(contentsOf: "data".utf8)
        appendLE(dataSize)
        for s in samples {
            let clamped = max(-1.0, min(1.0, s))
            let scaled = Int16((clamped * 32767.0).rounded())
            appendLE(scaled)
        }
        return out
    }

    /// Builds a standard `multipart/form-data` payload for OpenAI's `/v1/audio/transcriptions`.
    public static func multipartBody(wav: Data, model: String, boundary: String) -> Data {
        var body = Data()
        func addField(_ name: String, _ value: String) {
            body.append(contentsOf: "--\(boundary)\r\n".utf8)
            body.append(contentsOf: "Content-Disposition: form-data; name=\"\(name)\"\r\n\r\n".utf8)
            body.append(contentsOf: "\(value)\r\n".utf8)
        }
        body.append(contentsOf: "--\(boundary)\r\n".utf8)
        body.append(contentsOf: "Content-Disposition: form-data; name=\"file\"; filename=\"speech.wav\"\r\n".utf8)
        body.append(contentsOf: "Content-Type: audio/wav\r\n\r\n".utf8)
        body.append(wav)
        body.append(contentsOf: "\r\n".utf8)

        let cleanModel = model.trimmingCharacters(in: .whitespacesAndNewlines)
        addField("model", cleanModel.isEmpty ? "whisper-1" : cleanModel)
        addField("response_format", "json")
        body.append(contentsOf: "--\(boundary)--\r\n".utf8)
        return body
    }

    /// Queries `<address>/models` and returns ASR model IDs first (Whisper, Parakeet, Canary, etc.).
    public static func discoverModels(
        address: String,
        apiKey: String = "",
        send: Sender? = nil
    ) async throws -> [String] {
        var req = try request(address, path: "models", key: apiKey, timeout: 5)
        req.httpMethod = "GET"

        let (data, resp) = try await perform(req, timeout: 5, send: send)
        let status = (resp as? HTTPURLResponse)?.statusCode ?? 0
        guard (200...299).contains(status) else {
            throw Down(errorMessage(status: status, data: data))
        }
        guard let root = try? JSONSerialization.jsonObject(with: data) else { return [] }
        let rows: [Any]
        if let dict = root as? [String: Any] {
            rows = (dict["data"] as? [Any]) ?? (dict["models"] as? [Any]) ?? []
        } else if let list = root as? [Any] {
            rows = list
        } else {
            return []
        }
        var ids: [String] = []
        var seen = Set<String>()
        for row in rows {
            let id: String?
            if let s = row as? String { id = s }
            else if let d = row as? [String: Any] { id = (d["id"] as? String) ?? (d["name"] as? String) }
            else { id = nil }
            if let id, !id.isEmpty, id.count <= 200, seen.insert(id).inserted {
                ids.append(id)
            }
        }
        let asr = ids.filter { asrModelPattern.has($0) }
        if !asr.isEmpty { return asr }
        return ids.filter { !ttsModelPattern.has($0) }
    }

    /// Sends 16 kHz mono PCM samples to `<address>/audio/transcriptions` and returns the recognized text.
    public static func transcribe(
        samples: [Float],
        sampleRate: Int = SpeechServer.sampleRate,
        config: SpeechServerConfig,
        apiKey: String = "",
        send: Sender? = nil
    ) async throws -> String {
        guard !samples.isEmpty else { return "" }
        var req = try request(config.address, path: "audio/transcriptions", key: apiKey, timeout: 10)
        let boundary = "TerpPilot-\(UUID().uuidString)"
        let wav = encodeWAV(samples: samples, sampleRate: sampleRate)
        let body = multipartBody(wav: wav, model: config.model, boundary: boundary)

        req.httpMethod = "POST"
        req.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")
        req.httpBody = body

        let (data, resp) = try await perform(req, timeout: 10, send: send)
        let status = (resp as? HTTPURLResponse)?.statusCode ?? 0
        guard (200...299).contains(status) else {
            throw Down(errorMessage(status: status, data: data))
        }
        return try parseTranscript(data)
    }

    /// Probes `<address>/audio/transcriptions` with a short silent WAV and returns round-trip latency in milliseconds.
    public static func test(
        config: SpeechServerConfig,
        apiKey: String = "",
        send: Sender? = nil
    ) async throws -> Int {
        let started = Date()
        let silence = [Float](repeating: 0, count: sampleRate / 2) // 0.5s
        _ = try await transcribe(samples: silence, config: config, apiKey: apiKey, send: send)
        return max(1, Int((Date().timeIntervalSince(started) * 1000).rounded()))
    }

    /// Parses JSON `{"text": "..."}` or plain-text responses from `/v1/audio/transcriptions`.
    public static func parseTranscript(_ data: Data) throws -> String {
        let raw = String(decoding: data, as: UTF8.self).trimmingCharacters(in: .whitespacesAndNewlines)
        if raw.first == "{" || raw.first == "[" || raw.first == "<" {
            guard let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any], let text = obj["text"] as? String else {
                throw Down("The speech server did not return a transcript.")
            }
            return text.trimmingCharacters(in: .whitespacesAndNewlines)
        }
        return raw
    }

    private static func perform(_ req: URLRequest, timeout: TimeInterval, send: Sender?) async throws -> (Data, URLResponse) {
        do {
            if let send { return try await send(req) }
            let cfg = URLSessionConfiguration.ephemeral
            cfg.timeoutIntervalForRequest = timeout
            cfg.timeoutIntervalForResource = timeout + 2
            if let url = req.url, WebBrain.isHome(url.absoluteString) || loopback(url, raw: url.absoluteString) {
                cfg.connectionProxyDictionary = [:]          // local or LAN speech servers never go through a proxy
            }
            try Task.checkCancellation()
            return try await URLSession(configuration: cfg).data(for: req, delegate: WebBrain.Stay())
        } catch let e as Down {
            throw e
        } catch let e as URLError {
            switch e.code {
            case .timedOut: throw Down("The speech server took too long to answer.")
            case .cannotConnectToHost, .networkConnectionLost: throw Down("Nothing is running at that speech server address.")
            case .cannotFindHost, .dnsLookupFailed: throw Down("There is no machine with that name.")
            default: throw Down("The speech server could not be reached.")
            }
        } catch {
            throw Down("The speech server could not be reached.")
        }
    }

    private static func errorMessage(status: Int, data: Data) -> String {
        if let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
            if let err = obj["error"] as? [String: Any], let msg = err["message"] as? String, !msg.isEmpty {
                return String(msg.prefix(160))
            }
            for k in ["error", "detail", "message"] {
                if let s = obj[k] as? String, !s.isEmpty { return String(s.prefix(160)) }
            }
        }
        if status == 404 { return "That server has no /audio/transcriptions endpoint. Check the address (including /v1)." }
        return "The speech server answered with error \(status)."
    }
}

/// Thread-safe energy-gated 16 kHz utterance buffer for local speech servers.
/// Keeps a short pre-roll so word starts are not clipped, and emits a complete utterance after a brief silence.
public final class ServerSpeechBuffer: @unchecked Sendable {
    private let lock = NSLock()
    private let speechThreshold: Float
    private let silenceSamples: Int
    private let preRollSamples: Int
    private let minSpeechSamples: Int
    private let maxUtteranceSamples: Int

    private var preRoll: [Float] = []
    private var active: [Float] = []
    private var inSpeech = false
    private var trailingQuiet = 0
    private var cooldownUntil = Date.distantPast

    public init(
        speechThreshold: Float = 0.012,
        silenceSeconds: Double = 0.38,
        preRollSeconds: Double = 0.25,
        minSpeechSeconds: Double = 0.18,
        maxUtteranceSeconds: Double = 25.0
    ) {
        self.speechThreshold = speechThreshold
        let rate = Double(SpeechServer.sampleRate)
        self.silenceSamples = max(1, Int(silenceSeconds * rate))
        self.preRollSamples = max(1, Int(preRollSeconds * rate))
        self.minSpeechSamples = max(1, Int(minSpeechSeconds * rate))
        self.maxUtteranceSamples = max(1, Int(maxUtteranceSeconds * rate))
    }

    /// Returns true while the speech server is in fallback cooldown after an error.
    public func inCooldown(at now: Date = Date()) -> Bool {
        lock.withLock { now < cooldownUntil }
    }

    /// Marks the server unavailable for `seconds` (default 20s) so Apple speech takes over cleanly.
    public func markFailed(cooldown seconds: TimeInterval = SpeechServer.retryCooldown, now: Date = Date()) {
        lock.withLock {
            cooldownUntil = now.addingTimeInterval(seconds)
        }
    }

    public var hasSpeech: Bool { lock.withLock { inSpeech } }

    /// Clears fallback cooldown after a successful server transcription.
    public func markHealthy() {
        lock.withLock { cooldownUntil = .distantPast }
    }

    /// Drops any buffered audio (e.g. on `Ears.cut()` or mute).
    public func reset() {
        lock.withLock {
            preRoll = []; active = []; inSpeech = false; trailingQuiet = 0
        }
    }

    /// Appends 16 kHz mono samples and returns a finalized utterance once trailing silence (or max length) is reached.
    public func append(_ samples: [Float]) -> [Float]? {
        guard !samples.isEmpty else { return nil }
        let rms = vDSP.rootMeanSquare(samples)
        return lock.withLock {
            if !inSpeech {
                if rms >= speechThreshold {
                    inSpeech = true
                    trailingQuiet = 0
                    active = preRoll + samples
                    preRoll = []
                } else {
                    preRoll.append(contentsOf: samples)
                    if preRoll.count > preRollSamples {
                        preRoll.removeFirst(preRoll.count - preRollSamples)
                    }
                    return nil
                }
            } else {
                active.append(contentsOf: samples)
                if rms >= speechThreshold {
                    trailingQuiet = 0
                } else {
                    trailingQuiet += samples.count
                }
            }

            if active.count >= maxUtteranceSamples || trailingQuiet >= silenceSamples {
                let captured = active
                active = []; inSpeech = false; trailingQuiet = 0
                return captured.count >= minSpeechSamples ? captured : nil
            }
            return nil
        }
    }

    /// Forces any in-progress spoken audio to flush immediately.
    public func flush() -> [Float]? {
        lock.withLock {
            guard inSpeech, active.count >= minSpeechSamples else {
                active = []; inSpeech = false; trailingQuiet = 0
                return nil
            }
            let captured = active
            active = []; inSpeech = false; trailingQuiet = 0
            return captured
        }
    }
}
