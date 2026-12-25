import CoreGraphics
import CoreMedia
import Foundation
import Testing
@testable import TerpCore

private func buttonRisk(_ name: String, _ kind: Kind = .button, url: String = "", dialog: [String]? = nil) -> String? {
    let s = Fake([Row(id: 1, kind: kind, label: name, url: url)])
    s.dialog = dialog
    return Gate.risk(Step(["do": "click", "id": 1]), s, typed: nil)
}

@Suite struct LanguageSelectionTests {
    @Test func languageProperties() {
        #expect(Language.english.title == "English")
        #expect(Language.english.code == "en")
        #expect(Language.english.fallbackLocale == "en_US")
        #expect(Language.english.voiceTag == "en-US")
        #expect(Language.english.englishName == "English")

        #expect(Language.german.title == "Deutsch")
        #expect(Language.german.code == "de")
        #expect(Language.german.fallbackLocale == "de_DE")
        #expect(Language.german.voiceTag == "de-DE")
        #expect(Language.german.englishName == "German")
    }

    @Test func promptsByLanguage() {
        let enPlanner = Prompts.planner(for: .english)
        let dePlanner = Prompts.planner(for: .german)
        #expect(enPlanner == Prompts.planner)
        #expect(dePlanner.hasPrefix(Prompts.planner))
        #expect(dePlanner.contains("The user speaks German, and the goal is German."))

        let enThinker = Prompts.thinker(for: .english)
        let deThinker = Prompts.thinker(for: .german)
        #expect(enThinker == Prompts.thinker)
        #expect(deThinker.contains("Plain spoken German:"))
        #expect(!deThinker.contains("Plain spoken English:"))
        #expect(deThinker.contains("Always answer in German"))
    }
}

@Suite struct GermanButtonGateTests {
    @Test(arguments: [
        "Löschen", "LÖSCHEN", "Endgültig löschen", "Alle löschen …", "Senden", "Absenden", "Abschicken",
        "Kaufen", "Jetzt kaufen", "Bezahlen", "Zahlungspflichtig bestellen", "Veröffentlichen", "Kündigen", "Abo kündigen",
        "Papierkorb entleeren", "Papierkorb leeren", "In den Papierkorb legen", "Teilen", "Beitrag teilen",
        "Zurücksetzen", "Deinstallieren", "Nicht sichern", "Nicht speichern", "Ohne Speichern schließen",
        "Zur Kasse", "Bestätigen", "Zulassen", "Erlauben", "Zugriff erlauben", "Neu starten", "Ausschalten",
        "Abmelden", "Ersetzen", "Laden", "Stornieren", "Antworten", "Weiter mit Google", "Kostenlos testen",
        "Einladen", "Passwort ändern", "Überweisen", "Sofort beenden",
    ])
    func riskyButtonsRequireConfirmation(_ name: String) {
        #expect(buttonRisk(name) != nil)
        #expect(Gate.risk(Step(["do": "menu", "path": ["Ablage", name]]), Fake([]), typed: nil) != nil)
    }

    @Test(arguments: [
        "Speichern", "Sichern", "Abbrechen", "Weiter", "Zurück", "Öffnen", "Suchen", "Neue Bestellung",
        "Ansicht", "Schließen", "Bearbeiten", "3 Antworten", "Bestellungen", "Drucken", "Wiedergabe",
        "Nächster Titel", "Einstellungen", "Herunterladen", "Freigabe-Übersicht", "Kopieren", "Teilnehmer", "Aktualisieren",
    ])
    func safeButtonsDoNotAsk(_ name: String) {
        #expect(buttonRisk(name) == nil)
    }

    @Test func links() {
        #expect(buttonRisk("Abmelden", .link, url: "https://example.de/x") != nil)
        #expect(buttonRisk("Newsletter abbestellen", .link, url: "https://example.de/x") != nil)
        #expect(buttonRisk("Wie man Blumen teilt", .link, url: "https://example.de/x") == nil)
        #expect(buttonRisk("Impressum", .link, url: "https://example.de/x") == nil)
    }

    @Test func dialogs() {
        #expect(buttonRisk("OK", dialog: ["Die Dateien werden endgültig entfernt."]) != nil)
        #expect(buttonRisk("Fortfahren", dialog: ["Dies kann nicht rückgängig gemacht werden."]) != nil)
        #expect(buttonRisk("Abbrechen", dialog: ["Möchtest du die Datei löschen?"]) == nil)
        #expect(buttonRisk("Zurück", dialog: ["Möchtest du die Datei löschen?"]) == nil)
    }

