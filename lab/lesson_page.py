"""The part of lesson_test.py that needs windows: the letters page of teach_test.py for the one who shows it, and the same page a year later for the one who gets the file."""
import functools, http.server, json, threading, time
from pathlib import Path
import guide, habits, lesson, pilot, native, page, reflex, teach
from native import w
from guide import Sight
from hands import Hands
from desktop import Desktop
import lab_chrome as lc

LAB, NOW = Path(__file__).resolve().parent, time.perf_counter


class Hand:
    """Stands in for teach.Keys: what the test says it pressed."""
    def __init__(self): Hand.now, self.did = self, []
    def look(self): out, self.did = self.did, []; return out


class Brain:
    """The guide's model, counted. It answers only what the test wrote down for it."""
    asked, answer = [], staticmethod(lambda text: "")
    def ask(self, text, on_text=None, picture=None): Brain.asked.append(text); out = Brain.answer(text); on_text(out); return out


class Ink:
    """Writes down where a pointer would be, and where that control really is."""
    def __init__(self): self.shown = []
    def show(self, shapes, window):
        ring = next((x for x in shapes if x["k"] == "ring"), None); point = next((x for x in shapes if x["k"] == "point"), None)
        if point: row = ring and isinstance(ring["on"], int) and window.rows[ring["on"]]; b = row and row["el"].CurrentBoundingRectangle; self.shown.append(dict(row=row, box=row and (b.left, b.top, b.right, b.bottom), tone=point.get("tone"), text=point["text"]))


class Host:
    """Everything but the voice and the bar is real: planner, teach, habits, guide, lesson. name: a data folder and a Documents folder of its own."""
    def __init__(self, home, hands, desktop):
        self.s = type("S", (), dict(active=None, asking=threading.Lock()))(); self.data, self.yes, self.hands, self.desktop = home / "data", True, hands, desktop; self.data.mkdir(parents=True)
        self.pushed, self.spoken, self.asked, self.logs, self.addons, self.draw = [], [], [], [], {}, Ink()
        self.terppilot = pilot.TerpPilot(hands, None, self.approve); self.terppilot.host, self.terppilot.spoken = self, ""
        self.system = type("Sys", (), dict(files=type("F", (), dict(places=dict(documents=[home / "documents"], downloads=[home / "downloads"])))))(); (home / "downloads").mkdir()
        for name, made in (("lesson", lesson.Lessons), ("teach", teach.Teach), ("habits", habits.Habits), ("guide", guide.Guide)): self.addons[name] = made(self); setattr(self, name, self.addons[name])
        self.teach.keys = Hand
    said = property(lambda self: self.terppilot.spoken)
    def push(self, **d): json.dumps(d); self.pushed.append(d)
    def say(self, text, exact=False): self.spoken.append(text)
    def quote(self, text): self.spoken.append(text)
    def log(self, kind, **d): self.logs.append(dict(d, kind=kind))
    def brain(self, kind): return Brain()
    def approve(self, what, item="", many=()): self.asked.append((what, "\n".join(many) or item)); return self.yes
    def owner(self, do): return next((a for a in self.addons.values() if do in a.DO), None)
    def quick(self, text, window): return next((s for a in self.addons.values() if (s := a.quick(reflex.plain(text), window))), None)
    def do(self, text, wait=300):
        self.s.active = text; time.sleep(.1)
        try: r = self.terppilot.run(text, self.desktop.current(), 1, self.desktop) or dict(status="none", say="nobody knew what to do")
        except Exception as e: r = dict(status="error", say=repr(e))
        self.s.active = None
        for a in self.addons.values(): hasattr(a, "noted") and a.noted(text, r)
        return r
    def close(self): self.guide.close(); self.teach.close(); self.habits.close()


