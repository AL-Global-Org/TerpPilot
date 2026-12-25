import AVFoundation
import Accelerate
import Speech

/// How loud each part of the sound is right now, for everything on screen that moves with a voice.
public final class Levels: @unchecked Sendable {
    public static let count = 24
    private let lock = NSLock()
    private var bands = [Float](repeating: 0, count: count), loud: Float = 0
    public init() {}
    public var now: [Float] { lock.withLock { bands } }
    public var loudness: Float { lock.withLock { loud } }
    #if DEBUG
    public func pretend() {
        lock.withLock {
            bands = (0..<Self.count).map { i -> Float in
                let x = Float(i)
                let wave: Float = abs(sin(x * 0.9 + 0.6))
                return 0.2 + 0.5 * wave * (1 - x / 34)
            }
            loud = 0.6
        }
    }
    #endif
    public func rest() { lock.withLock { bands = bands.map { _ in 0 }; loud = 0 } }

    private let setup = vDSP.FFT(log2n: 10, radix: .radix2, ofType: DSPSplitComplex.self)!
    private let window = vDSP.window(ofType: Float.self, usingSequence: .hanningDenormalized, count: 1024, isHalfWindow: false)

    func take(_ samples: UnsafeBufferPointer<Float>, rate: Double) {
        guard samples.count >= 256 else { return }
        let level = vDSP.rootMeanSquare(samples)
        var x = [Float](repeating: 0, count: 1024)
        let n = min(1024, samples.count)
        for i in 0..<n { x[i] = samples[samples.count - n + i] }
        x = vDSP.multiply(x, window)
        var re = [Float](repeating: 0, count: 512), im = re, power = re
        re.withUnsafeMutableBufferPointer { r in im.withUnsafeMutableBufferPointer { i in
            var s = DSPSplitComplex(realp: r.baseAddress!, imagp: i.baseAddress!)
            x.withUnsafeBytes { vDSP.convert(interleavedComplexVector: Array($0.bindMemory(to: DSPComplex.self)), toSplitComplexVector: &s) }
            setup.forward(input: s, output: &s)
            vDSP.squareMagnitudes(s, result: &power)
        } }
        var out = [Float](repeating: 0, count: Self.count)
        let low = 90.0, high = min(6500, rate * 0.47)
        for b in 0..<Self.count {                       // equal steps for the ear, not for the numbers
            let f0 = low * pow(high / low, Double(b) / Double(Self.count)), f1 = low * pow(high / low, Double(b + 1) / Double(Self.count))
            let i0 = min(510, max(1, Int(f0 / rate * 1024))), i1 = min(511, max(i0 + 1, Int(f1 / rate * 1024)))
            let db = 10 * log10(power[i0..<i1].reduce(0, +) / Float(i1 - i0) + 1e-9) - 12
            out[b] = min(1, max(0, (db + 34) / 52))
        }
        lock.withLock {
            loud = level
            for b in 0..<Self.count { bands[b] += (out[b] - bands[b]) * (out[b] > bands[b] ? 0.65 : 0.22) }
        }
    }
}

/// Hears English on this Mac. No sound leaves it. The microphone is open between `start` and `stop`, and never otherwise.
public final class Ears: @unchecked Sendable {
    public let levels = Levels()
    /// Everything heard since the last `cut`, again and again while it grows.
    /// The number tells which `cut` it came after: what was on its way before the last one does not count any more.
    public var heard: @Sendable (String, Int) -> Void = { _, _ in }
    public var age: Int { lock.withLock { cuts } }
    public var broke: @Sendable (String) -> Void = { _ in }
    /// Called once when a configured speech server fails and Apple's built-in recognition takes over.
    public var onServerNotice: @Sendable (String) -> Void = { _ in }
    /// Optional local/LAN speech server (`/v1/audio/transcriptions`). Apple's recognition stays the default and automatic fallback.
    public var speechServer: SpeechServerConfig {
        get { lock.withLock { _speechServer } }
        set { lock.withLock { _speechServer = newValue; serverNoticed = false }; serverBuffer.markHealthy(); serverBuffer.reset() }
    }
    public var speechServerKey: String {
        get { lock.withLock { _speechServerKey } }
        set { lock.withLock { _speechServerKey = newValue } }
    }

