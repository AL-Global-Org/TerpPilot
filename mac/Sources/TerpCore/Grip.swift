import CoreGraphics
import Foundation

/// If macOS ends Terp in the middle of a press, nobody would let go of the key. So a small helper, this same program once more, is told of each press
/// before it happens. When Terp is gone, however that came about, the helper lets go of what is still down, and ends.
public enum Grip {
    /// What starts the helper. Nothing: there is none, as in tests.
    nonisolated(unsafe) public static var helper: (program: URL, arguments: [String])?
    /// What is down now, as the helper knows it.
    public struct Held: Equatable, Sendable {
        public internal(set) var keys: [String] = []
        public mutating func hear(_ line: String) {
            guard let c = line.first, line.count > 1 else { return }
            let k = String(line.dropFirst())
            keys.removeAll { $0 == k }; if c == "+" { keys.append(k) }
        }
        /// The last one down comes up first.
        public var release: [CGEvent] {
            keys.reversed().compactMap { k in
                guard let n = Int(k.dropFirst()) else { return nil }
                let e: CGEvent?
                if k.hasPrefix("b") {
                    e = CGEvent(mouseEventSource: nil, mouseType: n == 1 ? .rightMouseUp : .leftMouseUp, mouseCursorPosition: CGEvent(source: nil)?.location ?? .zero, mouseButton: n == 1 ? .right : .left)
                } else { e = CGEvent(keyboardEventSource: nil, virtualKey: CGKeyCode(n), keyDown: false); e?.flags = [] }
                e?.setIntegerValueField(.eventSourceUserData, value: Fingers.mark)
                return e
            }
        }
    }

    /// "+k13" for a key that goes down, "-b0" for the left button that comes up. Nothing for what stays as it is.
    static func line(_ e: CGEvent) -> String? {
        let code = e.getIntegerValueField(.keyboardEventKeycode)
        switch e.type {
        case .keyDown: return e.getIntegerValueField(.keyboardEventAutorepeat) == 0 ? "+k\(code)" : nil
        case .keyUp: return "-k\(code)"
        case .flagsChanged: return Fingers.held.values.first { Int64($0.code) == code }.map { (e.flags.contains($0.flag) ? "+k" : "-k") + "\(code)" }
        case .leftMouseDown: return "+b0"
        case .leftMouseUp: return "-b0"
        case .rightMouseDown: return "+b1"
        case .rightMouseUp: return "-b1"
        default: return nil
        }
    }

    private static let lock = NSLock()
    nonisolated(unsafe) private static var to: Int32 = -1
    static func tell(_ line: String) {
        guard let helper else { return }
        lock.withLock {
            for _ in 0..<2 {                                // it may have been ended by somebody; then there is a new one
                if to < 0 { to = start(helper) ?? -1 }
                guard to >= 0 else { return }
                let b = Array((line + "\n").utf8)
                if write(to, b, b.count) == b.count { return }
                close(to); to = -1
            }
        }
    }
    private static func start(_ h: (program: URL, arguments: [String])) -> Int32? {
        let p = Process(), pipe = Pipe()
        p.executableURL = h.program; p.arguments = h.arguments; p.standardInput = pipe
        p.standardOutput = FileHandle.nullDevice; p.standardError = FileHandle.nullDevice
        guard (try? p.run()) != nil else { return nil }
        // A copy that no other program inherits, or the helper would never notice that Terp is gone.
        let fd = fcntl(pipe.fileHandleForWriting.fileDescriptor, F_DUPFD_CLOEXEC, 3)
        try? pipe.fileHandleForWriting.close()
        if fd >= 0 { _ = fcntl(fd, F_SETNOSIGPIPE, 1) }
        return fd >= 0 ? fd : nil
    }

    /// The helper itself. It reads until Terp is gone.
    public static func serve(_ letGo: (Held) -> Void = { $0.release.forEach { $0.post(tap: .cghidEventTap) } }) {
        signal(SIGINT, SIG_IGN); signal(SIGTERM, SIG_IGN); signal(SIGHUP, SIG_IGN)          // it ends by itself, right after Terp
        var held = Held()
        while let l = readLine() { held.hear(l) }
        if !held.keys.isEmpty { letGo(held); Thread.sleep(forTimeInterval: 0.1) }
    }
}
