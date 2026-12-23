"""An impatient person at the bar: 66 typed requests to the whole app and the real planner, one after the other, without a restart. It judges nothing. It writes down what somebody would have
seen on the bar, and when, what was asked, and what changed in the practice windows, so that a reader can find every moment that annoys.

    python lab/aside.py lab/impatient.py            all of it, about 12 minutes and 66 requests of a Claude plan
    python lab/aside.py lab/impatient.py 11-20      only these

Nothing outside the practice windows is in reach: the clipboard, the sound, the media keys, his files and Windows' own settings are stand-ins, and only the test Chrome opens pages.
"""
from here import LAB, ROOT, SCRATCH
import json, os, sys, time
from pathlib import Path
sys.path[:0] = [ROOT, LAB]; sys.stdout.reconfigure(encoding="utf-8")
OUT = Path(SCRATCH + "/impatient"); OUT.mkdir(parents=True, exist_ok=True)
(OUT / "setup.toml").write_text('[voice]\nuse = "none"\n[ears]\nuse = "off"\n[addons]\nleave_out = ["agents", "workers", "office", "obs", "media", "tweaks", "programs", "skills", "listen"]\n', "utf-8"); os.environ["TERPPILOT_SETUP"] = str(OUT / "setup.toml")
import app, app_test, bench, native, pc, system

# (what he types, more): then = typed again after so many seconds, while the first one runs; yes = what he answers if it asks
TALK = [
    # short, no patience
    ("add mia wong pottery fri 2 seats",), ("make it 3",), ("and veggie",), ("whos on friday",), ("kim to friday",), ("adler",), ("undo that",), ("how many seats total",), ("packing list",), ("tick socks n charger",),
    # changes his mind
    ("untick socks",), ("add sunglasses", dict(then=(1.2, "no wait, goggles"))), ("actually drop both, dont need them",), ("stock",), ("set rice to 40", dict(then=(1.0, "no 45"))), ("cocoa price 6", dict(then=(.8, "stop"))),
    ("ok do it after all",), ("put oat biscuits on shelf A1, no wait, B1",), ("never mind put it back",), ("back to the sign ups",),
    # two things at once
    ("mark black tea and sea salt for reorder and tell me what else is low",), ("rename the trip album to lisbon and make a new one called porto",), ("set a timer for 20 minutes and save the wool blanket for later",),
    ("how long left on the timer, and cancel it",), ("take one candle out of the cart and tell me the total",), ("add milk and eggs to my shopping list",), ("whats on it",), ("star amiras mail and then go back to the shop",),
    ("delete the old phone album and the drafts one", dict(yes=True)), ("write sam@riverside.example that im late and save it as a draft",),
    # a question in between
    ("whats the cheapest thing in the shop",), ("ok put 2 of them in the cart",), ("what does this page want from me",), ("what time is it",), ("whats 15 percent of 84",), ("wait what did you just do",),
    ("is the white mug cheaper than the blue one",), ("then swap them",), ("who are you",), ("can you see my screen",),
    # grumpy, and half wrong
    ("thats wrong",), ("no i meant the other one",), ("opne the text",), ("fix teh typos",), ("save",), ("make it bigger",), ("its not working",), ("close the mail thing",), ("ugh just order the stuff",), ("i said order it", dict(yes=False)),
    # whatever comes to mind
    ("anything i forgot to pack",), ("tick everything",), ("wheres the thing with the songs",), ("scroll down",), ("next",), ("turn it up",), ("what can you do",), ("remind me in 2 min to drink",), ("whats the weather in berlin",), ("thanks",),
    ("hello?",), ("do the thing from before",), ("why so slow",), ("open the inbox and tell me whats new",), ("which one is about keys",), ("ok bye",),
]


