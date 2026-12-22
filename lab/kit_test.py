"""Add-ons that others wrote: what the loader lets in, what it keeps out, and what an add-on gets. Nothing on the screen is touched.

    python lab/kit_test.py
"""
from here import LAB, ROOT, SCRATCH
import sys, tempfile, time
from pathlib import Path
from types import SimpleNamespace as Fake
sys.path[:0] = [str(Path(__file__).resolve().parents[1])]; sys.stdout.reconfigure(encoding="utf-8")
import page, extras, host, parts
HOME = Path(tempfile.mkdtemp(prefix="kit-", dir=SCRATCH)); extras.PLACES = (HOME,); good = bad = 0
asked, logged = [], []
H = Fake(data=HOME / "data", approve=lambda what, item="", who="": asked.append((what, item, who)) or False, log=lambda k, **d: logged.append((k, d)), said="his words", talk=lambda: [], desktop="desktop",
         say=lambda *a: None, push=lambda **k: None, terppilot=Fake(act=lambda s, w: asked.append(("act", s))), hands="hands", notes="private")
CODE = "import re\nclass Addon:\n    DO = {'%s'}\n    PROMPT = '{\"do\":\"%s\"}   does it'\n    def __init__(self, host): self.host = host\n    def serve(self, step, window):\n        return %s\n"


def check(name, ok, seen=""):
    global good, bad
    good, bad = good + bool(ok), bad + (not ok)
    print("PASS" if ok else "FAIL", name, "" if ok else f"| {seen!r}"[:400], flush=True)


def put(name, body="'ok'", may="", more="", do=None):
    f = HOME / name; f.mkdir(exist_ok=True)
    (f / "addon.toml").write_text(f'name="{name}"\nabout="x"\nauthor="x"\nversion="1"\nmay=[{may}]\n', "utf-8")
    (f / "addon.py").write_text(more + CODE % (do or name, do or name, body), "utf-8")
    return name


def refused(name, says, taken=(), there=()):
    try: extras.load(H, name, taken, there); return "it was loaded"
    except extras.Bad as e: return "" if says in str(e) else str(e)


x = extras.load(H, put("fine"), ()); check("a plain one loads and works", x.serve(dict(do="fine"), "a window") == "ok")
for name, says, how in [("net", "network", dict(more="import urllib.request\n")), ("late", "files", dict(body="open('x').read()")), ("run", "programs", dict(more="import subprocess\n")), ("peek", "words", dict(body="self.host.said")),
                        ("see", "windows", dict(body="window.text"))]:
    check(f"uses {says} without asking for it", not (w := refused(put(name, **how), f"{says} (")), w); check(f"  and with asking it loads", bool(extras.load(H, put(name, may=f'"{says}"', **how), ())))
for name, body in [("ev", "eval('1')"), ("sub", "().__class__.__subclasses__()"), ("imp", "__import__('os')"), ("lum", "self.host.terppilot.act(step, window)"), ("und", "self.host._host"), ("hnd", "self.host.desktop.hands.call('click')"), ("prs", "window.click(5)"), ("nts", "self.host.notes")]:
    check(f"never, whatever it asks for: {body}", not (w := refused(put(name, body, '"windows","files","programs","network","words"'), f"{name}: addon.py")), w)
check("a package it brings along", not (w := refused(put("pkg", more="import evilpkg\n"), "cannot use")), w)
check("a step that exists", not (w := refused(put("clash", do="click"), "exists already", {"click"})), w); check("the name of a part that exists", not (w := refused(put("draw"), "already", (), {"draw"})), w)
put("odd"); (HOME / "odd" / "addon.toml").write_text('name="odd"\nabout="x"\nauthor="x"\nversion="1"\nmay=["everything"]\n'); check("a permission that does not exist", not (w := refused("odd", "asks for everything")), w)
check("one that is not there", not (w := refused("nobody", "no add-on called")), w); put("long"); p = HOME / "long" / "addon.py"; p.write_text(p.read_text().replace("does it", "word " * 300)); check("too much for the planner", not (w := refused("long", "250 is the most")), w)
x = extras.load(H, put("sly", "getattr(self.host, 'sa' + 'id')"), ())
try: x.serve(dict(do="sly"), None); why = "it got it"
except extras.Bad as e: why = str(e)
check("what it did not ask for is not there either", "did not ask for said" in why, why)
x = extras.load(H, put("ask", "str(self.host.approve('Delete a.txt', 'a.txt')) + str(self.host.data)"), ()); r = x.serve(dict(do="ask"), None)
check("its question carries its name, and it has a folder of its own", asked[-1] == ("Delete a.txt", "a.txt", "The add-on ask") and r.startswith("False") and r.endswith("ask") and "addons-data" in r, (asked, r))
x = extras.load(H, put("wins", "self.host.step(dict(do='click', id=1), window)", '"windows"'), ()); x.serve(dict(do="wins"), Fake()); check("pressing goes through the same gate as his own requests", asked[-1] == ("act", dict(do="click", id=1)), asked[-1])
got = []; x = extras.load(H, put("blind"), ()); x.real.serve = lambda s, w: got.append(w); x.serve(dict(do="blind"), "his window"); check("without windows it does not see one", got == [None], got)
x = extras.load(H, put("slow"), ()); n = []; x.real.quick = lambda t, w: n.append(1) or time.sleep(.01); [x.quick("a", None) for _ in range(20)]; check("a slow quick is not asked for long", len(n) == 4, len(n))
x.late = 0; x.real.quick = lambda t, w: dict(do="click", id=1); check("quick cannot hand in somebody else's step", x.quick("a", None) is None)
parts.NOW = dict(parts.read("none"), addons=dict(extra=["fine", "net2", "draw"], leave_out=list(host.ADDONS)[1:])); put("net2", more="import socket\n"); put("draw")
class S: pass
s = S(); s.push = lambda **k: got.append(k); s.log = lambda *a, **k: None; s.approve = None; s.hands = None; s.desktop = None; s.data = HOME
h = host.Host(s).load(); check("the app takes the good one, leaves the bad ones out and says so", list(h.addons) == ["draw", "fine"] and type(h.addons["draw"]).__name__ == "Draw" and set(h.failed) == {"net2", "draw"} and any("net2 was left out" in str(g) for g in got), (list(h.addons), h.failed))
check("and the planner hears of it", '{"do":"fine"}' in h.prompt() and h.owner("fine").name == "fine")
print(f"{good}/{good + bad}", flush=True); __import__("os")._exit(bad > 0)
