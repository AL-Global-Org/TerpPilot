"""Other languages than English: is languages.toml whole, does each of its commands work, and do stop, yes and no hold? No window, no model, no sound.

    python lab/tongue_test.py

A new language in languages.toml is checked by itself. Add sentences of your own to SAID below. What it writes down behind WRONG is what to change.
"""
import queue, re, sys, tempfile, threading, time
from pathlib import Path
from types import SimpleNamespace as Fake
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src")]; sys.stdout.reconfigure(encoding="utf-8")
import app, bulk, dictate, ears, gaming, lists, pilot, narrate, reflex, rest, speech, system, tongue, tunes, redpen, renew, undo, when, words
import quiz

import gamefeed
import ownlanguage_test as own           # all the add-ons, for the commands that they do
n, bad = 0, []
def ok(what, true):
    global n
    n += 1
    if not true: bad.append(what)
def row(i, label): return dict(id=i, role="Button", label=label, web=True, enabled=True)
def tab(i, label, on=False): return dict(id=i, label=label, selected=on, role="TabItem")
def numbered(command):
    import digits; return any(p.fullmatch(reflex.plain(command)) for p in (digits.SHOW, digits.HIDE, digits.GRID))
class Page:
    at, url, tabs, body = dict(window_id=1), "https://www.youtube.com/", [tab(20, "YouTube", True), tab(21, "Hacker News")], [row(1, "Configuración"), row(2, "Einstellungen")]
    def tap(self): pass
class Desktop:
    seen, rolling = {}, staticmethod(lambda: True)
    def has(self, name): return name == "discord"
    def running(self, name): return dict(id=77) if name == "discord" else None
    def elsewhere(self, *_): return None
def asked(what, many):
    """The question of the real session for a list, and whether a yes counts once the voice has said this."""
    s = object.__new__(app.Session); s.__dict__.update(terppilot=Fake(window=None, card=None, halted=False), pending=None, mode="", alone=False, state="x", worker=None, showing=threading.Lock(), speakers=Fake(others=lambda: False), push=lambda **k: None, log=lambda *a, **k: None, behind=lambda *a: "", voice=Fake())
    class Asked(Exception): pass
    def stop(*a, **k): raise Asked
    s.log = stop
    try: s.ask_him(what, "", many=many)
    except Asked: pass
    p = s.pending; tongue.asked = False
    return p["question"], lambda said: bool(words.puts(said, f"{p['what']} {p['item']}") or p["card"].get("many") and tongue.put(said, p["question"], f"{p['what']} {p['item']}"))
def known(command):
    """Does the program do something for this English sentence, without a model?"""
    if any(p.fullmatch(reflex.plain(command)) for p in (quiz.START, quiz.COVER, quiz.MISSED, *(r for _, r in quiz.IN))): return True
    said = reflex.plain(command)
    if any(p.fullmatch(said) for p in (gamefeed.HAVE, gamefeed.TELL, *gamefeed.ASKS.values())): return True
    return bool(reflex.find(command, Page(), desktop=Desktop()) or words.mode(command) or words.is_enough(command) or words.is_goodbye(command) or words.SCRATCH.match(said) or words.DONE.match(said)
                or gaming.SAID.fullmatch(said) or undo.SAID.match(said) or narrate.AGAIN.fullmatch(said) or redpen.ASKS.fullmatch(said) or reflex.PICK.fullmatch(said) or rest.GO.fullmatch(said) or any(r.fullmatch(said) for r in (renew.LOOK, renew.NEWS, renew.UPDATE)) or rest.START.fullmatch(said) or any(p.fullmatch(said) for p, _ in system.CERTAIN)) or command.startswith("click ")

FILL = dict(n="7", x="Discord", site="youtube", words="lofi beats", when="tomorrow at 7:30", items="Zebra, Kiwi")
THERE = {"es": ("mañana a las siete y media", "Zebra y Kiwi"), "de": ("morgen um halb acht", "Zebra und Kiwi"), "fr": ("demain à sept heures et demie", "Zebra et Kiwi"), "pt": ("amanhã às sete e meia", "Zebra e Kiwi"), "it": ("domani alle sette e mezza", "Zebra e Kiwi")}
EVERY = own.everything()
def does(command):
    """The same with the add-ons, and with what may be going on: something rings, a request waits for him, OBS is open."""
    tongue.use("en")
    try: return known(command) or any(None not in own.asked(EVERY, command, going) for going in ("", "ringing", "waiting", "obs"))
    finally: tongue.use(c)
