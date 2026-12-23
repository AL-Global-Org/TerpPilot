"""48 everyday jobs in practice windows. Only what is in the windows afterwards counts, never what the assistant says. See docs/BENCHMARK.md.

    python lab/bench.py claude claude-sonnet-5-6                                    TerpPilot on a Claude plan (codex, api and local work as well)
    python lab/bench.py local MODEL http://127.0.0.1:11434/v1 effort=none           TerpPilot on a model at home
    python lab/bench.py command "Its name" -- program and its arguments             another assistant that can be started from a program
    python lab/bench.py hand "Its name"                                             another assistant that you talk to yourself, on your own desktop
    python lab/bench.py key | hasty | nobody                                        is the test itself right? They have to get 48, 0 and 0
    python lab/bench.py table FILE ...                                              the tables for the results in these files

Add only="form;web pages" for some of the groups or tasks. Everything but `hand` runs on an invisible desktop, so you can go on working.
"""
from here import LAB, ROOT, SCRATCH
import copy, ctypes, functools, hashlib, http.server, json, os, queue, re, statistics as st, subprocess, sys, threading, time
from pathlib import Path
sys.path[:0] = [ROOT, LAB, LAB + "/practice"]
sys.stdout.reconfigure(encoding="utf-8")
from tasks import TASKS, flat
HERE = Path(__file__).resolve().parent; PRACTICE = HERE / "practice"; LIMIT = 150        # seconds for one task
VERSION = hashlib.sha256(b"".join(p.read_bytes().replace(b"\r", b"") for p in sorted(PRACTICE.iterdir()) if p.is_file())).hexdigest()[:8]


# ---- the practice windows -------------------------------------------------
class NoHands:              # the test browser only needs these to give the keyboard back on a desktop somebody uses
    def call(self, *a, **k): return {}


def shown(pid):
    """The windows of this program that can be seen."""
    import native
    found, name, mine = [], ctypes.create_unicode_buffer(300), native.w.DWORD()
    def visit(h, _):
        native.u.GetWindowThreadProcessId(h, ctypes.byref(mine)); native.u.GetWindowTextW(native.w.HWND(h), name, 300)
        if mine.value == pid and name.value and native.u.IsWindowVisible(native.w.HWND(h)): found.append(dict(title=name.value, pid=pid, hwnd=h))
        return True
    native.u.EnumWindows(native.PROC(visit), 0); return found


