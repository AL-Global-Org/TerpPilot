import Foundation
import Testing
@testable import TerpCore

@Suite struct LongPlans {
    private func form(_ n: Int = 16) -> Fake {
        Fake((1...n).map { Row(id: $0, kind: .field, label: "Row \($0)") })
    }
    private var edits: [String] {
        (1...16).map { #"{"do":"set","id":\#($0),"value":"Ada"}"# + "\n" + #"{"do":"look"}"# }
    }
    private let goal = "Fill each of the sixteen rows with Ada, one row at a time."
    private let done = #"{"do":"done","say":"Filled the rows.","expect":[{"id":16,"value":"Ada"}]}"#

    @Test func severalFreshViewsOfTheSameForm() async {
        let s = form(), (p, b) = pilot(Desk(s), edits + [done])
        let o = await p.run(goal)
        #expect(o?.status == .done && b.asked.count == 17)
        #expect(s.did.count == 16 && s.rows.allSatisfy { $0.value == "Ada" })
        #expect(b.asked.filter { $0.contains("edits were checked") }.count == 2)
        #expect(b.asked.last?.contains(goal) == true && b.asked.last?.contains("Row 16") == true)
    }

    @Test func earlierActionsAndResultsSurviveLongRuns() {
        var checked = PlanProgress()
        var steps = [Step(["do": "click", "id": 9, "on": "Submit order"])]
        checked.remember(steps, replies: ["Reference 123"])
        for i in 1...16 {
            steps.append(Step(["do": "set", "id": i, "value": "large draft"]))
            checked.remember(steps, replies: [])
        }
        #expect(checked.recap.contains("Submit order") && checked.recap.contains("Reference 123"))
        #expect(!checked.recap.contains("large draft"))
        for i in 1...12 {
            steps.append(Step(["do": "click", "id": i]))
            checked.remember(steps, replies: [String(repeating: "a", count: 3000)])
        }
        #expect(checked.recap.contains("omitted") && checked.recap.count < 3000)
    }

    @Test func aGuestCannotRenew() async {
        let s = form(), (p, b) = pilot(Desk(s), edits + [done])
        let o = await p.run(goal, guest: true)
        #expect(o?.status == .unproven && b.asked.count == 7 && s.did.count == 7)
        #expect(s.rows[7].value.isEmpty)
    }

    @Test func stopAfterTheOldLimit() async {
        let s = form(), (p, _) = pilot(Desk(s), edits + [done])
        s.onRead = { page in if page.did.count == 8 { p.halt() } }
        let o = await p.run(goal)
        #expect(o?.status == .stopped && s.did.count == 8 && s.rows[8].value.isEmpty)
    }

    @Test func noChangeDoesNotEarnMoreAttempts() async {
        let s = form(), (p, b) = pilot(Desk(s), Array(repeating: edits[0], count: 16))
        s.onRead = { page in page.rows[0].value = ""; page.rows[1].value = UUID().uuidString }
        let o = await p.run(goal)
        #expect(o?.status == .unproven && b.asked.count == 7)
    }

    @Test func singleTargetAndDistinctResults() throws {
        let s = form(2)
        var progress = PlanProgress()
        func edit(_ v: String, _ turn: Int) throws {
            let e = try #require(PlanProgress.Edit(Step(["do": "set", "id": 1, "value": v]), on: s))
            s.rows[0].value = v
            progress.observe([e], on: s, turn: turn)
        }
        try edit("one", 1); try edit("two", 2); try edit("one", 3); try edit("two", 4)
        #expect(progress.last == 2 && progress.verified == 2)
        s.at = 1
        let typing = try #require(PlanProgress.Edit(Step(["do": "type", "text": "!"]), on: s))
        s.rows[0].value = "two!"; s.at = 2
        progress.observe([typing], on: s, turn: 5)
        s.at = 1; s.url = "https://example.org/other"
        progress.observe([typing], on: s, turn: 6)
        s.url = ""; s.key = 912
        progress.observe([typing], on: s, turn: 7)
        s.key = 1; s.rows[0].label = "Another row"
        progress.observe([typing], on: s, turn: 8)
        #expect(progress.last == 2 && progress.verified == 2)
        s.rows[0].label = "Row 1"
        progress.observe([typing], on: s, turn: 9)
        #expect(progress.last == 9 && progress.verified == 3)
    }

    @Test func togglingOneBoxOnlyCountsOnce() throws {
        let s = Fake([Row(id: 1, kind: .checkbox, label: "Ready", selected: false)])
        var progress = PlanProgress()
        for turn in 1...12 {
            let e = try #require(PlanProgress.Edit(Step(["do": "click", "id": 1]), on: s))
            s.rows[0].selected = !s.rows[0].selected!
            progress.observe([e], on: s, turn: turn)
        }
        #expect(progress.last == 1 && progress.verified == 1)
    }

    @Test func appendedTextMustMatchWhatTheMacWrites() throws {
        for (old, extra, expected) in [("", "Ada", "Ada"), ("Ada", "Bob", "Ada Bob"),
                                       ("Ada ", "Bob", "Ada Bob"), ("Ada\n", "Bob", "Ada\nBob"),
                                       ("Ada", "\nBob", "Ada\nBob")] {
            let s = Fake([Row(id: 1, kind: .area, label: "Draft", value: old)])
            let e = try #require(PlanProgress.Edit(Step(["do": "set", "id": 1, "add": true, "value": extra]), on: s))
            var progress = PlanProgress()
            s.rows[0].value = old + (expected == old + extra ? " " : "") + extra
            progress.observe([e], on: s, turn: 1)
            #expect(progress.verified == 0)
            s.rows[0].value = expected
            progress.observe([e], on: s, turn: 2)
            #expect(progress.last == 2 && progress.verified == 1)
        }
        let s = Fake([Row(id: 1, kind: .field, label: "Name", value: "Ada", web: true)])
        let e = try #require(PlanProgress.Edit(Step(["do": "set", "id": 1, "add": true, "value": "Bob\nRay"]), on: s))
        s.rows[0].value = "Ada Bob Ray"
        var progress = PlanProgress()
        progress.observe([e], on: s, turn: 1)
        #expect(progress.verified == 1)
    }

    @Test func appendChecksThePartBeyondTheRowPreview() throws {
        let s = LongField()
        let old = s.text, preview = s.rows[0].value
        #expect(old != preview)
        let append = Step(["do": "set", "id": 1, "add": true, "value": "Bob"])
        let e = try #require(PlanProgress.Edit(append, on: s))
        #expect(PlanProgress.Edit(Step(["do": "set", "id": 1, "value": old]), on: s) == nil)
        var progress = PlanProgress()
        for wrong in [preview + "Bob", preview + " Bob", old + "Bob", old] {
            s.text = wrong
            progress.observe([e], on: s, turn: 1)
        }
        #expect(progress.verified == 0)
        s.text = old + " Bob"
        progress.observe([e], on: s, turn: 2)
        #expect(progress.last == 2 && progress.verified == 1)
        let typed = try #require(PlanProgress.Edit(Step(["do": "type", "text": "!"]), on: s))
        for wrong in [old + " Bob !", old + "! Bob", preview + "!"] {
            s.text = wrong
            progress.observe([typed], on: s, turn: 3)
        }
        #expect(progress.verified == 1)
        s.text = old + " Bob!"
        progress.observe([typed], on: s, turn: 4)
        #expect(progress.last == 4 && progress.verified == 2)
    }

    /// AX keeps only a prefix in rows. The full text is a separate read.
    private final class LongField: Screen {
        let app = "Notes", bundle = "test.notes", title = "Draft", url = "", key = 1, isBrowser = false, frame = CGRect.zero
        var text = String(repeating: "x", count: AXScreen.most) + "Ada"
        var rows: [Row] { [Row(id: 1, kind: .area, label: "Body", value: String(text.prefix(AXScreen.most)))] }
        func whole(_ row: Row) -> String { text }
        func focused() -> Row? { rows.first }
        func read() throws {}
        func menuCommands() -> [[String]] { [] }
        func press(_ row: Row) throws { throw Trouble("read only") }
        func set(_ row: Row, _ value: String, add: Bool) throws { throw Trouble("read only") }
        func type(_ text: String) throws { throw Trouble("read only") }
        func key(_ combo: String) throws { throw Trouble("read only") }
        func scroll(_ way: String) throws { throw Trouble("read only") }
        func menu(_ path: [String]) throws { throw Trouble("read only") }
        func window(_ act: String) throws { throw Trouble("read only") }
    }
}
