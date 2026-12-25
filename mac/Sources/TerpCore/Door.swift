import Foundation

/// What other programs can ask for with an address: `terppilot://ask?text=…` and `terppilot://listen`.
///
/// Any page can hold such a link. So a text is only put into the box, for the user to read and send, and nothing here ever runs one.
public enum Door: Equatable, Sendable {
    case ask(String), listen

    public init?(_ url: URL) {
        guard let c = URLComponents(url: url, resolvingAgainstBaseURL: false), c.scheme?.lowercased() == "terppilot", c.path.isEmpty || c.path == "/" else { return nil }
        switch c.host?.lowercased() {
        case "listen": self = .listen
        case "ask":
            // On one line, and without signs that nobody can see: what is in the box has to be what is sent.
            let hidden: Set<Unicode.GeneralCategory> = [.control, .format, .privateUse, .surrogate, .unassigned]
            var kept = String.UnicodeScalarView()
            for u in (c.queryItems?.first { $0.name == "text" }?.value ?? "").unicodeScalars {
                if u.properties.isWhitespace { kept.append(" ") } else if !hidden.contains(u.properties.generalCategory) { kept.append(u) }
            }
            let text = String(kept).flat
            guard text.count <= 1000 else { return nil }
            self = .ask(text)
        default: return nil
        }
    }
}