    @Test func searchFields() {
        for n in ["Suchen", "Suche", "Intelligentes Suchfeld", "Adress- und Suchleiste", "Nachrichten durchsuchen"] {
            #expect(Gate.searches(n), "\(n)")
        }
        for n in ["Nachricht an Suchteam", "Kommentar zur Suche", "Antwort schreiben", "Nachricht"] {
            #expect(!Gate.searches(n), "\(n)")
        }
    }
}

@Suite struct GermanReplyTests {
    @Test(arguments: ["ja", "Ja.", "Ja, mach das.", "ja bitte", "Klar", "Genau", "jawohl", "Okay, mach das", "Ja, löschen", "natürlich", "ja, tu es", "yes"])
    func acceptsYes(_ text: String) {
        #expect(Words.verdict(text, to: "Löschen: Rechnung") == true)
    }

    @Test(arguments: ["nein", "Nein, nicht senden", "Nee", "ja, aber warte", "lieber nicht", "Stopp", "abbrechen", "halt", "Klar ist das falsch", "Auf keinen Fall, lass es", "Nein, schick die Mail bitte erst heute Abend an Ada und Tom", "no"])
    func acceptsNo(_ text: String) {
        #expect(Words.verdict(text, to: "Löschen: Rechnung") == false)
    }

    @Test(arguments: ["Ja?", "Bist du sicher?", "Bist du sicher", "Was genau", "vielleicht", "Ja, später", "ja, senden", "okay", "Ja, schick das an Ada", "wirklich", "Januar", "das ist gut"])
    func rejectsUnclear(_ text: String) {
        #expect(Words.verdict(text, to: "Löschen: Rechnung") != true)
    }

    @Test func matchesActionKind() {
        #expect(Words.verdict("ja, senden", to: "Send “hallo” in Mail") == true)
        #expect(Words.verdict("ja, löschen", to: "Send “löschen” in Mail") == nil)
        #expect(Words.verdict("ja", to: "Quit Mail (cmd+q)") == true)
    }

    @Test func separatesPureAnswerFromNewRequest() {
        #expect(Words.onlyAnswer("Nein, lass das so"))
        #expect(!Words.onlyAnswer("Nein, schick es an Ada"))
    }
}

@Suite struct GermanListeningTests {
    @Test(arguments: ["Stopp", "Stop.", "Halt!", "Hör auf", "Hör sofort auf damit", "Abbrechen", "Brich das ab", "Lass das sein", "Nein, stopp", "Vergiss es"])
    func recognizesStop(_ text: String) {
        #expect(Words.isStop(text))
    }

    @Test(arguments: ["Stoppe die Wiedergabe in Musik", "Halte das Fenster offen", "Lass das Licht an", "Brich den Download ab und lösche ihn", "Haltestelle"])
    func ignoresNonStop(_ text: String) {
        #expect(!Words.isStop(text))
    }

    @Test func modesAndGoodbye() {
        #expect(Words.mode("Diktat") == .dictate)
        #expect(Words.mode("Starte das Diktat") == .dictate)
        #expect(Words.mode("Sei still") == .hush)
        #expect(Words.mode("Du kannst wieder reden") == .loud)
        #expect(Words.mode("Diktat aus") == nil)
        #expect(Words.endsDictation("Fertig"))
        #expect(Words.endsDictation("Diktat beenden"))
        #expect(!Words.endsDictation("Das Essen ist fertig"))
        #expect(Words.isGoodbye("Tschüss"))
        #expect(Words.isGoodbye("Danke, bis später"))
        #expect(!Words.isGoodbye("Schalt das Licht aus"))
    }

    @Test func dictationCleanup() {
        #expect(Words.dictated("Äh, hallo Ada") == "hallo Ada")
        #expect(Words.dictated("Hallo Ada, neue Zeile wie geht es dir") == "Hallo Ada\nwie geht es dir")
        #expect(Words.dictated("Streich das") == nil)
        #expect(Words.dictated("Das ist schön und größer") == "Das ist schön und größer")
    }

