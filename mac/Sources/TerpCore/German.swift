import Foundation

/// Additive German rules for speech understanding, safety gating, and prompts.
/// These supplement the English rules without replacing any of them.
/// Words compared against `Words.clean` or `Gate.plain` are folded without umlauts ("loschen", "zuruck").
public enum German {

    // MARK: yes, no, stop

    static let filler: Set<String> = ["bitte", "ah", "ahm", "ohm", "na", "also", "danke", "mal", "jetzt", "und"]
    static let yes: Set<String> = ["ja", "jo", "jep", "jawohl", "klar", "naturlich", "genau", "sicher", "gerne", "einverstanden", "bestatigt", "mach das", "mach es", "tu das", "tu es", "ok ja", "okay ja", "ok mach", "okay mach"]
    static let afterYes: Set<String> = ["ja", "mach", "das", "es", "tu", "klar", "genau", "richtig", "los", "gerne", "sicher", "ist", "gut", "passt", "naturlich", "sende", "senden", "schick", "schicke", "abschicken", "absenden", "losche", "loschen", "ab"]
    static let against: Set<String> = ["nein", "nee", "ne", "nicht", "kein", "keine", "keinen", "stopp", "halt", "abbrechen", "abbruch", "warte", "moment", "lass", "lieber", "stattdessen", "sondern", "aber", "vergiss", "nie", "niemals", "falsch", "doch nicht"]
    /// Initial words that turn a longer reply into a clear "no": "Nein, schick es lieber an Ada und ..."
    static let firstNo: Set<String> = ["nein", "nee", "ne", "stopp", "halt", "abbrechen"]
    static let small: Set<String> = ["heute", "noch", "spater", "alles", "will", "mochte", "ich", "sein", "bleiben", "so", "im", "ganze", "danke", "allein", "zuruck"]
    static let deeds: [Set<String>] = [
        ["senden", "sende", "schick", "schicke", "abschicken", "absenden", "verschicken", "posten", "teilen", "veroffentlichen", "antworten"],
        ["loschen", "losche", "entfernen", "entferne", "verwerfen", "leeren", "entleeren"],
        ["kaufen", "kauf", "bezahlen", "bezahl", "bestellen", "bestell"],
    ]

