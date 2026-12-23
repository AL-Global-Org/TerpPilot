import Foundation

/// Antigravity keeps every conversation, with the text of the window in it. Terp writes down the ID of each one it opens, and deletes those once they are
/// over. An ID that is not on that list is never touched, and Antigravity is never asked to delete without naming one.
final class Traces: @unchecked Sendable {
    private let list: URL, home: URL, clean: @Sendable ([String]) async -> Void
    private let lock = NSLock()
    private var open: Set<String> = [], busy = false, again = false
    private static let me = ProcessInfo.processInfo.processIdentifier

    init(list: URL, home: URL, clean: @escaping @Sendable ([String]) async -> Void) { self.list = list; self.home = home; self.clean = clean }

    /// Exactly as Antigravity writes them, so never empty, a path or a pattern.
    static func good(_ id: String) -> Bool { UUID(uuidString: id)?.uuidString.lowercased() == id }
    /// Each line: the ID, and the Terp that opened it.
    private func read() -> [(id: String, by: pid_t)] {
        ((try? String(contentsOf: list, encoding: .utf8)) ?? "").split(separator: "\n").compactMap { l in
            let w = l.split(separator: " ").map(String.init)
            return w.count == 2 && Self.good(w[0]) ? pid_t(w[1]).map { (w[0], $0) } : nil
        }
    }
    private func write(_ all: [(id: String, by: pid_t)]) {
        if all.isEmpty { try? FileManager.default.removeItem(at: list); return }
        try? Data(all.map { "\($0.id) \($0.by)\n" }.joined().utf8).write(to: list, options: .atomic)
    }

    func began(_ id: String) {
        guard Self.good(id) else { return }
        lock.withLock { open.insert(id); write(read().filter { $0.id != id } + [(id, Self.me)]) }
    }
    func ended(_ id: String) async { _ = lock.withLock { open.remove(id) }; await tidy() }

    /// Also what an earlier Terp left behind when it was quit. What another one that still runs has opened is its own.
    func tidy() async {
        guard lock.withLock({ if busy { again = true; return false }; busy = true; return true }) else { return }
        while true {
            let over = lock.withLock { read().filter { $0.by == Self.me ? !open.contains($0.id) : kill($0.by, 0) != 0 && errno == ESRCH }.map(\.id) }
            let there = over.filter { FileManager.default.fileExists(atPath: talk($0).path) }
            if !there.isEmpty { await clean(there) }
            // Antigravity's own command leaves the full transcript in a second folder. If it did not do its part, the ID stays on the list for the next time.
            let gone = over.filter { !FileManager.default.fileExists(atPath: talk($0).path) && forget($0) }
            let more = lock.withLock { () -> Bool in
                if !gone.isEmpty { write(read().filter { !gone.contains($0.id) }) }
                if again { again = false; return true }
                busy = false; return false
            }
            if !more { return }
        }
    }
    private func talk(_ id: String) -> URL { home.appendingPathComponent("conversations/\(id).db") }
    private func forget(_ id: String) -> Bool {
        let at = home.appendingPathComponent("brain/\(id)")
        guard Self.good(id), let kind = try? FileManager.default.attributesOfItem(atPath: at.path)[.type] as? FileAttributeType else { return Self.good(id) }          // nothing there
        return kind == .typeDirectory && (try? FileManager.default.removeItem(at: at)) != nil
    }
}
