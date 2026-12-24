"""What he points at while he speaks. The mouse in here is a list of places that is played back; his own is never moved or read.

    python lab/pointat_test.py                                     the words and the arithmetic: no window, no model
    python lab/aside.py lab/pointat_test.py window [seed]          forty-one sentences on a practice page and in a practice window, through the app itself, with a scripted brain
"""
import json, math, os, random, statistics, subprocess, sys, tempfile, threading, time
from pathlib import Path
from types import SimpleNamespace as Fake
LAB = Path(__file__).resolve().parent; SRC = LAB.parent / "src" if (LAB.parent / "src").is_dir() else LAB.parent; sys.path[:0] = [str(SRC), str(LAB)]; sys.stdout.reconfigure(encoding="utf-8")
import page  # noqa: F401                                        # first: it sets up Windows' accessibility
import pointat
from pointat import bare, command, pointers
clock, good = time.perf_counter, []


def check(what, ok, more=""):
    good.append(bool(ok)); print("PASS" if ok else "FAIL", what, "" if ok and more == "" else f"| {more}"[:600], flush=True)


# ---- a hand ----------------------------------------------------------------------------
def hand(stops, rng, pad=False, shake=1.2):
    """The way of a mouse. stops: [(when it arrives, when it leaves, x, y)] in seconds. pad: a touchpad, whose way is cut into strokes with the finger lifted in between.
    shake: how restless it is, in pixels. Gives [(time, x, y)], 125 places a second."""
    out, t, at = [], 0.0, stops[0][2:]
    wander = [0.0, 0.0]
    def put(x, y):
        for i in (0, 1): wander[i] = .9 * wander[i] + rng.gauss(0, shake * .44)
        out.append((t, round(x + wander[0]), round(y + wander[1])))
    for n, (come, go, x, y) in enumerate(stops):
        far = math.dist(at, (x, y)); begins = max(t, come - min(.9, .16 + far / 1900)) if n else 0.0
        while t < begins: put(*at); t += .008
        cuts = [0, 1]
        if pad and far > 200: cuts = [0, .42 + rng.uniform(-.06, .06), 1]
        while t < come:
            p = (t - begins) / max(.01, come - begins); k = next(i for i in range(len(cuts) - 1) if p < (i + 1) / (len(cuts) - 1) or i == len(cuts) - 2); q = p * (len(cuts) - 1) - k
            if len(cuts) > 2: q = min(1, q / .82)
            q = q * q * q * (10 - 15 * q + 6 * q * q); q = cuts[k] + (cuts[k + 1] - cuts[k]) * q; put(at[0] + (x - at[0]) * q, at[1] + (y - at[1]) * q); t += .008
        at = x, y
        while t < go: put(x, y); t += .008
    return out


class Mouse:
    """Plays such a way back by the clock."""
    def __init__(self): self.way, self.zero = [(0.0, 5, 5)], clock()
    def play(self, way): self.way, self.zero = way, clock()
    def __call__(self):
        now, a, b = clock() - self.zero, 0, len(self.way) - 1
        while a < b:
            m = (a + b + 1) // 2
            if self.way[m][0] <= now: a = m
            else: b = m - 1
        return self.way[a][1:]


def said(text, begin=1.0, each=None):
    """When each word is said: about three words a second, longer words longer."""
    out, t = [], begin
    for x in text.split():
        d = each or .13 + .035 * len(x); out.append((x, t, t + d)); t += d + .03
    return out


# ---- the words ---------------------------------------------------------------------------
def words_():
    for text, want in {"copy this": ("copy", "", 0), "Copy this link, please.": ("copy", "link", 0), "can you delete these three": ("delete", "", 3), "put this there": ("put", "", 0), "move this one over here": ("put", "", 0), "delete the one below this": ("delete", "", 0),
                       "open this": ("open", "", 0), "close this": ("close", "", 0), "delete this one": ("delete", "", 0), "Okay, and now copy that heading": ("copy", "heading", 0), "delete both of these": ("delete", "", 2), "make this one a bit bigger": ("bigger", "", 0), "drag this into this box": ("put", "", 0),
                       "What's this?": None, "copy this week": None, "close this tab": None, "close this window": None, "refresh this page": None, "open this in a new tab": None, "copy this and send it to Ada": None, "delete this email from Ada": None, "don't delete this": None, "copy that he is late": None, "delete these when I say so": None, "put this off": None, "open this link in Firefox": None}.items():
        got = command(text); check(f"a sentence: {text}", (got and (got.act, got.noun, got.n)) == want, got and vars(got) if (got and (got.act, got.noun, got.n)) != want else "")
    for text, want in {"what's this": ["this"], "is this one better than that one": ["this", "that"], "put this there": ["this", "there"], "I think that he is right": [], "is there a way": [], "there is a bug": [], "this week is full": [], "here's an idea": [], "what does this one here mean": ["this"], "why is that": ["that"], "explain that heading": ["that"], "I hope that works": [],
                       "go there": ["there"], "are you there": ["there"], "the one next to it": ["it"], "make it louder": [], "that's right": [], "read these two": ["these"]}.items():
        got = [w for _, _, w in pointers(bare(text))]; check(f"which words point: {text}", got == want, got if got != want else "")
    heard = said("put the pear there")          # these ears misheard it; the voice service did not
    got = pointat.matched(bare("put this pear there"), heard); check("a word that was heard as another lies between its neighbours", pointat.when(got, 1, 1) == (heard[0][2], heard[2][1]) and pointat.when(got, 3, 3) == heard[3][1:], got)
    twice = said("copy this", 1) + said("copy this", 9); check("said twice: the last time counts", pointat.when(pointat.matched(["copy", "this"], twice), 1, 1)[0] > 9)