    private let lock = NSLock(), converting = NSLock()
    private var engine: AVAudioEngine?, analyzer: SpeechAnalyzer?, feed: AsyncStream<AnalyzerInput>.Continuation?, reader: Task<Void, Never>?
    private var converter: AVAudioConverter?, single: AVAudioConverter?, format: AVAudioFormat?
    private struct Piece { let raw: String, text: String, start: CMTime, end: CMTime }          // as it was heard, and what of it was not dealt with yet
    private var kept: [Piece] = [], seen: [Piece] = [], from = CMTime.zero, hard = CMTime.zero, clock = CMTime.zero, told = CMTime.zero, _muted = false, cuts = 0, telling = Telling()
    private var line: Task<Void, Never>?, watch: NSObjectProtocol?, hints: [String] = []
    private var _speechServer = SpeechServerConfig(), _speechServerKey = "", serverNoticed = false, serverPending = false, serverText = ""
    private var serverQueue: [(samples: [Float], age: Int)] = []
    private var serverTask: Task<Void, Never>?
    private let serverBuffer = ServerSpeechBuffer()
    public var muted: Bool { get { lock.withLock { _muted } } set { lock.withLock { _muted = newValue }; if newValue { levels.rest(); serverBuffer.reset() } } }

    public init() {}

    public static func locale() async -> Locale? {
        let mine = Locale.current.language.languageCode?.identifier == "en" ? Locale.current : Locale(identifier: "en_US")
        if let l = await SpeechTranscriber.supportedLocale(equivalentTo: mine) { return l }
        return await SpeechTranscriber.supportedLocale(equivalentTo: Locale(identifier: "en_US"))
    }

    /// Makes sure the speech model is on this Mac. macOS downloads it once.
    public static func prepare() async throws {
        guard SpeechTranscriber.isAvailable, let l = await locale() else { throw Down("This Mac cannot turn speech into text by itself. You can still type.") }
        let t = SpeechTranscriber(locale: l, transcriptionOptions: [], reportingOptions: [], attributeOptions: [])
        if let r = try await AssetInventory.assetInstallationRequest(supporting: [t]) { try await r.downloadAndInstall() }
    }

    private func listen() async throws -> AVAudioFormat {
        try await Self.prepare()
        guard let l = await Self.locale() else { throw Down("English speech is not available on this Mac.") }
        let t = SpeechTranscriber(locale: l, transcriptionOptions: [], reportingOptions: [.volatileResults, .fastResults], attributeOptions: [])
        let a = SpeechAnalyzer(modules: [t], options: .init(priority: .userInitiated, modelRetention: .processLifetime))
        guard let f = await SpeechAnalyzer.bestAvailableAudioFormat(compatibleWith: [t]) else { throw Down("The speech model did not load.") }
        try? await a.setContext(Self.context(lock.withLock { hints }))
        try await a.prepareToAnalyze(in: f)
        let (stream, put) = AsyncStream<AnalyzerInput>.makeStream()
        lock.withLock { analyzer = a; feed = put; format = f; kept = []; seen = []; from = .zero; hard = .zero; clock = .zero; told = .zero; telling = Telling() }
        reader = Task { [weak self] in
            do { for try await r in t.results { self?.got(String(r.text.characters), r.range, r.isFinal) } }
            catch is CancellationError {} catch { self?.broke("I stopped hearing you. Try again.") }
        }
        try await a.start(inputSequence: stream)
        return f
    }

    func got(_ raw: String, _ range: CMTimeRange, _ final: Bool) {
        let new: (String, Int)? = lock.withLock {
            let slack = CMTime(value: 1, timescale: 40)
            if range.start < hard - slack { return nil }                // words from before a question are no answer to it, not even in part
            guard let text = left(raw, range.start, range.end, final) else { return nil }
            told = max(told, range.end)
            let piece = Piece(raw: raw, text: text, start: range.start, end: range.end)
            seen.append(piece); if seen.count > 400 { seen.removeFirst(200) }
            let now = (kept.map(\.text).joined() + text).flat
            if final, !kept.isEmpty || !Words.clean(text).isEmpty { kept.append(piece) }
            let tell = telling.hear(now), age = cuts
            return tell.map { ($0, age) }
        }
        if let (all, age) = new { heard(all, age) }
    }