class Clip:
    """A clipboard of its own. The real one belongs to everybody on this PC."""
    def __init__(self): self.now, self.past, self.kind = ("nothing", 0), [], ("nothing", "")
    def look(self): return self.kind
    def cells(self): return self.kind[1]
    def text(self, text): self.kind, self.now = ("text", text), ("text", len(text)); self.past.insert(0, text)
    def put(self, *a): raise pc.Trouble("pictures and files are not part of this test")
    image = files = put
    def note(self): pass
    close = note


def pretend():
    """Stand-ins for all of the PC that is his."""
    now = dict(volume=40, mute=False, playing=True)
    def sound(act, to=None): now.update(mute=act == "mute") if act in ("mute", "unmute") else now.update(volume=max(0, min(100, now["volume"] + dict(louder=10, quieter=-10)[act] if act in ("louder", "quieter") else int(float(to)))))
    pc.volume, pc.sound, pc.playing, pc.media = lambda: (now["volume"], now["mute"]), sound, lambda: dict(title="Slow river", by="Mara", playing=now["playing"]), lambda act: now.update(playing=act != "pause")
    system.Clip = Clip; files = OUT / "files"; files.mkdir(exist_ok=True); (files / "garden plan.txt").write_text("Beans on the left, peas on the right.", "utf-8"); system.places = lambda: {k: [files] for k in ("downloads", "documents", "desktop", "pictures", "videos", "music", "screenshots")}
    def no(self, step, window): raise pc.Trouble("that part of the PC is not here in this test")
    for act in "theme brightness display settings power record mic output app shot space force_close".split(): setattr(system.System, "do_" + act, no)
    def launch(what): raise pc.Trouble("this test starts no programs")
    native.launch = launch