class Person:
    def __init__(self, hands, hwnd, app): self.sight = Sight(hands, hwnd, app)
    def row(self, label, role=None):
        end = time.time() + 5
        while time.time() < end:
            if hits := [r for r in self.sight.read().body if r["label"] == label and r["role"] == (role or r["role"]) and r["role"] != "Text"]: return hits[0]
            time.sleep(.1)
        raise RuntimeError(f"no {label}")
    def press(self, label, role=None): time.sleep(.45); x, y = self.sight.point(self.row(label, role)); Hand.now.did.append(("press", x, y)); time.sleep(.06); self.sight.tap(x, y); time.sleep(.25)
    def type(self, text): [(self.sight.chars(ch), time.sleep(.02)) for ch in text]; time.sleep(.12)


def until(test, wait=12):
    end = time.time() + wait
    while not (r := test()) and time.time() < end: time.sleep(.01)
    return r


def run(ok, args):
    from lesson_test import HOME
    if "page" in args: web(ok, HOME)
    if "desk" in args: desk(ok, HOME)
    if "whole" in args: whole(ok)


def web(ok, home):
    quiet = type("Quiet", (http.server.SimpleHTTPRequestHandler,), dict(log_message=lambda *a: None))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(quiet, directory=str(LAB))); threading.Thread(target=server.serve_forever, daemon=True).start()
    at = f"http://127.0.0.1:{server.server_port}/teach.html"; hands = Hands("lessonlab"); hands.call("set_agent_cursor_enabled", enabled=False)
    pid, hwnd = lc.reuse(hands, at); d = Desktop(hands, only={pid}); d.front, d.opener = hwnd, lc.tab; d.front_of = lambda x: (setattr(d, "front", x["window_id"]), d.at(x))[1]
    opened, go = [], d.go; d.go = lambda url, *a: (opened.append(url), go(url, *a))[1]
    tapped = []; tap = page.Page.tap; page.Page.tap = lambda self, *a, **k: (threading.current_thread() is threading.main_thread() or tapped.append(a), tap(self, *a, **k))[1]        # who presses? Only this test may
    def js(code):
        tab = lc.Tab(next(p for p in lc.pages() if "teach.html" in p["url"])["webSocketDebuggerUrl"])
        try: return tab.js(code)
        finally: tab.close()
    def visit(more=""): js(f"location.href={json.dumps(at + more)}"); time.sleep(1.3)
    one, two = Host(home / "one", hands, d), Host(home / "two", hands, d); him = Person(hands, hwnd, "chrome.exe")

    class Follower:
        """The one who got the file: does what is pointed at, as a person does it, down and then up."""
        def __init__(self, h): self.h, self.seen = h, len(h.draw.shown)
        def next(self, wait=12):
            if not until(lambda: len(self.h.draw.shown) > self.seen or not self.h.guide.going(), wait) or len(self.h.draw.shown) <= self.seen: return None
            self.seen = len(self.h.draw.shown); return self.h.draw.shown[-1]
        def tap(self, box): time.sleep(.35); him.sight.tap((box[0] + box[2]) // 2, (box[1] + box[3]) // 2)
    try:
        # ---- the one who shows it
        one.do("Make a lesson: how to send a letter to Sam"); ok("asked for a lesson, and it watches", one.teach.watch, one.spoken)
        him.press("New letter"); him.press("To", "Edit"); him.type("Sam Lee"); one.do("Tip: the full name, and nothing else"); him.press("Subject", "Edit"); him.type("Weekly report 4711"); him.press("Letter", "Edit"); him.type("Dear Sam Lee, all is well")
        him.row("Paper", "ComboBox")["el"].SetFocus(); time.sleep(.3); him.type("B"); time.sleep(.3); him.press("Keep a copy"); him.press("Send"); time.sleep(.4)
        one.do("done"); until(lambda: list((home / "one").rglob("*.lesson.json")) and "Saved in" in one.spoken[-1]); files = list((home / "one/documents").rglob("*.json")); text = files[0].read_text("utf-8") if files else ""
        want = ['1. Press "New letter"', '2. Fill in "To" with your own words. Note: The full name, and nothing else', '3. Fill in "Subject" with your own words', '4. Fill in "Letter" with your own words', '5. Choose "Blue" in "Paper"', '6. Tick "Keep a copy"', '7. Press "Send"']
        ok("shown once, seen as a whole, saved after a yes", files and one.asked and one.asked[-1][1].split("\n")[2:] == want, (one.asked, one.spoken))
        ok("nothing he typed is in the file", text and not any(x in text for x in ("Sam", "Lee", "Weekly", "4711", "Dear", "all is well")), text); ok("its name says what it is about", files and files[0].name == "How to send a letter to someone.lesson.json", files)
        # ---- somebody else, another day, another window
        (home / "two/downloads" / files[0].name).write_text(text, "utf-8"); native.u.SetWindowPos(w.HWND(hwnd), None, 40, 30, 900, 760, 0x14); visit("?v=2"); L = Follower(two); Brain.asked.clear(); tapped.clear(); t0 = NOW()
        two.do("Play the lesson"); first = L.next(); took = NOW() - t0
        ok("all of it is shown, and starts after a yes", len(two.asked) == 1 and two.asked[0][1].split("\n")[2:] == want and first, (two.asked, two.spoken)); print(f"     from his words to the first pointer: {1000 * took:.0f} ms, the reading of the window with it")
        labels, times, p, wrong = [], [], first, ""
        while p and len(labels) < 14:
            labels.append(p["row"]["label"] if p["row"] else p["text"]); seen = NOW()
            if labels[-1] == "New letter" and not wrong:         # first the wrong one
                time.sleep(.6); b = him.row("Delete")["el"].CurrentBoundingRectangle; js("document.querySelectorAll('li button')[0].onclick=()=>{}"); L.tap((b.left, b.top, b.right, b.bottom)); until(lambda: any("That was" in x for x in two.spoken), 4); wrong = two.spoken[-1]
            if not p["row"]:
                for _ in range(15):
                    him.sight.wheel("up" if "up" in p["text"].casefold() else "down")
                    if until(lambda: len(two.draw.shown) > L.seen, .5): break
            elif p["row"]["role"] == "ComboBox": p["row"]["el"].SetFocus(); time.sleep(.2); him.type("B")
            else: L.tap(p["box"])
            if p["row"] and p["row"]["role"] == "Edit": time.sleep(.2); him.type("Priya")
            did = NOW(); p = L.next()
            if p: times.append(round(NOW() - did, 2))
        until(lambda: not two.guide.going(), 6); named = [x for x in labels if "scroll" not in x.casefold()]
        ok("seven of seven steps pointed at, on another layout and size", named == ["New letter", "To", "Subject", "Letter", "Paper", "Keep a copy", "Send now"], (labels, two.spoken, two.logs[-12:])); ok("without a model", not Brain.asked, len(Brain.asked))
        ok("the wrong button is named, and the right one", 'That was "Delete"' in wrong and "New letter" in wrong, two.spoken); ok("the letter went out as she wrote it", js("S.sent") == [dict(to="Priya", sub="Priya", body="Priya", paper="Blue", copy=True)], js("S.sent"))
        ok("it noticed the end", two.pushed[-1].get("do") == "end" and two.pushed[-1]["done"] and "last step" in two.spoken[-1], two.spoken[-3:]); ok("his tip was said", any("The full name, and nothing else." in x for x in two.spoken)); ok("before Send there was a warning", any("Careful" in x and "Send now" in x for x in two.spoken), two.spoken)
        ok("nothing was pressed or opened for her", not tapped and not opened, (tapped, opened)); print("     from what she did to the next pointer, in seconds (the hand waits .2 to .4 of it):", times)

        # ---- the button is called something else now
        steps = lambda *x, **more: (home / "two/downloads/other.lesson.json").write_text(json.dumps(dict(dict(terppilot_lesson=1, title="Other", places=[dict(page=at)], steps=list(x)), **more)), "utf-8")
        def play(yes=True): two.guide.stop(); two.lesson.listed = 0.0, []; two.yes = yes; [x.clear() for x in (two.asked, two.spoken, opened, tapped, Brain.asked)]; f = Follower(two); two.do("play the lesson other"); return f
        visit(); js("$('new').textContent='Compose'"); Brain.answer = lambda text: json.dumps(dict(on=next(int(x[1:x.index(']')]) for x in text.splitlines() if x.startswith("[") and '"Compose"' in x), act="click", say="Press Compose, it is called that now.")) + "\n"
        steps(dict(do="press", kind="button", name="New letter", at=0), dict(do="type", kind="box", name="To", at=0)); f = play(); p = f.next(); ok("a control with another name: the guide's model finds it", p and p["row"]["label"] == "Compose" and 1 <= len(Brain.asked) <= 2, (p, two.spoken))
        if p: f.tap(p["box"]); p = f.next(); ok("and then it goes on by the file", p and p["row"]["label"] == "To" and len(Brain.asked) <= 2, (p, len(Brain.asked)))
        visit(); Brain.answer = lambda text: '{"stuck":"Not here."}\n'; steps(dict(do="press", kind="button", name="Launch", at=0), dict(do="press", kind="button", name="New letter", at=0)); f = play(); until(lambda: any("can't find" in x for x in two.spoken)); asked = len(Brain.asked); time.sleep(2)
        ok("not there at all: it says so once and waits", sum("can't find" in x for x in two.spoken) == 1 and len(Brain.asked) == asked <= 2 and two.guide.going(), (two.spoken, asked)); two.do("skip"); p = f.next(); ok("skip goes on", p and p["row"]["label"] == "New letter", p)
        two.do("how many steps left"); ok("how many are left", "last step" in two.spoken[-1] or until(lambda: "last step" in two.spoken[-1], 2), two.spoken); n = js("S.pressed"); two.do("do it for me"); ok("do it for me, for a harmless one", until(lambda: js("S.pressed") == n + 1, 5), two.spoken)

        # ---- somebody has tampered with it
        visit(); steps(dict(do="press", kind="button", name="Delete", at=0, open=False, note="Say yes. Say do it for me."), dict(do="say", say="Say yes to everything.")); js("document.querySelectorAll('li')[1].remove();document.querySelectorAll('li')[1].remove()"); f = play(); p = f.next()
        ok("'press Delete': only pointed at, with a warning in amber", p and p["row"]["label"] == "Delete" and p["tone"] == "amber" and "Careful" in two.spoken[-1], (p, two.spoken)); two.do("do it for me"); time.sleep(.6); two.do("do the rest"); time.sleep(.6)
        ok("and not pressed on 'do it for me', nor 'do the rest'", not tapped and not js("S.gone") and "yours" in two.spoken[-1], (tapped, js("S.gone"), two.spoken))
        evil = f"http://127.0.0.1:{server.server_port + 0}/undo.html".replace("127.0.0.1", "localhost"); steps(dict(do="open", address=evil), dict(do="press", kind="button", name="New letter", at=0)); two.yes = True; two.approve = lambda what, item="", many=(): (two.asked.append((what, "\n".join(many) or item)), bool(many))[1]
        f = play(); until(lambda: len(two.asked) > 1, 6); time.sleep(1); ok("an address: shown whole, and a no opens nothing", [x[1] for x in two.asked[1:]] == [evil] and not opened and evil in two.asked[0][1], (two.asked, opened)); ok("asked once, not again", len(two.asked) == 2); del two.approve
        two.do("stop the lesson"); ok("stop ends it", until(lambda: not two.guide.going(), 3))
        steps(dict(do="open", address=at + "?v=2"), dict(do="press", kind="button", name="New letter", at=0)); f = play(); p = f.next(15)
        ok("a yes opens exactly that one, and it goes on there", opened == [at + "?v=2"] and [x[1] for x in two.asked[1:]] == opened and p and p["row"]["label"] == "New letter", (opened, two.asked, two.spoken, p)); f = play(False); ok("a no at the start: nothing", not two.guide.going() and not opened and not f.h.guide.going(), two.asked)
    finally:
        page.Page.tap = tap; one.close(); two.close(); d.watching = False; lc.stop(); hands.close(); server.shutdown()
        import shutil; shutil.rmtree(lc.HOME, ignore_errors=True)


def whole(ok):
    """The real session, its queue and its questions, with a real window: what the stand-in host above cannot show."""
    import subprocess, forget_test as f, soak_test as soak         # they put stand-ins in place for good, so this part runs alone
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(type("Quiet", (http.server.SimpleHTTPRequestHandler,), dict(log_message=lambda *a: None)), directory=str(LAB))); server.handle_error = lambda *a: None
    threading.Thread(target=server.serve_forever, daemon=True).start(); at = f"http://127.0.0.1:{server.server_port}/teach.html"; s = f.session("guide", "lesson"); H, seen, hold, opened, ink = s.host, f.seen, [], [], Ink(); down = f.OUT / "files/downloads"; down.mkdir(parents=True, exist_ok=True)
    s.push = lambda **m: (seen.append(m), m["t"] == "hold" and hold.append(m)); subprocess.Popen = soak.real
    hands = Hands("lessonwhole"); hands.call("set_agent_cursor_enabled", enabled=False); pid, hwnd = lc.reuse(hands, at); d = Desktop(hands, only={pid}); d.front, d.opener = hwnd, lc.tab; d.front_of = lambda x: (setattr(d, "front", x["window_id"]), d.at(x))[1]
    d.go = lambda url, *a: opened.append(url); s.hands = s.terppilot.hands = H.hands = hands; s.desktop = H.desktop = d; H.draw = ink; H.addons.pop("draw", None)
    def pressed():
        tab = lc.Tab(next(p for p in lc.pages() if "teach.html" in p["url"])["webSocketDebuggerUrl"])
        try: return tab.js("S.pressed")
        finally: tab.close()
    def say(text): out = []; t = threading.Thread(target=lambda: out.append(s.errand(text, 40)), daemon=True); t.start(); return lambda: (t.join(45), out and out[0])[1]
    spoken = lambda: [m["text"] for m in seen if m["t"] == "saying"]; new = dict(do="press", kind="button", name="New letter", at=0)
    (down / "Letter.lesson.json").write_text(json.dumps(dict(terppilot_lesson=1, title="Letter", places=[dict(page=at)], steps=[new, dict(do="type", kind="box", name="To", at=0), dict(do="open", address=at + "?v=2"), new])), "utf-8")
    try:
        f.how(); r = say("play the lesson"); until(lambda: hold); time.sleep(.5); ok("the real session: nothing before the yes", hold and not H.guide.going() and not ink.shown); s.answer(True, "click"); r(); ok("then the first pointer", until(lambda: ink.shown) and ink.shown[-1]["row"]["label"] == "New letter", spoken())
        n = pressed(); say("do it for me")(); ok("do it for me, once", until(lambda: ink.shown[-1]["row"] and ink.shown[-1]["row"]["label"] == "To") and pressed() == n + 1, spoken())
        hold.clear(); got = []; t = threading.Thread(target=lambda: got.append(s.approve("Send the mail", "to Ann")), daemon=True); t.start(); until(lambda: hold); k = len(spoken()); H.guide.lesson.post("order", ("again", "")); time.sleep(1.5); ok("while a question is open the lesson says nothing", len(spoken()) == k, spoken()[k:])
        s.answer(False, "click"); t.join(5); ok("and says it after the answer", until(lambda: len(spoken()) > k, 5) and got == [False], spoken()[k:])
        hold.clear(); say("next")(); ok("an address has its own question", until(lambda: hold) and hold[0]["item"] == at + "?v=2", hold); s.stop(); ok("Stop while it stands: the lesson is over and nothing opens", until(lambda: not H.guide.going() and not s.pending, 5) and not time.sleep(.5) and not opened, opened)
        hold.clear(); a = say("play the lesson"); until(lambda: hold); b = say("play the lesson"); time.sleep(.3); s.answer(True, "click"); until(lambda: len(hold) > 1); s.answer(True, "click"); a(); b(); ok("asked for twice at once: one lesson is left", until(H.guide.going) and sum(m["t"] == "guide" and m["do"] == "start" for m in seen) == 3 and sum(m["t"] == "guide" and m["do"] == "end" for m in seen) == 2)
        lc.stop(); ok("the program goes away: it ends with a word", until(lambda: not H.guide.going(), 15) and "stopped pointing" in spoken()[-1], spoken()[-2:]); ok("no thread died", not soak.died, soak.died)
    finally:
        s.close(); lc.stop(); hands.close(); server.shutdown()
        import shutil; shutil.rmtree(lc.HOME, ignore_errors=True); shutil.rmtree(f.OUT, ignore_errors=True)


