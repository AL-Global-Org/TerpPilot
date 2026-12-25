import Foundation

/// `codex app-server` on the user's own ChatGPT plan: read-only sandbox, no tools, one thread per conversation.
public final class CodexBrain: Brain, @unchecked Sendable {
    public private(set) var name: String
    public let room = 48_000, sees = true
    private let rules: String, web: Bool, effort: String
    private let lock = NSLock()
    @Locked private var p: Program?
    @Locked private var thread: String?
    @Locked private var turn: String?
    @Locked private var asked = false
    @Locked private var again = false
    @Locked private var late = false                        // its answer was whole, but its turn is not over yet
    private var _n = 0, last: Task<String, Error>?, ended = 0          // how often it was told to stop. What was asked before that is not begun any more
    private func number() -> Int { lock.withLock { _n += 1; return _n } }
    private static let fine: Set<String> = ["userMessage", "agentMessage", "reasoning"]
    // Its own agent gets nothing to work with. It is here to write text.
    private static let off = ["plugins", "apps", "shell_tool", "unified_exec", "browser_use", "browser_use_external", "computer_use", "multi_agent", "in_app_browser", "image_generation"]
    private static let keys = ["OPENAI_API_KEY", "CODEX_API_KEY", "CODEX_ACCESS_TOKEN"]      // never bill per call

    public init(model: String?, rules: String, web: Bool = false, effort: String = "low") {
        name = model ?? ""; self.rules = rules; self.web = web; self.effort = effort
    }

    public static var installed: Bool { Program.find("codex") != nil }