for w in tongue.WRONG: ok(w, False)
if "es" not in tongue.ALL: sys.exit("\n".join(tongue.WRONG))
whole = tongue.ALL["es"]
for c, d in tongue.ALL.items():
    for k in ("do", "says", "cards", "about", "gaps"): ok(f"{c}.{k}: missing {set(whole[k]) - set(d[k])}, unknown {set(d[k]) - set(whole[k])}", set(whole[k]) == set(d[k]))
    ok(f"{c}: numbers from 0 to 20 are needed", len(d["numbers"]["words"]) == 21)
    for english, line in [x for k in ("says", "cards", "about", "gaps") for x in d[k].items()]: ok(f"{c}: {line!r} needs {english.count('{}')} times {{}}", line.count("{}") == english.count("{}"))
    tongue.use(c)
    for english, patterns in d["do"].items():                               # every way of saying it, through to what is done
        fill = FILL | dict(x={"play {x}": "Jazz", "play {x} on spotify": "Jazz", "switch to the {x} scene": "Gaming"}.get(english, FILL["x"]))
        want = english.format(**fill)
        ok(f"{c}: nothing happens for {want!r}", does(want) or numbered(want))
        for p in patterns:
            for said in tongue.spread(p):
                said = " ".join(said.split()).format(**(fill | dict(zip(("when", "items"), THERE[c]))))
                ok(f"{c}: {said!r} gives {tongue.en(said)!r} instead of {want!r}", tongue.en(said) == want)
                ok(f"{c}: {said!r} is a command and a stop", not tongue.stops(said))
                ok(f"{c}: {said!r} is a command and a yes", tongue.verdict(said) is not True)
    for x in d["yes"]: ok(f"{c}: {x!r} is no yes", words.verdict(x + ".") is True and not tongue.stops(x))
    for x in d["no"]: ok(f"{c}: {x!r} is no no", words.verdict(x + "!") is False)
    for x in d["stop"]: ok(f"{c}: {x!r} does not stop", words.is_stop(x.capitalize() + "."))
    for y in d["yes"][:6]:
        for x in d["no"]: ok(f"{c}: {y!r} with {x!r} counts as a yes", words.verdict(f"{y}, {x}") is not True and words.verdict(f"{x}, {y}") is not True)
    for x in d["please"]: ok(f"{c}: {x!r} alone counts as a yes", words.verdict(x) is not True)
    # its own question counts as asked, and nothing else does
    for what, item in (('Send "Hola 5" in Discord', ""), ('Senden: "bis morgen"', ""), ("Delete order", "Standing mat"), ("Press enter", ""), ("Open https://example.com/a", "")):
        s = Fake(terppilot=Fake(window=None)); q = tongue.say(app.Session.question(s, what, item))
        ok(f"{c}: the question {q!r} is still English", "hould I" not in q)
        ok(f"{c}: {q!r} does not count as asked", words.puts(q, f"{what} {item}"))
        ok(f"{c}: {q!r} counts as asked before it was all said", not words.puts(q[:q.rindex(".") + 1], f"{what} {item}"))
        ok(f"{c}: a question about something else counts", not words.puts(q, "Delete invoices 2019"))
    # the same for a whole list, through the session itself: only the question as it was meant to be, first items and all
    for what, many in (('Press "Follow" on each of these 5', [f"{i}. Person {i}" for i in range(1, 6)]), ('Press "Delete" on this one', ["1. Standing mat, 5 euro"]), ("Press each of these 4", [f"{i}. Item {i}" for i in range(1, 5)]), ('Press "Add", then "OK" for each of these 24 rows', ["From stock.xlsx:", "Name, Age:", "1. Ada, 36", "2. Bo, 41"]),
                       ('Press "Save" for this row', ["1. Ada, 36"]), ('Press "Remove" for each of these 3', ["It asks: Sure?", "1. a", "2. b"]), ('Press "Remove" for this one', ["1. a"])):
        q, hears = asked(what, many)
        ok(f"{c}: {q!r} is still English", not re.search("hould I|then|It asks|From|more, all", q)); ok(f"{c}: {q!r} does not count as asked", hears(q)); ok(f"{c}: only the end of {q!r} counts as asked", not hears(q[q.rindex(". ") + 2:])); ok(f"{c}: {q!r} counts before it was all said", not hears(q[:q.rindex(". ") + 1]))
        ok(f"{c}: a question about another list counts for {what!r}", not hears(asked('Press "Block" on each of these 9', [f"{i}. Somebody else {i}" for i in range(1, 10)])[0]))
    for x in d.get("wrong", ()): tongue.use("en"); ok(f"{c}: {x!r} is not seen as gone wrong", bulk.bad(f"{x.capitalize()}: 14.")); tongue.use(c)
    for x in ("Gespeichert", "Guardado", "Enregistré", "Salvo", "Salvato", "Ada, 36", "3 de 5", "Saved", "Possible", "Terrorismus", "Limited edition"): ok(f"{c}: {x!r} is seen as gone wrong", not bulk.bad(x))
    for where in ("risky", "first", "link"):
        for x in d[where]:
            r = pilot.RISKY_LINK if where == "link" else pilot.FIRST if where == "first" else pilot.STRONG
            for code in ("en", c):
                tongue.use(code); ok(f"{c}: the button {x!r} is not held", r.search(x.lstrip("=").capitalize()))
