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
}