    /// Tool servers the user set up in Codex, so that each can be switched off for this process only. Only their names are read.
    private static func servers() -> [String] {
        let home = ProcessInfo.processInfo.environment["CODEX_HOME"].map { URL(fileURLWithPath: $0) } ?? FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent(".codex")
        guard let text = try? String(contentsOf: home.appendingPathComponent("config.toml"), encoding: .utf8) else { return [] }
        let found = Rule(#"^\s*\[mcp_servers\.("[^"\]]+"|[A-Za-z0-9_-]+)"#, .anchorsMatchLines).all(text).compactMap { $0[1] }
        return Array(Set(found))
    }

    private func start() async throws -> Program {
        if let p, p.running { return p }
        guard let exe = Program.find("codex") else { throw Down("Codex is not installed on this Mac.") }
        thread = nil; late = false
        let made = try Program(exe, ["app-server"] + Self.servers().flatMap { ["-c", "mcp_servers.\($0).enabled=false"] } + Self.off.flatMap { ["--disable", $0] } + ["-c", "web_search=\"\(web ? "live" : "disabled")\""], drop: Self.keys)
        p = made
        do {
            _ = try await rpc("initialize", ["clientInfo": ["name": "terppilot", "title": "TerpPilot", "version": "0.3"]])
            try made.send(["jsonrpc": "2.0", "method": "initialized"])
            let who = try await rpc("account/read", [:])["account"] as? [String: Any]
            guard let who else { throw Down("ChatGPT is signed out in Codex. Run codex login in Terminal, then try again.") }
            guard who["type"] as? String == "chatgpt" else { throw Down("Codex is signed in with a key, so this would be billed. Sign in with ChatGPT, then try again.") }
            let left = (try await rpc("mcpServerStatus/list", [:])["data"] as? [[String: Any]] ?? []).filter { s in
                (s["tools"] as? [String: Any]).map { !$0.isEmpty } ?? (s["tools"] as? [Any]).map { !$0.isEmpty } ?? false
            }.compactMap { $0["name"] as? String }
            guard left.isEmpty else { throw Down("Codex still offers tools to its own agent: \(left.prefix(4).joined(separator: ", ")). I will not use it like that.") }
            if name.isEmpty {
                let models = try await rpc("model/list", [:])["data"] as? [[String: Any]] ?? []
                let ids = models.compactMap { $0["model"] as? String }
                name = ids.first { $0 == "gpt-6.2-sol" } ?? models.first { $0["isDefault"] as? Bool == true }?["model"] as? String ?? ids.first ?? "gpt-6.2-sol"
            }
        } catch { made.kill(); p = nil; throw error }
        return made
    }

    private func open() async throws -> String {
        _ = try await start()
        if let thread { return thread }
        let r = try await rpc("thread/start", ["model": name, "cwd": FileManager.default.temporaryDirectory.path, "approvalPolicy": "never", "sandbox": "read-only", "baseInstructions": rules, "ephemeral": true])
        guard let id = (r["thread"] as? [String: Any])?["id"] as? String else { throw Down("Codex did not start a conversation.") }
        thread = id; asked = false
        return id
    }

    private func rpc(_ method: String, _ params: [String: Any]) async throws -> [String: Any] {
        guard let p else { throw Down("Codex is not running.") }
        let mine = number()
        try p.send(["jsonrpc": "2.0", "id": mine, "method": method, "params": params])
        while true {
            let m = try await p.json()
            if m["method"] != nil { try refuse(m); continue }
            guard (m["id"] as? NSNumber)?.intValue == mine else { continue }
            if let e = m["error"] as? [String: Any] { throw Self.down(e["message"] as? String ?? "\(e)") }
            return m["result"] as? [String: Any] ?? [:]
        }
    }
    /// Whatever it asks permission for: always no.
    private func refuse(_ m: [String: Any]) throws {
        if let id = m["id"] { try p?.send(["jsonrpc": "2.0", "id": id, "error": ["code": -32000, "message": "Not available."]]) }
    }

    static func down(_ why: String) -> Down {
        if Rule(#"\b401\b|unauthori[sz]ed|token_(?:revoked|expired|invalidated)|signed out|sign in again|could not be refreshed"#, .caseInsensitive).has(why) { return Down("ChatGPT is signed out in Codex. Run codex login in Terminal, then try again.") }
        if let m = Rule(#"(?:you've hit|you have hit|usage limit|limit reached)[^\n]{0,90}"#, .caseInsensitive).find(why)?[0] { return Down(m.capital) }
        return Down("ChatGPT had a problem: " + why.flat.cut(140))
    }

    public func warm() async throws { _ = try await inTurn { try await self.open() } }
    public func fresh() { again = asked }

    /// One question at a time. After a "stop" the old one still has to end before the next can read from the same line.
    public func ask(_ text: String, picture: Data?, onText: @escaping @Sendable (String) -> Void) async throws -> String {
        let mine = lock.withLock { ended }
        asked = true                                        // also while it still waits for its turn
        return try await inTurn { guard self.lock.withLock({ self.ended }) == mine else { throw Down("Stopped.") }; return try await self.one(text, picture, mine, onText) }
    }
    private func inTurn(_ f: @escaping () async throws -> String) async throws -> String {
        let t = lock.withLock { () -> Task<String, Error> in
            let before = last, mine = Task { _ = try? await before?.value; return try await f() }
            last = mine
            return mine
        }
        return try await t.value
    }
    private func one(_ text: String, _ picture: Data?, _ mine: Int, _ onText: @escaping @Sendable (String) -> Void) async throws -> String {
        while late {
            guard let p, p.running, let m = try? await p.json() else { late = false; break }
            if m["id"] != nil, m["method"] != nil { try refuse(m) }
            if m["method"] as? String == "turn/completed" { late = false }
        }
        if again { thread = nil; again = false }
        let id = try await open()
        asked = true
        var input: [[String: Any]] = [["type": "text", "text": text, "text_elements": []]]
        if let picture { input.insert(["type": "image", "url": "data:image/jpeg;base64," + picture.base64EncodedString()], at: 0) }
        guard lock.withLock({ ended }) == mine else { throw Down("Stopped.") }          // while it was still starting
        let r = try await rpc("turn/start", ["threadId": id, "effort": effort, "input": input])
        turn = (r["turn"] as? [String: Any])?["id"] as? String
        defer { turn = nil }
        if lock.withLock({ ended }) != mine, let turn { try? p?.send(["jsonrpc": "2.0", "id": number(), "method": "turn/interrupt", "params": ["threadId": id, "turnId": turn]]) }          // just then
        var last = "", said = ""
        while true {
            guard let m = try await p?.json() else { throw Down("Codex stopped.") }
            let method = m["method"] as? String ?? "", params = m["params"] as? [String: Any] ?? [:], item = params["item"] as? [String: Any] ?? [:], type = item["type"] as? String ?? ""
            if m["id"] != nil && !method.isEmpty { try refuse(m); continue }
            switch method {
            case "item/agentMessage/delta":
                let d = params["delta"] as? String ?? ""; said += d; onText(d)
            case "item/started" where !Self.fine.contains(type) && !(web && type == "webSearch"):
                close(); throw Down("Codex tried to use a tool of its own, so I stopped it.")
            case "item/completed" where type == "agentMessage":
                last = item["text"] as? String ?? last
                if !last.isEmpty, item["phase"] as? String == "final_answer" { late = true; return last }          // the user's own hooks run now, for up to two seconds
            case "turn/completed":
                let t = params["turn"] as? [String: Any] ?? [:]
                if t["status"] as? String == "failed" { throw Self.down((t["error"] as? [String: Any])?["message"] as? String ?? "no reason given") }
                return last.isEmpty ? said : last
            default: break
            }
        }
    }
    public func stop() {
        guard let last = lock.withLock({ () -> Task<String, Error>? in self.ended += 1; return self.last }), let p else { return }
        if let thread, let turn { try? p.send(["jsonrpc": "2.0", "id": number(), "method": "turn/interrupt", "params": ["threadId": thread, "turnId": turn]]) }
        let gone = Flag()
        Task { _ = try? await last.value; gone.on = true }
        Task { try? await Task.sleep(for: .seconds(2)); if !gone.on { p.kill() } }         // it did not stop, so it is ended
    }
    private final class Flag: @unchecked Sendable { private let l = NSLock(); private var v = false; var on: Bool { get { l.withLock { v } } set { l.withLock { v = newValue } } } }
    public func close() { p?.kill(); p = nil; thread = nil }
}
