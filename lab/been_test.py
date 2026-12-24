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
    "https://www.youtube.com/watch?v=XPVFCZ0ZCFM": False,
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

GO = ("open the first result", "play drum and bass", "open Romeo and Juliet", "search Marlo and pick a song", "hey pull up youtube and play moonrise", "no play River's End instead", "scroll to the top and click on the second video", "take me to my subscriptions",
      "show me the trending page", "play Love and Theft", "okay go back and open the third video", "put on Stand and Deliver", "watch Pride and Prejudice", "Open YouTube, search lofi and play the first one", "play Simon and Garfunkel")
DO = ("open his channel and subscribe", "open the settings and turn on dark mode", "open YouTube and like the video", "like this and go to the next one", "follow this channel", "start following him", "open settings and dark mode on", "open the video, then subscribe",
      "open the shop and add the lamp to my cart", "open this and share it with Sam", "open that mail and archive it", "open the site and tell me the price", "go to my profile and change the picture", "open his page and unfollow him", "open the page, dislike it",
      "open the first video and leave a like", "turn on dark mode", "go to settings and switch it off", "open the group and join", "open the form and fill it in")
for goal in GO: check(f"an address can prove it: {goal}", L.only_goes(goal))
for goal in DO: check(f"an address cannot: {goal}", not L.only_goes(goal))


# ---- Notepad++ is not Notepad: with both open, "close Notepad++" closed the other one
import desktop, native, reflex
D = desktop.Desktop.__new__(desktop.Desktop); both = [dict(window_id=1, app_name="Notepad.exe", title="Untitled - Notepad"), dict(window_id=2, app_name="notepad++.exe", title="new 1 - Notepad++")]; now = list(both)
D.windows, D.apps, titles, native.titles = lambda: now, {desktop.plain(n): dict(name=n) for n in ("Notepad", "Notepad++", "7-Zip File Manager")}, native.titles, lambda: []
closes = lambda said: (r := reflex.find(said, NS(at=dict(window_id=9), url="", tabs=[], body=[], tap=lambda: None), desktop=D)) and r.kind == "close" and r.value["window_id"]
for said, want in (("close Notepad++", 2), ("close Notepad", 1), ("Close notepad plus plus.", 2)): check(f"{said} closes window {want}", closes(said) == want, closes(said))
now[:] = both[:1]; check("close Notepad++ with only Notepad open: nothing is closed", not closes("close Notepad++"), closes("close Notepad++"))
now[:] = both[1:]; check("and the other way round", not closes("close Notepad"), closes("close Notepad"))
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