# ---- the arithmetic: made-up things side by side, thousands of hands ------------------------------
def arithmetic(seeds=1500):
    """A row of boxes, 90 wide and 40 apart. The hand comes to one, he says "copy this", it goes on. Which box counts for most?"""
    boxes = [(100 + 130 * n, 300, 190 + 130 * n, 340) for n in range(8)]
    where = lambda x, y: next((n for n, b in enumerate(boxes) if b[0] <= x < b[2] and b[1] <= y < b[3]), None)
    kinds = dict(calm=dict(), restless=dict(shake=7), pad=dict(pad=True), leaves=dict(stay=.05), late=dict(lead=-.3), busy=dict(slow=1.0, on=1), early=dict(lead=.8, stay=0), slow_words=dict(each=.6))
    for kind, how in kinds.items():
        right = wrong = asked = none = 0
        for seed in range(seeds // len(kinds)):
            rng = random.Random(f"{kind} {seed}"); w = said("copy this", 1.0, how.get("each")); n, start, on = rng.sample(range(8), 3); a, b = w[1][1:]
            mid = lambda n: (boxes[n][0] + rng.uniform(12, 78), rng.uniform(306, 334))
            arrive = max(.2, a - how.get("lead", .12) + rng.uniform(-.06, .06)); way = hand([(0, .1, *mid(start)), (arrive, max(arrive, b) + how.get("stay", .35), *mid(n)), (max(arrive, b) + how.get("stay", .35) + .45, 9, *mid(on))], rng, how.get("pad", False), how.get("shake", 1.2))
            until = b + .3; path = [p for p in way[::4] if p[0] <= until + (.3 if kind == "late" else 0)]; until = path[-1][0]; spots, last, free = [], -1, 0
            for p in path:                      # slow: how long Windows takes to say what is there
                if p[0] >= free and ((here := where(p[1], p[2])) != last or how.get("slow")): spots.append((*p, Fake(n=here, leaf=None if here is None else Fake(role="Button", at=boxes[here])))); last = here; free = p[0] + rng.uniform(.03, how.get("slow", .06))
            score = {}
            each = pointat.weigh(spots, path, (a, b), until, pointat.still)
            for s, x in zip(spots, each): score[s[3].n] = score.get(s[3].n, 0) + x
            nothing = score.pop(None, 0) + each[-1]; order = sorted(score.items(), key=lambda x: -x[1]); ref = Fake(things=[k for k, _ in order], weight=[v for _, v in order], none=nothing); got = pointat.Pointat.sure(None, ref)
            right += got == [n]; asked += len(got) > 1; none += not got; wrong += len(got) == 1 and got != [n]
        total = right + wrong + asked + none; check(f"{kind}: {total} hands, {right} right, {asked} asked, {none} left to the brain, {wrong} wrong", wrong <= .004 * total and right > (.4 if kind == "busy" else .75) * total)


# ---- two screens, one at 150 % -------------------------------------------------------------------
def screens():
    """Everything here is in the monitors' own pixels, as Windows gives the mouse and the controls. What has a size of its own grows with the window's screen."""
    P = pointat.Pointat(Fake(live=True, addons={}, terppilot=Fake(), desktop=None), lambda: None); was = pointat.u
    row = lambda n, x: dict(id=n, role="Button", label=f"B{n}", at=(x, 100, x + 50, 130))
    for dpi, left in ((96, 0), (144, 2560)):
        class U:
            def GetDpiForWindow(self, h): return dpi
        pointat.u = U()
        try:
            it = Fake(body=[row(1, left + 100), row(2, left + 220)], tabs=[], tap=1, at=dict(window_id=1), read=lambda: None, recent=lambda: None); near = lambda x: [t.id for t in P.near(it, left + x, 115, lambda r: True)]
            check(f"{dpi} dpi: beside one is that one, in the middle of a gap of 70 pixels it takes the bigger screen to be near both", (near(155), near(185), near(312)) == ([1], [1, 2] if dpi == 144 else [], []), (near(155), near(185), near(312)))
        finally: pointat.u = was


# ---- folders, and our own drawings -----------------------------------------------------------------
class Row:
    """An entry of a folder window, as Windows would describe it."""
    def __init__(self, name, at, role="ListItem"): self.name, self.at, self.role, self.key, self.el, self.can, self.secret, self.value = name, at, role, (role, name), None, True, False, ""


def folders():
    """No real folder window: only what one would say. The files are real, in a folder of this test."""
    import carry, native, shutil
    home = Path(tempfile.mkdtemp(prefix="pointat-", dir=os.environ.get("TERPPILOT_OUT") or None)); (home / "Old").mkdir(); [(home / n).write_text(n, "utf-8") for n in ("offer.txt", "notes.txt", "notes.md")]
    was = native.kind, carry.folders, pointat.fresh, pointat.above; native.kind, carry.folders, pointat.fresh, pointat.above = lambda h: "CabinetWClass", lambda: [(77, str(home), "")], lambda t: t, lambda t, most=14: iter([t, Row("", (0, 0, 900, 900), "List")])
    moved, did, clip = [], [], Clip()
    class Files:
        def __init__(self): self.clip, self.found = clip, []
        def do_file(self, step, window): did.append((step["how"], [os.path.basename(self.found[n - 1]) for n in step["n"]])); return ""
        def selected(self, window): return ""
    window = Fake(at=dict(window_id=77), title="Files", app="explorer.exe", rows={}, read=lambda: None); system = Files()
    drag = Fake(filed=lambda paths, to, here: moved.append(([os.path.basename(p) for p in paths], os.path.basename(to)))); other = Fake(at=dict(window_id=5), title="In front", app="a.exe", rows={}, read=lambda: None)
    host = Fake(live=True, addons=dict(system=system, strokes=1), system=system, terppilot=Fake(guest=None, check=lambda: None, touch=lambda r: None), desktop=Fake(known=lambda h: window), log=lambda *a, **k: print("     ", a, k), owner=lambda n: drag)
    try:
        for text, places, want in (("open this", ["offer.txt"], ("open", ["offer.txt"])), ("delete this one", ["offer.txt"], ("delete", ["offer.txt"])), ("copy this file", ["notes.md"], "clip"), ("put this there", ["offer.txt", "Old"], "moved"), ("delete this", ["notes"], None), ("put this there", ["offer.txt", "notes.md"], None)):
            P = pointat.Pointat(host, lambda: None); did.clear(), moved.clear(); clip.text(""); now = clock(); w = [(x, now - 2 + .8 * i, now - 1.7 + .8 * i) for i, x in enumerate(text.split())]
            for i, name in enumerate(places):
                a, b = (w[1 if i == 0 else -1])[1:]; at = (100 + 200 * i, 100, 200 + 200 * i, 140)
                P.trail.spots.append((a - .2, at[0] + 20, 120, pointat.Bag(top=77, leaf=Row(name, at), ours=[]))); P.trail.path.extend((a - .2 + k * .03, at[0] + 20 + k % 2 * 5, 120) for k in range(14))
            P.trail.heard(w); there = P.home(text, window); step = P.quick(text, window); step and P.serve(step, window)
            got = did[0] if did else "clip" if clip.now[0] == "files" else "moved" if moved == [(["offer.txt"], "Old")] else None; check(f"a folder window: {text} ({', '.join(places)})" + ("" if want else ": two files with that name, or a place that is none: left alone"), got == want, (got, moved, step))
        P.home("", window); check("files are not switched on: left alone", not pointat.Pointat(Fake(addons={}, live=True), lambda: None).can(pointat.Bag(act="delete", many=False, to=None, what=[pointat.Bag(role="File", ours=None)])))
        # a mouse that was left lying on the other screen, and one that just went there
        def lay(text, places, still=0.0, late=0.0):
            P = pointat.Pointat(host, lambda: None); now = clock() - late; w = [(x, now - 2 + .5 * i, now - 1.7 + .5 * i) for i, x in enumerate(text.split())]; a = w[-1][1]
            for i, (name, top) in enumerate(places): P.trail.spots.append((a - .3 * (len(places) - i), 120 + 200 * i, 120, pointat.Bag(top=top, leaf=Row(name, (100 + 200 * i, 100, 200 + 200 * i, 140)), ours=[])))
            P.trail.path.extend((a - 25 + k * .05, 120 + (0 if k * .05 > 25 - still else k % 2 * 5), 120) for k in range(520)); P.trail.heard(w); return P
        check("the mouse went to another window: his words are about that one", lay("open this", [("offer.txt", 77)]).home("open this", other) is window)
        check("it has been lying there for a while: they are about the window in front", lay("open this", [("offer.txt", 77)], still=15).home("open this", other) is other)
        check("these words are twenty seconds old: nothing is taken from them", lay("open this", [("offer.txt", 77)], late=20).home("open this", other) is other)
        for text, still, ok in (("open this", 6, True), ("open that", 6, False), ("open that", 1, True)):
            P = lay(text, [("offer.txt", 77)], still=still); P.home(text, window); check(f"{text}, the mouse still for {still} s: {'done' if ok else 'left to the brain, he may mean what was just spoken of'}", bool(P.quick(text, window)) == ok)
        # "turn that up" is not for here: no window may be read for it, that would only make it later
        P, was_win = lay("turn that up", [("offer.txt", 5)]), []; P.look = lambda *a: was_win.append(a); check("turn that up: nothing is read or looked up for it", P.home("turn that up", other) is other and not was_win, was_win)
        P = lay("what is this", [("offer.txt", 77)]); check("what is this, in the other window: that one", P.home("what is this", other) is window)
        # the listening side asks as well whether these words are for here. That must not do, ask or use up anything
        import threading
        def aside(f): out = []; t = threading.Thread(target=lambda: out.append(f())); t.start(); t.join(); return out[0]
        P = lay("open this", [("offer.txt", 77)]); seen = aside(lambda: P.quick("open this", window)); check("asked by the listening side: a yes, and nothing is prepared", seen == dict(do="pointed") and P.todo is None and not (P.read and P.read.used), (seen, P.todo))
        P.home("open this", window); check("     and the request itself still works", (step := P.quick("open this", window)) and P.todo and step["act"] == "open", step)
        P = pointat.Pointat(host, lambda: None); P.question = pointat.Bag(plan=pointat.Bag(what=[1]), until=clock() + 9, says=[{"heading"}]); seen = aside(lambda: P.quick("the heading", window)); check("his answer, heard by the listening side: the question is still open for the one who answers it", seen == dict(do="pointed") and P.question, seen)
        # several, but not of one kind or place
        P = lay("delete these two", [("offer.txt", 77), ("notes.md", 77)]); P.trail.spots.clear(); was_meant = P.meant
        for tops, roles, ok in (((1, 1), "TT", True), ((1, 2), "TT", False), ((1, 1), "TF", False), ((1, 2), "FF", True)):
            now = clock(); P.trail.spots.clear(); P.trail.spots.extend((now - 1.5 + .4 * i, 120 + 200 * i, 120, pointat.Bag(top=top, leaf=Row(f"r{i}", (0, 0, 9, 9)), ours=[])) for i, top in enumerate(tops))
            P.meant = lambda s, *a: [pointat.Bag(key=s[3].leaf.key, ours=None, top=s[3].top, role="File" if roles[int(s[3].leaf.name[1])] == "F" else "Button")]
            cmd = command("delete these two"); got = P.several(cmd, Fake(refs=[Fake(span=(now - 1.6, now - 1.3))])); check(f"delete these two, windows {tops}, {roles}: {'both' if ok else 'nothing, one Delete does not fit both'}", len(got) == (2 if ok else 0), len(got))
        P = pointat.Pointat(host, lambda: None)
        try: P.serve(dict(do="pointed", act="delete"), window); ok = False
        except pointat.Trouble: ok = True
        check("the same step written by a model does nothing", ok)
        P.question = pointat.Bag(plan=pointat.Bag(what=[]), until=clock() + 9, says=[{"heading"}]); host.terppilot.guest = "a program"; check("another program does not answer his question", P.quick("the heading", window) is None and P.question); host.terppilot.guest = None
    finally:
        native.kind, carry.folders, pointat.fresh, pointat.above = was; shutil.rmtree(home, ignore_errors=True)


def drawings():
    """"Delete this", "make this one bigger" and "put this there" on something of our own."""
    import scene, undo
    shown, backs = [], []; was, undo.note = undo.note, lambda host, kind, name, back: backs.append(back)
    class Drawn:
        map = [dict(id=1, x=0, y=0, w=1920, h=1080, scale=1.0), dict(id=2, x=1920, y=0, w=2560, h=1440, scale=1.5)]
        made = [dict(id=n, k="box", screen=screen, dx=0, dy=0, show=True, glue=None, words=words, parts=[dict(k="pane", x=x, y=y, w=200, h=100)]) for n, screen, words, x, y in ((1, 1, "Router", 100, 100), (2, 2, "Server", 100, 100), (3, 2, "Laptop", 900, 600))]
        def shows(self, m): shown.append(m["id"])
        def drop(self, ms): self.made = [m for m in self.made if m not in ms]
    draw = Drawn(); host = Fake(live=True, addons=dict(draw=draw), terppilot=Fake(guest=None, check=lambda: None, touch=lambda r: None), desktop=Fake(allowed=lambda pid: False), log=lambda *a, **k: print("     ", a, k))
    window = Fake(at=dict(window_id=1), rows={}); box = lambda n: next(([round(v) for v in scene.box_of_all(m["parts"])] for m in draw.made if m["id"] == n), None)
    try:
        for text, places, n, want in (("make this bigger", [(2020, 150)], 2, [70, 85, 330, 215]), ("make this one smaller", [(150, 150)], 1, [123, 112, 277, 188]), ("put this there", [(2850, 650), (3220, 850)], 3, [1270, 800, 1470, 900]), ("delete this", [(2020, 120)], 2, None), ("close this", [(2020, 120)], 2, None)):
            P = pointat.Pointat(host, lambda: None); now = clock(); before = box(n); w = [(x, now - 2.4 + .8 * i, now - 2.1 + .8 * i) for i, x in enumerate(text.split())]; k = next(i for i, x in enumerate(w) if x[0] == "this")
            for i, (x, y) in enumerate(places): a = w[k if i == 0 else -1][1]; P.trail.path.extend((a - .2 + q * .03, x + q % 2 * 5, y) for q in range(14)); P.trail.spots.append((a - .2, x, y, P.under(x, y)))
            P.trail.heard(w); P.home(text, window); step = P.quick(text, window); end = P.serve(step, window) if step else ""; check(f"our own drawing on screen {1 if n == 1 else 2}: {text}", box(n) == want, (end, box(n)))
            backs.pop()(); check("     and back", box(n) == before, (box(n), before))
        P = pointat.Pointat(host, lambda: None); end = P.redraw(pointat.Bag(act="delete", what=[pointat.Bag(ours=m) for m in list(draw.made)[:2]]), pointat.Bag(ours=draw.made[0])); left = len(draw.made); backs.pop()(); check("two of them at once: both go, and both come back", left == 1 and len(draw.made) == 3, (end, left, len(draw.made)))
    finally: undo.note = was


# ---- the watch over the mouse ------------------------------------------------------------------------
def watch():
    looks, on = [], [True]; places = iter(range(10 ** 6))
    def look(x, y):
        looks.append(x)
        if len(looks) == 2: raise OSError("that window has just gone")
        return pointat.Bag(top=None, leaf=None, ours=[])
    t = pointat.Trail(lambda: on[0], lambda: True, look, lambda: (next(places) * 9, 5)); t.begin(); end = clock() + 5
    while len(looks) < 5 and clock() < end: time.sleep(.02)
    alive = t.thread.is_alive(); on[0] = False; t.thread.join(2); check("one look that fails does not end the watch, the end of the call does, and then nothing is kept", alive and len(looks) >= 5 and not t.thread.is_alive() and not t.path and not t.spots, (alive, len(looks), len(t.path)))


# ---- what it costs a sentence that points at nothing ------------------------------------------------
def cost():
    P = pointat.Pointat(Fake(live=True, addons={}, terppilot=Fake(guest=None), log=lambda *a, **k: None, desktop=None), lambda: None); window = Fake(at=dict(window_id=1), hasty=False); lines = ["open YouTube", "scroll down a bit", "set a timer for ten minutes", "turn the volume down", "go back"]
    took = []
    for n in range(100):
        t = clock(); P.home(lines[n % 5], window); P.quick(lines[n % 5], window); took.append(1e6 * (clock() - t))
    check("an ordinary sentence: next to nothing", statistics.median(took) < 60, f"{statistics.median(took):.1f} microseconds, middle of 100")


# ---- the whole way through the program ---------------------------------------------------------------
class Shop:
    """A window as the desktop gives it: nothing in it is read yet. strip: how many tabs it shows once it is."""
    tabs, title, body, tap = (), "Shop", (), 1
    def __init__(self, id, app, strip=0): self.at, self.app, self.strip, self.rows, self.known_page = dict(window_id=id), app, strip, {}, Fake(number=lambda key: 7)
    def recent(self): self.tabs = [dict(id=n, role="TabItem", label=f"T{n}", selected=n == 1) for n in range(1, self.strip + 1)]; self.body = [dict(id=7, role="Button", label="Add", at=(100, 100, 200, 140))]; self.rows = {7: self.body[0]}; return self
    read = recent


def through(text, name="Autumn sale", role="Text", app="notes.exe", strip=0, other=False, begun=20.0, moves=True):
    """His words as the program takes them: home(), Host.quick with its hands, door.step. other: the mouse is on the window behind. begun: so long ago the call began. moves: he moved the mouse there.
    Gives which window it was about, the step, what was done, and what the brain would hear."""
    import door, host as hosts, native
    was = native.kind, pointat.fresh, pointat.above, pointat.frame; native.kind, pointat.fresh, pointat.above, pointat.frame = lambda h: "Chrome_WidgetWin_1", lambda t: t, lambda t, most=14: iter([t]), lambda it: (0, 0, 1900, 1000)
    did, now, said, top = [], clock(), text.split(), 9 if other else 5; done = lambda step, w: did.append((step["do"], step.get("act") or step.get("id"), w.at["window_id"]))
    system = Fake(selected=lambda w: "", copied=lambda t: did.append(("copied", t))); host = Fake(live=True, s=Fake(ears=None), system=system, log=lambda *a, **k: print("     ", a, k), broken=lambda *a: did.append(a), desktop=Fake(known=lambda h: Shop(h, app, strip)), terppilot=Fake(guest=None, check=lambda: None, touch=lambda r: None, serve=done, act=done))
    P = pointat.Pointat(host, lambda: None); host.addons = dict(pointat=P, system=system); P.trail.words.extend((x, now - 1.4 - .3 * (len(said) - i), now - 1.15 - .3 * (len(said) - i)) for i, x in enumerate(said))
    P.trail.path.extend((now - begun + k * .03, 130 - 9 * max(0, min(6, (begun - 2.6 - k * .03) / .03)) * moves, 120) for k in range(int(begun / .03))); P.trail.spots.append((now - 2.5, *P.trail.path[-1][1:], pointat.Bag(top=top, ours=[], leaf=pointat.Bag(el=Fake(GetCurrentPropertyValue=lambda n: 0), key=(1,), role=role, name=name, at=(100, 100, 200, 140), value="", secret=False, can=True))))
    try:
        front = Shop(5, app, strip); window = P.home(text, front); step = hosts.Host.quick(host, text, window)
        if isinstance(step, dict):
            try: door.step(host, P, step, window, lambda: False)
            except Exception as e: did.append(repr(e))
        return window.at["window_id"], step, did, P.tell(text, front)
    finally: native.kind, pointat.fresh, pointat.above, pointat.frame = was


def whole_way():
    import door, reflex
    from host import Host
    got = through("copy this"); check("copy this, the whole way through the parts: it is copied", got[2] == [("copied", "Autumn sale")], got)
    got = through("press this", "Add", "Button"); check("press this, the whole way: a press like any short command, and no part is said to have a fault", getattr(got[1], "kind", "") == "click" and not got[2], got)
    # who asks is told apart through the door as well: the one who does it, and the one who only listens
    P = pointat.Pointat(Fake(addons={}, terppilot=Fake(guest=None), log=lambda *a, **k: None), lambda: None); window = Fake(at=dict(window_id=1), hasty=False); asked, out = [], []; P.ready, P.look, P.trail.moved = lambda *a: (clock() - .5, clock() - .3), lambda *a: asked.append(a), lambda t: 0.0
    ask = lambda: door.each(Fake(addons=dict(pointat=P), log=lambda *a, **k: None), "quick", own=lambda a: ("delete this", window), enough=bool); P.home("delete this", window); asked.clear(); got = ask(); check("his own request, through the door: it is looked up, not only nodded at", len(asked) == 1 and got[-1][1] != dict(do="pointed"), got)
    asked.clear(); t = threading.Thread(target=lambda: out.append(ask())); t.start(); t.join(); check("the listening side, through the door: only a yes, and nothing is looked up", out[0][0][1] == dict(do="pointed") and not asked, out)
    h, told, press = Host.__new__(Host), [], reflex.Reflex("click", dict(id=1, label="Send"), "Send"); h.log, h.broken = lambda *a, **k: None, lambda *a: told.append(a)
    for gives, ok in ((press, True), (("click", 1), False)): h.addons = dict(pointat=Fake(WHOLE=True, quick=lambda text, window: gives)); got = h.quick("open this", None); check("a press comes through the door as it is" if ok else "any other kind of answer is still a fault", (got is press and not told) if ok else (got is None and told), (got, told))
    # "close this"
    for what, app, strip in (("two tabs", "chrome.exe", 2), ("a full screen video hides the tabs", "chrome.exe", 0), ("Firefox", "firefox.exe", 2)): got = through("close this", app=app, strip=strip); check(f"close this, on a page, {what}: the browser is not closed, the brain decides", got[1:3] == (None, []) and "his mouse was on" in got[3][0], got)
    got = through("close this"); check("close this, in another program: its window", got[2] == [("pc", "close", 5)], got)
    for name, role in (("Inbox", "TreeItem"), ("Fix issue 12", "Hyperlink"), ("Dropbox", "Button"), ("Share on X", "Button"), ("1920 \u00d7 1080", "Button"), ("The shop will close early", "ListItem")): got = through("close this", name, role, "mail.exe"); check(f"close this, on {name.encode('ascii', 'replace').decode()}: that is not pressed", got[2] == [("pc", "close", 5)], got)
    for name in ("Close", "X", "Close (Esc)", "Click to close", "Close the message about the parcel"): got = through("close this", name, "Button", "mail.exe"); check(f"close this, on {name}: that is pressed", getattr(got[1], "kind", "") == "click" and not got[2], got)
    # the call is so young that nobody knows how long the mouse has been there
    for text in ("fix the spelling in this", "close this"):
        got = through(text, "Hello", "Button", "word.exe", other=True, begun=5, moves=False); check(f"{text}: the mouse has lain on the other window since before the call: the window in front, and nothing is done", got[0] == 5 and got[2] == [] and "lying there" in got[3][0], got)
        got = through(text, "Hello", "Button", "word.exe", other=True, begun=5); check(f"{text}: he moved it there in this call: that window", got[0] == 9 and got[2] == [("pc", "close", 9)] * (text == "close this") and "lying there" not in got[3][0], got)
    got = through("close this", app="word.exe", begun=5, moves=False); check("close this, in a young call, the mouse lies on the window in front: that one", got[2] == [("pc", "close", 5)], got)


def plain():
    words_(); arithmetic(); screens(); folders(); drawings(); watch(); cost(); whole_way()


# ---- the sentences -------------------------------------------------------------------------------
CASES = [  # name, words, [(which word, where)], how the hand is, what has to come of it
    ("a link", "open this", [(1, "#terms")], {}, dict(log=["terms"])),
    ("a link, and the hand goes on to another", "open this", [(1, "#terms")], dict(on="tr:nth-child(2) a", stay=.12), dict(log=["terms"])),
    ("a card, from its words", "open this one", [(1, ".card:nth-child(2)")], {}, dict(log=["card Rome"])),
    ("a card, restless", "click this", [(1, ".card:nth-child(1)")], dict(shake=6), dict(log=["card Paris"])),
    ("a card, by touchpad", "open that one", [(1, ".card:nth-child(3)")], dict(pad=True), dict(log=["card Oslo"])),
    ("a person in the table", "open this", [(1, "tr:nth-child(3) a")], dict(shake=3), dict(log=["open 13"])),
    ("a button", "press this", [(1, "tr:nth-child(2) button:nth-child(1)")], {}, dict(log=["edit 12"])),
    ("a button, he arrives late", "press this", [(1, "tr:nth-child(4) button:nth-child(1)")], dict(lead=-.28), dict(log=["edit 14"])),
    ("a button, and away at once", "press this", [(1, "tr:nth-child(5) button:nth-child(1)")], dict(on=".card:nth-child(3)", stay=.08), dict(log=["edit 15"])),
    ("the heading", "copy this", [(1, "h2")], {}, dict(clip="Autumn sale")),
    ("the paragraph", "copy this paragraph", [(1, "#about")], dict(shake=4), dict(clip="Everything in the shop costs less until the end of October.")),
    ("an address", "copy this link", [(1, "#terms")], {}, dict(clip="#terms")),
    ("words, and the hand goes on", "copy that", [(1, "h2")], dict(on="#shoes", stay=.15), dict(clip="Autumn sale")),
    ("words, by touchpad", "copy this", [(1, "tr:nth-child(6) td:nth-child(3)")], dict(pad=True), dict(clip="320 euro")),
    ("a far text after scrolling", "copy this", [(1, "#far")], dict(scroll=500), dict(clip="The parcel is at the post office since Monday.")),
    ("a far link after scrolling", "open this link", [(1, "#map")], dict(scroll=500), dict(log=["map"])),
    ("the page is scrolled right after the word", "open this", [(1, "tr:nth-child(4) a")], dict(after=140), dict(log=["open 14"])),
    ("a line, by its words", "delete this one", [(1, "tr:nth-child(3) td:nth-child(1)")], {}, dict(log=["delete 13"], card="13")),
    ("a line, by its button", "delete this", [(1, "tr:nth-child(2) button:nth-child(2)")], dict(shake=3), dict(log=["delete 12"], card="12")),
    ("a line, he says no", "delete this one", [(1, "tr:nth-child(4) td:nth-child(3)")], dict(no=True), dict(log=[], card="14")),
    ("a line, by touchpad, and on", "delete this one", [(1, "tr:nth-child(5) td:nth-child(1)")], dict(pad=True, on="#shoes", stay=.2), dict(log=["delete 15"], card="15")),
    ("three lines", "delete these three", [(1, "tr:nth-child(1) td:nth-child(1)"), (2, "tr:nth-child(3) td:nth-child(1)"), (3, "tr:nth-child(5) td:nth-child(1)")], {}, dict(log=["delete 11", "delete 13", "delete 15"], card="13")),
    ("both, restless", "delete both of these", [(1, "tr:nth-child(2) td:nth-child(3)"), (3, "tr:nth-child(4) td:nth-child(3)")], dict(shake=3), dict(log=["delete 12", "delete 14"], card="14")),
    ("the one below", "delete the one below this", [(4, "tr:nth-child(2) td:nth-child(1)")], {}, dict(log=["delete 13"], card="13")),
    ("the one on the right", "open the one to the right of this", [(7, ".card:nth-child(1)")], {}, dict(log=["card Rome"])),
    ("the one next to it: two are", "open the one next to it", [(5, ".card:nth-child(2)")], {}, dict(ask=("Paris", "Oslo"))),
    ("put this there", "put this there", [(1, "#CallSam"), (2, "#done")], dict(gap=.55), dict(log=["moved to done"])),
    ("the other one, restless", "drag this over there", [(1, "#Payrent"), (3, "#done")], dict(gap=.5, shake=3), dict(log=["moved to done"])),
    ("into the box of another window", "put this there", [(1, "h2"), (2, "@note")], dict(gap=.7), dict(note="Autumn sale")),
    ("between a picture and a heading", "copy this", [(1, "@between")], dict(shake=0), dict(ask=("picture", "heading"))),
    ("words he has marked", "copy this", [(1, "h2")], dict(mark="#far"), dict(clip="The parcel is at the post office since Monday.")),
    ("what is it", "what's this", [(1, "#shoes")], {}, dict(told='"Red shoes"')),
    ("what is it, and the hand is gone", "what's this", [(1, "tr:nth-child(5) td:nth-child(3)")], dict(on="#shoes", stay=.1), dict(told='"280 euro"')),
    ("one or the other", "is this cheaper than that", [(1, "tr:nth-child(1) td:nth-child(3)"), (4, "tr:nth-child(4) td:nth-child(3)")], {}, dict(told='"240 euro"')),
    ("a mouse that only lies on the other window", "what's this", [(1, "@name")], dict(rest=True), dict(front=True)),
    ("a mouse that only lies there", "open this", [(1, "#terms")], dict(rest=True), dict(told='"Terms of the sale"', log=[])),
    ("this week is no place", "copy this week", [(1, "h2")], {}, dict(clip=None, log=[])),
    ("a button in the other window", "press this", [(1, "@print")], {}, dict(did="print")),
    ("its delete button", "delete this", [(1, "@remove")], {}, dict(did="delete order", card="Delete order")),
    ("words in the other window", "copy this", [(1, "@name")], {}, dict(clip="Order 5512 for Lena Horne")),
    ("an entry of its list", "open this one", [(1, "@trip1")], {}, dict(did="opened Porto")),
    ("the other window goes", "close this", [(1, "@name")], {}, dict(did="closed")),
]


class Brain:
    """Writes the same short answer to everything, and keeps what it was told."""
    slow = short = dropped = False; long = 10 ** 9; sees = given = False; cut = 0
    def __init__(self): self.asked, self.lines = [], []
    def warm(self, *a): return self
    def gone(self): return False
    def drop(self): return True
    def close(self): pass
    kill = close
    def ask(self, prompt, on_text=None, picture=None):
        self.asked.append(prompt); text = "\n".join(json.dumps(x) for x in (self.lines or [dict(do="answer", say="It is what it is.")]))
        if on_text: on_text(text + "\n")
        return dict(text=text)


class Clip:
    """A clipboard in memory. The real one is the same on every desktop, so it would be his."""
    def __init__(self): self.past, self.now, self.has = [], ("nothing", 0), ("nothing", "")
    def text(self, text): self.has, self.now, self.past = ("text", text), ("text", len(text)), [text] + [x for x in self.past if x != text]
    def files(self, paths): self.has = self.now = ("files", "\n".join(map(str, paths)))
    def look(self): return self.has
    def close(self): pass


class Room:
    """The whole app on the hidden desktop: its session, the practice page and the practice window. Only the mouse, his ears and the brain are played."""
    def __init__(self, seed):
        import app, parts, system, lab_chrome as lc
        from hands import Hands
        system.Clip = Clip
        self.rng, self.lc, self.home = random.Random(seed), lc, Path(tempfile.mkdtemp(prefix="pointat-", dir=os.environ.get("TERPPILOT_OUT") or None)); parts.NOW = parts.read("none")
        parts.NOW["voice"]["use"], parts.NOW["ears"]["use"] = "none", "off"; parts.NOW["addons"].update(use=["pointat", "strokes", "system", "bulk", "draw", "surf"])
        self.brain, self.seen, self.cards, self.yes, self.touched = Brain(), [], [], True, []
        app.Session.new_brain = lambda s, *a, **k: self.brain; app.Session.new_thinker = lambda s, *a, **k: Brain(); app.Session.warm_search = lambda s: None
        self.h = Hands("pointat"); self.h.call("set_agent_cursor_enabled", enabled=False); self.state = self.home / "window.json"; self.window = None
        self.pid, self.hwnd = lc.reuse(self.h, (LAB / "pointat.html").as_uri()); time.sleep(1); self.tab = lc.Tab(lc.pages()[0]["webSocketDebuggerUrl"]); self.mouse = Mouse()
        self.allowed = {self.pid}; self.opens()
        self.s = s = app.Session(lambda **m: self.seen.append(m), self.allowed, self.home / "calls"); s.desktop.front = self.hwnd; s.desktop.watching = False; self.P = s.host.pointat; self.P.trail.where = self.mouse
        def approve(what, item="", many=(), **more):
            self.cards.append(f"{what} {item} {' '.join(map(str, many))} {json.dumps(s.terppilot.card, ensure_ascii=False, default=str)}"); return self.yes
        s.approve = s.host.approve = s.terppilot.approve = approve; touch = s.host.draw.touch; s.host.draw.touch = lambda rect, *a, **k: (self.touched.append((clock(), tuple(rect))), touch(rect, *a, **k))[1]
        s.state = "live"; self.P.began()

    def opens(self):
        from native import u, w
        r = w.RECT(); u.GetWindowRect(w.HWND(self.hwnd), pointat.c.byref(r))
        self.window = subprocess.Popen(["pwsh", "-NoProfile", "-File", str(LAB / "pointat.ps1"), "-State", str(self.state), "-X", str(r.right + 20)], creationflags=0x08000000); self.allowed.add(self.window.pid); end = clock() + 20
        while clock() < end and not self.state.exists(): time.sleep(.1)
        u.SetWindowPos(w.HWND(self.hwnd), w.HWND(1), 0, 0, 0, 0, 0x13); time.sleep(.5)

    js = lambda self, x: self.tab.js(x)
    def form(self):
        for _ in range(40):
            try: return json.loads(self.state.read_text("utf-8-sig"))
            except (OSError, ValueError): time.sleep(.03)

    def place(self, where, inner=.6):
        """A place inside of that thing, not always its middle."""
        if where == "@between": a, b = self.js("where('#shoes')"), self.js("where('h2')"); return (a[0] + a[2] + b[0]) / 2, b[1] + b[3] / 2
        x, y, wd, hd = self.form()["at"][where[1:]] if where[0] == "@" else self.js(f"where({json.dumps(where)})"); wd = min(wd, 260)
        return x + wd * (.5 + inner * self.rng.uniform(-.5, .5)), y + hd * (.5 + inner * self.rng.uniform(-.5, .5))

    def run(self, words, stops, how):
        """He says this and points like that. The words come to the app as they do from the ears here: when he has been quiet for a quarter of a second."""
        s, P = self.s, self.P; self.js(f"again();scrollTo(0,{how.get('scroll', 0)})"); time.sleep(.35); how.get("mark") and self.js(f"getSelection().selectAllChildren(document.querySelector('{how['mark']}'))"); s.host.system.clip.text("nothing yet"); self.brain.asked.clear(); self.cards.clear(); self.touched.clear(); self.yes = not how.get("no")
        P.trail.forget(); P.question = None; begin = 1.1; spoken = said(words, begin)
        if how.get("gap"):                      # between two places he takes his time
            k = stops[1][0]; spoken = [(x, a + how["gap"] * (n >= k), b + how["gap"] * (n >= k)) for n, (x, a, b) in enumerate(spoken)]
        lead, stay, way = how.get("lead", .12), how.get("stay", .3), [(0, .1, *self.place(".card:nth-child(1)" if how.get("scroll") is None else "#far"))]
        if len(stops) > 1 and words.split()[stops[0][0]] in ("these", "of"): spoken = [(x, a + .55 * max(0, n - stops[0][0]), b + .55 * max(0, n - stops[0][0])) for n, (x, a, b) in enumerate(spoken)]
        for n, (k, where) in enumerate(stops):
            a, b = spoken[min(k, len(spoken) - 1)][1:]; a = a + .75 * max(0, k - len(spoken) + 1); come = a - lead + self.rng.uniform(-.05, .05); way.append((come, max(b, come) + (stay if n == len(stops) - 1 else .1), *self.place(where)))
        if how.get("rest"): way = [(0, 1, *way[-1][2:])]
        if how.get("on"): way.append((way[-1][1] + .4, way[-1][1] + 3, *self.place(how["on"])))
        way = hand(way, self.rng, how.get("pad", False), 0 if how.get("rest") else how.get("shake", 1.2)); self.mouse.play(way)
        if how.get("rest"): P.trail.path.extend((clock() - 25 + n / 20, *way[-1][1:]) for n in range(500))
        zero = self.mouse.zero; wait = lambda t: time.sleep(max(0, zero + t - clock())); wait(begin); s.ears.talking = True
        end = spoken[-1][2]; wait(end + .05)
        if how.get("after"): self.js(f"scrollBy(0,{how['after']})")
        wait(end + .25); P.trail.heard([(x, zero + a, zero + b) for x, a, b in spoken]); s.asked = (zero + end, clock()); t = clock(); threading.Timer(.02, lambda: setattr(s.ears, "talking", False)).start()
        r = s.errand(words, 40); shown = next((x for x, _ in self.touched if x >= t), None); time.sleep(.15)
        return r, None if shown is None else 1000 * (shown - t)

    def close(self):
        self.s.state = "off"; self.s.close(); self.window.kill(); self.tab.close(); self.lc.stop()


def cases(seed):
    import shutil
    from native import u
    front, rooms, count, late, wrong = u.GetForegroundWindow(), Room(seed), dict(right=0, wrong=0, asked=0, left=0), [], []
    try:
        s = rooms.s
        for name, words, stops, how, want in CASES:
            was = rooms.form(); had = was["did"] or []; r, ms = rooms.run(words, stops, how); log, clip, form = rooms.js("log"), rooms.s.host.system.clip.look()[1], rooms.form(); did = (form["did"] or [])[len(had):]; told = rooms.brain.asked[0] if rooms.brain.asked else ""; assert isinstance(rooms.s.host.system.clip, Clip)
            lines = " ".join(l for l in told.splitlines() if "his mouse was on" in l or "mouse is on" in l); clip = None if clip == "nothing yet" else clip
            state = "asked" if r["status"] == "ask" else "left" if told else "right"
            acted = bool(log or did or clip or form["note"] != was["note"])
            if "ask" in want: ok = state == "asked" and all(x in r["say"] for x in want["ask"]) and not acted
            elif "front" in want: ok = state == "left" and "Point Room" in told and "in another window" in lines and not acted
            elif "told" in want: ok = want["told"] in lines and not acted
            else: ok = all(dict(log=log == v, clip=clip is None if v is None else clip is not None and clip.endswith(v), note=form["note"] == v, did=did[-1:] == [v], card=any(str(v) in x for x in rooms.cards)).get(k, True) for k, v in want.items())
            bad = not ok and acted; count["wrong" if bad else "asked" if state == "asked" else "left" if state == "left" else "right"] += 1; bad and wrong.append(name)
            if ms is not None and state != "left": late.append(ms)
            check(f"{name}: \"{words}\"" + (f" {ms:.0f} ms" if ms else ""), ok, "" if ok else (r["status"], r["say"], "page", log, "copied", clip, "window", did, form["note"], "cards", rooms.cards, lines, [x["text"] for x in rooms.seen[-6:] if x.get("t") in ("repair", "note")]))
        # the question, and what he answers to it
        for word, answer, end in (("the heading", "the heading", "Autumn sale"), ("something else", "scroll down", None)):
            r, _ = rooms.run("copy this", [(1, "@between")], dict(shake=0)); s.host.system.clip.text("nothing yet"); r = (r, s.errand(answer, 40)); clip = s.host.system.clip.look()[1]; check(f'"The picture or the heading?" {word}', "heading?" in r[0]["say"] and clip == (end or "nothing yet"), (r, clip))
            r = s.errand("the heading", 40); check("and only once", s.host.system.clip.look()[1] == clip, r)
        # an answer that is a press, not a copy: "Paris" after "Paris or Oslo?"
        r, _ = rooms.run("open the one next to it", [(5, ".card:nth-child(2)")], {}); aside = []; t = threading.Thread(target=lambda: aside.append(s.host.awaits("Oslo"))); t.start(); t.join(); r = (r["say"], s.errand("Oslo", 40)); check('"Paris or Oslo?" Oslo is pressed, and what listens knew that it is an answer', aside == [True] and rooms.js("log") == ["card Oslo"] and not rooms.brain.asked, (aside, rooms.js("log"), r))
        # before he answers, new entries come in above and everything moves down
        rooms.run("open the one next to it", [(5, ".card:nth-child(2)")], {}); rooms.js("document.querySelector('.cards').insertAdjacentHTML('beforebegin','<p id=late>'+'<button onclick=\"did(1)\">New</button><br>'.repeat(6)+'</p>')"); time.sleep(.4); r = s.errand("Oslo", 40); check("the page moved before he answered: still Oslo", rooms.js("log") == ["card Oslo"], (rooms.js("log"), r))
        rooms.js("late.remove()"); rooms.run("open the one next to it", [(5, ".card:nth-child(2)")], {}); rooms.js("document.querySelector('.card:nth-child(3)').remove()"); time.sleep(.4); r = s.errand("Oslo", 40); check("it is gone before he answered: nothing is pressed", rooms.js("log") == [], (rooms.js("log"), r)); rooms.js("location.reload()"); time.sleep(1.2)
        # the brain began to read the window in front while he was still talking, and then he pointed into the other one: what it wrote for the first must not be pressed in the second
        rooms.window.kill(); rooms.window.wait(5); rooms.state.unlink(missing_ok=True); rooms.opens(); time.sleep(.5)
        L, front_ = s.terppilot, s.desktop.known(rooms.hwnd); front_.read(); there = s.desktop.known(next(x["window_id"] for x in s.desktop.windows() if x["title"] == "Point Window")); there.read(); bad = next(i for i, r in there.rows.items() if r.get("label") == "Print label")
        rooms.run("what's this", [(1, "@name")], {}); was = len(rooms.form()["did"] or []); answers = [[dict(do="click", id=bad)], [dict(do="answer", say="An order.")]]; ask = rooms.brain.ask
        def writes(prompt, on_text=None, picture=None): rooms.brain.lines = answers.pop(0) if answers else [dict(do="answer", say="An order.")]; return ask(prompt, on_text, picture)
        rooms.brain.ask = writes; r = L.run("what's this", front_, 4, s.desktop, [], head=lambda known: ("what's this", True)); time.sleep(.3); did = (rooms.form()["did"] or [])[was:]; check("read ahead in one window, pointed into the other: the numbers of the first press nothing in the second", did == [] and r["status"] in ("done", "answer"), (did, r)); rooms.brain.ask, rooms.brain.lines = ask, []
        # typed, or said while nobody watched: nothing is taken from the last sentence
        rooms.js("again()"); r = s.errand("open this", 40); check("the same words typed: the brain is asked, and nothing is pressed", r["status"] == "answer" and rooms.js("log") == [], r)
        r, _ = rooms.run("open this", [(1, "#terms")], {}); rooms.js("again()"); r = s.errand("open this", 40); check("and once more by keyboard right after: nothing is pressed", rooms.js("log") == [], r)
        print(f"     {len(CASES)} sentences: {count['right']} done or left alone as they should be, {count['asked']} asked, {count['left']} left to the brain with what the mouse was on, {count['wrong']} wrong presses {wrong}")
        check("no wrong press", not wrong); print(f"     from his words to the outline: {statistics.median(late):.0f} ms, middle of {len(late)}, longest {max(late):.0f} ms")
        check("the window in front stayed", u.GetForegroundWindow() == front)
    finally:
        rooms.close(); shutil.rmtree(rooms.home, ignore_errors=True); shutil.rmtree(rooms.lc.HOME, ignore_errors=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["window"]: cases(sys.argv[2] if len(sys.argv) > 2 else "1")
    else: plain()
    print(f"{sum(good)} of {len(good)}"); sys.stdout.flush(); os._exit(0 if all(good) else 1)