    /// What of this piece was not dealt with yet. It may have begun before that, so that old words are in it.
    private func left(_ raw: String, _ start: CMTime, _ end: CMTime, _ final: Bool) -> String? {
        Self.rest(raw, start.seconds, end.seconds, from: from.seconds, final: final, old: seen.last { $0.end <= from + CMTime(value: 1, timescale: 40) && abs(($0.start - start).seconds) < 0.3 }?.raw)
    }
    /// `old`: how the same piece read when it was dealt with. "Next song" that is heard once more, a little longer, is not a second command.
    static func rest(_ text: String, _ start: Double, _ end: Double, from: Double, final: Bool, old: String?) -> String? {
        let slack = 0.025
        if end <= from + slack { return nil }
        if from - start <= slack { return text }
        guard final else { return nil }                     // what is still open will be cut in two
        if let old {
            let a = Words.clean(old), all = text.split(whereSeparator: \.isWhitespace).map(String.init)
            var had: [String] = [], i = 0
            while i < all.count, had.count < a.count || Words.clean(all[i]).isEmpty { had += Words.clean(all[i]); i += 1 }          // "… Undo." is one word in two pieces
            if !a.isEmpty, had == a { return i < all.count ? " " + all[i...].joined(separator: " ") : nil }
        }
        return from - start > end - from ? nil : text
    }

    /// Up to where the words told so far go.
    public var place: CMTime { lock.withLock { told } }
    /// What was heard so far has been dealt with. From here on, only what comes next counts. With a `place`, only up to there: what was said after it stays, and is told again.
    /// `question`: nothing that began before now may count.
    /// Gives what is left. `tell`: also through `heard`.
    @discardableResult public func cut(_ place: CMTime? = nil, question: Bool = false, tell: Bool = true) -> String {
        serverBuffer.reset()
        let (a, at, more, age) = lock.withLock { () -> (SpeechAnalyzer?, CMTime, String, Int) in
            // What was told may end a little after the sound that was counted.
            let now = max(clock, told); from = max(from, min(place ?? now, now)); cuts += 1; serverText = ""; serverQueue = []
            kept = place == nil ? [] : kept.compactMap { p in left(p.raw, p.start, p.end, true).map { Piece(raw: p.raw, text: $0, start: p.start, end: p.end) } }
            if let i = seen.lastIndex(where: { $0.end <= from }), i > 0 { seen.removeFirst(i) }
            if question { hard = from }
            return (analyzer, min(from, clock), telling.cut(kept.map(\.text).joined().flat), cuts)
        }
        if tell, !more.isEmpty { heard(more, age) }
        Task { try? await a?.finalize(through: at) }
        return more
    }

    /// Flushes any buffered speech-server audio (e.g. when a push-to-talk key is released) and waits for pending server requests.
    public func flush() async {
        let (cfg, key) = lock.withLock { (_speechServer, _speechServerKey) }
        guard cfg.enabled, !cfg.address.trimmingCharacters(in: .whitespaces).isEmpty else { return }
        if !serverBuffer.inCooldown(), let tail = serverBuffer.flush() {
            enqueueForSpeechServer(tail, config: cfg, apiKey: key)
        }
        let task = lock.withLock { serverTask }
        await task?.value
    }

    /// Names on the screen and of the apps here, so that they are written the way they are spelled. They stay on this Mac.
    public func expect(_ names: [String]) {
        let a = lock.withLock { () -> SpeechAnalyzer? in hints = names; return analyzer }
        guard let a else { return }
        Task { try? await a.setContext(Self.context(names)) }
    }
    private static func context(_ names: [String]) -> AnalysisContext {
        let c = AnalysisContext()
        c.contextualStrings[.general] = ["Terp", "TerpPilot", "Safari", "Finder", "Xcode", "Excalidraw", "GitHub", "YouTube", "Codex", "Claude"] + names
        return c
    }