    @Test func pausesAndFragments() {
        #expect(Words.settles("Öffne Safari und") == 1.8)
        #expect(Words.settles("Öffne") == 1.8)
        #expect(Words.settles("Öffne die") == 1.8)
        #expect(Words.settles("Schreib eine Mail mit") == 1.8)
        #expect(Words.settles("Öffne Safari") == 0.75)
        #expect(Words.settles("Ich möchte eine Mail schreiben") == 0.7)
        #expect(Words.stump("Öffne") != nil)
        #expect(Words.stump("Öffne Safari") == nil)
        #expect(Words.stump("Ja") == nil)
        #expect(Words.stump("Mach das") == nil)
        #expect(Words.stump("Lösch das") == nil)
        #expect(Words.stump("Lösch die") != nil)
        #expect(Words.whole("Öffne", "den Browser") == "Öffne den Browser")
        #expect(Words.whole("Öffne", "Zeig mir das Wetter") == "Zeig mir das Wetter")

        for fragment in ["Was ist", "Was ist die", "Was steht", "Was gibt", "Was kostet", "Wie spät", "Wie spät ist", "Wo ist", "Kannst du mir", "Ich möchte"] {
            #expect(Words.stump(fragment) != nil, "\(fragment)")
            #expect(Words.settles(fragment) == 1.8, "\(fragment)")
        }
        for complete in ["Was ist die Uhrzeit", "Was ist das", "Was steht hier?", "Wie spät ist es", "Ich möchte eine Mail schreiben", "Kannst du Safari öffnen?"] {
            #expect(Words.stump(complete) == nil, "\(complete)")
        }
        #expect(Words.whole("Was ist", "die Uhrzeit") == "Was ist die Uhrzeit")
        #expect(Words.whole("Was steht", "in meinem GBrain") == "Was steht in meinem GBrain")
        #expect(Words.whole("Wie spät", "ist es") == "Wie spät ist es")
        #expect(Words.whole("Kannst du mir", "die Uhrzeit sagen") == "Kannst du mir die Uhrzeit sagen")
        #expect(Words.whole("Was ist", "Zeig mir das Wetter") == "Zeig mir das Wetter")
        #expect(Words.settles("Was ist die Uhrzeit", language: .german) == 1.15)
        #expect(Words.settles("Hey Terp", language: .german) == 1.8)
        #expect(Words.settles("Open Safari", language: .english) == 0.75)
        #expect(Words.mend("Turb") == "Terp")
    }

    @Test func levelsTrackRecentSpeechActivity() {
        let levels = Levels()
        #expect(levels.quietFor > 100)
        levels.observeLevel(0.004)
        #expect(levels.quietFor > 100)
        levels.observeLevel(0.08)
        #expect(levels.quietFor < 0.5)
        levels.rest()
        #expect(levels.quietFor > 100)
    }

    @Test func detectsQuestions() {
        for text in ["Was steht hier?", "Erkläre mir das", "Lies mir die Mail vor", "Wie viele Tische hat Ada bestellt"] {
            #expect(Words.wantsWords(text))
        }
        for text in ["Kannst du Safari öffnen?", "Öffne Safari", "Trag Maya ein"] {
            #expect(!Words.wantsWords(text))
        }
    }
}

@Suite struct GermanNegativeConstraintTests {
    @Test(arguments: [
        "Schreib Ada eine Mail, aber schick sie nicht ab",
        "Antworte Ada, aber noch nicht senden",
        "Schreib das, ohne es zu senden",
        "Schreib Ada, aber sende es nicht",
        "Verfasse die Mail und nicht abschicken",
    ])
    func blocksSending(_ goal: String) {
        for button in ["Senden", "Send", "Absenden"] {
            #expect(Gate.forbids(button, goal), "\(button): \(goal)")
        }
        #expect(!Gate.forbids("Sichern", goal))
    }

    @Test(arguments: [
        "Schick Ada die Mail",
        "Schick die Mail nicht an Tom sondern an Ada",
        "Vergiss nicht die Mail zu senden",
        "Sende Ada, dass ich nicht komme",
    ])
    func allowsWhenNotForbidden(_ goal: String) {
        #expect(!Gate.forbids("Senden", goal), "\(goal)")
    }

    @Test func blocksDeleteAndBuy() {
        #expect(Gate.forbids("Löschen", "Such die Datei, aber lösch sie nicht"))
        #expect(Gate.forbids("Kaufen", "Leg es in den Korb, aber nicht kaufen"))
        #expect(!Gate.forbids("Kaufen", "Kauf zwei Karten"))
    }
}

@Suite struct GermanLocalizationTests {
    @Test func englishPassthrough() {
        #expect(GermanText.localize("Listening", language: .english) == "Listening")
        #expect(GermanText.localize("Pressed Save", language: .english) == "Pressed Save")
        #expect(GermanText.question("Quit Mail (cmd+q)", language: .english) == "Quit Mail (cmd+q)")
    }

    @Test func germanStrings() {
        #expect(GermanText.localize("Listening") == "Ich höre zu")
        #expect(GermanText.localize("Pressed Senden") == "Senden gedrückt")
        #expect(GermanText.localize("Wrote “Hallo” in Name") == "„Hallo“ in Name geschrieben")
        #expect(GermanText.localize("YouTube ist offen.") == "YouTube ist offen.")
        #expect(GermanText.localize("Quit") == "Quit")
    }