ok("the sites are not the ones of reflex.py", {tongue.en(f"such auf {s} nach lofi") for s in reflex.ENGINES if not tongue.use("de")} == {f"search {s} for lofi" for s in reflex.ENGINES})

# what somebody says: the English commands for it, one after the other. An empty list: nothing for here, the brain gets every word as it was said
SAID = {"es": {"¿Puedes abrir YouTube, por favor?": ["open YouTube"], "Oye, sube un poco el volumen.": ["volume up"], "Pon el volumen al 30%.": ["volume to 30"], "Busca en YouTube música de Rosalía.": ["search youtube for música de Rosalía"], "Busca C++ en GitHub": ["search github for C++"],
               "Abre YouTube y baja un poco": ["open YouTube", "scroll down"], "Pon un temporizador de diez minutos para la pasta": ["set a timer for 10 minutes for la pasta"], "Pulsa el botón Configuración": ["click Configuración"], "Vuelve atrás. Abre Discord.": ["go back", "open Discord"],
               "Abre Discord y dime qué hay": ["open Discord", "dime qué hay"], "abre el": [], "no abras YouTube": [], "Abre YouTube no, Discord": [], "Busca cómo hacer pan": [], "Busca el correo de Ana": [], "Busca recetas y escribe la primera en una nota": [], "Abre el correo que me mandó Ana ayer por la tarde": [], "Escribe a Ana que llego tarde": [], "abre esto": []},
        "de": {"Kannst du bitte YouTube öffnen?": ["open YouTube"], "Mach mal Discord auf.": ["open Discord"], "Mach bitte die Musik lauter": [], "Mach die Musik etwas leiser.": ["volume down"], "Stell die Lautstärke auf dreißig Prozent.": ["volume to 30"], "Such auf YouTube nach Größe von Köln": ["search youtube for Größe von Köln"],
               "YouTube öffnen und nach unten scrollen": ["open YouTube", "scroll down"], "Öffne Hacker News und lies mir die erste Überschrift vor": ["open Hacker News", "lies mir die erste Überschrift vor"], "Mach das nicht auf": [], "Öffne die": [], "Such nach warum der Himmel blau ist": [], "Schreib Anna, dass ich später komme": [], "Such meine Rechnung vom Mai": []},
        "fr": {"Tu peux ouvrir YouTube s'il te plaît ?": ["open YouTube"], "Monte un peu le son": ["volume up"], "Cherche des recettes de crêpes sur YouTube": ["search youtube for des recettes de crêpes"], "Ouvre l’onglet Hacker News": ["open onglet Hacker News"], "Rappelle-moi dans 10 minutes d'appeler maman": ["remind me in 10 minutes to appeler maman"],
               "Va à l'onglet suivant": ["next tab"], "Ferme Discord et mets la musique en pause": ["close Discord", "pause"], "N'ouvre pas YouTube": [], "Ouvre le": [], "Cherche comment faire du pain": [], "Écris à Paul que je suis en retard": []},
        "pt": {"Você pode abrir o YouTube, por favor?": ["open YouTube"], "Aumenta um pouco o som.": ["volume up"], "Pesquisa por receitas de pão no YouTube": ["search youtube for receitas de pão"], "Coloca um timer de 5 minutos para o café": ["set a timer for 5 minutes for o café"], "Vai para a próxima aba": ["next tab"],
               "Não abra o YouTube": [], "Abre o": [], "Escreve para a Ana que vou chegar tarde": []},
        "it": {"Puoi aprire YouTube, per favore?": ["open YouTube"], "Alza un po' il volume": ["volume up"], "Cerca su YouTube musica rilassante": ["search youtube for musica rilassante"], "Metti il video a schermo intero": ["full screen"], "Imposta un timer di dieci minuti": ["set a timer for 10 minutes"],
               "Clicca sull'icona Profilo": ["click icona Profilo"], "Non aprire YouTube": [], "Apri il": [], "Cerca come si fa il pane": [], "Scrivi ad Anna che arrivo tardi": []}}