    private func take(_ b: AVAudioPCMBuffer) {
        let quiet = muted
        if !quiet, let c = b.floatChannelData { levels.take(UnsafeBufferPointer(start: c[0], count: Int(b.frameLength)), rate: b.format.sampleRate) }
        guard !quiet else { return }

        let (cfg, key, appleReady) = lock.withLock { (_speechServer, _speechServerKey, format.flatMap { f in feed.map { (f, $0) } }) }
        let useServer = cfg.enabled && !cfg.address.trimmingCharacters(in: .whitespaces).isEmpty && !serverBuffer.inCooldown()
        if useServer {
            if let mono = Self.extractMonoFloats(b) {
                let pcm16 = SpeechServer.resampleTo16k(mono, from: b.format.sampleRate)
                if let utterance = serverBuffer.append(pcm16) {
                    enqueueForSpeechServer(utterance, config: cfg, apiKey: key)
                }
            }
            return
        }

        guard let (f, put) = appleReady else { return }
        converting.lock(); defer { converting.unlock() }
        var out = b
        if b.format != f {
            guard let made = fit(b, f) else { return }
            out = made
        }
        guard out.frameLength > 0 else { return }
        lock.withLock { clock = clock + CMTime(value: CMTimeValue(out.frameLength), timescale: CMTimeScale(f.sampleRate)) }
        put.yield(AnalyzerInput(buffer: out))
    }

    private static func extractMonoFloats(_ b: AVAudioPCMBuffer) -> [Float]? {
        let n = Int(b.frameLength)
        guard n > 0, let from = b.floatChannelData else { return nil }
        let step = b.format.isInterleaved ? Int(b.format.channelCount) : 1
        var out = [Float](repeating: 0, count: n)
        for i in 0..<n { out[i] = from[0][i * step] }
        return out
    }

    /// Enqueues an utterance for serial transcription so follow-up speech is never dropped while a prior request is in flight.
    private func enqueueForSpeechServer(_ samples: [Float], config: SpeechServerConfig, apiKey: String) {
        let shouldStart: Bool = lock.withLock {
            if serverQueue.count >= 4 { serverQueue.removeFirst() }
            serverQueue.append((samples, cuts))
            guard !serverPending else { return false }
            serverPending = true
            return true
        }
        guard shouldStart else { return }
        let t = Task { [weak self] in
            await self?.drainSpeechServer(config: config, apiKey: apiKey)
        }
        lock.withLock { serverTask = t }
    }

    private func drainSpeechServer(config: SpeechServerConfig, apiKey: String) async {
        while true {
            let next: (samples: [Float], age: Int, prompt: String)? = lock.withLock {
                guard !serverQueue.isEmpty else {
                    serverPending = false
                    serverTask = nil
                    return nil
                }
                let item = serverQueue.removeFirst()
                return (item.samples, item.age, hints.prefix(30).joined(separator: ", "))
            }
            guard let next else { return }
            if lock.withLock({ cuts != next.age }) { continue }

            do {
                let text = try await SpeechServer.transcribe(samples: next.samples, config: config, apiKey: apiKey, prompt: next.prompt)
                serverBuffer.markHealthy()
                lock.withLock { serverNoticed = false }
                let cleaned = text.flat
                guard !cleaned.isEmpty else { continue }
                let emit: (String, Int)? = lock.withLock {
                    guard cuts == next.age else { return nil }
                    serverText = serverText.isEmpty ? cleaned : "\(serverText) \(cleaned)"
                    return (serverText, next.age)
                }
                if let (all, currentAge) = emit {
                    heard(all, currentAge)
                }
            } catch {
                serverBuffer.markFailed()
                let pendingAfterFailure: [[Float]] = lock.withLock {
                    let rest = serverQueue.filter { $0.age == next.age }.map(\.samples)
                    serverQueue = []
                    return [next.samples] + rest
                }
                let shouldNotify: Bool = lock.withLock {
                    let first = !serverNoticed
                    serverNoticed = true
                    return first
                }
                if shouldNotify {
                    let reason = (error as? Down)?.description ?? "The speech server could not be reached."
                    onServerNotice("\(reason) Using Apple speech recognition until it is back.")
                }
                // Start Apple's on-device recognizer and feed the failed utterance straight into it so this very sentence is not lost.
                let needsApple = lock.withLock { analyzer == nil }
                if needsApple {
                    _ = try? await listen()
                }
                for chunk in pendingAfterFailure {
                    await feedFallbackToApple(chunk)
                }
                lock.withLock { serverPending = false; serverTask = nil }
                return
            }
        }
    }

