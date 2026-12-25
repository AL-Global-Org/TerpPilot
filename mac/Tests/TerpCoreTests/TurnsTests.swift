import Foundation
import Testing
@testable import TerpCore

/// "At five, open Mail" comes due while something else goes on.
@Suite struct TurnsTests {
    private let mine = Turn(goal: "open Notes"), due = Turn(goal: "open Mail", due: true)

    @Test func nothingBeginsByItselfInADictation() {
        #expect(Turns.next([due], writing: true) == nil); #expect(Turns.next([due], writing: false) == 0)
        #expect(Turns.next([due, mine], writing: true) == 1); #expect(Turns.next([], writing: false) == nil)
    }
    @Test(arguments: [Pilot.Status.declined, .error, .ask, .fail, .done]) func anotherJobDoesNotTakeItAlong(_ s: Pilot.Status) {
        let l = Turns.left([due], s, chain: nil, corrected: false); #expect(l.waits == [due] && l.lost.isEmpty)
    }
    @Test func aStopIsForAllAndIsTold() {
        let l = Turns.left([mine, due], .stopped, chain: nil, corrected: false)
        #expect(l.waits.isEmpty && l.lost.count == 1 && l.lost[0].contains("open Mail"))
        #expect(Turns.left([mine, due], .stopped, chain: nil, corrected: true).waits == [mine, due])
    }
    @Test func whatTheUserSaidGoesWithTheJob() { #expect(Turns.left([mine, due], .error, chain: nil, corrected: false).waits == [due]) }
    @Test func aRoutineEndsWithTheStepThatFailed() {
        let step = Turn(goal: "press Send", of: 4, due: true)
        for s in [Pilot.Status.error, .fail, .declined] { #expect(Turns.left([step, due], s, chain: 4, corrected: false).waits == [due]) }
        #expect(Turns.left([step, due], .done, chain: 4, corrected: false).waits == [step, due])
    }
}