def run(server):
    pretend_open(server); s, only = server.session, server.only; pick = sys.argv[1] if len(sys.argv) > 1 else f"1-{len(TALK)}"; a, _, b = pick.partition("-"); talk = list(enumerate(TALK, 1))[int(a) - 1:int(b or a)]
    office = bench.Office(dict(windows=["signup", "packing", "stock", "albums", "mail", "writer:typos", "queue", "web shop:full"]), OUT / "windows"); only.update(p.pid for _, _, p in office.opened)
    import lab_chrome as lc
    chrome, d = lc.mine(), s.desktop; only.add(chrome[0]); lc.tab(f"{office.address()}/town.html?page=inbox&name=inbox&options=&run=inbox"); bench.Office.pages["inbox"] = dict(window="inbox", n=0, data={}, log=[]); d.opener = lc.tab
    d.front_of = lambda x: (setattr(d, "front", x["window_id"]), d.at(x))[1]; d.front = next(w["hwnd"] for w in office.windows if w["pid"] == office.opened[0][2].pid)
    n = [0]
    def js(code):
        n[0] += 1; k = n[0]; server.push(t="shell", do="test", id=k, window="capsule", js=code); end = time.time() + 8
        while time.time() < end:
            for _, m in list(server.seen.queue)[-60:]:
                if m.get("t") == "test" and m.get("id") == k: return m["out"]
            time.sleep(.01)
    def truth():
        for _ in range(9):
            try: return dict({x["window"]: x["data"] for x in office.read()}, inbox=bench.Office.pages["inbox"]["data"])
            except (OSError, ValueError): time.sleep(.1)
    def typed(text): js(f"write(true);$('box').value={json.dumps(text)};$('type').requestSubmit();1")
    names = lambda: {x["window_id"]: x["title"] for x in d.windows()}
    def differs(was, now, at=""):
        if isinstance(was, dict) and isinstance(now, dict): return [y for k in {**was, **now} for y in differs(was.get(k), now.get(k), f"{at}.{k}".strip("."))]
        if isinstance(was, list) and isinstance(now, list) and len(was) == len(now): return [y for i, (p, q) in enumerate(zip(was, now)) for y in differs(p, q, f"{at}.{i}")]
        if isinstance(was, list) and isinstance(now, list): return [f"{at}: gone {[x for x in was if x not in now]}, new {[x for x in now if x not in was]}"[:400]]
        return [] if was == now else [f"{at}: {json.dumps(was, ensure_ascii=False)} -> {json.dumps(now, ensure_ascii=False)}"[:400]]
    why, log = [], s.log
    def noted(kind, **f): (kind in ("repair", "note", "lesson") and why.append(str(f)[:500])); log(kind, **f)
    s.log = noted
    out = open(OUT / f"talk-{time.strftime('%H%M%S')}.txt", "w", encoding="utf-8")
    def tell(x): print(x, flush=True); out.write(x + "\n"); out.flush()
    for i, (text, *more) in talk:
        more = dict(more[0]) if more else {}; was, open_ = truth(), names(); start, mark, shown, over, calm = time.perf_counter(), server.seen.qsize(), [], time.time() + 100, 0
        typed(text); then, held = more.get("then"), None
        tell(f"\n[{i}] > {text}" + (f"      ({then[0]} s later: {then[1]})" if then else ""))
        while time.time() < over:
            bar = js("[$('line').innerText,$('sub').innerText,B.className].join(' | ')")
            if not shown or shown[-1][1] != bar: shown.append((time.perf_counter() - start, bar))
            if then and time.perf_counter() - start > then[0]: typed(then[1]); then = None; continue
            if s.pending and s.pending is not held: held = s.pending; time.sleep(.7); shown.append((time.perf_counter() - start, "CARD " + str(js("$('line').innerText+' / '+$('sub').innerText+' / '+$('item').innerText")))); js(f"$('{'yes' if more.get('yes') else 'no'}').click();1"); continue
            news = [m for _, m in list(server.seen.queue)[mark:]]; busy = s.active or s.pending or not s.jobs.empty() or then
            calm = calm + 1 if not busy and any(m.get("t") in ("result", "note", "hello", "ring") for m in news) else 0
            if calm > 4: break
            time.sleep(.08)
        else: tell("    NOTHING CAME OF IT IN 100 s"); s.stop()
        for t, bar in shown: tell(f"    {t:5.1f}  {bar[:300]}")
        for t, m in list(server.seen.queue)[mark:]:
            if m.get("t") in ("result", "note", "saying", "hold"): tell(f"    {t - start:5.1f}  = {m['t']} {m.get('status', '')} {str(m.get('text') or m.get('what'))[:500]}")
        for w in why: tell("           why " + w)
        why.clear()
        r = s.terppilot; tell("           steps " + json.dumps([{k: v for k, v in x.items() if k != 'ms'} for x in getattr(r, 'steps', [])], ensure_ascii=False)[:700])
        time.sleep(.3)
        for x in differs(was, truth()): tell("           now " + x)
        for h, x in names().items(): h in open_ or tell(f"           new window {x}")
        front = next((x for h, x in names().items() if h == d.front), None); tell(f"           in front: {front}"); app_test.picture(server.windows["capsule"], f"{i:02}"); time.sleep(.6)
    out.close(); office.close()


def pretend_open(server):
    """What is open can be brought up. What is not is not there: a real program would open on his desktop."""
    d = server.session.desktop
    def opens(name):
        x = d.running(name) or next((x for x in d.windows() if app.words.clean(name) and app.words.clean(name) in x["title"].casefold()), None)
        if not x: raise app.Stop(f"no installed app is called {name!r}")
        return d.front_of(x)
    d.open = opens


def ready(server):
    code = 1
    try: run(server); code = 0
    except Exception: import traceback; traceback.print_exc()
    server.result = code; server.closed.set()


if __name__ == "__main__":
    import shutil
    shutil.rmtree(OUT / "data", ignore_errors=True); (OUT / "data").mkdir(); (OUT / "data" / "learned").write_text("3"); app_test.OUT = OUT; pretend()
    server = app.Server(port=app_test.port(47650), only=set(), logs=OUT / "data" / "calls"); app.os._exit = lambda code: sys.exit(getattr(server, "result", 1))
    app.main(server, OUT / "data", ("--test",), ready)