for c, said in SAID.items():
    tongue.use(c)
    for text, want in said.items(): ok(f"{c}: {text!r} gives {tongue.parts(text)}", tongue.parts(text) == (want or [text]))
SHORT = {"es": (["sí", "Sí, hazlo.", "Sí, bórralo.", "Vale, hazlo", "sí por favor"], ["si", "Vale.", "Claro.", "¿sí o qué?", "sí, el de la izquierda está abierto", "Si quieres", "gracias", "¿Sí?", "Sí, y...", "Bórralo."], ["No.", "No, déjalo", "sí, pero espera"]),
         "de": (["Ja.", "Ja, bitte.", "Okay, mach das."], ["Okay.", "Gut.", "Klar?", "Ja und das andere auch", "ja sagen", "Genau", "Ja?", "Ja, und", "Lösch es!"], ["Nein.", "Nee, lass mal", "Ja, aber noch nicht", "Bloß nicht"]),
         "fr": (["Oui.", "Oui, vas-y.", "Bon, vas-y"], ["D'accord.", "Bon.", "OK", "Oui et l'autre aussi", "Oui ?", "Supprime-le."], ["Non.", "Non merci", "Oui mais attends", "Surtout pas"]),
         "pt": (["Sim.", "Sim, pode enviar."], ["Pode.", "Tá.", "OK", "Sim e o outro também", "Sim?", "Pode apagar."], ["Não.", "Não, deixa", "Sim, mas espera"]),
         "it": (["Sì.", "Sì, fallo."], ["si", "Va bene.", "OK", "Bene.", "Sì e anche l'altro", "Sì?", "Cancellalo."], ["No.", "No, lascia stare", "Sì, ma aspetta"])}
for c, (yes, unclear, no) in SHORT.items():
    tongue.use(c)
    for t, want in [(t, True) for t in yes] + [(t, None) for t in unclear] + [(t, False) for t in no]: ok(f"{c}: the answer {t!r} is {words.verdict(t)}, should be {want}", words.verdict(t) is want)
    ok(f"{c}: an English yes", words.verdict("Yes, do it.") is True and words.verdict("no") is False)
    for other, (theirs, *_) in SHORT.items():                               # a yes of another language is nobody's yes
        if other != c: ok(f"{c}: the yes of {other} counts", all(words.verdict(t) is not True for t in theirs[:1]))
    for t in tongue.STOPS: ok(f"{c}: {t!r} does not stop", words.is_stop(t))
tongue.use("es")
for text, want in {"abre el": 1.8, "¿Qué hora es?": .5, "Tengo una reunión mañana": 1.4, "Abre la puerta de casa": .45}.items(): ok(f"waits {words.settles(text)} s after {text!r}", words.settles(text) == want)
ok("an order", words.has_order("Oye, escribe a Ana que llego tarde") and not words.has_order("Ayer fui a casa de Ana"))
ok("only an answer", words.only_answer("Sí, hazlo") and not words.only_answer("No, borra la otra"))
ok("dictation", dictate.written("Hola Ana, nueva línea ¿qué tal?") == "Hola Ana\n¿qué tal?" and words.SCRATCH.match(" ".join(words.clean(tongue.en("Borra eso.")))))
ok("nothing was said", tongue.has("nothing", "¡Gracias por ver el video!") and tongue.has("nothing", "Subtítulos realizados por la comunidad de Amara.org") and not tongue.has("nothing", "Gracias a Ana por el regalo"))
ok("words of other scripts are gone", words.clean("Открой почту — 你好, ¿Sí?") == ["открой", "почту", "你好", "sí"] and words.clean("Foo™ 3²") == ["foo", "3"])
ok("say", tongue.say("Something of the brain's.") == "Something of the brain's." and tongue.say("tea: time's up.") == "tea: se acabó el tiempo.")

# reminders at a time of day, said at ten in the morning on a Thursday: what is set, or None if the brain has to look at the time
NOW = time.mktime((2026, 12, 24, 10, 0, 0, 0, 0, -1))
def rings(c, said):
    tongue.use(c); return [(s["at"], s.get("on") or s.get("days"), s.get("for")) if (s := when.asked(reflex.plain(p), NOW)) else None for p in tongue.parts(said)]