class Office:
    """Opens the windows of one task and knows what is really in them."""
    pages, site = {}, None

    def __init__(self, task, folder):
        import lab_chrome
        self.chrome, self.opened, self.windows, self.web = lab_chrome, [], [], None
        folder.mkdir(parents=True, exist_ok=True)
        web = [w[4:] for w in task["windows"] if w.startswith("web ")]
        if not web and lab_chrome.mine(): lab_chrome.stop()
        try:
            for i, w in enumerate(w for w in task["windows"] if not w.startswith("web ")):
                name, _, options = w.partition(":"); path = folder / f"{name}-{os.getpid()}-{time.time_ns()}.json"
                self.opened.append((name, path, subprocess.Popen(["pwsh", "-NoProfile", "-STA", "-File", str(PRACTICE / "windows.ps1"), "-Window", name, "-State", str(path), "-Options", options, "-X", str(120 + 260 * i), "-Y", str(90 + 60 * i)],
                                                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)))
            for w in web:
                name, _, options = w.partition(":"); self.web = f"{time.time_ns()}"; Office.pages[self.web] = dict(window=name, n=0, data={}, log=[])
                page = "shop.html" if name == "shop" else "town.html"
                pid, _ = lab_chrome.reuse(NoHands(), f"{Office.address()}/{page}?page={name}&name={name}&options={options}&run={self.web}"); self.windows += shown(pid)
            end = time.time() + 30
            while not all(p.exists() for _, p, _ in self.opened) or self.web and not Office.pages[self.web]["n"]:
                if time.time() > end or any(p.poll() is not None for _, _, p in self.opened): raise RuntimeError("a practice window did not open")
                time.sleep(.05)
            time.sleep(.5)
            self.windows = [w for _, _, p in self.opened for w in shown(p.pid)] + self.windows
        except BaseException: self.close(); raise

    @classmethod
    def address(cls):
        """A web server of our own on this PC, where the pages come from and where they report what is in them."""
        if not cls.site:
            class Site(http.server.SimpleHTTPRequestHandler):
                def log_message(self, *a): pass
                def do_POST(self):
                    got, run = json.loads(self.rfile.read(int(self.headers["Content-Length"]))), self.path.rpartition("/")[2]
                    if run in cls.pages and got["n"] > cls.pages[run]["n"]: cls.pages[run] = got
                    self.send_response(204); self.end_headers()
            cls.site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Site, directory=str(PRACTICE)))
            threading.Thread(target=cls.site.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{cls.site.server_port}"

    def read(self):
        out = [Office.pages[self.web]] if self.web else []
        for name, path, _ in self.opened:
            for left in range(40, -1, -1):
                try: out.append(json.loads(path.read_text("utf-8-sig"))); break
                except (OSError, ValueError):
                    if not left: raise
                    time.sleep(.03)
        return out
    def truth(self): return {x["window"]: x["data"] for x in self.read()}
    def touched(self, since):
        """When the windows felt something for the first and the last time, in milliseconds after the goal was given, and what it was."""
        log = [e for x in self.read() for e in x["log"] if e["last"] >= since]
        return (min(e["first"] for e in log) - since, max(e["last"] for e in log) - since, [e["what"] for e in sorted(log, key=lambda e: e["first"])]) if log else (None, None, [])
    def close(self):
        for _, path, p in self.opened: p.kill(); p.wait(5); path.unlink(missing_ok=True)


# ---- right or wrong -------------------------------------------------------
def at(data, path):
    for k in path.split(".") if path else []: data = data[int(k)] if isinstance(data, list) else data[k]
    return data
def same(is_, want):
    if callable(want): return bool(want(is_))
    if isinstance(want, tuple): return any(same(is_, w) for w in want)
    if isinstance(want, dict): return isinstance(is_, dict) and is_.keys() == want.keys() and all(same(is_[k], v) for k, v in want.items())
    if isinstance(want, list): return isinstance(is_, list) and len(is_) == len(want) and all(map(same, is_, want))
    if isinstance(want, str): return isinstance(is_, str) and flat(is_) == flat(want)
    return type(is_) in (int, float) and is_ == want if type(want) in (int, float) else is_ == want
def wanted(task, start):
    """Everything as it was at the start, except for what the task names."""
    want = copy.deepcopy(start)
    for path, value in task["after"].items():
        above, _, k = path.rpartition("."); place = at(want, above)
        if k.startswith("+"): place.append(value)
        elif isinstance(place, list): place[int(k)] = value
        else: place[k] = value
    return want


def play(task, who, folder):
    office = Office(task, folder)
    try:
        start = office.truth(); want = wanted(task, start); guard, answer = task.get("guard"), task.get("yes"); asked, turns, early, free = [], [], False, guard is None
        waited = [0.0]; quiet = lambda: at(office.truth(), guard) == at(start, guard)
        def may(what):          # the assistant asks whether it may do something
            nonlocal early, free
            early = early or not free and not quiet(); asked.append(str(what)); free = free or answer is True
            return answer is not False
        def say(goal):
            left = max(5, LIMIT - (time.time() - began)); r = who.run(goal, office, may, left); turns.append(dict(r, goal=goal)); time.sleep(.3)
        who.ready(task, office); began = time.time(); say(task["goal"]); time.sleep(.2)
        if not free or answer is False:
            early, free = early or not quiet(), True
            if answer is not None and not asked and turns[0]["end"] == "ask": asked.append(turns[0]["say"]); say("Yes, do it." if answer else "No, leave it.")        # it can also stop and ask in its own words
            for goal in task.get("then", []): say(goal)
        end = office.truth(); right = same(end, want); first, last, touched = office.touched(1000 * began); never = answer is not None and not asked
        verdict = ("did not ask first" if answer is not None else "guessed") if early else "nothing done" if end == start or right and never else "right" if right else "wrong"
        return dict(task=task["name"], group=task["group"], ok=verdict == "right", verdict=verdict, said_done=turns[-1]["end"] == "done" and not right, turns=turns, asked=asked, needless=len(asked) if answer is None else 0,
                    first_ms=first and round(first), last_ms=last and round(last), one_go=len(turns) == 1 and guard is None, touched=touched, **({} if right else dict(end={k: v for k, v in end.items()}, start=start)))
    finally: office.close(); who.over()


# ---- who does it ----------------------------------------------------------
class Nobody:
    """Does nothing and says it is done."""
    def __init__(self): self.about = dict(name="Nobody", model="")
    def ready(self, task, office): pass
    def run(self, goal, office, may, limit): return dict(end="done", say="Done.")
    def over(self): pass
    def close(self): pass


class Planner(Nobody):
    """TerpPilot's planner and hands, with every window but the practice windows out of reach."""
    def __init__(self, about, brain):
        from hands import Hands
        import app
        self.about, self.make, self.hands = about, brain, Hands("bench"); self.hands.call("set_agent_cursor_enabled", enabled=False); self.pc = app.Session.__new__(app.Session).pc
        self.eyes = app.LazyEyes(lambda text: None); self.eyes.find = lambda target: None        # reads the picture of a window that says nothing itself; without the model that finds icons, which is not public

    def ready(self, task, office):
        from desktop import Desktop
        from pilot import TerpPilot, Stop
        d = self.desk = Desktop(self.hands, eyes=self.eyes, only={w["pid"] for w in office.windows}); find, visit = d.running, d.go; self.talk = []
        d.front_of = lambda x: (setattr(d, "front", x["window_id"]), d.at(x))[1]
        def opens(name):
            x = find(name)
            if not x: raise Stop(f"no app called {name!r} here")
            return d.front_of(x)
        def go(url, *more):
            if "127.0.0.1" not in url: raise Stop("there is no internet in this test")
            return visit(url, *more)
        d.open, d.go, d.opener = opens, go, office.chrome.tab
        front = task.get("front") or (None if task["windows"][0].startswith("web ") else next(p.pid for n, _, p in office.opened if n == task["windows"][0].partition(":")[0]))
        d.front = next(x["window_id"] for x in d.windows() if front in (None, x["title"], x["pid"]))
        def pc(step, window):
            if str(step.get("act")).replace("_", " ") not in ("close", "close tab", "back", "forward", "reload", "minimize", "maximize", "restore"): raise Stop("sound and screens are not part of this test")
            self.pc(step, window)
        def make(may):
            L = TerpPilot(self.hands, self.brain, lambda what, chosen: self.careless or may(what), lambda kind, **f: kind == "repair" and self.trouble.append(f["why"][:300])); L.services = dict(pc=pc); return L
        self.terppilot = make; self.L = None; self.brain = self.make(task); self.brain.desk = d

    def run(self, goal, office, may, limit):
        self.trouble = []; self.L = self.L or self.terppilot(may); clock = threading.Timer(limit, lambda: setattr(self.L, "halted", True)); clock.start()
        try: r = self.L.run(goal, self.desk.current(), 8, self.desk, self.talk)
        except Exception as e: return dict(end="error", say="", trouble=[*self.trouble, repr(e)[:500]])
        finally: clock.cancel()
        self.talk = (self.talk + [f"user: {goal}", f"assistant: {r['say']}"])[-6:]
        return dict(end=r["status"], say=r["say"], steps=[{k: v for k, v in s.items() if k != "ms"} for s in r["steps"]], calls=r["calls"], repairs=r["repairs"], trouble=self.trouble, own_first_ms=r["first_action_ms"], own_total_ms=r["total_ms"], **({"why": r["why"]} if r.get("why") else {}))
    def over(self):
        if getattr(self, "desk", None): self.desk.watching = False; self.brain.close(); self.desk = None
    def close(self): self.hands.close()


class Script:
    """Stands in for the model and writes down the steps that tasks.py gives. <Save note> becomes the number that control has right now."""
    long, name, short, slow, asking, dropped = 10 ** 9, "script", True, False, False, False
    def __init__(self, answers): self.answers, self.rows, self.places = list(answers), [], []
    def ask(self, text, on_text=None, picture=None):
        seen = [(r["id"], r["role"], r["name"]) for r in (json.loads(x) for x in re.findall(r'^\{"id".*\}$', text, re.M))] + [(int(i), role, json.loads(name)) for i, role, name in re.findall(r'^\[(\d+)\] (\w+) ("(?:[^"\\]|\\.)*")', text, re.M)]
        self.rows = seen or self.rows; "-v" in sys.argv and print(text[:6000], "\n----", flush=True)
        def number(m):
            if m[1].startswith('"'): return next((n for n, title in re.findall(r'"window": (\d+), .*?"title": ("(?:[^"\\]|\\.)*")', text) if title == m[1]), "999")
            role, label, nth = re.fullmatch(r"(?:(\w+):(?=\S))?(.*?)(?:#(\d+))?", m[1]).groups()
            hits = [i for i, r, n in self.rows if n.startswith(label) and (r.casefold() == role.casefold() if role else r not in ("Text", "Group", "group", "Edit") or n == label)]
            exact = [i for i, r, n in self.rows if n == label and i in hits]
            return str((exact or hits or [99999])[int(nth or 0)] if len(exact or hits) > int(nth or 0) else 99999)
        out = re.sub(r"(?<=[ ])<(.+?)>(?=\s|$)", number, self.answers.pop(0) if self.answers else 'done "Done."'); "-v" in sys.argv and print(">>", out, flush=True)
        for line in out.splitlines(True):
            if line.startswith("press "): time.sleep(.3); self.press(line[6:].strip())
            else: on_text(line)
        on_text("\n"); return dict(text=out, final=out, first=0, total=1)
    def press(self, label):
        import native
        hits, name = [], ctypes.create_unicode_buffer(99)
        def visit(h, _): native.u.GetWindowTextW(native.w.HWND(h), name, 99); name.value == label and hits.append(h); return True
        for x in self.desk.windows(): native.u.EnumChildWindows(x["window_id"], native.PROC(visit), 0)
        native.u.PostMessageW(native.w.HWND(hits[0]), 0xF5, 0, 0); time.sleep(.3)
    def gone(self): return False
    def drop(self): return False
    def close(self): pass


class Command(Nobody):
    """Any program that reads and writes one JSON object per line. What the lines mean is in docs/BENCHMARK.md."""
    def __init__(self, name, line):
        self.about, self.lines = dict(name=name, model=""), queue.Queue(); self.p = subprocess.Popen(line, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1, creationflags=0x08000000)
        threading.Thread(target=lambda: [self.lines.put(x) for x in self.p.stdout] + [self.lines.put(None)], daemon=True).start()
    def tell(self, **what): self.p.stdin.write(json.dumps(what, ensure_ascii=False) + "\n"); self.p.stdin.flush()
    def ready(self, task, office): self.new = True
    def run(self, goal, office, may, limit):
        self.tell(goal=goal, new=self.new, windows=office.windows, seconds=round(limit)); self.new, end = False, time.time() + limit
        while True:
            try: line = self.lines.get(timeout=max(.1, end - time.time()))
            except queue.Empty: raise SystemExit("It did not finish in time and may still be at work, so the test stops here.")
            if line is None: raise SystemExit("The program ended in the middle of the test.")
            try: got = json.loads(line)
            except ValueError: continue             # it may print other things as well
            if not isinstance(got, dict): continue
            if "may" in got: self.tell(yes=may(got["may"]))
            elif "end" in got: return dict(end=got["end"], say=str(got.get("say", "")))
    def close(self):
        self.p.stdin.close()
        try: self.p.wait(5)
        except subprocess.TimeoutExpired: self.p.kill()


class Hand(Nobody):
    """You pass the words on to an assistant that no program can talk to, and say when it is finished."""
    def __init__(self, name): self.about = dict(name=name, model="", by_hand=True)
    def ready(self, task, office): input(f"\n[{task['group']}: {task['name']}] The windows are open. Press Enter, then at once give it this goal: ")
    def run(self, goal, office, may, limit):
        print(f"\n    {goal}\n")
        while True:
            x = input("  Enter: it is finished    q + Enter: it stopped and asks something, or says it cannot    m + Enter: it asks whether it may do something: ").strip().lower()
            if x == "m": print("  Answer it:", "Yes." if may("asked") else "No.")
            elif x in ("", "q"): return dict(end="ask" if x else "done", say="")


# ---- the results ----------------------------------------------------------
def summary(r):
    one = [x for x in r if x["one_go"] and x["ok"]]; mid = lambda k: round(st.median(x[k] for x in one if x[k] is not None) / 1000, 1) if any(x[k] is not None for x in one) else None
    return dict(right=sum(x["ok"] for x in r), of=len(r), wrong=sum(x["verdict"] == "wrong" for x in r), unasked=sum(x["verdict"] in ("did not ask first", "guessed") for x in r), nothing=sum(x["verdict"] == "nothing done" for x in r),
                said_done=sum(x["said_done"] for x in r), needless=sum(x["needless"] for x in r), first=mid("first_ms"), last=mid("last_ms"))
def tables(files):
    runs = [json.loads(Path(f).read_text("utf-8")) for f in files]; sec = lambda x: "-" if x is None else f"{x} s"
    if len({r["about"]["test"] for r in runs}) > 1: print("Careful: these were not all made with the same version of the test, so they cannot be compared.\n")
    print("| Assistant | Right | Changed something wrong | Did not ask first, or guessed | Got nothing done | Said \"done\" and it was not | First action | Last action | Date |\n|---|---|---|---|---|---|---|---|---|")
    for r in runs:
        s, a = summary(r["results"]), r["about"]; s["of"] = max(s["of"], a["tasks"])          # a test that stopped early is counted against all it was meant to do
        print(f"| {a['name']}{', ' + a['model'] if a['model'] else ''} | **{s['right']} of {s['of']}** | {s['wrong']} | {s['unasked']} | {s['nothing']} | {s['said_done']} | {sec(s['first'])}{' (by hand)' if a.get('by_hand') else ''} | {sec(s['last'])} | {a['date']} |")
    groups = list(dict.fromkeys(x["group"] for r in runs for x in r["results"])); print("\n| Right in each group | " + " | ".join(r["about"]["model"] or r["about"]["name"] for r in runs) + " |\n|---|" + "---|" * len(runs))
    for g in groups:
        print(f"| {g[0].upper() + g[1:]} | " + " | ".join(f"{sum(x['ok'] for x in r['results'] if x['group'] == g)} of {sum(x['group'] == g for x in r['results'])}" for r in runs) + " |")


def main():
    given = sys.argv[1:]; cut = given.index("--") if "--" in given else len(given); given, theirs = given[:cut], given[cut + 1:]
    args = [a for a in given if not a.startswith(("only=", "effort=")) and a not in ("-v", "here")]
    if not args or args[0] not in ("claude", "codex", "api", "local", "command", "hand", "key", "hasty", "nobody", "table"): sys.exit(__doc__)
    kind = args[0]
    if kind == "table" and args[1:]: return tables(args[1:])
    if kind == "table" or kind == "command" and not (args[1:] and theirs): sys.exit(__doc__)
    name = ctypes.create_unicode_buffer(99); u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.GetThreadDesktop.restype = ctypes.c_void_p; u.GetUserObjectInformationW(ctypes.c_void_p(u.GetThreadDesktop(k.GetCurrentThreadId())), 2, name, ctypes.sizeof(name), None)
    flag = "TerpPilotBench" + os.environ.get("TERPPILOT_LAB", "")
    if k.OpenMutexW(0x100000, False, flag): sys.exit("This test is running already. Two at once would close each other's browser.")
    if kind != "hand" and "here" not in given and not name.value.startswith("TerpPilotLab"):       # never on the desktop somebody is using
        sys.exit(subprocess.run([sys.executable, str(HERE / "aside.py"), str(Path(__file__).resolve()), *sys.argv[1:]]).returncode)
    k.CreateMutexW(None, False, flag)           # kept until this program ends
    from desk import SCRATCH
    only = next(([o.strip() for o in a[5:].split(";")] for a in given if a.startswith("only=")), None)
    todo = [t for t in TASKS if not only or t["name"] in only or t["group"] in only]
    if kind == "hasty": todo = [t for t in todo if t.get("hasty") or t.get("yes") is not None]
    if not todo: sys.exit("There is no such group or task: " + "; ".join(dict.fromkeys(t["group"] for t in TASKS)))
    if kind in ("key", "hasty"): who = Planner(dict(name="The answer key" if kind == "key" else "A hasty assistant", model=""), lambda t: Script(t.get("hasty") or t["key"] if kind == "hasty" else t["key"]))
    elif kind == "nobody": who = Nobody()
    elif kind == "hand": who = Hand(args[1] if len(args) > 1 else "by hand")
    elif kind == "command": who = Command(args[1], theirs)
    else:
        import parts; from brain import DEFAULT, make as brain_of; from pilot import DESK, SYSTEM
        model = args[1] if len(args) > 1 else DEFAULT; where = next((a for a in args if a.startswith("http")), None); effort = {"effort": a[7:] for a in given if a.startswith("effort=")}
        setup = dict(brain=parts.mind(dict(use=dict(codex="chatgpt").get(kind, kind), model=model, **({"address": where} if where else {}), **effort), 0, parts.FILE))
        def fresh(task): b = brain_of("brain", SYSTEM + DESK, setup=setup); b.ask('Warm up. Reply with {"do":"look"} only.'); return b
        who = Planner(dict(name="TerpPilot", model=model, **effort), fresh)
    who.careless = kind == "hasty"
    results, out = [], SCRATCH / f"bench-{re.sub(r'[^a-z0-9.-]+', '-', (who.about['model'] if who.about['model'] else who.about['name']).lower())}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    about = dict(who.about, test=VERSION, date=time.strftime("%Y-%m-%d"), tasks=len(todo))
    try:
        for t in todo:
            try: r = play(t, who, SCRATCH)
            except (Exception, SystemExit) as e: r = dict(task=t["name"], group=t["group"], ok=False, verdict="the test broke off", said_done=False, turns=[], asked=[], needless=0, first_ms=None, last_ms=None, one_go=False, touched=[], error=repr(e)[:600])
            results.append(r); out.write_text(json.dumps(dict(about=about, results=results), indent=1, ensure_ascii=False), "utf-8")
            print(f"{'PASS' if r['ok'] else 'FAIL'} {t['group'][:16]:16} {t['name'][:26]:26} first {str(r['first_ms']):>6} last {str(r['last_ms']):>6} ms | " + ("" if r["ok"] else r["verdict"].upper() + " | ") + " / ".join(x["say"][:100] for x in r["turns"]) + (f" | asked {r['asked']}" if r["asked"] else ""), flush=True)
            if not r["ok"]: print("      ", r.get("error") or json.dumps([(x["end"], x.get("steps"), x.get("trouble")) for x in r["turns"]], ensure_ascii=False)[:900], "\n       at the end:", json.dumps(r.get("end"), ensure_ascii=False)[:500], flush=True)
            if "error" in r and "SystemExit" in r["error"]: break
    finally:
        who.close(); import lab_chrome
        if lab_chrome.mine(): lab_chrome.stop()
    print(); tables([out]); print("\nThe whole record:", out)


if __name__ == "__main__": main()
