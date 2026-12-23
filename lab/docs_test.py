"""The guides: every link leads somewhere, the short commands in them are short commands, the scores agree. No window, no model, no internet.

    python lab/docs_test.py
"""
import re
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "release" / "public"        # before the export the guides lie in two places, afterwards in one
PLACES = [PUBLIC, ROOT] if PUBLIC.is_dir() else [ROOT]
sys.path[:0] = [str(ROOT / "src" if (ROOT / "src").is_dir() else ROOT)]; sys.stdout.reconfigure(encoding="utf-8")
import reflex, words

MADE = {"requirements.txt", "lab/requirements.txt", "src"}                 # the export writes these
# Written for people who build TerpPilot itself. They do not go out
INSIDE = {"docs/CONTRACT.md", "docs/CAPABILITIES.md"}
bad = []


def find(name):
    """A path as it will be in the public repository."""
    flat = name.removeprefix("src/")
    return next((p for at in PLACES for p in (at / name, at / flat) if p.exists()), None)


def pages():
    names = {p.relative_to(at).as_posix() for at in PLACES for pattern in ("*.md", "docs/*.md", "kit/*.md") for p in at.glob(pattern)}
    return {n: find(n).read_text("utf-8") for n in sorted(names - INSIDE)}


def anchors(text):
    """The names GitHub gives the headings."""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return {re.sub(r"[^\w\- ]", "", re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", h).strip().lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}


PAGES = pages()
links = 0
for name, text in PAGES.items():
    plain = re.sub(r"```.*?```", "", text, flags=re.S)
    for to in re.findall(r"\]\(([^)\s]+)\)", plain) + re.findall(r'(?:href|src)="([^"]+)"', plain) + re.findall(r"^\[\w+\]: (\S+)", plain, re.M):
        links += 1
        if re.match(r"https?:", to):
            continue
        path, _, spot = to.partition("#")
        parts = [] if not path else list(Path(name).parent.parts)
        for part in Path(path).parts:
            parts = parts[:-1] if part == ".." else parts + [part]
        there = "/".join(parts) if path else name
        if there not in MADE and not find(there):
            bad.append((name, "links to", to, "which is not there"))
        elif spot and spot not in anchors(PAGES.get(there, "")):
            bad.append((name, "links to", to, "but there is no such heading"))
    for used in set(re.findall(r"^\[[^]]+\]\[(\w+)\]|\]\[(\w+)\]", plain, re.M)):
        if not re.search(rf"^\[{used[0] or used[1]}\]: ", plain, re.M):
            bad.append((name, "has no address for", used))
    if odd := re.findall(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2014]", text):
        bad.append((name, "has", odd))
    # the form that virus scanners stop may be named, but never stand there to be copied
    if re.search(r"^\s*powershell .*-Command.*\biex\b", text, re.M | re.I):
        bad.append((name, "shows the install line in the form that scanners stop"))


# ---- "at once, without an AI model" has to be true ----
class Page:
    """YouTube's results, or a page like X, with some tabs open."""
    at = dict(window_id=1)
    tabs = [dict(id=20, label="Home / X", selected=True, role="TabItem"), dict(id=21, label="lofi - YouTube", selected=False, role="TabItem")]
    def __init__(self, url, *body):
        self.url, self.body = url, [dict(id=i, role=role, label=label, value=value, web=True, enabled=True, selected=None) for i, (role, label, value) in enumerate(body, 1)]
    def tap(self): pass


class Desktop:
    seen = {}
    def has(self, name): return name in ("discord", "calculator")
    def running(self, name): return dict(window_id=77, id=77) if name in ("discord", "calculator") else None
    def elsewhere(self, pick, here=None): return None


X = Page("https://x.com/home", ("TabItem", "For you", None), ("Hyperlink", "Notifications (3 unread)", None), ("Edit", "Search query", None))
VIDEOS = Page("https://www.youtube.com/results?search_query=lofi", *(("Hyperlink", f"Lofi mix number {i}", f"https://www.youtube.com/watch?v=abcdefgh{i}") for i in range(4)))


def at_once(said):
    return any(reflex.find(said, page, desktop=Desktop()) for page in (X, VIDEOS))


table = PAGES["docs/COMMANDS.md"].split("## At once")[1].split("\n## ")[0]
said = [s for row in table.splitlines() if row.startswith("| ") for s in re.findall(r'"([^"]+)"', row.split(" Then ")[0])]
bad += [("docs/COMMANDS.md", repr(s), "is said to work without a model, and does not") for s in said if not at_once(s)]
for s, mode in {"Quiet mode.": "hush", "You can talk again": "loud", "Hold on a second.": "hold", "I'm back": "back", "Type everything I say.": "dictate"}.items():
    if s not in PAGES["docs/COMMANDS.md"] or words.mode(s) != mode:
        bad.append(("docs/COMMANDS.md", s, "should be", mode))

# ---- scores stand in two places, and only there ----
scored = {n for n, t in PAGES.items() if re.search(r"\b\d+ of \d+\b", t)}
bad += [(n, "has scores. They belong in README.md and docs/MODELS.md") for n in sorted(scored - {"README.md", "docs/MODELS.md"})]

for b in bad:
    print("WRONG", *b)
print(f"{len(PAGES)} pages, {links} links, {len(said)} short commands: {'all right' if not bad else f'{len(bad)} wrong'}"); sys.exit(bool(bad))
