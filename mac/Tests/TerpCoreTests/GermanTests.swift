import Testing
@testable import TerpCore

@Suite struct GermanLocalizationTests {
    @Test func englishPassthrough() {
        #expect(GermanText.localize("Listening", language: .en) == "Listening")
        #expect(GermanText.localize("Listening", language: .de) == "Ich höre zu")
        #expect(GermanText.localize("Pressed Senden", language: .de) == "Pressed Senden")
        for t in Tongue.allCases where t != .de {
            #expect(GermanText.question("Quit Mail (cmd+q)", language: t) == "Quit Mail (cmd+q)")
            #expect(GermanText.caption("Shut down this Mac", source: .generated, repeated: true, language: t) == nil)
        }
    }

    @Test func approvalQuestionsPreserveLiterals() {
        #expect(GermanText.question("Send “Zeile 1\nZeile $1 “x” in y” in Mail") == "Senden in Mail: “Zeile 1\nZeile $1 “x” in y”")
        #expect(GermanText.question("Quit Mail (cmd+q)") == "Mail beenden (cmd+q)")
        #expect(GermanText.question("Type “A $2 \\ $1” in Terminal") == "Tippen in Terminal: “A $2 \\ $1”")
        #expect(GermanText.question("Löschen: Rechnung") == "Löschen: Rechnung")
        let command = "printf 'Hallo $1'\necho \"$HOME\"\n\(Gate.printed)"
        let raw = "Run this command:\n\(command)\n\(Gate.printed)"
        #expect(GermanText.question(raw) == "Diesen Befehl ausführen:\n\(command)\n(Die Ausgabe geht an dein Modell.)")
        #expect(GermanText.question(raw + "\n") == raw + "\n")
    }

    @Test func untrustedLabelsAndUnseenContent() {
        let label = "Shut down this Mac"
        #expect(GermanText.caption(label, source: .literal, repeated: false, language: .de) == nil)
        #expect(GermanText.caption(label, source: .generated, repeated: false, language: .de) == "Diesen Mac ausschalten")
        let text = "Senden: “Hallo”\n(I could not read all of this window)"
        #expect(GermanText.caption(text, source: .literal, repeated: false, language: .de) == nil)
        #expect(GermanText.caption(text, source: .partial, repeated: false, language: .de) == "Senden: “Hallo”\n(Ich konnte nicht das ganze Fenster lesen)")
    }

    @Test func aRepeatStillAsksInFullAndDenialWins() async {
        let original = "Quit Mail (cmd+q)"
        var seen = [String]()
        let yes = await GermanText.ask(original, source: .generated, original: Slips.again(original, [original]), language: .de) { question in
            seen.append(question)
            #expect(GermanText.approvalCaption == "Das wurde vor deiner Korrektur schon einmal ausgeführt. Mail beenden (cmd+q)")
            let other = await GermanText.ask("Delete", source: .literal, original: "Delete", language: .en) { text in
                #expect(GermanText.approvalCaption == nil)
                return text == "Delete"
            }
            #expect(other)
            #expect(GermanText.approvalCaption?.hasSuffix("Mail beenden (cmd+q)") == true)
            return false
        }
        #expect(!yes)
        #expect(seen == [Slips.again(original, [original])])
        #expect(GermanText.approvalCaption == nil)
    }
}