    /// Feeds 16 kHz mono samples from a failed server attempt into Apple's SpeechAnalyzer so the sentence is recovered automatically.
    private func feedFallbackToApple(_ samples: [Float]) async {
        guard !samples.isEmpty,
              let srcFmt = AVAudioFormat(commonFormat: .pcmFormatFloat32, sampleRate: Double(SpeechServer.sampleRate), channels: 1, interleaved: false),
              let srcBuf = AVAudioPCMBuffer(pcmFormat: srcFmt, frameCapacity: AVAudioFrameCount(samples.count)),
              let ch = srcBuf.floatChannelData else { return }
        samples.withUnsafeBufferPointer { ptr in
            if let base = ptr.baseAddress { ch[0].update(from: base, count: samples.count) }
        }
        srcBuf.frameLength = AVAudioFrameCount(samples.count)
        guard let (a, f, put) = lock.withLock({ () -> (SpeechAnalyzer, AVAudioFormat, AsyncStream<AnalyzerInput>.Continuation)? in
            guard let a = analyzer, let f = format, let put = feed else { return nil }
            return (a, f, put)
        }) else { return }

        let converted: AVAudioPCMBuffer? = converting.withLock {
            srcBuf.format == f ? srcBuf : fit(srcBuf, f)
        }
        guard let out = converted, out.frameLength > 0 else { return }
        let at: CMTime = lock.withLock {
            clock = clock + CMTime(value: CMTimeValue(out.frameLength), timescale: CMTimeScale(f.sampleRate))
            return clock
        }
        put.yield(AnalyzerInput(buffer: out))
        try? await a.finalize(through: at)
    }

    /// In the speech model's format. Multi-channel layouts (such as CoreAudio DiscreteInOrder aggregates) can silently convert to all-zero mono in AVAudioConverter, so extract mono first whenever targeting 1 channel.
    private func fit(_ b: AVAudioPCMBuffer, _ f: AVAudioFormat) -> AVAudioPCMBuffer? {
        Self.fitBuffer(b, to: f, converter: &converter, single: &single)
    }
    static func fitBuffer(_ b: AVAudioPCMBuffer, to f: AVAudioFormat, converter: inout AVAudioConverter?, single: inout AVAudioConverter?) -> AVAudioPCMBuffer? {
        if f.channelCount == 1, b.format.channelCount > 1, let mono = Self.firstChannel(b) {          // whole numbers instead of Float32 go the ordinary way
            if mono.format == f { return mono }
            if single?.inputFormat != mono.format { single = AVAudioConverter(from: mono.format, to: f); single?.primeMethod = .none }
            return single.flatMap { Self.convert(mono, $0, f) }
        }
        if converter?.inputFormat != b.format { converter = AVAudioConverter(from: b.format, to: f); converter?.primeMethod = .none }
        return converter.flatMap { Self.convert(b, $0, f) }
    }
    static func convert(_ b: AVAudioPCMBuffer, _ c: AVAudioConverter, _ f: AVAudioFormat) -> AVAudioPCMBuffer? {
        guard let made = AVAudioPCMBuffer(pcmFormat: f, frameCapacity: AVAudioFrameCount(Double(b.frameLength) * f.sampleRate / b.format.sampleRate) + 32) else { return nil }
        var given = false, error: NSError?
        let s = c.convert(to: made, error: &error) { _, s in if given { s.pointee = .noDataNow; return nil }; given = true; s.pointee = .haveData; return b }
        return s == .error || error != nil ? nil : made
    }
    /// Channel 0 of a buffer, as mono Float32 at the same rate.
    static func firstChannel(_ b: AVAudioPCMBuffer) -> AVAudioPCMBuffer? {
        guard let from = b.floatChannelData, let mono = AVAudioFormat(commonFormat: .pcmFormatFloat32, sampleRate: b.format.sampleRate, channels: 1, interleaved: false),
              let out = AVAudioPCMBuffer(pcmFormat: mono, frameCapacity: max(1, b.frameLength)), let to = out.floatChannelData else { return nil }
        let step = b.format.isInterleaved ? Int(b.format.channelCount) : 1
        for i in 0..<Int(b.frameLength) { to[0][i] = from[0][i * step] }
        out.frameLength = b.frameLength
        return out
    }

