import Foundation

/// Display copy for TerpPilot's own status lines and approval templates.
/// The question used to check a spoken answer is always the original.
public enum GermanText {
    private static let exact: [String: String] = [
        "One moment": "Einen Moment",
        "Listening": "Ich höre zu",
        "Muted": "Stumm",
        "Stopped": "Gestoppt",
        "Stopping": "Ich halte an",
        "Dictation is off": "Diktat ist aus",
        "Dictating": "Diktat läuft",
        "Say “done” to end": "Sag „fertig“ zum Beenden",
        "Working": "Ich arbeite",
        "Listening…": "Ich höre zu …",
        "What should I do?": "Was soll ich tun?",
        "Should I do this?": "Soll ich das tun?",
        "Listening for your answer…": "Ich warte auf deine Antwort …",
        "Use the buttons to answer": "Antworte mit den Schaltflächen",
        "I couldn't hear that. Use the buttons to answer.": "Ich habe dich nicht verstanden. Antworte mit den Schaltflächen.",
        "Let go to write it": "Zum Schreiben loslassen",
        "Scroll to read all of it": "Scrolle, um alles zu lesen",
        "Go on, or pause and I start": "Sprich weiter. Bei einer Pause lege ich los.",
        "Terp hears nothing until you unmute it": "Terp hört nichts, bis du das Mikrofon wieder einschaltest.",
        "Say it in your own words": "Sag es in deinen eigenen Worten",
        "Tell Terp what to do": "Sag Terp, was zu tun ist",
    ]

    /// The caller supplies a fixed UI string. Never pass a transcript or a model reply here.
    public static func localize(_ text: String, language: Tongue) -> String {
        language == .de ? exact[text] ?? text : text
    }

    private static let questions: [(Rule, String)] = [
        (#"Type “(.*)” in (.+), where no text box is chosen\. A page can take letters for commands"#, "Tippen in $2: “$1”. Dort ist kein Textfeld gewählt, eine Seite kann Buchstaben als Befehle auffassen"),
        (#"Type “(.*)” in (.+)"#, "Tippen in $2: “$1”"),
        (#"Delete the (\d+) selected characters in (.+)"#, "Die $1 markierten Zeichen in $2 löschen"),
        (#"Replace the (\d+) selected characters in (.+)"#, "Die $1 markierten Zeichen in $2 ersetzen"),
        (#"Quit (.+) \((.+)\)"#, "$1 beenden ($2)"),
        (#"Send “(.*)” in (.+)"#, "Senden in $2: “$1”"),
        (#"Open (\S+) with “(.*)” in the address"#, "$1 öffnen, mit “$2” in der Adresse"),
        (#"Open (.+)"#, "Öffnen: $1"),
        (#"Run this command:\n(.*)\n\(What it prints goes to your brain\.\)"#, "Diesen Befehl ausführen:\n$1\n(Die Ausgabe geht an dein Modell.)"),
        (#"Restart this Mac"#, "Diesen Mac neu starten"),
        (#"Shut down this Mac"#, "Diesen Mac ausschalten"),
        (#"Log out of this Mac"#, "Von diesem Mac abmelden"),
        (#"Empty the Trash\. What is in it is gone for good"#, "Den Papierkorb leeren. Der Inhalt ist dann endgültig weg"),
        (#"Turn off Wi-Fi"#, "WLAN ausschalten"),
        (#"Put this Mac to sleep"#, "Diesen Mac in den Ruhezustand versetzen"),
        (#"Play in (.+)\. I then make moves there without asking before each one"#, "In $1 spielen. Ich mache die Züge dann, ohne jedes Mal zu fragen"),
    ].map { (Rule("(?s)" + $0.0), $0.1) }

    private static func substitute(_ text: String, _ rules: [(Rule, String)]) -> String? {
        for (rule, template) in rules {
            guard let m = rule.full(text), m[0] == text else { continue }
            // Single pass so literal "$1" in window content is never re-interpreted as a capture group.
            var out = "", i = template.startIndex
            while i < template.endIndex {
                let next = template.index(after: i)
                if template[i] == "$", next < template.endIndex, let k = template[next].wholeNumberValue {
                    out += m[k] ?? ""
                    i = template.index(after: next)
                } else {
                    out.append(template[i])
                    i = next
                }
            }
            return out
        }
        return nil
    }

    /// The caller selects this only for a TerpPilot template. A window's own
    /// button caption can look exactly like a command and must stay verbatim.
    static func question(_ text: String, language: Tongue = .de) -> String {
        guard language == .de else { return text }
        return substitute(text, questions) ?? text
    }

    enum Source { case literal, generated, partial }

    /// A concurrent approval has its own presentation. The existing approval
    /// callback, authorization and repeat checks all see the canonical wording.
    @TaskLocal private static var current: String?
    public static var approvalCaption: String? { current }

    static func ask(_ text: String, source: Source, original: String, language: Tongue,
                    approve: (String) async -> Bool) async -> Bool {
        let shown = caption(text, source: source, repeated: original != text, language: language)
        return await $current.withValue(shown) { await approve(original) }
    }

    /// Preserve text, names, the warning when the window was incomplete, and the
    /// extra warning for a repeated action. Apply the latter only from the ledger.
    static func caption(_ text: String, source: Source, repeated: Bool, language: Tongue) -> String? {
        guard language == .de else { return nil }
        let partial = "\n(I could not read all of this window)"
        let translated: String
        switch source {
        case .generated: translated = question(text)
        case .partial where text.hasSuffix(partial):
            translated = String(text.dropLast(partial.count)) + "\n(Ich konnte nicht das ganze Fenster lesen)"
        default: translated = text
        }
        if repeated { return "Das wurde vor deiner Korrektur schon einmal ausgeführt. " + translated }
        return translated == text ? nil : translated
    }
}