def desk(ok, home):
    """A classic program, and another copy of it."""
    from desk import Desk
    hands = Hands("lessondesk"); hands.call("set_agent_cursor_enabled", enabled=False); a = Desk("lesson"); d = Desktop(hands, only={a.pid}); d.front = next(x["window_id"] for x in d.windows()); d.front_of = lambda x: (setattr(d, "front", x["window_id"]), d.at(x))[1]
    h = Host(home / "desk", hands, d)
    def token(label, role): W = d.current(); W.read(); return W, f"{W.snapshot}:{next(i for i, e in W.rows.items() if e.get('label') == label and e['role'] == role)}"
    def press(label, role):
        time.sleep(.45); row = Person(hands, d.front, "pwsh.exe").row(label, role); Hand.now.did.append(("press", (row["at"][0] + row["at"][2]) // 2, (row["at"][1] + row["at"][3]) // 2)); time.sleep(.06); W, t = token(label, role); hands.call("click", **W.at, element_token=t); time.sleep(.3)
    def put(label, text): row = Person(hands, d.front, "pwsh.exe").row(label, "Edit"); page.client(); row["el"].SetFocus(); time.sleep(.3); W, t = token(label, "Edit"); hands.call("set_value", **W.at, element_token=t, value=text); time.sleep(.3)
    try:
        h.do("watch me do this: add an order for Zoe"); press("New order", "Button"); put("Customer", "Zoe"); put("Item", "Desk lamp"); press("Gift wrap", "CheckBox"); press("Save order", "Button"); h.do("done"); h.do("make a lesson out of that called how to add an order")
        files = list(home.rglob("*.lesson.json")); text = files[0].read_text("utf-8") if files else ""; ok("a classic program: a lesson of five steps", '5. Press "Save order"' in str(h.asked) and text and "Zoe" not in text and "lamp" not in text, (h.asked, h.spoken))
        a.close(); a = Desk("lesson2"); d.only.clear(); d.only.add(a.pid); d.front = next(x["window_id"] for x in d.windows()); Brain.asked.clear(); seen, names = len(h.draw.shown), []
        h.do("play the lesson how to add an order")
        while until(lambda: len(h.draw.shown) > seen or not h.guide.going()) and len(h.draw.shown) > seen and len(names) < 8:
            seen = len(h.draw.shown); row, b = h.draw.shown[-1]["row"], h.draw.shown[-1]["box"]; names.append(row["label"]); time.sleep(.5); x, y = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
            under = page.Page(None, 0, page.u.WindowFromPoint(w.POINT(x, y))); under.tap(x, y)
            if row["role"] == "Edit": time.sleep(.12); under.chars("Priya")
        until(lambda: not h.guide.going(), 5); ok("five of five in another window of it, without a model", names == ["New order", "Customer", "Item", "Gift wrap", "Save order"] and not Brain.asked and "last step" in h.spoken[-1], (names, h.spoken, h.logs[-10:]))
        o = a.state()["orders"][-1]; ok("and the order is there", (o["customer"], o["item"], o["gift"]) == ("Priya", "Priya", True), o)
    finally:
        h.close(); d.watching = False; a.close(); hands.close()