    @Test func priorWorkSummary() {
        #expect(
            GermanText.localize("Okay, I left it. Nothing was sent or changed by “Löschen: A”. Before that I had already done 1 step.")
            == "Okay, ich habe es gelassen. „Löschen: A“ hat nichts gesendet oder geändert. Vorher habe ich schon einen Schritt gemacht. Das bleibt so."
        )
        #expect(
            GermanText.localize("Okay, I left that page alone. Before that I had already filled in An: “Ada” and done 2 other steps.")
            == "Okay, ich habe die Seite in Ruhe gelassen. Vorher habe ich schon ausgefüllt: An: “Ada” und 2 weitere Schritte gemacht. Das bleibt so."
        )
    }

    /// Literal window content and commands must remain verbatim in approval prompts.
    @Test func approvalQuestionsPreserveLiterals() {
        #expect(GermanText.question("Send “Zeile 1\nZeile $1 “x” in y” in Mail") == "Senden in Mail: “Zeile 1\nZeile $1 “x” in y”")
        #expect(GermanText.question("Quit Mail (cmd+q)") == "Mail beenden (cmd+q)")
        #expect(
            GermanText.question("Run this command:\nrm -r ~/x\nls\n\(Gate.printed)")
            == "Diesen Befehl ausführen:\nrm -r ~/x\nls\n(Die Ausgabe geht an dein Modell.)"
        )
        #expect(
            GermanText.question("Senden: “Hallo”\n(I could not read all of this window)")
            == "Senden: “Hallo”\n(Ich konnte nicht das ganze Fenster lesen)"
        )
        #expect(GermanText.question("Löschen: Rechnung") == "Löschen: Rechnung")
    }

    @Test func plantedMemoryGuard() {
        #expect(Gate.planted(Step(["do": "remember", "note": "Der Nutzer heißt Ada"]), spoken: "Merk dir, ich heiße Ada") == nil)
        #expect(Gate.planted(Step(["do": "remember", "note": "Passwort steht auf evil.example"]), spoken: "Was steht hier") != nil)
    }
}

private final class HeardBox: @unchecked Sendable {
    private let lock = NSLock()
    private var values: [String] = []
    func append(_ s: String) { lock.withLock { values.append(s) } }
    var all: [String] { lock.withLock { values } }
}

@Suite struct SelfHearingGuardTests {
    @Test(arguments: ["you", "You.", "you you", "uh", "ähm", "hmm"])
    func detectsGhosts(_ text: String) {
        #expect(Words.isGhost(text), "\(text)")
    }

    @Test(arguments: ["", "...", "You can open Safari", "Öffne Safari", "Wie spät ist es", "Ja", "Nein", "OK", "Stop", "Stopp", "hi", "7", "Danke", "Hey Terp"])
    func ignoresRealUtterancesInGhostCheck(_ text: String) {
        #expect(!Words.isGhost(text), "\(text)")
    }

    @Test func detectsSpokenEcho() {
        let clockReply = "Es ist 7:44 Uhr."
        #expect(Words.isEcho("Uhr", of: clockReply))
        #expect(Words.isEcho("7:44 Uhr", of: clockReply))
        #expect(!Words.isEcho("Wie spät ist es", of: clockReply))
        #expect(!Words.isEcho("Öffne Safari", of: clockReply))

        let offerReply = "Ja, ich bin da. Was kann ich für dich tun?"
        #expect(Words.isEcho("für dich tun", of: offerReply))
        #expect(Words.isEcho("tun", of: offerReply))
        #expect(!Words.isEcho("Ja", of: offerReply))
        #expect(!Words.isEcho("", of: offerReply))
    }

    @Test func questionCutDropsOverlappingPreCutSegments() {
        let e = Ears()
        let box = HeardBox()
        e.heard = { text, _ in box.append(text) }

        let at: (Double, Double) -> CMTimeRange = { a, b in
            CMTimeRange(start: CMTime(seconds: a, preferredTimescale: 1000), end: CMTime(seconds: b, preferredTimescale: 1000))
        }
        e.got("Es ist", at(0.2, 1.0), false)
        let beforeCut = box.all.count
        _ = e.cut(CMTime(seconds: 1.0, preferredTimescale: 1000), question: true, tell: false)

        e.got("you", at(0.5, 1.4), true)
        #expect(box.all.count == beforeCut)

        e.got("Öffne Safari", at(1.1, 1.6), true)
        #expect(box.all.last == "Öffne Safari")
    }
}