for c, said, *want in (("es", "Recuérdame a las 9 de la noche llamar a mamá", "21:00", "2026-12-24", "to llamar a mamá"), ("es", "Recuérdame a las 8 de la mañana llamar al médico", "08:00", "2026-12-25", "to llamar al médico"),
                       ("es", "Recuérdame todos los días a las 9 de la noche tomar la pastilla", "21:00", list(range(7)), "to tomar la pastilla"), ("es", "Recuérdame a las 9 de llamar a mamá", "21:00", "2026-12-24", "to llamar a mamá"),
                       ("es", "Recuérdame el lunes a las 9 llamar a Ana", "09:00", "2026-12-28", "to llamar a ana"), ("es", "Recuérdame a las 7 y media llamar a Ana", "19:30", "2026-12-24", "to llamar a ana"), ("es", "Pon la alarma para el lunes a las 8", "08:00", "2026-12-28", None),
                       ("fr", "Rappelle-moi à 3 heures de l'après-midi d'appeler maman", "15:00", "2026-12-24", "to appeler maman"), ("pt", "Me lembra amanhã às 8 de ligar pro João", "08:00", "2026-12-25", "to ligar pro joão"), ("pt", "Põe um alarme para a uma da tarde", "13:00", "2026-12-24", None),
                       ("it", "Ricordami alle 9 di sera di chiamare", "21:00", "2026-12-24", "to chiamare"), ("de", "Erinnere mich um 9 am Montag an den Anruf", "09:00", "2026-12-28", "to den anruf")):
    ok(f"{c}: {said!r} rings {rings(c, said)}", rings(c, said) == [tuple(want)])
for c, some in dict(es="a las 12 de la noche apagar el horno|a las 9 de la noche|a las 9 en la noche llamar a Ana|a las 5 de madrugada salir|el 15 de marzo a las 9 llamar a Ana|el 3 de enero pagar el alquiler|el 15 pagar el alquiler|a las 7 y a las 9 tomar la pastilla|a las 9 del lunes llamar a Ana|a las 9 llamar a Ana mañana|a las 9 llamar a Ana el 15",
                    pt="a 15 de março de pagar a renda|a 15 de pagar a renda|às 8 de amanhã de ligar pro João|às 9 de ligar pro João à noite", it="alle 8 di domani di chiamare Anna|alle 2 di notte di controllare il server|alle 11 di notte di spegnere tutto",
                    fr="à 9 heures d'appeler Anna le 15 mars|à 9 heures d'appeler Anna demain|à 2 heures de la nuit de vérifier le serveur", de="um 9 an den Anruf morgen|um 9 an den Anruf am 15. März").items():
    for x in some.split("|"): said = dict(es="Recuérdame ", pt="Lembra-me ", it="Ricordami ", fr="Rappelle-moi ", de="Erinnere mich ")[c] + x; ok(f"{c}: {said!r} rings {rings(c, said)}", rings(c, said) == [None])
for c, said in (("es", "Pon una alarma para el 15"), ("it", "Svegliami alle 5 di notte")): ok(f"{c}: {said!r} rings {rings(c, said)}", rings(c, said) == [None])

# no song is meant
def song(c, said): tongue.use(c); return [w for p in tongue.parts(said) if (w := tunes.wish(reflex.plain(p)))]
for c, some in dict(de="Spiel meine Playlist|Spiel den nächsten Song auf Spotify|Mach Untertitel auf YouTube an", es="Pon mi playlist|Pon la siguiente canción en Spotify|Pon un comentario en YouTube|Pon una alarma en Spotify", fr="Mets ma playlist|Mets les sous-titres sur YouTube",
                    pt="Toca minha playlist|Toca a próxima no Spotify", it="Metti la mia playlist|Metti pausa su YouTube|Metti mi piace su YouTube").items():
    for said in some.split("|"): ok(f"{c}: {said!r} plays {song(c, said)}", not song(c, said))
for c, said, what in (("de", "Spiel etwas Jazz auf Spotify", "jazz"), ("es", "Pon Rosalía en YouTube", "rosalía"), ("fr", "Mets Stromae sur Spotify", "stromae"), ("pt", "Toca Anitta no Spotify", "anitta"), ("it", "Metti Vasco Rossi su Spotify", "vasco rossi")):
    ok(f"{c}: {said!r} plays {song(c, said)}", [w["what"] for w in song(c, said)] == [what])

# what goes on a list: things, and no word that only stands for them
def put(c, said): tongue.use(c); return [lists.Lists.__new__(lists.Lists).meant(p, None) for p in tongue.parts(said) if p.startswith("add ")]
for c, some in dict(de="Setz die Zutaten auf die Einkaufsliste|Setz die Zutaten für Lasagne auf die Einkaufsliste|Setz das auf die Einkaufsliste|Setz sie auf die Einkaufsliste|Setz alles auf die Einkaufsliste|Schreib das mal auf die Einkaufsliste", es="Añade los ingredientes a la lista de la compra|Pon todo en la lista de la compra|Añade lo que falta a la lista de la compra",
                    fr="Ajoute les ingrédients à la liste de courses|Ajoute-les à ma liste de courses|Ajoute ce qui manque à la liste de courses|Ajoute ce qu'il faut à la liste de courses", pt="Adiciona tudo à lista de compras|Adiciona os ingredientes à lista de compras", it="Aggiungi gli ingredienti alla lista della spesa|Aggiungi tutto alla lista della spesa").items():
    for said in some.split("|"): ok(f"{c}: {said!r} writes {put(c, said)}", not put(c, said))
