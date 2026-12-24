import CoreGraphics
import Foundation

/// Looks at one window now and then until something in it has happened. It only looks: nothing is ever pressed.
public final class Watch: Identifiable, @unchecked Sendable {
    public enum News: Equatable, Sendable { case nothing, happened(String), lost(String) }
    public let id = UUID(), app: String, key: Int, since = Date()
    /// What it waits for, in a few words.
    public let what: String
    private let screen: Screen, shows: String?, gone: String?, bar: Int?
    private var missed = 0, sure = 0, last = ""
    var whole = Date()                                  // when all of it was read last

    /// `shows`, `gone`: words that will be there, or not be there any more. Neither: the one progress bar in this window that is still moving.
    init(_ s: Screen, shows: String? = nil, gone: String? = nil) throws {
        screen = s.twin(); app = s.app; key = s.key; self.shows = shows; self.gone = gone
        try screen.read()
        if screen.partial { try screen.readAll() }
        let rows = screen.rows
        if let w = shows {
            guard !Words.clean(w).isEmpty else { throw Trouble("say which words will show up") }
            if Watch.there(w, screen) { throw Trouble("the window already says \(w.json)") }
            what = "“\(w.cut(40))” in \(app)"; bar = nil
        } else if let w = gone {
            guard !Words.clean(w).isEmpty, Watch.there(w, screen) else { throw Trouble("the window does not say \(w.json) now") }
            what = "“\(w.cut(40))” to go from \(app)"; bar = nil
        } else {
            let bars = rows.filter { $0.kind == .progress && $0.value != "100%" }
            guard bars.count == 1 else { throw Trouble(bars.isEmpty ? "I see no progress bar in \(app)" : "there are \(bars.count) progress bars in \(app)") }
            bar = bars[0].id; last = bars[0].value
            what = (bars[0].label.isEmpty ? "the progress bar" : bars[0].label.cut(40)) + " in \(app)"
        }
    }
    /// Exactly these words, one after the other: "build not complete" is not "build complete".
    static func there(_ want: String, _ s: Screen) -> Bool {
        let w = " " + Words.joined(want) + " "
        // Of a long text, such as the log in a terminal, the end counts. What stands in a field was written by the user.
        return s.rows.contains { (" " + Words.joined($0.label) + " " + ($0.kind == .field ? "" : Words.joined($0.kind == .area ? String(s.whole($0).suffix(6000)) : $0.value)) + " ").contains(w) }
    }
    nonisolated(unsafe) static var pause = 10.0
    public func same(as o: Watch) -> Bool { key == o.key && shows == o.shows && gone == o.gone && bar == o.bar }
    public var progress: String { last }
    #if DEBUG
    /// For pictures only: it never sees anything.
    public init(picture what: String, _ app: String) { screen = Nowhere(); self.app = app; key = 0; self.what = what; shows = what; gone = nil; bar = nil }
    private final class Nowhere: Screen {
        let app = "", bundle = "", title = "", url = "", key = 0, rows: [Row] = [], isBrowser = false, frame = CGRect.zero
        func read() throws { throw Trouble("nothing here") }
        func press(_ r: Row) throws {}
        func set(_ r: Row, _ v: String, add: Bool) throws {}
        func type(_ t: String) throws {}
        func key(_ c: String) throws {}
        func scroll(_ w: String) throws {}
        func menu(_ p: [String]) throws {}
        func menuCommands() -> [[String]] { [] }
        func focused() -> Row? { nil }
        func window(_ a: String) throws {}
    }
    #endif

    /// One look. Asked every few seconds, never on the main thread.
    public func look() -> News {
        if Date().timeIntervalSince(since) > 6 * 3600 { return .lost("I stopped waiting for \(what) after six hours") }
        do {
            try screen.read()
            // In a large window the ordinary look ends before all of it was read. Then a long one now and then, and at once to be sure of something.
            if screen.partial, shows.map({ !Watch.there($0, screen) }) ?? gone.map({ !Watch.there($0, screen) }) ?? (screen.row(bar) == nil) {
                guard sure > 0 || Date().timeIntervalSince(whole) >= Watch.pause else { return .nothing }
                whole = Date(); try screen.readAll()          // also after one that failed, the next waits its turn
            }
            missed = 0
        } catch { missed += 1; sure = 0; return missed > 4 ? .lost("I can't see \(app) any more, so I don't know whether it finished") : .nothing }
        let done: String?
        if let shows { done = Watch.there(shows, screen) ? "\(app) now says “\(shows.cut(60))”" : nil }
        else if screen.partial, gone != nil || screen.row(bar) == nil { sure = 0; return .nothing }         // what is missing may only not have been read
        else if let gone { done = Watch.there(gone, screen) ? nil : "“\(gone.cut(60))” is gone from \(app)" }
        else if let b = screen.row(bar) { last = b.value; done = b.value == "100%" ? "It's done in \(app)" : nil }
        else { done = "The progress bar in \(app) is gone" + (last.isEmpty ? "" : ". It was at \(last)") + ((Int(last.dropLast()) ?? 100) > 80 ? ". That looks finished, but have a look" : ". Please check it") }          // cancelled looks the same
        sure = done == nil ? 0 : sure + 1           // twice in a row, or a window that is just being drawn anew would count
        return sure > 1 ? .happened(done!) : .nothing
    }
}
