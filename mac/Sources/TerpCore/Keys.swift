import Carbon.HIToolbox
import CoreGraphics
import Foundation

/// A key with what is held down beside it, however it was written: "cmd+return", "Return + Cmd" and "command+enter" are the same.
public struct Chord: Equatable, Sendable {
    public enum Mod: Int, Sendable { case cmd, ctrl, alt, shift, fn }
    public let mods: Set<Mod>, key: String

    private static let names: [String: Mod] = ["cmd": .cmd, "command": .cmd, "meta": .cmd, "super": .cmd, "⌘": .cmd, "ctrl": .ctrl, "control": .ctrl, "⌃": .ctrl, "alt": .alt, "option": .alt, "opt": .alt, "⌥": .alt, "shift": .shift, "⇧": .shift, "fn": .fn]
    private static let same = ["enter": "return", "backspace": "delete", "del": "forwarddelete", "esc": "escape", "spacebar": "space"]

    public init?(_ text: String) {
        var held: Set<Mod> = [], key: String?
        for p in text.lowercased().split(whereSeparator: { $0 == "+" || $0.isWhitespace }).map(String.init) {
            if let m = Self.names[p] { held.insert(m) } else { guard key == nil else { return nil }; key = Self.same[p] ?? p }
        }
        guard let key, Keys.fixed[key] != nil || Keys.ansi[key] != nil else { return nil }
        mods = held; self.key = key
    }
    init(_ mods: Set<Mod>, _ key: String) { self.mods = mods; self.key = key }

    /// ⇧⌘E, as menus show it.
    public var signs: String {
        let look = ["return": "↩", "delete": "⌫", "forwarddelete": "⌦", "escape": "esc", "tab": "⇥", "left": "←", "right": "→", "up": "↑", "down": "↓"]
        return [(Mod.ctrl, "⌃"), (.alt, "⌥"), (.shift, "⇧"), (.cmd, "⌘")].filter { mods.contains($0.0) }.map(\.1).joined() + (look[key] ?? key.uppercased())
    }
    /// Harmless in every app that has it in none of its menus: moving about, copying, letters with an accent.
    var isPlain: Bool {
        if ["left", "right", "up", "down", "home", "end", "pageup", "pagedown", "tab", "escape", "space"].contains(key) || mods.isSubset(of: [.alt, .shift]) { return true }
        if mods == [.ctrl] { return "aefbnp".contains(key) }
        return mods.isSubset(of: [.cmd, .shift]) && key.count == 1 && "acxvzsfgntopwlrbiukmh,[]+-=0123456789`".contains(key)
    }
    public var erases: Bool { key == "delete" || key == "forwarddelete" }
    var flags: CGEventFlags {
        let all: [Mod: CGEventFlags] = [.cmd: .maskCommand, .ctrl: .maskControl, .alt: .maskAlternate, .shift: .maskShift, .fn: .maskSecondaryFn]
        return mods.reduce(into: []) { $0.insert(all[$1]!) }
    }
}

/// Where each key is. Letters sit elsewhere on other keyboards: what is A on an American one is Q on a French one, so "select all" would quit the app.
public enum Keys {
    static let fixed: [String: CGKeyCode] = ["return": 36, "tab": 48, "space": 49, "delete": 51, "forwarddelete": 117, "escape": 53, "left": 123, "right": 124, "down": 125, "up": 126, "home": 115, "end": 119, "pageup": 116, "pagedown": 121,
                                             "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98, "f8": 100, "f9": 101, "f10": 109, "f11": 103, "f12": 111]
    static let ansi: [String: CGKeyCode] = ["a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25,
                                            "7": 26, "-": 27, "8": 28, "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34, "p": 35, "l": 37, "j": 38, "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44, "n": 45, "m": 46, ".": 47, "`": 50]
    private static let lock = NSLock()
    nonisolated(unsafe) private static var here: [String: CGKeyCode] = [:]

    /// The keyboard in use now. Only on the main thread; call it at the start and when the keyboard changes.
    @MainActor public static func learn() {
        guard let s = TISCopyCurrentASCIICapableKeyboardLayoutInputSource()?.takeRetainedValue(), let p = TISGetInputSourceProperty(s, kTISPropertyUnicodeKeyLayoutData) else { return }
        let found = read(Unmanaged<CFData>.fromOpaque(p).takeUnretainedValue() as Data)
        lock.withLock { here = found }
    }
    static func read(_ layout: Data) -> [String: CGKeyCode] {
        var out: [String: CGKeyCode] = [:]
        layout.withUnsafeBytes { b in
            guard let l = b.bindMemory(to: UCKeyboardLayout.self).baseAddress else { return }
            for code in CGKeyCode(0)...50 where code != 36 && code != 48 && code != 49 {
                var dead: UInt32 = 0, n = 0, c = [UniChar](repeating: 0, count: 4)
                guard UCKeyTranslate(l, code, UInt16(kUCKeyActionDown), 0, UInt32(LMGetKbdType()), OptionBits(kUCKeyTranslateNoDeadKeysBit), &dead, 4, &n, &c) == noErr, n == 1 else { continue }
                let k = String(utf16CodeUnits: c, count: 1).lowercased()
                if ansi[k] != nil, out[k] == nil { out[k] = code }
            }
        }
        return out
    }
    static func code(_ key: String) -> CGKeyCode? { fixed[key] ?? lock.withLock { here[key] } ?? ansi[key] }
}
