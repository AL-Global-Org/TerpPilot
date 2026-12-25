import Foundation

/// The official `claude` program, as the user signed it in. One long-lived process per conversation, all tools removed.
public final class ClaudeBrain: Brain, @unchecked Sendable {
    public let name: String, room = 48_000, sees = true
    private let rules: String, tools: String, once: Bool
    private let lock = NSRecursiveLock()            // getting ready and the first question may come at the same moment, and need the same one
    private var p: Program?, spare: Program?, late: Program?, told = 0          // late: its answer was whole, but it has not said yet that it is ready
    /// It uses the plan it is signed in with, never a key that is billed, and nothing of a Claude Code that Terp may have been started from.
    static func drop(_ names: some Sequence<String>) -> [String] { names.filter { ($0.hasPrefix("CLAUDE") || $0.hasPrefix("ANTHROPIC")) && !["CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN"].contains($0) } }
    private static var drop: [String] { drop(ProcessInfo.processInfo.environment.keys) }

    /// `once`: there will be no second conversation, so none is kept ready.
    public init(model: String, rules: String, web: Bool = false, once: Bool = false) { name = model; self.rules = rules; tools = web ? "WebSearch" : ""; self.once = once }
    public static let login = Login(find: { Program.claude() }, check: ["auth", "status"], start: ["auth", "login"], drop: { drop })
    public static var installed: Bool { login.installed }

    private func start() throws -> Program {
        lock.lock(); defer { lock.unlock() }
        if let p, p.running { return p }
        told = 0
        let made = try spare.flatMap { $0.running ? $0 : nil } ?? make()
        spare = nil; p = made
        return made
    }
    private func make() throws -> Program {
        guard let exe = Program.claude() else { throw Down("Claude Code is not installed on this Mac.") }
        return try Program(exe, ["-p", "--model", name, "--effort", "low", "--input-format", "stream-json", "--output-format", "stream-json", "--include-partial-messages", "--verbose", "--tools", tools]
            + (tools.isEmpty ? [] : ["--allowedTools", tools]) + ["--setting-sources", "", "--strict-mcp-config", "--no-session-persistence", "--system-prompt", rules], drop: Self.drop, add: ["MAX_THINKING_TOKENS": "0"])
    }

    public func warm() async throws { _ = try start() }
    /// What one window said must not work on in the next request, so each gets a conversation of its own. The next one was started while the last was answering.
    public func fresh() { lock.withLock { if told > 0 { p?.kill(); p = nil } } }

    public func ask(_ text: String, picture: Data?, onText: @escaping @Sendable (String) -> Void) async throws -> String {
        var (p, waits) = try lock.withLock { () -> (Program, Bool) in
            let p = try start()
            told += text.count
            if !once, spare?.running != true { spare = try? make() }
            defer { late = nil }
            return (p, late === p)
        }
        while waits {
            do { waits = try await p.json()["type"] as? String != "result" } catch { throw Self.down(p.said) }
        }
        var content: [[String: Any]] = [["type": "text", "text": text]]
        if let picture { content.insert(["type": "image", "source": ["type": "base64", "media_type": "image/jpeg", "data": picture.base64EncodedString()]], at: 0) }
        let message: [String: Any] = ["type": "user", "message": ["role": "user", "content": content]]
        try p.send(message)
        var silent = true, end = Ending()
        while true {
            let e: [String: Any]
            do { e = try await p.json() } catch {
                // It now and then dies at the start, when another Claude is just writing the settings they share. Not when it was ended from here.
                guard silent, let other = try lock.withLock({ () -> Program? in
                    guard self.p === p else { return nil }
                    self.p = nil; defer { told = text.count }; return try start()
                }) else { throw Self.down(p.said) }
                silent = false; p = other; try p.send(message); continue
            }
            silent = false
            if e["type"] as? String == "stream_event", let v = e["event"] as? [String: Any] {
                if let t = (v["delta"] as? [String: Any])?["text"] as? String { onText(t) }
                // It tidies up for a moment before it reports the same again.
                if let all = end.add(v) { lock.withLock { late = p }; return all }
            } else if e["type"] as? String == "result" {
                let text = e["result"] as? String ?? ""
                if e["is_error"] as? Bool == true { throw Self.down(text) }
                return text
            }
        }
    }
    /// Tells from the stream when an answer is whole, and what its last part says, after any search.
    struct Ending {
        private var text = "", why = ""
        mutating func add(_ v: [String: Any]) -> String? {
            let d = v["delta"] as? [String: Any]
            switch v["type"] as? String {
            case "message_start": text = ""; why = ""
            case "content_block_delta": if d?["type"] as? String == "text_delta" { text += d?["text"] as? String ?? "" }
            case "message_delta": why = d?["stop_reason"] as? String ?? why
            case "message_stop": if why == "end_turn", !text.isEmpty { return text }
            default: break
            }
            return nil
        }
    }
    static func down(_ why: String) -> Down {
        if Rule(#"/login|not logged in|oauth token|authentication_error|invalid api key"#, .caseInsensitive).has(why) { return Down("Claude Code is signed out on this Mac. Press Sign in under Settings, Brain, then ask me again.") }
        if let m = Rule(#"(?:you've hit|you have hit|usage limit|limit reached)[^\n]{0,90}"#, .caseInsensitive).find(why)?[0] { return Down(m.capital) }
        return Down("Claude stopped working on that. Ask me once more.")
    }
    /// It has no way to be interrupted that keeps the conversation, so the process ends and the next question starts another.
    public func stop() { lock.withLock { p?.kill(); p = nil } }
    public func close() { stop(); lock.withLock { spare?.kill(); spare = nil } }
}