    static let stop = Rule(#"(?:(?:nein|nee|warte|ok|okay|hey|terp|terp ?pilot|bitte|mal|los|jetzt) )*(?:stopp?|halt|halt an|anhalten|abbrechen|abbruch|brich (?:das |es |alles )?ab|hor (?:sofort |jetzt |bitte )?auf|aufhoren|vergiss (?:es|das)|lass (?:es|das)(?: sein| bleiben)?)(?: (?:bitte|jetzt|mal|sofort|damit|terp|terp ?pilot))*"#)
    static let enough = Rule(#"(?:(?:ok|okay|ja|gut|super|perfekt|terp|bitte) )*(?:reicht|das reicht|es reicht|genug|gut so|hier|genau (?:hier|da)|da|so ist (?:es )?gut|nicht weiter|pause)(?: (?:bitte|jetzt|so|danke))*"#)

    // MARK: listening modes

    private static let lead = "^(?:(?:ok|okay|hey|terp|terp ?pilot|bitte|jetzt|also|und|mal|kannst du|konntest du) )*"
    static let hush = Rule(lead + #"(?:sei (?:bitte |jetzt |mal )?(?:still|leise|ruhig)|(?:nicht mehr|hor auf zu) (?:reden|sprechen)|(?:leiser|stiller) modus|halt (?:den mund|die klappe))\b"#)
    static let loud = Rule(lead + #"(?:du (?:kannst|darfst) (?:jetzt )?wieder (?:reden|sprechen)|(?:sprich|rede) wieder|(?:leiser|stiller) modus aus)\b"#)
    static let dictate = Rule(lead + #"(?:(?:starte |beginne )?(?:ein |das )?(?:diktat|diktieren|diktiermodus)\b(?! (?:aus|beenden|ende|stopp?))|schreib(?:e)? (?:alles )?(?:auf|mit) was ich sage|ich (?:mochte|will) (?:etwas )?diktieren)\b"#)
    static let done = Rule(#"(?:(?:ok|okay|so|und|jetzt|terp) )*(?:(?:ich bin )?fertig|(?:diktat|diktieren) (?:aus|beenden|ende|stopp?)|(?:beende|stoppe?) (?:das )?diktat|das war's|das wars|das ist alles)"#)
    static let scratch = Rule(#"(?:(?:ahm|ah|nein|warte|okay|oh) )*(?:streich|losch|losche|streiche) (?:das|den letzten satz|das letzte(?: wort)?)(?: wieder)?"#)
    static let um = Rule(#",? ?\b(?:äh+m*|öh+m*|ähm)\b,?"#, .caseInsensitive)
    static let paragraph = Rule(#"[ ,.]*\bneuer absatz\b[,.]? *"#, .caseInsensitive)
    static let line = Rule(#"[ ,.]*\bneue zeile\b[,.]? *"#, .caseInsensitive)
    static let goodbye = Rule(#"(?:(?:ok|okay|danke|vielen dank|super|gut|alles klar|das war's|das wars|das ist alles|terp|terp ?pilot|bitte|und) )*(?:tschuss|tschuß|tschau|ciao|auf wiedersehen|bis (?:spater|dann|bald|morgen)|gute nacht|schalt(?:e)? dich (?:aus|ab)|hor auf zuzuhoren|mikrofon (?:aus|ausschalten|schließen|schliessen)|mach das mikrofon aus|geh schlafen)(?: (?:terp|terp ?pilot|danke|bitte|jetzt))*"#)

    // MARK: utterance boundaries

    static let half = Rule(#"\b(?:und|oder|aber|weil|dass|der|die|den|dem|ein|eine|einen|einem|für|von|im|in|mit|auf|zu|zum|zur|am|beim|über|äh|ähm)\W*$"#, .caseInsensitive)
    static let wish = Rule(#"^\W*ich (?:möchte|will|brauche|hätte gern|würde gern)\b"#, .caseInsensitive)
    static let telling = Rule(#"^\W*(?:(?:also|gut|okay|ok|und|hey|äh|ähm|aber)\W+)*(?:ich|wir|mein|meine|unser|unsere|es|er|sie|da|das ist|eigentlich)\b"#, .caseInsensitive)
    private static let verbs = #"offne|starte|geh(?:e)?|klick(?:e)?|druck(?:e)?|wahl(?:e)?|wechsel|wechsle|schreib(?:e)?|tipp(?:e)?|such(?:e)?|find(?:e)?|zeig(?:e)?|sag(?:e)?|schalt(?:e)?|stell(?:e)?|setz(?:e)?|trag(?:e)?|losch(?:e)?|entfern(?:e)?|verschieb(?:e)?|zieh(?:e)?|scroll(?:e)?|mach(?:e)?|schließ(?:e)?|schliess(?:e)?|schick(?:e)?|send(?:e)?"#
    private static let starts = "(?:\(verbs))(?: (?:mir|mal|auf|nach|zu|zum|zur|in))?(?: (?:der|die|den|dem|ein|eine|einen|mein|meine|meinen))?"
    private static let fragments = #"(?:was|wer|wo|wann|wie|warum|wieso|weshalb|welche[rsnm]?|(?:was|wer|wo|wann|wie|warum|wieso|weshalb) (?:ist|sind|war|waren|wird|werden|hat|haben|kann|kannst|soll|muss|steht|stehen|gibt|liegt|liegen|kommt|kommen|macht|machen|passiert|heisst|heißt|bedeutet|kostet|kosten|braucht|brauchen|sagt|sagen)(?: (?:der|die|den|dem|ein|eine|einen|einem|mein|meine|meinen))?|wie (?:spat|viel|viele|lange|oft|hoch|gross|groß|weit|alt)(?: (?:ist|sind|war|waren))?|(?:kannst|konntest|wurdest|magst|darfst) du(?: (?:mir|mal|bitte))?|ich (?:mochte|will|brauche|hatte gern|wurde gern)(?: (?:ein|eine|einen|den|die|das|mal|bitte))?)"#
    static let begun = Rule("(?:(?:hey|ok|okay|bitte|terp|und|dann|jetzt|also|kannst du|konntest du|ich mochte|ich will) )*(?:\(starts)|\(fragments))")          // "Lösch das" is complete
    static let anew = Rule("^(?:(?:bitte|terp|nein|ok|okay|hey|kannst du|konntest du) )*(?:\(verbs)|spiel(?:e)?|pause|stopp?|halt|abbrechen|vergiss|was|wer|wo|wann|warum|wie|welche[rsnm]?|ja|nein|lies|merk|erinner(?:e)?)\\b")
    static let scraps: Set<String> = ["und", "oder", "aber", "weil", "dass", "der", "die", "das", "den", "dem", "ein", "eine", "einen", "fur", "von", "mit", "im", "ah", "ahm"]
    static let tiny: Set<String> = ["ja", "ne", "jo", "da", "ab", "an", "zu", "um", "er", "es", "ok"]

    static let polite = Rule(#"^\W*(?:(?:hey|terp|ok|okay|und|also|bitte)\W+)*(?:kannst|könntest|würdest|magst) du\b"#, .caseInsensitive)
    static let asks = Rule(#"\b(?:sag mir|was|welche[rsnm]?|wer|wen|wem|wann|wo|warum|wieso|weshalb|wie ?viele?|wie|lies|erklär\w*|fass|zusammenfass\w*|beschreib\w*|prüf\w*|gibt es|zähl\w*|schau nach|sieh nach|finde? heraus)\b"#, .caseInsensitive)

    // MARK: safety gate (folded without umlauts)

    /// Risky anywhere on a button label.
    private static let strong = Rule(#"\b(?:loschen|losche|entleeren|leeren|deinstallieren|abschicken|verschicken|zurucksetzen|formatieren|nicht sichern|ohne (?:zu )?(?:sichern|speichern)|anderungen verwerfen|in den papierkorb|kostenpflichtig|zahlungspflichtig|zur kasse|kauf abschließen|kauf abschliessen|gebot abgeben|geld senden|konto schließen|konto schliessen|abo (?:beenden|abschließen|abschliessen|starten)|(?:gratis|kostenlos) testen|probe(?:monat|abo|zeitraum) starten|nochmals? senden|erneut senden|alle zulassen|zulassen|gestatten|zugriff erlauben|passwort (?:andern|zurucksetzen)|(?:weiter|anmelden|fortfahren|registrieren) mit (?:google|apple|facebook|microsoft|github|amazon|linkedin)|mit (?:google|apple|facebook|microsoft|github|amazon|linkedin) (?:anmelden|fortfahren|registrieren)|jetzt aktualisieren|alle aktualisieren|(?:installieren|aktualisieren) und neu ?starten)\b"#, .caseInsensitive)
    /// Risky at the end of a button label (German verb-final phrasing such as "Beitrag teilen", not "3 Antworten von Ada").
    private static let last = Rule(#"^(?!\W*\d+ \w+\W*$)(?:.*\b)?(?:teilen|freigeben|buchen|posten|bestatigen|zustimmen|akzeptieren|annehmen|genehmigen|autorisieren|sperren|blockieren|blockierung aufheben|spenden|abonnieren|ubertragen|neu ?starten|neustart|herunterfahren|ausschalten|einladen|anrufen|beenden|sofort beenden|trennen|verlassen|abbuchen|einzahlen|auszahlen|weiterleiten|antworten|kommentieren|widerrufen|verkaufen|tauschen|verlangern|einlosen|aufladen|reservieren|ausfuhren|vertrauen|zuruckziehen|stornieren|deaktivieren|unterschreiben)\W*$"#, .caseInsensitive)
    /// Risky only when standing alone on a button.
    private static let alone = Rule(#"\W*(?:laden|antwort senden|bestellung|upgrade|zahlen|jetzt zahlen)\W*"#, .caseInsensitive)
    static func risky(_ name: String) -> Bool { let p = Gate.plain(name); return strong.has(p) || last.has(p) || alone.full(p) != nil }
    /// Links that trigger side effects on navigation.
    private static let link = Rule(#"\b(?:loschen|abbestellen|abmelden|ausloggen|jetzt kaufen|kaufen|jetzt bezahlen|bezahlen|zur kasse|bestellen|kundigen|bestatigen|stornieren|deaktivieren|annehmen)\b"#, .caseInsensitive)
    static func riskyLink(_ name: String) -> Bool { link.has(Gate.plain(name)) }

    static let writes = Rule(#"\b(?:nachricht(?:en)?|antwort\w*|kommentar\w*|kommentier\w*|schreib\w*|verfass\w*|beitrag|senden|frag\w*|bildunterschrift)\b"#, .caseInsensitive)
    static let seeks = Rule(#"^\W*(?:(?:intelligentes |schnell)?such(?:e|en|feld|leiste)?|suche nach|finden|filtern?|adresse|adress- und suchleiste|spotlight-suche)\b|^[\w ]{0,30}\bdurchsuchen\W*$"#, .caseInsensitive)
    static let searchy = Rule(#"\bsuch(?:e|en|feld|leiste|begriff)?\b|suchleiste|suchfeld|\bdurchsuchen\b|\bfiltern\b"#, .caseInsensitive)
    static let sends = Rule(#"\b(?:senden|absenden|abschicken|verschicken|posten|veröffentlichen|teilen|antworten|weiterleiten|kommentieren)\b"#, .caseInsensitive)
    static let guards = Rule(#"\b(?:bildschirmfreigabe|dateifreigabe|medienfreigabe|internetfreigabe|druckerfreigabe|entfernte (?:anmeldung|verwaltung|apple[- ]events)|bildschirmfernzugriff|(?:zwei|2)[- ]?(?:faktor|stufen)\w*|gastbenutzer|blockierungsmodus|entwicklermodus|tarnmodus|automatisch anmelden|automatische anmeldung|privates (?:konto|profil))\b|^\W*(?:offentlich|jeder(?:mann)?|alle|jeder mit (?:dem |diesem )?link)\W*$"#, .caseInsensitive)
    /// System Settings pages where toggles do not expose access or security.
    static let calm: Set<String> = ["erscheinungsbild", "schreibtisch dock", "hintergrundbild", "bildschirmschoner", "ton", "tastatur", "maus", "mitteilungen", "fokus", "kontrollzentrum", "menuleiste", "batterie", "datum uhrzeit", "sprache region", "drucker scanner"]
    static let steps = Rule(#"^\W*(?:ja|weiter|fortfahren|fertig|anwenden|zustimmen|einverstanden|sichern|trotzdem)\b"#, .caseInsensitive)
    static let backs = Rule(#"^\W*(?:zurück|schließen|später|nicht jetzt|behalten|hilfe|mehr erfahren|einblenden|nicht)\b"#, .caseInsensitive)
    static let grave = Rule(#"\b(?:zugriff|erlaub\w*|berechtigung\w*|endgültig|unwiderruflich|dauerhaft|(?:nicht|kann nicht) (?:rückgängig|widerrufen)\w*|gelöscht|installier\w*|ersetz\w*|überschrieben|überschreiben|bezahl\w*|kostenpflichtig\w*|berechnet|abgebucht|abonn\w*|nutzungsbedingungen|neu ?start\w*|zurückgesetzt|zurücksetzen|veröffentlicht|gesendet|übertragen|verloren|abgemeldet|verlängert|beendet|entfernt|firewall)\b"#, .caseInsensitive)

    // MARK: "aber schick es nicht ab"

    private static let not = #"(?<!vergiss )(?<!vergessen )\b(?:nicht|ohne|nie|niemals|kein\w*)\b"#, rest = #"\b(?! (?:an|nur|zu|mit|die|den|dem|der|das|sondern|alle|als|so|vergessen)\b)"#
    private static func family(_ verb: String) -> Rule { Rule("\(not)(?: \\w+){0,2}? \(verb)|\\b\(verb)(?: \\w+){0,4} nicht\(rest)", .caseInsensitive) }
    private static let families: [(Rule, [String])] = [
        (family(#"(?:ab|ver)?(?:zu)?(?:send\w*|schick\w*)"#), ["send", "submit", "absend", "abschick", "verschick", "schick"]),
        (family(#"(?:post(?:e|en)|zu posten)\b"#), ["post"]),
        (family(#"(?:veröffentlich\w*)"#), ["publish", "post", "veroffentlich"]),
        (family(#"teil(?:e|en)\b"#), ["share", "teil"]),
        (family(#"antwort(?:e|en)\b"#), ["reply", "antwort"]),
        (family(#"lösch\w*"#), ["delete", "losch"]),
        (family(#"(?:kauf(?:e|en)?|bestell(?:e|en)?)\b"#), ["buy", "order", "kauf", "bestell"]),
        (family(#"(?:ab)?(?:zu)?(?:speicher\w*|sicher(?:e|n))\b"#), ["save", "speicher", "sicher"]),
        (family(#"schließ\w*"#), ["clos", "schließ", "schliess"]),
        (family(#"beend\w*"#), ["quit", "beend"]),
    ]
    /// Button name prefixes blocked by a negative instruction in the user's goal.
    static func ruledOut(_ goal: String) -> [String] { families.flatMap { $0.0.has(goal) ? $0.1 : [] } }

    static let keeps = Rule(#"\b(?:merk\w*|notier\w*|notiz\w*|vergiss nicht|denk daran|routine|wenn ich .{1,40} sage|ab jetzt|ab sofort|immer|nie|ich bin|ich habe|ich heiße|mein\w*|nenn mich|speicher\w*)\b"#, .caseInsensitive)
    static let dull: Set<String> = ["der", "die", "das", "und", "ist", "hat", "fur", "ein", "eine", "nutzer", "nutzers", "sein", "seine", "ihr", "ihre", "heißt", "heisst", "mag", "den", "dem", "von", "mit"]

    // MARK: model prompt addenda

    static let plannerPrompt = """

    Language:
    - The user speaks German, and the goal is German. Write every "say" in German, in one short plain sentence, and address the user with "du". Never answer in English.
    - Names of controls, menus, options and apps stay exactly as the window shows them, in whatever language. This Mac may be set to German: then its menus are called Ablage, Bearbeiten, Darstellung, Fenster, and so on. The words of the steps themselves ("do", "way", "act" and their values) stay English.
    - What is written for somebody else is written in the language the user asks for, and otherwise in German.
    - Notes, routines and what a timer is for are kept in German.
    - The speech recognition often garbles English names in a German sentence: "Kot" can be "Code", "Cloud" can be "Claude". Prefer the name that the window or the list of open apps shows, and ask if it matters.
    """
    static let answersPrompt = "\nThe user speaks German. Always answer in German, in plain spoken sentences, and address the user with \"du\"."
}
