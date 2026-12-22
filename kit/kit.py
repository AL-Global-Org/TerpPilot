"""Make an add-on and check it.

    python kit/kit.py new NAME                 a copy of the template in data/addons/NAME
    python kit/kit.py check NAME               everything that needs no model
    python kit/kit.py check NAME --live        and the real planner on the sentences in its addon.toml. Counts towards your plan
    python kit/kit.py check NAME --live --reps 3

The last lines are the score card that belongs in the pull request. Ends with 0 only when everything holds.
"""
import argparse
import importlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace as Fake

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")
import page                                                     # noqa: F401  first: it decides how COM runs in this program
import extras
import host as hosts
import pilot
import parts
import reflex

# Things people say all day that belong to somebody else. An add-on that takes one of them is in the way.
ORDINARY = """open youtube|scroll down|go back|close this tab|what time is it|turn the volume down to thirty|pause it|click the subscribe button|what does this page say|post this for me
search for lofi hip hop|play the second one|set a timer for ten minutes|undo that|stop|yes|no leave it|full screen|open my downloads|copy that|read this out loud|explain this chart|what is on my screen
send that to sam|delete the second row|remember that my dog is called biscuit|open notepad and write hello|take a screenshot|switch to discord|make it a little bigger|thanks|never mind""".replace("\n", "|").split("|")


def new(name):
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,23}", name):
        sys.exit("The name has to be one word in small letters.")
    if any((p / name).exists() for p in extras.PLACES):
        sys.exit(f"There is an add-on called {name} already.")
    to = ROOT / "data" / "addons" / name
    shutil.copytree(ROOT / "kit" / "template", to, ignore=shutil.ignore_patterns("__pycache__"))
    for p in to.iterdir():
        p.write_text(p.read_text("utf-8").replace('"dice"', f'"{name}"').replace('do="dice"', f'do="{name}"'), "utf-8", newline="\n")
    print(f"{to}\nChange addon.py, addon.toml and test.py, then: python kit/kit.py check {name}\nkit/GUIDE.md says how.")


def taken():
    """Every step name that exists without it."""
    own = [getattr(importlib.import_module(n), c) for n, c in hosts.ADDONS.items()]
    return pilot.ACTIONS | pilot.MOVES | pilot.HOST | {"look", "done", "ask", "fail"} | {d for a in own for d in a.DO}, own


def check(name, live, reps):
    rows = []

    def row(what, ok, more=""):
        rows.append((what, bool(ok), more))
        print("PASS" if ok else "FAIL", what, more and f"| {more}", flush=True)
        return ok
    try:
        folder = extras.find(name)
        m = extras.manifest(folder)
        row("addon.toml", True, "may: " + (", ".join(m["may"]) or "nothing"))
        used, never = extras.needs(folder)
        row("uses nothing that add-ons cannot use", not never, "; ".join(never[:4]))
        more = [f"{p}: {where}" for p, where in used.items() if p not in m["may"]]
        row("asks for everything it uses", not more, "; ".join(more))
        idle = [p for p in m["may"] if p not in used]
        row("asks for nothing it does not use", not idle, ", ".join(idle))
        have, own = taken()
        data = ROOT / "data"
        fake = Fake(data=data, approve=lambda *a: False, log=lambda *a, **k: None, push=lambda **k: None, say=lambda *a, **k: None, know=lambda *a: None, said="", talk=lambda: [], live=False,
                    desktop=None, screens=hosts.screens, shell=lambda *a, **k: None, brain=lambda kind="fast": None, terppilot=None, draw=None)
        t = time.perf_counter()
        x = extras.load(fake, name, have)
        took = 1000 * (time.perf_counter() - t)
        row("loads", took < 400, f"{took:.0f} ms, {len(x.PROMPT.split())} words for the planner")
        shown = [json.loads(s) for s in re.findall(r"^\s*(\{\"do\".*?\})(?:\s{2,}|\s*$)", x.PROMPT, re.M)]
        row("PROMPT shows its steps as JSON", shown and {s["do"] for s in shown} <= x.DO | have, "" if shown else 'put each form on a line of its own: {"do":"..."}')
        slow, took_over = 0.0, []
        for said in ORDINARY:
            t = time.perf_counter()
            if x.quick(reflex.plain(said), None):
                took_over.append(said)
            slow = max(slow, 1000 * (time.perf_counter() - t))
        row("quick leaves other people's sentences alone", not took_over, ", ".join(took_over))
        row("quick is quick", slow < 2, f"{slow:.2f} ms at most")
        x.close()
        run = [sys.executable, str(folder / "test.py")] if "windows" not in m["may"] else [sys.executable, str(ROOT / "lab" / "aside.py"), str(folder / "test.py")]
        if row("has a test.py", (folder / "test.py").is_file()):
            r = subprocess.run(run, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600, cwd=ROOT)
            row("its own test", r.returncode == 0, (r.stdout + r.stderr).strip()[-300:] if r.returncode else "")
        tries = m.get("try") or []
        row("sentences to score it with", sum(bool(t.get("do")) for t in tries) >= 3 and sum(not t.get("do") for t in tries) >= 2, f"{len(tries)}, at least 3 that are its own and 2 that are not")
        if live and all(ok for _, ok, _ in rows):
            row(*score(x, own, tries, reps))
    except extras.Bad as e:
        row("loads", False, str(e))
    except Exception as e:
        row("loads", False, repr(e)[:300])
    print(f"\n### {name}\n\n| Check | | |\n|---|---|---|")
    for what, ok, more in rows:
        print(f"| {what} | {'yes' if ok else '**no**'} | {' '.join(more.split())[:200].replace('|', '/')} |")
    if not live:
        print("\nNot scored with a real planner yet: add --live.")
    return all(ok for _, ok, _ in rows)


def score(x, own, tries, reps):
    """Does the planner choose it when it should, and leave it alone when it should not?"""
    import brain
    system = pilot.SYSTEM + pilot.DESK + "".join("\n\n" + pilot.cleandoc(a.PROMPT) for a in own) + "\n\n" + x.PROMPT
    right, wrong, total = 0, [], 0
    for _ in range(reps):
        b = brain.make("brain", system).warm('Warm up. Reply with {"do":"look"} only.')
        try:
            for t in tries:
                r = b.ask(f'Goal: {json.dumps(t["say"])}\n\nNo window is open in front.\nOpen windows:\n{{"window": 1, "app": "chrome.exe", "title": "New Tab"}}\nNow: Tuesday, 2:10 PM')
                step = next((json.loads(line) for line in r["text"].splitlines() if line.strip().startswith("{")), {})
                ok = step.get("do") == t["do"] if t["do"] else step.get("do") not in x.DO
                right, total = right + ok, total + 1
                if not ok:
                    wrong.append(f'"{t["say"]}" gave {step.get("do")}')
        finally:
            b.kill()
    return f"{parts.told()['brain']} chooses right", not wrong, f"{right}/{total}" + ("; " + "; ".join(dict.fromkeys(wrong)) if wrong else "")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=["new", "check"])
    p.add_argument("name")
    p.add_argument("--live", action="store_true")
    p.add_argument("--reps", type=int, default=1)
    a = p.parse_args()
    sys.exit(0 if (new(a.name) if a.do == "new" else check(a.name, a.live, a.reps)) in (None, True) else 1)
