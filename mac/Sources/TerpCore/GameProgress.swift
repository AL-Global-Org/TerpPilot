import Foundation

/// Only the owner's request can name a whole match. A timer, a puzzle or a
/// request for a single move must keep its own stopping point.
enum ChessMatch {
    private static let name = Rule(#"\b(?:chess|lichess)\b"#, .caseInsensitive)
    private static let play = Rule(#"\b(?:play(?: out)?|finish|win|continue|keep playing|start)\b.{0,80}\b(?:chess|match|game|lichess)\b|\b(?:keep playing|continue playing|play on)\b"#, .caseInsensitive)
    private static let short = Rule(#"\b(?:puzzles?|lessons?|practice|hint|how (?:do|can|should) I|show me how|teach|analyse|analyze|explain|(?:a|one|two|three|four|five|the next|just|single|\d+) moves?|seconds?|minutes?|hours?)\b"#, .caseInsensitive)
    static func requested(_ goal: String, in s: Screen?) -> Bool {
        let line = goal.flat
        guard play.has(line), !short.has(line) else { return false }
        return name.has(line) || s?.bundle == "com.apple.Chess" || name.has(s?.host ?? "") || name.has(s?.title ?? "")
    }

    // Match a whole status line. A move list, a puzzle countdown, a Draw
    // button and the model's own description are not evidence of a result.
    private static let result = Rule(#"(?:(?:white|black|you|your opponent|opponent) (?:has |have )?(?:wins?|won|lost|loses|resigned|resigns|ran out of time|timed out)(?: (?:by|on) (?:checkmate|time|timeout|resignation|forfeit|abandonment))?|(?:checkmate|stalemate|game over)(?:[.!:, -]+(?:white|black|you) (?:wins?|won))?|(?:game drawn|draw by (?:agreement|repetition|stalemate|insufficient material|the fifty[- ]move rule)|(?:1[–-]0|0[–-]1|½[–-]½|1/2[–-]1/2)))[.!]?"#, .caseInsensitive)
    private static let opponent = Rule(#"(?:waiting for (?:your |the )?opponent(?:['’]s move)?|opponent['’]s (?:move|turn)|(?:your )?opponent is thinking)[.…!]*"#, .caseInsensitive)
    private static let ours = Rule(#"(?:(?:it['’]s )?your (?:move|turn)|you (?:are )?to move)[.!]?"#, .caseInsensitive)

    struct Board {
        var results: [String] = []
        let waiting: Bool
        init(_ sight: Sight, _ rows: [Row]) {
            var other = false, us = false
            let labels = rows.lazy.filter { $0.kind == .text }.flatMap { [$0.label, $0.value] }
            for raw in sight.lines.map(\.text) + Array(labels) {
                guard !raw.isEmpty, raw.utf8.count <= 160 else { continue }
                let line = raw.flat
                if result.full(line) != nil { results.append(line) }
                if opponent.full(line) != nil { other = true }
                if ours.full(line) != nil { us = true }
            }
            waiting = other && !us && results.isEmpty
        }
    }
}

/// An hour without a move that changed the game ends an unattended session.
/// Long games that still progress can continue. A timeout proves no result.
struct GameProgress {
    private var last: Duration
    private var seen: Set<String>
    private var missed = 0
    init(at now: Duration, initial: [String]) {
        last = now
        seen = Set(initial.map { $0.lowercased() })
    }
    func idle(at now: Duration) -> Bool { now - last >= .seconds(3600) }
    mutating func observed(_ results: [String], moved: Bool, at now: Duration) -> String? {
        if moved { last = now; missed = 0 }
        let fresh = results.first { !seen.contains($0.lowercased()) }
        seen.formUnion(results.map { $0.lowercased() })
        return fresh
    }
    mutating func mayRetryEnding() -> Bool {
        missed += 1
        return missed <= 3
    }
}
