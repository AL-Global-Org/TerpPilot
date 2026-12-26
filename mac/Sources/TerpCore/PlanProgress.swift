import Foundation

/// Keep a request going when the same window shows the edit we just made.
/// Nothing is written to disk. Only the current turn holds proposed text.
struct PlanProgress {
    fileprivate struct Mark: Hashable {
        let window: Int, page: Int, control: Int, label: Int, change: Int
    }
    struct Edit {
        private let key: Int, bundle: String, page: String, id: Int, kind: Kind, label: String
        private let expected: String, selected: Bool?, focus: Bool
        private let change: Int

        init?(_ step: Step, on screen: Screen?) {
            guard let s = screen else { return nil }
            let typing = step.act == "type"
            guard ["set", "type", "click"].contains(step.act),
                  let r = typing ? s.focused() : s.row(step.id), r.enabled else { return nil }
            key = s.key; bundle = s.bundle; page = s.url; id = r.id; kind = r.kind
            label = r.label; focus = typing
            if step.act == "click" {
                guard r.kind == .checkbox, let old = r.selected else { return nil }
                selected = !old; expected = ""; change = 0    // switching it back does not buy more turns
            } else {
                guard r.kind.holdsText, let v = step.string(typing ? "text" : "value") else { return nil }
                let value = typing || step.bool("add") ? r.value + v : v
                guard value != r.value else { return nil }
                expected = value; selected = nil; change = v.hashValue
            }
        }

        fileprivate func matches(_ s: Screen) -> Bool {
            guard key == s.key, bundle == s.bundle, page == s.url, !s.isClosed,
                  let row = s.row(id), row.kind == kind, row.label == label,
                  !focus || s.focused()?.id == id else { return false }
            if let selected { return row.selected == selected }
            return s.whole(row) == expected
        }

        fileprivate var mark: Mark {
            Mark(window: key, page: page.hashValue, control: id, label: label.hashValue, change: change)
        }
    }

    private var recent: Set<Mark> = []
    private var order: [Mark] = []
    private(set) var verified = 0
    private(set) var last = 0
    private var refreshed = 0

    mutating func observe(_ edits: [Edit], on screen: Screen?, turn: Int) {
        guard let screen else { return }
        for edit in edits where edit.matches(screen) && recent.insert(edit.mark).inserted {
            order.append(edit.mark)
            if order.count > 512 { recent.remove(order.removeFirst()) }
            last = turn; verified += 1
        }
    }

    mutating func shouldRefresh(_ turn: Int) -> Bool {
        guard last > refreshed, turn - refreshed >= 7 else { return false }
        refreshed = turn
        return true
    }
}