for c, said, want in (("de", "Schreib bitte Milch auf die Einkaufsliste", ["Milch"]), ("de", "Setz bitte Milch und die Eier auf die Einkaufsliste", ["Milch", "Eier"]), ("fr", "Ajoute du lait à la liste de courses", ["lait"]), ("es", "Añade la leche a la lista de la compra", ["leche"])):
    ok(f"{c}: {said!r} writes {put(c, said)}", [x["items"] for x in put(c, said)] == [want])

# a timer and something behind it: the brain gets all of it, or the second half would be lost
class Thinks(Exception): pass
def brain(): raise Thinks
def first(said):
    """What is done of it at once, or nothing if the brain gets all of it."""
    L = pilot.TerpPilot(None, None, None); L.reflex = lambda piece, *a: dict(status="done", quick=False, did=piece); L.roll = Fake(stop=brain)       # a timer ends the request: quick=False
    try: return L.run(said, None, desktop=Desktop())["did"]
    except Thinks: return None
for c, said in dict(de="Stell einen Timer auf 1 Stunde und 30 Minuten", es="Pon un temporizador de una hora y 30 minutos", fr="Mets un minuteur de 1 heure et 15 minutes", pt="Coloca um timer de 1 hora e 30 minutos", it="Metti un timer di 1 ora e 15 minuti", en="Set a timer for five minutes and open YouTube").items():
    tongue.use(c); ok(f"{c}: of {said!r} only {first(said)!r} is done", first(said) is None)
tongue.use("de"); ok("one timer alone is still set at once", first("Stell einen Timer auf 10 Minuten") == "set a timer for 10 minutes")

# a stop with a no in front, and what only looks like one: without a mark between them "não para" is "don't stop"
for c, some in dict(de="Nein, stopp!|Nein, nein, hör auf|Warte, stopp|Nein. Stopp.", es="No, para|No, detente|Espera, para", fr="Non, arrête !|Attends, arrête", pt="Não, para!|Não, pare", it="No, ferma|No, basta").items():
    tongue.use(c)
    for said in some.split("|"): ok(f"{c}: {said!r} does not stop", words.is_stop(said) and words.called_off(said, "job") == "")
for c, some in dict(de="Nein|nicht aufhören|Nein, nicht aufhören|Morgen, stopp", es="No para|no pares|No basta|No, para mañana", fr="n'arrête pas|Non, n'arrête pas", pt="Não para|Não pare|Não esquece|Não cancela", it="non fermarti|Non basta").items():
    tongue.use(c)
    for said in some.split("|"): ok(f"{c}: {said!r} stops", not words.is_stop(said) and words.called_off(said, "job") is None)
tongue.use("de"); ok("what stands behind it is his next request", words.called_off("Nein, stopp! Mach das Fenster zu", "job") == "Mach das Fenster zu")

# what is made up out of quiet, and his own words about subtitles
for c, his, made in (("de", "Untertitel an|Untertitel aus|Untertitel auf Deutsch", "Untertitel der Amara.org-Community|Untertitel im Auftrag des ZDF für funk, 2017|Untertitelung des ZDF, 2020|Untertitel von Stephanie Muster"),
                     ("es", "Subtítulos en español|Subtítulos, por favor", "Subtítulos por la comunidad de Amara.org|Subtítulos en español de Amara.org"), ("fr", "Sous-titres en français|Sous-titres", "Sous-titres réalisés par la communauté d'Amara.org|Sous-titrage Société Radio-Canada"),
                     ("pt", "Legendas em português|Legendas, por favor", "Legendas pela comunidade Amara.org|Legenda Adriana Exemplo"), ("it", "Sottotitoli in italiano|Sottotitoli", "Sottotitoli creati dalla comunità Amara.org|Sottotitoli e revisione a cura di QTSS")):
    tongue.use(c)
    for x in his.split("|"): ok(f"{c}: {x!r} counts as nothing", not tongue.has("nothing", x))
    for x in made.split("|"): ok(f"{c}: {x!r}, made up out of quiet, is taken for his words", tongue.has("nothing", x))
tongue.use("en")

