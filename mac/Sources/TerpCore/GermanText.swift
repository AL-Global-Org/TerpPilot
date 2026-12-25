import Foundation

/// German translations for fixed UI/status strings and safety-gate prompts.
/// Engine internals stay English; only user-facing phrases with a known translation are localized,
/// preserving embedded window text, quotes, and commands verbatim.
public enum GermanText {
    private static let exact: [String: String] = [
        "One moment": "Einen Moment",
        "Listening": "Ich höre zu",
        "Muted": "Stumm",
        "Stopped": "Gestoppt",
        "Stopping": "Ich halte an",
        "Thinking": "Ich denke nach",
        "Done": "Erledigt",
        "Dictation is off": "Diktat ist aus",
        "Quiet mode is on": "Ich bin jetzt still",
        "I can talk again": "Ich spreche wieder",
        "Dictating": "Diktat läuft",
        "Say “done” to end": "Sag „fertig“ zum Beenden",
        "Tap the key instead of holding it, then say “dictation”": "Tippe die Taste nur an, statt sie zu halten, und sag dann „Diktat“",
        "I don't dictate into a terminal.": "In ein Terminal diktiere ich nicht.",
        "Go on?": "Der Satz war noch nicht zu Ende. Was genau soll ich tun?",
        "Say that again?": "Sag das bitte noch einmal.",
        "The microphone could not be opened.": "Das Mikrofon ließ sich nicht öffnen.",
        "I stopped hearing you. Try again.": "Ich höre dich nicht mehr. Versuch es noch einmal.",
        "The microphone went away. Press the key to try again.": "Das Mikrofon ist weg. Drück die Taste, um es noch einmal zu versuchen.",
        "No microphone found. Plug one in, then try again.": "Ich finde kein Mikrofon. Schließ eines an und versuch es noch einmal.",
        "Allow the microphone in System Settings, Privacy & Security, then try again.": "Erlaube das Mikrofon in den Systemeinstellungen unter Datenschutz & Sicherheit und versuch es noch einmal.",
        "This Mac cannot turn speech into text by itself. You can still type.": "Dieser Mac kann Sprache nicht selbst in Text umwandeln. Du kannst aber tippen.",
        "German speech is not available on this Mac.": "Die deutsche Spracherkennung ist auf diesem Mac nicht verfügbar.",
        "English speech is not available on this Mac.": "Die englische Spracherkennung ist auf diesem Mac nicht verfügbar.",
        "The speech model did not load.": "Das Sprachmodell wurde nicht geladen.",
        "The model is taking too long. Ask me once more, or choose another brain in Settings.": "Das Modell braucht zu lange. Frag mich noch einmal oder wähle in den Einstellungen ein anderes.",
        "The model stopped answering. Ask me once more, or choose another brain in Settings.": "Das Modell antwortet nicht mehr. Frag mich noch einmal oder wähle in den Einstellungen ein anderes.",
        "I did not get a usable answer. Try saying it another way.": "Ich habe keine brauchbare Antwort bekommen. Sag es bitte anders.",
        "I could not confirm that it worked. Please check the window.": "Ich konnte nicht bestätigen, dass es geklappt hat. Bitte sieh im Fenster nach.",
        "I ran out of turns. Please check the window.": "Ich bin nicht fertig geworden. Bitte sieh im Fenster nach.",
        "I can't do that here.": "Das kann ich hier nicht.",
        "Name the model in Settings first.": "Trag zuerst in den Einstellungen das Modell ein.",
        "That did not work.": "Das hat nicht geklappt.",
        "It did not answer within a minute.": "Es kam eine Minute lang keine Antwort.",
        "It answered with nothing.": "Die Antwort war leer.",
        "I can tell you when something has happened, but I can't go on by myself then. Ask me only to tell you, and give me the rest afterwards.": "Ich kann dir sagen, wenn etwas passiert ist, aber dann nicht von selbst weitermachen. Gib mir den Rest danach.",
        "I'll tell you. You can go on working": "Ich sage dir Bescheid. Du kannst weiterarbeiten",
        "Stopped waiting": "Ich warte nicht mehr",
        "Reading what is selected": "Ich lese die Auswahl vor",
        "Pressed a control": "Knopf gedrückt",
        "Changed the selected text": "Auswahl geändert",
        "Watching": "Ich beobachte das Fenster",
        "Turned": "Gedreht",
        "Turned the wheel": "Mausrad gedreht",
        "Waited": "Gewartet",
        "Changed window": "Fenster gewechselt",
        "Marked it": "Markiert",
        "Cancelled the timer": "Timer gelöscht",
        "Set a timer": "Timer gestellt",
        "Remembered that": "Gemerkt",
        "Forgot that": "Vergessen",
        "Looked up what is private": "Private Liste nachgesehen",
        "Looks there again": "Ich sehe dort wieder hin",
        "Keeps out of it": "Ich halte mich da raus",
        "Looked for files": "Dateien gesucht",
        "Took it back": "Rückgängig gemacht",
        "Erased it": "Gelöscht",
        "Cleared": "Geleert",
        "Scrolled down": "Nach unten gescrollt",
        "Scrolled up": "Nach oben gescrollt",
        "Scrolled bottom": "Ans Ende gescrollt",
        "Scrolled top": "An den Anfang gescrollt",
        "Louder": "Lauter",
        "Quieter": "Leiser",
        "Mute": "Ton aus",
        "Unmute": "Ton an",
        "Play": "Wiedergabe",
        "Next": "Weiter",
        "Previous": "Zurück",
        "Minimize": "Fenster minimiert",
        "Maximize": "Fenster vergrößert",
        "Close": "Fenster geschlossen",
        "Close tab": "Tab geschlossen",
        "New tab": "Neuer Tab",
        "Back": "Zurück",
        "Forward": "Vor",
        "Reload": "Neu geladen",
        "Left half": "Linke Hälfte",
        "Right half": "Rechte Hälfte",
        "Dark mode": "Dunkles Erscheinungsbild",
        "Light mode": "Helles Erscheinungsbild",
        "Screenshot": "Bildschirmfoto",
        "Lock": "Gesperrt",
        "Full screen": "Vollbild",
        "Brighter": "Heller",
        "Darker": "Dunkler",
        "It is still there": "Es ist noch da",
    ]

