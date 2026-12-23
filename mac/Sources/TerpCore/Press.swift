import Foundation

/// The last thing that was pressed, and the window right before it. A press can go nowhere without a word: something lies over the button, the form says no, a message comes up,
/// the page is not ready. This is found by comparing the window before and after, and costs no question to a brain. What came up is passed on word for word. It can never approve anything.
struct Press {
    let step: Step, name: String, kind: Kind?, key: Int
    private let title: String, url: String, looks: [Int: String], words: Set<String>, written: [String], asked: Bool
    /// Something was written since, so the same press again is a new one.
    var edited = false
    /// The brain said it was done, and the window did not show it.
    var doubt = false
    /// What was passed on already.
    var told: Set<String> = []
    /// The last thing that read like a no.
    var no: String?

    init(_ step: Step, _ row: Row?, _ s: Screen) {
        self.step = step; kind = row?.kind; key = s.key; title = s.title; url = s.url; asked = s.dialog != nil
        name = (row?.name ?? (step.act == "menu" ? step.strings("path").last : step.string("keys")) ?? "").flat.cut(60)
        looks = Self.looks(s); words = Set(Self.texts(s).map { $0.lowercased() })
        written = s.rows.filter { $0.kind.holdsText }.map { $0.value.flat.lowercased() }.filter { $0.count > 2 }
    }
    private static func looks(_ s: Screen) -> [Int: String] { Dictionary(s.rows.map { ($0.id, $0.looks) }, uniquingKeysWith: { a, _ in a }) }
    private static func texts(_ s: Screen) -> [String] { s.rows.filter { $0.kind == .text }.map(\.label.flat).filter { !$0.isEmpty } }

    /// Words that say no, in what came up. A wrong guess costs one more look, never a wrong step.
    private static let wrong = Rule(#"\b(?:errors?|invalid|incorrect|wrong|fail(?:ed|ure|s)?|denied|expired|rejected|declined|unavailable|unable to|required|mandatory|missing|cannot|(?:can|could|did|does|do|is|was|were|has|have|must|may|should)(?:n['’]t| not)|not (?:yet |been )?(?:\w+ed|sent|found|possible|valid|a valid)|too (?:long|short|large|big|small|many|few|weak)|already (?:taken|exists?|in use|used|booked)|must (?:be|have|contain|match)|has to be|try again|(?:log|sign) in (?:again|to|first)|please (?:enter|select|choose|fill|check|provide|correct|add|pick|tick|specify|complete)|no longer|fehler\w*|ungültig\w*|erforderlich|fehlgeschlagen|bitte (?:geben|wählen|füllen)|pflichtfeld|obligatori[oa]s?|inválid[oa]s?|erreurs?|invalides?|obligatoires?|échoué\w*|errore|obbligatori[oa]|verplicht|ongeldig\w*|obrigatóri[oa])\b"#, .caseInsensitive)
    private static let fine = Rule(#"\b(?:no|0|zero|without(?: any)?)\s+(?:\w+\s+)?(?:errors?|problems?|failures?|issues?)\b"#, .caseInsensitive)
    private static let waits = Rule(#"\W*(?:please wait|one moment|(?:loading|saving|sending|submitting|uploading|processing|working|verifying|checking|posting|updating|deleting|creating|connecting|publishing|signing in|placing)(?: (?!was|is|done)[\w'’]+){0,4})\s*(?:\.{2,3}|…)\W*"#, .caseInsensitive)
    /// Twice is not the same as once, even when the first press can be seen to have done something.
    private static let commits = Rule(#"\b(?:save|add|create|send|submit|post|publish|book|order|pay|buy|confirm|register|sign up|upload|import|apply|insert|duplicate|delete|remove|invite|reply|share)\b"#, .caseInsensitive)
    /// Once more does no harm.
    private static let harmless = Rule(#"\b(?:more|next|previous|back|forward|open|show|view|expand|collapse|menu|refresh|reload|search|close|dismiss|cancel|play|pause|zoom|scroll)\b"#, .caseInsensitive)
    /// These often leave nothing to see.
    private static let silent = Rule(#"\b(?:copy|play|pause|mute|unmute|next|previous|volume|print|refresh|reload|bold|italic|underline)\b"#, .caseInsensitive)
    static func bad(_ t: String) -> Bool { wrong.has(fine.replace(t, " ")) }
    var isSilent: Bool { Self.silent.has(name) }

    private func fresh(_ s: Screen) -> [String] {
        var seen = words
        return Self.texts(s).filter { seen.insert($0.lowercased()).inserted }
    }
    /// Did anything in the window become different?
    func moved(_ s: Screen) -> Bool { s.key != key || s.title != title || s.url != url || (s.dialog != nil) != asked || Self.looks(s) != looks || !fresh(s).isEmpty }
    /// Does it say itself that it is not finished yet?
    func isBusy(_ s: Screen) -> Bool { s.key == key && fresh(s).contains { Self.waits.full($0) != nil } }

    /// A dialog that was not there before, in its own words.
    func dialog(_ s: Screen) -> String? {
        guard let d = s.dialog, s.key != key || !asked else { return nil }
        let t = d.joined(separator: " ").flat
        return (t.isEmpty ? s.title.flat : t).cut(300)
    }
    /// What came up and reads like a no, or like a question. Nothing if there is so much new that it is another page.
    func complaint(_ s: Screen) -> String? {
        if let d = dialog(s) { return Self.bad(d) || d.contains("?") ? d : nil }
        let new = fresh(s)
        guard s.key == key, s.url == url, new.count <= 14 else { return nil }
        let hits = new.filter { t in
            // The user's own words, now shown as a message or in a list, can say "wrong" as well.
            let k = t.lowercased()
            guard t.count <= 240, !written.contains(where: { $0.contains(k) && 2 * k.count > $0.count || $0.contains(k) && k.count > 11 }) else { return false }
            return Self.bad(written.reduce(k) { $0.replacingOccurrences(of: $1, with: " ") })
        }
        return hits.isEmpty ? nil : hits.prefix(2).joined(separator: " / ").cut(300)
    }
    /// Is that still to be read there?
    func says(_ t: String, _ s: Screen) -> Bool { complaint(s) == t }

    /// The same control once more, although nobody knows what came of the first time?
    func isAgain(_ step: Step, _ row: Row?, _ s: Screen) -> Bool {
        guard !edited, s.key == key, step.act == self.step.act, !Self.harmless.has(name) else { return false }
        switch step.act {
        case "click": return kind == .button && row?.kind == .button && row?.name.flat.cut(60) == name && step.id == self.step.id
        case "menu": return step.strings("path") == self.step.strings("path")
        default: return false
        }
    }
    var isCommit: Bool { Self.commits.has(name) }
}
/// Something the brain has to look at before it goes on. No mistake of its own.
struct News: Error, CustomStringConvertible { let description: String }
