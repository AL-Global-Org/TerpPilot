"""What an agent really did, for the one that takes over and for the one that checks it.

It is read from the agent's folder, from git and from test runs, never from what the agent says about itself. Nothing is changed there.
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

import pc

NOWINDOW, EMPTY = 0x08000000, "4b825dc642cb6eb9a060e54bf8d69288fbee4904"        # git's name for a folder with nothing in it
SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache"}
FILE = re.compile(r"(?<![\w/\\.:-])(?:[\w.-]+[\\/])*[\w-][\w.-]*\.(?:py|pyw|js|jsx|ts|tsx|mjs|cjs|html|css|scss|json|toml|ya?ml|md|txt|csv|sql|rs|go|java|kt|cs|c|h|cpp|hpp|lua|luau|rb|php|sh|ps1|bat|ini|cfg|xml|svg)\b(?![\\/])")


def git(folder, *what):
    """What git says, or None where there is no git. It never waits for its lock: the agent may be at work in there."""
    env = dict({k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-c", "log.showSignature=false", *what], cwd=folder, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=20, creationflags=NOWINDOW)
    except subprocess.TimeoutExpired:
        raise pc.Trouble(f"git took too long in {folder}")
    except OSError:
        return None
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def home(name, extra, named=""):
    """The folder a chat works in: the one he says, or the one its app has written down for it."""
    import workers
    if not named and not re.match(r"[A-Za-z]:[\\/]", str(extra or "")):
        raise pc.Trouble(f"I do not know in which folder {name} works. Tell me the folder")
    path = workers.place(named or extra)
    try:
        return workers.place(git(path, "rev-parse", "--show-toplevel").strip())
    except (AttributeError, pc.Trouble):            # no git, or all of his own folder is one
        return path


def changes(folder, since):
    """What is different there since then: dict(files={name: how}, before=how many files were changed already, git, base, branch, commits)."""
    folder = Path(folder)
    if git(folder, "rev-parse", "--git-dir") is None:
        return dict(files=touched(folder, since), before=0, git=False, base="", branch="", commits=[])
    names = lambda *a: [x for x in (git(folder, *a) or "").split("\0") if x and not SKIP & set(x.split("/")[:-1])]
    head = (git(folder, "rev-parse", "--verify", "-q", "HEAD") or "").strip()
    base = head and (git(folder, "rev-list", "-1", f"--before={time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(since))}", "HEAD") or "").strip() or EMPTY
    diff = "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--relative", "-z"
    kept = set(names(*diff, "--name-only", base, head)) if head and base != head else set()
    new, files, before = set(names(*diff, "--name-only", "--diff-filter=A", base)), {}, 0
    rows = [x.split("\t", 2) for x in names(*diff, "--numstat", base)] + [["", "", n] for n in names("ls-files", "--others", "--exclude-standard", "-z")]
    for plus, minus, n in rows:
        path = folder / n
        at = stamp(path) or next((s for p in path.parents if (s := stamp(p))), 0)        # one that is gone: its folder knows when
        if n not in kept and at < since - 2:
            before += 1                             # his, or another agent's, from before this one began
        else:
            files[n] = "deleted" if not os.path.lexists(path) else f"new{lines(path)}" if not plus or n in new else f"+{plus} -{minus}" if plus != "-" else "changed"
    subjects = (git(folder, "log", "-20", "--format=%s", head if base == EMPTY else f"{base}..HEAD") or "").splitlines() if head and base != head else []
    return dict(files=files, before=before, git=True, base=base, branch=(git(folder, "branch", "--show-current") or "").strip(), commits=subjects)


def stamp(path):
    try:
        return path.stat().st_mtime
    except OSError:
        return 0


def lines(path):
    try:
        data = path.read_bytes() if path.stat().st_size < 1_000_000 else b"\0"
    except OSError:
        return ""
    return "" if b"\0" in data else f", {(n := len(data.splitlines()))} line{'s' * (n != 1)}"


def touched(folder, since):
    """The same for a folder without git: which files were written since."""
    out, seen = {}, 0
    for at, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            path, seen = Path(at, f), seen + 1
            try:
                s = path.stat()
            except OSError:
                continue
            if s.st_mtime >= since - 2:
                out[path.relative_to(folder).as_posix()] = "new" + lines(path) if s.st_ctime >= since - 2 else "changed"
        if seen > 50_000:
            raise pc.Trouble(f"{folder} has too many files to look through without git")
    return out


def listed(did, most=12):
    """The changed files, the biggest changes first."""
    size = lambda how: sum(map(int, re.findall(r"\d+", how)))
    rows = sorted(did["files"].items(), key=lambda x: -size(x[1]))
    return "\n".join([f"- {n} ({how})" for n, how in rows[:most]] + ([f"- and {len(rows) - most} more files"] if len(rows) > most else []))


def absent(text, folder, did):
    """An agent can name a file that it never wrote. That is marked, once."""
    if not did["git"]:
        return text
    there = {Path(n).name.lower() for n in [*(git(folder, "ls-files", "-z") or "").split("\0"), *did["files"]] if n}

    def mark(m):
        name = Path(m[0]).name.lower()
        if name in there or (Path(folder) / m[0]).exists():
            return m[0]
        there.add(name)
        return f"{m[0]} (not in the folder)"
    return FILE.sub(mark, text)


# ---- test runs ----------------------------------------------------------------
MISSING = re.compile(r"(?:No module named|Cannot find (?:module|package)) ['\"]([^'\"\n]+)")
COUNT = r"(\d+) (failed|passed|errors?|failures?)"


def tally(text):
    """(how many failed, how many ran, the names of those that failed) from what a test program printed, or None."""
    text = re.sub(r"\x1b\[[\d;]*m", "", str(text))
    last = lambda pattern: next(iter(re.findall(pattern, text, re.M)[-1:]), None)
    named = lambda pattern: list(dict.fromkeys(x.strip() for x in re.findall(pattern, text, re.M)))
    add = lambda line: (sum(int(n) for n, w in re.findall(COUNT, line) if w != "passed"), sum(int(n) for n, _ in re.findall(COUNT, line)))
    if line := last(r"^=*[ \t]*((?:\d+ [a-z]+(?:, )?)+) in [\d.]+s"):                                       # pytest
        return *add(line), [re.split(r"::|/", x)[-1] for x in named(r"^(?:FAILED|ERROR) (.+?)(?: - .*)?$")]
    if ran := last(r"^Ran (\d+) tests? in"):                                                              # unittest
        bad = last(r"^FAILED \((.*)\)") or ""
        return sum(map(int, re.findall(r"(?:failures|errors)=(\d+)", bad))), int(ran), named(r"^(?:FAIL|ERROR): (\S+)")
    if ran := last(r"^\S tests (\d+)$"):                                                              # node --test
        bad = [re.sub(r" \([\d.]+m?s\)$", "", x) for x in named(r"^[ \t]*(?:not ok \d+ - |\u2716 )(.+)")]
        return int(last(r"^\S fail (\d+)$") or 0), int(ran), [x for x in dict.fromkeys(bad) if x != "failing tests:"]
    if line := last(r"^[ \t]*Tests:?\s+((?:\d+ \w+(?:, | \| )?)+)"):                                         # jest, vitest
        return *add(line), named(r"^[ \t]*(?:\u25cf|FAIL .*? >) (.+)")
    if rows := re.findall(r"^test result: \w+\. (\d+) passed; (\d+) failed", text, re.M):                 # cargo
        bad = sum(int(b) for _, b in rows)
        return bad, bad + sum(int(a) for a, _ in rows), named(r"^test (\S+) \.\.\. FAILED")
    return None


def counted(t):
    failed, ran, names = t
    if not ran:
        return "No tests were found."
    if not failed:
        return "All " + f"{ran} tests pass." if ran > 1 else "The one test passes."
    which = " and ".join(names[:3]) if len(names) < 3 else f"{', '.join(names[:2])} and {names[2] if len(names) == 3 else f'{len(names) - 2} more'}"
    return (f"{failed} of {ran} tests fail{'s' * (failed == 1)}" if ran > 1 else "The one test fails") + (f": {which}." if names else ".")


def verdict(runs):
    """What the test runs [(command, exit code, output)] of a checker come to. Only runs on a copy of the project count, and the fullest one of them."""
    runs = [r for r in runs if re.search(r"\bin[\\/]", r[0])]
    got = [(t, code, out) for _, code, out in runs if (t := tally(out)) and t[1]]
    whole = [x for x in got if not MISSING.search(x[2])] or got
    if whole:
        t, code, out = max(whole, key=lambda x: (x[0][1], x[0][0]))
        lost = MISSING.search(out)
        return counted(t) + (f" {lost[1]} is missing there." if t[0] and lost else " But the test program ended with an error." if not t[0] and code else "")
    if lost := next((m for _, _, out in runs if (m := MISSING.search(out))), None):
        return f"The tests could not run: {lost[1]} is missing."
    return "The tests did not finish in time." if any(code is None for _, code, _ in runs) else "No tests ran."


# ---- what a checker gets -------------------------------------------------------
def order(x):
    """The facts for a worker that only checks, fresh from git, and every changed line in a file in its folder."""
    import workers
    folder, about = x.named, x.looks
    if not folder:
        raise pc.Trouble("the folder it was to check is not there any more")
    did = changes(folder, about["since"])
    about["seen"] = {n: stamp(folder / n) for n in did["files"]}         # as long as this holds, its test run does
    if did["git"]:
        names = (git(folder, "diff", "--no-ext-diff", "--no-renames", "--relative", "-z", "--name-only", did["base"]) or "").split("\0")
        hidden = [f":(exclude,literal){n}" for n in names if n and workers.private(folder / n)]          # also those he changed himself, before
        diff = git(folder, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--relative", did["base"], "--", ".", *hidden) or ""
        (x.own / "changes.diff").write_text(diff[:400_000] + "\n(cut off here)" * (len(diff) > 400_000), "utf-8")
    quote = lambda text: json.dumps(text, ensure_ascii=False)
    return f"""You check the finished work of another agent. Change nothing in {folder}: there you can only read.
Changed there since {time.strftime('%A %H:%M', time.localtime(about['since']))}, from {'git' if did['git'] else 'the dates of the files'}:
{listed(did, 60) or '- nothing'}
{f"changes.diff in your folder has the changed lines{'. Files in it that are not on this list were changed before that: leave them out' if did['before'] else ''}. " if did['git'] else ''}Read new files in the folder itself.
What it was asked for, the newest last: {quote(about['asked'])}
What it says it did, a claim and no fact: {quote(about['claim'])}
1. Read the changes. Is it what was asked for? Is something broken, left out, or not what it claims?
2. Run the project's own tests, all of them, on a copy: run with use=[{quote(str(folder))}] and a command that starts with cd "in\\{folder.name}" && ... There is python -m pytest -q, python -m unittest and node --test; no npm. If they need packages, add the project's node_modules folder to use. Never mend the copy, and write no tests of your own in place of missing ones.
At the end `say` is the most important thing you found in the changes, and whether the claim holds. Do not say how many tests pass or fail: that is taken from your run and put in front. In `details` what you found, with file and line.
"""
