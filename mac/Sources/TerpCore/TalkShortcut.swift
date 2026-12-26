import Carbon.HIToolbox

/// Preferences store the index. Append new choices without moving old ones.
public enum TalkShortcut {
    public static let choices: [(name: String, code: Int, mods: Int)] = [
        ("⌃⌥L", kVK_ANSI_L, controlKey | optionKey),
        ("⌥Space", kVK_Space, optionKey),
        ("⌃⌥Space", kVK_Space, controlKey | optionKey),
        ("⇧⌘J", kVK_ANSI_J, shiftKey | cmdKey),
        ("F6", kVK_F6, 0),
        ("⇧⌘Space", kVK_Space, shiftKey | cmdKey),
        ("⌃⌥J", kVK_ANSI_J, controlKey | optionKey)
    ]
}

/// A failed change must never give away the key that still works.
/// The app supplies Carbon handles. Tests can exercise the same transitions without claiming global keys.
public final class HotKeyBinding<Handle> {
    private var current: (index: Int, handle: Handle)?
    private let release: (Handle) -> Bool
    public var active: Int? { current?.index }

    public init(release: @escaping (Handle) -> Bool) { self.release = release }
    deinit { if let current { _ = release(current.handle) } }

    @discardableResult public func select(_ index: Int, register: () -> Handle?) -> Bool {
        if active == index { return true }
        guard let next = register() else { return false }
        if let current, !release(current.handle) {
            _ = release(next)
            return false
        }
        current = (index, next)
        return true
    }
}
