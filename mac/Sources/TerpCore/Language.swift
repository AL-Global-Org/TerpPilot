import Foundation

/// Spoken and displayed language for TerpPilot on Mac.
public enum Language: String, Codable, CaseIterable, Identifiable, Sendable {
    case english = "en"
    case german = "de"

    public var id: String { rawValue }
    public var title: String { switch self { case .english: "English"; case .german: "Deutsch" } }
    public var code: String { rawValue }
    public var fallbackLocale: String { switch self { case .english: "en_US"; case .german: "de_DE" } }
    public var voiceTag: String { switch self { case .english: "en-US"; case .german: "de-DE" } }
    /// Human-readable English name used in error messages before localization.
    public var englishName: String { switch self { case .english: "English"; case .german: "German" } }
}