    /// Pattern pairs where `$1`, `$2`, ... preserve literal window text or user input verbatim.
    private static let patterns: [(Rule, String)] = [
        (#"Okay, I left it: (.*)\."#, "Okay, ich habe es gelassen: $1."),
        (#"Okay, I left it\. Nothing was sent or changed by “(.*?)”\."#, "Okay, ich habe es gelassen. „$1“ hat nichts gesendet oder geändert."),
        (#"Okay, I left that page alone\."#, "Okay, ich habe die Seite in Ruhe gelassen."),
        (#"I only caught “(.*)”\. Say it again\?"#, "Ich habe nur „$1“ verstanden. Sag es bitte noch einmal."),
        (#"(.+) what\?"#, "$1 was?"),
        (#"You went to another window, so I did not write “(.*)”"#, "Du bist in ein anderes Fenster gewechselt, deshalb habe ich „$1“ nicht geschrieben"),
        (#"Pressed (.+)"#, "$1 gedrückt"),
        (#"Wrote “(.*)” in (.+)"#, "„$1“ in $2 geschrieben"),
        (#"Wrote “(.*)”"#, "„$1“ geschrieben"),
        (#"Typed “(.*)”"#, "„$1“ getippt"),
        (#"Chose (.+)"#, "$1 gewählt"),
        (#"Clicked (.+)"#, "$1 angeklickt"),
        (#"Double-clicked (.+)"#, "$1 doppelt angeklickt"),
        (#"Right-clicked (.+)"#, "$1 mit rechts angeklickt"),
        (#"Ran “(.*)”"#, "„$1“ ausgeführt"),
        (#"Opened (.+)"#, "$1 geöffnet"),
        (#"Went to (.+)"#, "$1 geöffnet"),
        (#"Switched to (.+)"#, "Zu $1 gewechselt"),
        (#"Marked (.+)"#, "$1 markiert"),
        (#"Quit (.+)"#, "$1 beendet"),
        (#"Searched for (.+)"#, "Nach $1 gesucht"),
        (#"Volume (\d+)"#, "Lautstärke $1"),
        (#"Saved the routine (.*)"#, "Routine $1 gespeichert"),
        (#"Waiting for (.+)"#, "Ich warte auf $1"),
        (#"Dragged (.+)"#, "$1 gezogen"),
        (#"Held (.+)"#, "$1 gehalten"),
        (#"I will not send your key to (.+) without https\."#, "Ich schicke deinen Schlüssel nicht ohne https an $1."),
        (#"(\S+) is there, but no model answers at that port\. Is it running\?"#, "$1 ist erreichbar, aber dort antwortet kein Modell. Läuft es?"),
        (#"(\S+) did not accept the key\."#, "$1 hat den Schlüssel abgelehnt."),
        (#"(\S+) had a problem \((\d+)\)\."#, "$1 meldet einen Fehler ($2)."),
        (#"(\S+) says that is too much right now\."#, "$1 ist gerade ausgelastet."),
        (#"(\S+) took too long to answer\."#, "$1 hat zu lange für eine Antwort gebraucht."),
        (#"(.+) could not be pressed\."#, "$1 ließ sich nicht drücken."),
        (#"No installed app is called (.+)\."#, "Es ist keine App namens $1 installiert."),
        (#"(.+) is not open\."#, "$1 ist nicht offen."),
        (#"I stay out of password managers\.?"#, "Aus Passwortmanagern halte ich mich raus."),
        (#"That is a password field, and I never type in those\."#, "Das ist ein Passwortfeld, dort tippe ich nie."),
        (#"There is no window in front\."#, "Es ist kein Fenster vorn."),
        (#"That control is gone\."#, "Das Bedienelement ist nicht mehr da."),
    ].map { (Rule("(?s)" + $0.0), $0.1) }

    private static let questions: [(Rule, String)] = [
        (#"Type “(.*)” in (.+), where no text box is chosen\. A page can take letters for commands"#, "Tippen in $2: “$1”. Dort ist kein Textfeld gewählt, eine Seite kann Buchstaben als Befehle auffassen"),
        (#"Type “(.*)” in (.+)"#, "Tippen in $2: “$1”"),
        (#"Delete the (\d+) selected characters in (.+)"#, "Die $1 markierten Zeichen in $2 löschen"),
        (#"Replace the (\d+) selected characters in (.+)"#, "Die $1 markierten Zeichen in $2 ersetzen"),
        (#"Replace all (\d+) characters of (.+) in (.+)"#, "Alle $1 Zeichen von $2 in $3 ersetzen"),
        (#"Turn off (.+) in (.+)"#, "In $2 ausschalten: $1"),
        (#"Turn on (.+) in (.+)"#, "In $2 einschalten: $1"),
        (#"Choose (.+) in (.+)"#, "In $2 wählen: $1"),
        (#"(.+), in the dialog “(.*)”"#, "$1, im Dialog “$2”"),
        (#"Quit (.+) \((.+)\)"#, "$1 beenden ($2)"),
        (#"Press (\S+) in (.+), where no text box is chosen\. A page can take letters for commands"#, "$1 drücken in $2. Dort ist kein Textfeld gewählt, eine Seite kann Buchstaben als Befehle auffassen"),
        (#"Press (\S+) in (.+)"#, "$1 drücken in $2"),
        (#"Press (\S+)"#, "$1 drücken"),
        (#"Send “(.*)” in (.+)"#, "Senden in $2: “$1”"),
        (#"Search or open “(.*)”"#, "Suchen oder öffnen: “$1”"),
        (#"Open (\S+) with “(.*)” in the address"#, "$1 öffnen, mit “$2” in der Adresse"),
        (#"Open (.+)"#, "Öffnen: $1"),
        (#"Run this command:\n(.*)\n\(What it prints goes to your brain\.\)"#, "Diesen Befehl ausführen:\n$1\n(Die Ausgabe geht an dein Modell.)"),
        (#"Restart this Mac"#, "Diesen Mac neu starten"),
        (#"Shut down this Mac"#, "Diesen Mac ausschalten"),
        (#"Log out of this Mac"#, "Von diesem Mac abmelden"),
        (#"Empty the Trash\. What is in it is gone for good"#, "Den Papierkorb leeren. Der Inhalt ist dann endgültig weg"),
        (#"Turn off Wi-Fi"#, "WLAN ausschalten"),
        (#"Put this Mac to sleep"#, "Diesen Mac in den Ruhezustand versetzen"),
        (#"Remember “(.*)”"#, "Merken: “$1”"),
        (#"Never look at (.+) again"#, "Nie mehr ansehen: $1"),
        (#"Keep the routine “(.*?)”: (.*)"#, "Routine “$1” speichern: $2"),
        (#"Play in (.+)\. I then make moves there without asking before each one"#, "In $1 spielen. Ich mache die Züge dann, ohne jedes Mal zu fragen"),
        (#"A link to (.+)"#, "Ein Link zu $1"),
    ].map { (Rule("(?s)" + $0.0), $0.1) }

    private static func substitute(_ text: String, _ rules: [(Rule, String)]) -> String? {
        for (rule, template) in rules {
            guard let m = rule.full(text) else { continue }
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

    /// Translates an app status or error message when `language == .german`.
    /// Model-generated prose is returned unchanged.
    public static func localize(_ text: String, language: Language = .german) -> String {
        guard language == .german else { return text }
        if let r = text.range(of: " Before that I had already ", options: .backwards), text.hasSuffix(".") {
            return localize(String(text[..<r.lowerBound]), language: .german) + " " + prior(String(text[r.upperBound...].dropLast()))
        }
        if let hit = exact[text] { return hit }
        if let hit = substitute(text, patterns) { return hit }
        if text.hasSuffix("."), let hit = exact[String(text.dropLast())] { return hit + "." }
        return text
    }

    private static let steps = Rule(#"(?s)(?:filled in (.*?))?(?: and )?(?:done (\d+) (?:other )?steps?)?"#)
    private static func prior(_ text: String) -> String {
        guard let m = steps.full(text) else { return "Vorher: " + text + "." }
        var parts: [String] = []
        if let what = m[1] { parts.append("ausgefüllt: \(what)") }
        if let n = m[2] { parts.append(n == "1" ? "einen \(m[1] == nil ? "" : "weiteren ")Schritt gemacht" : "\(n) \(m[1] == nil ? "" : "weitere ")Schritte gemacht") }
        return "Vorher habe ich schon " + parts.joined(separator: " und ") + ". Das bleibt so."
    }

    /// Translates an approval prompt when `language == .german`, keeping every target name, text, and command verbatim.
    public static func question(_ text: String, language: Language = .german) -> String {
        guard language == .german else { return text }
        let partial = "\n(I could not read all of this window)"
        if text.hasSuffix(partial) {
            return question(String(text.dropLast(partial.count)), language: .german) + "\n(Ich konnte nicht das ganze Fenster lesen)"
        }
        return substitute(text, questions) ?? text
    }
}