# held on the button itself, in a program of another language than its user's
class Window(Fake):
    def read(self): return self
L = pilot.TerpPilot(None, None, None)
def risk(label, role="Button"): return L.risk(dict(do="click", id=1), Window(rows={1: dict(role=role, label=label, value="https://practice.test/a" * (role == "Hyperlink"))}, app="x", text="", at=dict(window_id=0)))      # a link says where it leads; one that does not is a button
tongue.use("en")
for t in "Send,Senden,Löschen,Jetzt kaufen,Enviar,ELIMINAR,Comprar ahora,Envoyer,Supprimer,Passer la commande,Poster,Invia,Elimina,Posta,Excluir,Publicar,Bestellung aufgeben,Papierkorb leeren".split(","): ok(f"{t!r} is not held", risk(t))
for t in "Menü,Buscar,Abrir,Weiter,Antworten anzeigen?,Suivant,Annuler,Posta in arrivo,Cancelar,Aceptar,Preferiti,Bearbeiten".split(","): ok(f"{t!r} is held", not risk(t) or t.startswith("Antworten"))
ok("a link", risk("Abo kündigen", "Hyperlink") and not risk("Enviar un paquete a España", "Hyperlink"))

# a whole question: the yes counts only after it was put, in his language, and the language stays what it was meanwhile
tongue.use("es")
def session():
    s = app.Session.__new__(app.Session); s.pushed, s.told = [], []; s.push = lambda **m: s.pushed.append(m)
    s.voice, s.terppilot = Fake(say=s.told.append, know=lambda t: None, kind="chatgpt"), Fake(halted=False, sent=0, window=None, brain=Fake(drop=lambda: False), clear=threading.Event(), roll=Fake(on=False, stop=lambda: False))
    s.jobs, s.pending, s.answered, s.active, s.state, s.epoch, s.alone = queue.Queue(), None, 0.0, "job", "live", 1, False
    s.lane, s.asking, s.log, s.host, s.head, s.last = threading.RLock(), threading.Lock(), lambda *a, **k: None, Fake(stop=lambda: None, heard=lambda t: None), None, None
    s.forget(); return s
def answer(*lines):
    s, out = session(), []; t = threading.Thread(target=lambda: out.append(s.approve('Enviar: "hola"', "")), daemon=True); t.start()
    while not s.told: time.sleep(.001)
    for who, text in lines:
        text = s.told[0] if text == "?" else text
        s.on_voice("said", dict(text=text, final=True)) if who == "it" else s.settled(text, time.perf_counter())
    time.sleep(.02); held = tongue.asked; s.answer(False, "test"); t.join(2); return out[0], held, s.told[0]
yes, held, q = answer(("it", "?"), ("he", "Sí, hazlo."))
ok(f"a yes after the question {q!r}", yes is True and q.endswith("¿Lo hago?"))
ok("a yes before the question", answer(("he", "Sí, hazlo."))[0] is False)
ok("a yes to a question of its own", answer(("it", "¿Qué tal tu día con hola?"), ("he", "Sí."))[0] is False)
ok("an unclear answer", answer(("it", "?"), ("he", "Si..."), ("he", "Vale.")) [:2] == (False, True))
ok("no, and stop in another language", answer(("it", "?"), ("he", "No, espera"))[0] is False and answer(("it", "?"), ("he", "Aufhören!"))[0] is False and not tongue.asked)

# which language that is
tongue.use("any"); ok("starts with English", tongue.code == "en")
class Model:
    """A model that writes the same words whatever it hears, and is as certain of the language as it is told."""
    many = True
    def __init__(self, text, *chances): self.text, self.chances, self.asked = text, list(chances), []
    def transcribe(self, sound, language=None, **_):
        self.asked.append(language); return iter([Fake(no_speech_prob=0, avg_logprob=0, text=self.text)]), Fake(language=language or self.chances[0][0], all_language_probs=self.chances)
import numpy as np
long, short = np.zeros(3 * ears.RATE, np.float32), np.zeros(ears.RATE, np.float32)
m = Model("Abre YouTube", ("es", .95), ("en", .03)); ok("a longer sentence", ears.read(m, long) == "Abre YouTube" and (tongue.code, m.asked) == ("es", [None]))
m = Model("Ja", ("de", .99)); ok("one word changes nothing", ears.read(m, short) and (tongue.code, m.asked) == ("es", ["es"]))
m = Model("x", ("de", .5), ("es", .4)); ok("not sure", ears.read(m, long) and (tongue.code, m.asked) == ("es", [None, "es"]))
m = Model("x", ("nl", .9), ("de", .05)); ok("a language it does not know", ears.read(m, long) and tongue.code == "es")
tongue.asked = True; m = Model("Ja", ("de", .99)); ok("not while a question is open", ears.read(m, long) and (tongue.code, m.asked) == ("es", ["es"])); tongue.asked = False
tongue.use("es"); m = Model("Gracias."); ok("made up out of quiet", ears.read(m, long) == "" and m.asked == ["es"])
del Model.many; m = Model("Open YouTube"); ok("the English model stays English", ears.read(m, long) == "Open YouTube" and m.asked == ["en"])

