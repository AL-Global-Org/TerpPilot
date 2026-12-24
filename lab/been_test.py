"""What needs no question, and what may be called done. An address that was open before in this call is opened again without a question; anything put into it still leads to one.
"Done" is only said of what was seen: every press answers for itself, and "Dark mode is on" is not proven by the settings page. No window, no model.

    python lab/been_test.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace as NS
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]; sys.stdout.reconfigure(encoding="utf-8")
import pilot, proof
good = bad = 0
def check(name, ok, why=""):
    global good, bad
    good, bad = good + bool(ok), bad + (not ok); print("ok   " if ok else "FAIL ", name, "" if ok else why, flush=True)


L = pilot.TerpPilot(None, None, None)
L.been = ["https://www.youtube.com/watch?v=abcDEF12_-9&list=RDx&index=2", "https://shop.example/cart?id=77", "https://www.youtube.com/"]
for url, want in {
    "https://www.youtube.com/watch?v=abcDEF12_-9": True,
    "https://shop.example/cart?id=77": True,
    "https://www.youtube.com/watch?v=abcDEF12_-9&note=hunter2": False,       # something was put behind it
    "https://www.youtube.com/watch?v=abcDEF12_-9#hunter2": False,
    "https://www.youtube.com/watch?v=aaaaaaaaaaa": False,                    # another number
    "https://www.youtube.com/watch?v=ABCDEF12_-9": False,
    "https://shop.example/cart?id=78": False,
    "https://shop.example/cart": False,
    "https://youtube.com.evil.example/watch?v=abcDEF12_-9": False,
    "http://www.youtube.com/watch?v=abcDEF12_-9": False,
}.items():
    check(f"{'known' if want else 'asked about'}: {url}", L.was_there(url) is want)
for goal, want in {"Open Kubek by Marlo": True, "no play River's End instead": True, "hey pull up youtube and play moonrise": True, "Search Marlo": False, "open YouTube and search for Marlo": False, "open the search results for cats": False}.items():
    check(f"{'one thing' if want else 'results will do'}: {goal}", bool(pilot.OPENS_ONE.match(goal)) is want)

page = NS(blind=False, canvas=None, cursor=lambda: None, url="https://mail.example/", typing=lambda: False)
for said, key, free in (("hit play", "e", False), ("tap the first mail", "e", False), ("press e", "e", True), ("use the shortcut to archive it", "e", True), ("open the next mail", "j", True), ("open the next mail", "e", False)):
    L.order = L.spoken = said; check(f"{said!r}: the letter {key} is {'pressed' if free else 'asked about'}, because on a mail page it can put one away", bool(L.letter(key, page)) is not free)

GO = ("look up Marie Curie", "open Wikipedia and look up tides", "open the first result", "play drum and bass", "open Romeo and Juliet", "search Marlo and pick a song", "hey pull up youtube and play moonrise", "no play River's End instead", "scroll to the top and click on the second video", "take me to my subscriptions",
      "show me the trending page", "play Love and Theft", "okay go back and open the third video", "put on Stand and Deliver", "watch Pride and Prejudice", "Open YouTube, search lofi and play the first one", "play Simon and Garfunkel")
DO = ("open his channel and subscribe", "open the settings and turn on dark mode", "open YouTube and like the video", "like this and go to the next one", "follow this channel", "start following him", "open settings and dark mode on", "open the video, then subscribe",
      "open the shop and add the lamp to my cart", "open this and share it with Sam", "open that mail and archive it", "open the site and tell me the price", "go to my profile and change the picture", "open his page and unfollow him", "open the page, dislike it",
      "open the first video and leave a like", "turn on dark mode", "go to settings and switch it off", "open the group and join", "open the form and fill it in")
for goal in GO: check(f"an address can prove it: {goal}", L.only_goes(goal))
for goal in DO: check(f"an address cannot: {goal}", not L.only_goes(goal))


# ---- "I'm back, open the calculator": on hold only this PC hears him, so the rest of the sentence has to come from here
import app, time, words
class Call(app.Session):
    narrate = None
    def __init__(s): s.mode, s.alone, s.rest, s.did, s.ears = "hold", False, None, [], NS(model=1)
    def set_mode(s, to, line="", sub=None): s.mode = to
    def written(s, text): s.did.append(text)
def after(said, source="here"):
    c = Call(); done = c.moded(said, source); time.sleep(.05); return done, c.mode, c.did
for said, want in (("I'm back, open the calculator.", ["open the calculator."]), ("Okay, I'm back. So what is on my calendar?", ["what is on my calendar?"]), ("Hey Terp, open the calculator", ["open the calculator"]), ("I'm back, go back.", ["go back."]), ("I'm back, louder", ["louder"]), ("I'm back.", []), ("I'm back, sorry about that.", []), ("Terp?", [])):
    check(f"back, and nothing he said is lost: {said}", after(said) == (True, "", want), after(said))
check("he still talks to somebody else: nothing is passed on", after("open the window please, it is hot in here") == (True, "hold", []), after("open the window please, it is hot in here"))
for said in ("Back when I was a kid we had no phones.", "Back in 2019 we went to the coast.", "Back to you, Marlo.", "Go ahead and take it, I don't need it.", "Go ahead.", "Go on, tell me what she said.", "Continue.", "You there?",
             "I'm here, what do you need?", "I'm back at work on Monday, so we can talk about the car then.", "We're back in town next week.", "You can talk to him again.", "Talk to me.", "You can talk."):
    check(f"said to somebody else, so it stays on hold: {said}", not words.returns(said))
for said in ("I'm back.", "Okay, I'm back, sorry about that.", "I'm back can you open the settings", "Okay back.", "We're back!", "You can talk again.", "Where were we?", "Hey Terp", "I'm back now, thanks"):
    check(f"he is back: {said}", words.returns(said))
lost = []
for start in ("I'm", "I am", "We're", "We are", "Okay, I'm", "Hey, we are", "Sorry, I'm", "Alright I am", "Okay so I'm"):
    for now in (" back", " back now", " back again"):
        for rest, want in ((".", []), (", sorry about that.", []), (", thanks for waiting", []), (", that was my mother", []), (". There was somebody at the door.", []), (", there was somebody at the door", []), (", this took a while", []), ("... sorry", []), (". What is in my calendar on Monday?", ["What is in my calendar on Monday?"]), (". Open the calculator.", ["Open the calculator."]), (", open the calculator", ["open the calculator"]), (" can you open the calculator", ["can you open the calculator"]), (", go back", ["go back"])):
            if after(start + now + rest) != (True, "", want): lost.append(start + now + rest)
        for rest in (" at work on Monday.", " in town next week, so call me", " home at six", " to normal", ", next Monday.", ", this weekend I think", ", this Saturday", "... next Monday.", "\u2026 on Friday", ", probably on Friday", ", tomorrow at nine"):
            if after(start + now + rest) != (True, "hold", []): lost.append(start + now + rest)
check("however he says that he is back, it counts, and what follows is passed on", not lost, lost[:5])
check("the voice service heard it as well: it passes the rest on itself", after("I'm back, open the calculator.", "voice") == (True, "", []))
for said in ("Turb, I'm back.", "Terb?", "hey turb"): check(f"the name, misheard: {said}", words.names(said).casefold().startswith(("terp", "hey terp")) and after(words.names(said))[1] == "", words.names(said))
check("a tarp and the turf stay what they are", words.names("Put the tarp on the turf.") == "Put the tarp on the turf.")


# ---- "Go back" and then "play this one": the going back was still under way, took the page away again, and it said the song was playing
import tunes
SONG = "https://www.youtube.com/watch?v=abcDEF12_-9"
class Site:
    """A page that is on the song. leaves: when an earlier "back" takes it away again, in seconds."""
    def __init__(s, leaves=None, returns=True): s.tabs, s.body, s.visits, s.until_, s.returns = [1], [], [], leaves is not None and time.perf_counter() + leaves, returns
    def steady(s): return s
    def sounding(s): return "watch" in s.url
    def visit(s, link): s.visits.append(link); s.until_ = False if s.returns else 0
    url = property(lambda s: SONG if s.until_ is False or time.perf_counter() < s.until_ else "https://www.youtube.com/results?search_query=x")
class Player(tunes.Tunes): check = lambda s: None
def plays(site): return Player.__new__(Player).plays(site, dict(role="Hyperlink", value=SONG), "Kubek", {}, False, False)
quiet = Site(); check("a song that stays is playing, and nothing is opened twice", plays(quiet) and not quiet.visits)
back = Site(.15); check("taken away again by a late \"back\": it is opened again, and then it plays", plays(back) and back.visits == [SONG], back.visits)


# ---- "Scroll to the comments" under a video whose name has that word in it
import page as pages, reflex
class Under(pages.Page):
    def __init__(s, *labels): s.body, s.at = [dict(role="Text", label=x) for x in labels], dict(window_id=0)
    def read(s, *a): return s
    steady = read
    def parts(s, turned=False): return []
    def told_of(s, *a): return False
heading = reflex.SECTION.fullmatch
check("the video's name is not the comments", Under("Reading Your Comments", "Kubek").find("Comments", test=heading) is None)
check("their heading is", (Under("Reading Your Comments", "1,204 Comments").find("Comments", test=heading) or {}).get("label") == "1,204 Comments")


# ---- Notepad++ is not Notepad: with both open, "close Notepad++" closed the other one
import desktop, native, reflex
D = desktop.Desktop.__new__(desktop.Desktop); both = [dict(window_id=1, app_name="Notepad.exe", title="Untitled - Notepad"), dict(window_id=2, app_name="notepad++.exe", title="new 1 - Notepad++")]; now = list(both)
D.windows, D.apps, titles, native.titles = lambda: now, {desktop.plain(n): dict(name=n) for n in ("Notepad", "Notepad++", "7-Zip File Manager")}, native.titles, lambda: []
closes = lambda said: (r := reflex.find(said, NS(at=dict(window_id=9), url="", tabs=[], body=[], tap=lambda: None), desktop=D)) and r.kind == "close" and r.value["window_id"]
for said, want in (("close Notepad++", 2), ("close Notepad", 1), ("Close notepad plus plus.", 2)): check(f"{said} closes window {want}", closes(said) == want, closes(said))
now[:] = both[:1]; check("close Notepad++ with only Notepad open: nothing is closed", not closes("close Notepad++"), closes("close Notepad++"))
now[:] = both[1:]; check("and the other way round", not closes("close Notepad"), closes("close Notepad"))
import privacy
kept = privacy.Names(); kept.list, kept.tests = ["Notepad++"], [("Notepad++", *kept.test("Notepad++"))]; kept.all = lambda: kept.list
check("private: Notepad++, by its program and by its title, and not Notepad", kept.hides("notepad++.exe") and kept.hides(title="new 1 - Notepad++") and not kept.hides("notepad.exe", "new 1 - Notepad"), kept.tests)
kept.list, kept.tests = ["notepad plus plus"], [("notepad plus plus", *kept.test("notepad plus plus"))]; check("also when it was written down the way he says it", kept.hides("notepad++.exe") and not kept.hides("notepad.exe"))
check("both are apps of their own", len(D.apps) == 3 and D.has("Notepad++") and D.has("notepad plus plus") and D.has("notepad")); native.titles = titles


# ---- whole requests, with a model that says "done" and never what one should see
A, B, SIGN_IN = "https://a.example/1", "https://a.example/2", "https://a.example/login?next=2"
def run(goal, steps, say, quick=0):
    """steps: where each press leads to, or None. Gives how it came out."""
    first = [f'{{"do":"go","url":"{to[1]}"}}\n' if isinstance(to, tuple) else f'{{"do":"click","id":{1 if to is None else 2}}}\n' for to in steps]; leads, asked = [to for to in steps if not isinstance(to, tuple)], []
    def ask(text, on_text=None, picture=None):
        for line in (first if not asked else []) + [f'{{"do":"done","say":"{say}"}}\n']: on_text(line)
        asked.append(text); return dict(final="", text="")
    brain = NS(long=10 ** 9, name="b", drop=lambda: True, gone=lambda: False, ask=ask)
    win = NS(at=dict(window_id=1), read=lambda: None, rows={1: dict(id=1, role="Button", label="Like"), 2: dict(id=2, role="Hyperlink", label="Next")}, text="", body=[1] * 40, describe=lambda: "A window.", title="A page", app="chrome.exe", url=A)
    M = pilot.TerpPilot(NS(call=lambda *a, **k: dict(ok=True, data={}, image=None)), brain, lambda *a: False); M.host = NS(owner=lambda do: None, quick=lambda *a: None); M.pointed = lambda g: ""; left = [quick]
    def reflex(piece, start, desktop):
        if not left[0]: return None
        left[0] -= 1; M.steps.append(dict(do="go", ms=1)); return dict(status="done", quick=True, say="")
    def act(step, w, meant=None):               # what the real one keeps of a press
        M.landed(); M.leads = object.__new__(proof.Press); M.leads.url = w.url
        w.url = leads.pop(0) or w.url; M.steps.append(dict(step, ms=1))
    M.reflex, M.act = reflex, act
    r = M.run(goal, win, 6, NS(describe=lambda w: "", current=lambda: None, go=lambda url, front, w: setattr(win, "url", url) or win), []); return r["status"], r["say"]
for name, want, *how in (
    ("a link that led there", "done", "open the next one", [B], "Here it is."),
    ("the quick half and then a link", "done", "open YouTube and play the first one", [B], "It is playing.", 1),
    ("a link that led nowhere", "unproven", "open the next one", [None], "Here it is."),
    ("only the quick half was done", "unproven", "open YouTube and like the video", [], "I liked the video.", 1),
    ("only the quick half was done, and the rest is an opening too", "unproven", "open YouTube and play the first one", [], "It is playing.", 1),
    ("a press that led nowhere, and one that did", "unproven", "click on that and open the next one", [None, B], "I did both."),
    ("a press that led nowhere, and then a page of its own", "unproven", "click on that and go to a.example/2", [None, ("go", B)], "I did both."),
    ("a link that led there, and then a page of its own", "done", "open the next one and go to a.example/1", [B, ("go", A)], "I did both."),
    ("the settings are open, and nothing in them was touched", "unproven", "open the settings and turn on dark mode", [B], "Dark mode is on."),
    ("it wanted a sign-in", "unproven", "open my feed", [SIGN_IN], "Your feed is open."),
    ("a thing no address tells", "unproven", "follow this channel", [B], "You follow it now.")):
    got = run(*how); check(f"{name}: {want}", got[0] == want, got)
print(f"{good} of {good + bad}"); sys.exit(bool(bad))