    // Opening and closing take their turns, in the order they were asked for: a quick double tap must not open twice, or leave the microphone on.
    private func inTurn<T: Sendable>(_ f: @escaping @Sendable () async -> T) -> Task<T, Never> {
        lock.withLock {
            let before = line, t = Task { await before?.value; return await f() }
            line = Task { _ = await t.value }
            return t
        }
    }
    public func open() -> Task<Result<Void, Error>, Never> { inTurn { do { try await self.start(); return .success(()) } catch { await self.end(); return .failure(error) } } }
    @discardableResult public func close() -> Task<Void, Never> { inTurn { await self.end() } }
    public func stop() async { await close().value }

    private func start() async throws {
        await end()
        guard await AVCaptureDevice.requestAccess(for: .audio) else { throw Down("Allow the microphone in System Settings, Privacy & Security, then try again.") }
        serverBuffer.reset()
        lock.withLock { serverText = ""; serverQueue = []; serverPending = false; serverTask = nil }
        let useServer = lock.withLock { _speechServer.enabled && !_speechServer.address.trimmingCharacters(in: .whitespaces).isEmpty } && !serverBuffer.inCooldown()
        if !useServer {
            _ = try await listen()
        }
        let e = AVAudioEngine()
        engine = e
        try tap(e)
        // Headphones in or out, another microphone, a call that takes over: the engine stops by itself then, and nobody would notice.
        watch = NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: e, queue: nil) { [weak self] _ in self?.again(e) }
    }
    private func again(_ e: AVAudioEngine) {
        _ = inTurn {
            guard self.engine === e else { return }
            for wait in [0.1, 0.4, 1.0] {
                try? await Task.sleep(for: .seconds(wait))
                e.inputNode.removeTap(onBus: 0); e.stop()
                if (try? self.tap(e)) != nil { return }
            }
            await self.end()
            self.broke("The microphone went away. Press the key to try again.")
        }
    }
    private func tap(_ e: AVAudioEngine) throws {
        let i = e.inputNode, f = i.outputFormat(forBus: 0)
        guard f.sampleRate > 0, f.channelCount > 0 else { throw Down("No microphone found. Plug one in, then try again.") }
        i.installTap(onBus: 0, bufferSize: 1024, format: nil) { [weak self] b, _ in self?.take(b) }        // nil: whatever the microphone gives at that moment
        e.prepare()
        do { try e.start() } catch { i.removeTap(onBus: 0); throw Down("The microphone could not be opened.") }
    }

    /// The same path with a recording instead of the microphone, at real speed. For tests.
    public func play(_ file: URL, silence: Double = 1.5) async throws {
        _ = try await listen()
        let f = try AVAudioFile(forReading: file), size: AVAudioFrameCount = 1024
        while f.framePosition < f.length {
            guard let b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: size) else { return }
            try f.read(into: b, frameCount: size)
            take(b)
            try await Task.sleep(for: .seconds(Double(b.frameLength) / f.processingFormat.sampleRate))
        }
        for _ in 0..<Int(silence * f.processingFormat.sampleRate / Double(size)) {
            guard let b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: size) else { return }
            b.frameLength = size
            take(b)
            try await Task.sleep(for: .seconds(Double(size) / f.processingFormat.sampleRate))
        }
    }

    private func end() async {
        if let watch { NotificationCenter.default.removeObserver(watch) }
        watch = nil
        engine?.inputNode.removeTap(onBus: 0); engine?.stop(); engine = nil
        serverBuffer.reset()
        let (a, p, st) = lock.withLock { () -> (SpeechAnalyzer?, AsyncStream<AnalyzerInput>.Continuation?, Task<Void, Never>?) in
            let x = (analyzer, feed, serverTask)
            analyzer = nil; feed = nil; kept = []; seen = []; serverQueue = []; serverPending = false; serverText = ""; serverTask = nil
            return x
        }
        st?.cancel()
        p?.finish()
        reader?.cancel(); reader = nil
        await a?.cancelAndFinishNow()
        converting.withLock { converter = nil; single = nil }
        levels.rest()
    }
}