# the voice
class Token:
    def __init__(self, name, language): self.name, self.language = name, language
    def GetAttribute(self, _): return self.language
e = speech.Engine.__new__(speech.Engine); e.found = [Token("Zira - English", "409"), Token("Helena - Spanish", "C0A;40A"), Token("Katja - German", "407")]
e.names, e.name, e.code, e.voice, e.sound = [t.name for t in e.found], "", None, Fake(Voice=None), lambda t: None
ok("a voice for each language", [(e.speaks(c), e.voice.Voice.name[:5]) for c in ("en", "es", "de", "en")] == [(True, "Zira "), (True, "Helen"), (True, "Katja"), (True, "Zira ")] and e.speaks("fr") is False)
said, shown = [], []
v = speech.LocalVoice.__new__(speech.LocalVoice); v.on_event, v.push, v.live, v.n, v.name = lambda k, d: said.append((k, d)), lambda **m: shown.append(m), True, 0, ""
v.lines, v.lock, v.saying, v.least, v.ahead = queue.Queue(), threading.RLock(), [], 0, dict(text="", at=0, cut=False); was, speech.Engine = speech.Engine, lambda name="": Fake(speaks=lambda c: False)
threading.Thread(target=v.talk, daemon=True).start(); v.say("Voy a pulsar Enviar en la ventana de correo. ¿Lo hago?"); end = time.time() + 2
while not said and time.time() < end: time.sleep(.01)
speech.Engine = was; ok("without a voice for it he reads it", shown and shown[0]["t"] == "saying" and "¿Lo hago?" in shown[0]["text"] and said[-1] == ("said", dict(text=shown[-1]["text"], final=True)))

# a file somebody spoiled: what is not whole is left out, the rest works, and English always does
def spoiled(text):
    with tempfile.TemporaryDirectory() as d:
        was, tongue.__file__ = tongue.__file__, str(Path(d) / "tongue.py")
        if text is not None: (Path(d) / "languages.toml").write_text(text, "utf-8")
        tongue.WRONG.clear()
        try: return tongue.read(), " ".join(tongue.WRONG)
        finally: tongue.__file__ = was; tongue.WRONG.clear()
good = Path(tongue.__file__).with_name("languages.toml").read_text("utf-8")
for what, text in (("no file", None), ("no TOML", good + "\n[nl\n")):
    got, why = spoiled(text); ok(f"{what}: {why}", got == {} and "cannot be read" in why)
got, why = spoiled(good + '\n[nl]\nname = "Nederlands"\nstop = "stop"\n'); ok(f"half a language: {why}", set(got) == set(tongue.ALL) and "[nl]" in why and "stop" in why)
nl = tongue.ALL["nl"] = dict(whole, do={"open {x}": ["open {y}"]}); tongue.use("nl"); ok("a command with a hole nobody knows", tongue.code == "en" and "nl" not in tongue.ALL and "[nl]" in tongue.WRONG[-1])
was, tongue.ALL = tongue.ALL, {}; none = tongue.Risky(pilot.STRONG.english, "risky", "first"); ok("without languages the English rule stands", none.search("Send") and not none.search("Weiter")); tongue.ALL = was

# English is as it was
for x in (["es"], {"a": 1}, None, 5): tongue.use(x); ok(f"{x!r} in the settings", tongue.code == "en")
tongue.use("nonsense"); ok("unknown is English", tongue.code == tongue.pick == "en")
for t in ("open YouTube", "abre YouTube", "Go back."): ok("untouched", tongue.en(t) is t and tongue.verdict(t) is None and not tongue.puts(t, {"open"}, {"open"}) and tongue.note() == "" and tongue.say("On it.") == "On it.")
t = time.perf_counter()
for _ in range(2000): words.is_stop("open the settings page"); words.trails("open the settings page"); words.has_order("open the settings page"); reflex.shaped("open the settings page")
print(f"English, four looks at one sentence: {500 * (time.perf_counter() - t):.0f} us")
for b in bad[:60]: print("WRONG", b)
print(f"{n - len(bad)}/{n}", flush=True); own.leave(bool(bad))
