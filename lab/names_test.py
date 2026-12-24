"""Names, products and numbers, heard with and without knowing what is on the screen. Computer-made speech from files; no microphone.

    python lab/names_test.py [large|small|tiny] [cpu] [show] [crowd] [tune|new|plain|other|newother]      the sentences are in lab/voice/names.txt
"""
from here import LAB, ROOT, SCRATCH
import re, statistics, subprocess, sys, time, wave
from pathlib import Path
sys.path.insert(0, ROOT); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import ears, likely, words
OUT = Path(SCRATCH + "/names")
SAME = [(r"\bdr\.? (?=\w)", "doctor "), (r"\$(\d+)(?!\d|\.\d)", r"\1 dollars"), (r"(\d):(\d\d)", r"\1 \2"), (r"(\d)(?:st|nd|rd|th)\b", r"\1"), (r"\bok\b", "okay"), (r"-", " "), (r"['’]s\b", "s"), (r"o'clock|:00\b", "")]


def sentences():
    out, kind, seen = [], "", []
    for line in Path(ROOT + "/lab/voice/names.txt").read_text("utf-8").splitlines():
        if line.startswith("=="):
            kind, *seen = [x.strip() for x in line[2:].split(" | ")]
        elif line and line[0] != "#":
            out.append((f"{kind}{len(out):03}", kind, line, seen))
    return out


def clips(all_):
    """Two voices, each sentence once by each. Made again only when a sentence has changed."""
    for voice in ("David", "Zira"):
        at = OUT / voice; at.mkdir(parents=True, exist_ok=True); rows = "\n".join(f"{n}\t{t}" for n, _, t, _ in all_); listed = at / "lines.txt"
        if not listed.exists() or listed.read_text("utf-8") != rows:
            fresh = at / "new.txt"; fresh.write_text(rows, "utf-8")
            subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ROOT + "/lab/voice/say.ps1", "-Out", str(at), "-Lines", str(fresh), "-Voice", voice], check=True)
            fresh.replace(listed)
        for name, kind, text, seen in all_:
            with wave.open(str(at / f"{name}.wav")) as f: a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
            loud = np.where(np.abs(a) > .01)[0]
            yield voice, name, kind, text, seen, np.concatenate((np.zeros(4000, np.float32), a[loud[0]:loud[-1]], np.zeros(2000, np.float32)))


def even(text):
    for wrong, right in SAME: text = re.sub(wrong, right, text.casefold().replace("’", "'"))
    return words.numbers(text)


def misses(said, got):
    """How many words are wrong, left out or added. "Alphacalls" for "alpha calls" is right."""
    a, b = even(said), even(got)
    if "".join(a) == "".join(b): return 0
    old = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1): new.append(min(old[j] + 1, new[j - 1] + 1, old[j - 1] + (x != y)))
        old = new
    return old[-1]


def main():
    use = next((a for a in sys.argv[1:] if a in ears.MODELS), "large"); device = "cpu" if "cpu" in sys.argv else "auto"; only = [a for a in sys.argv[1:] if a in ("tune", "new", "plain", "other", "newother")]
    model, rng = ears.load(use, device), np.random.default_rng(7); print("model", use, model.model.device)
    every = [x for x in clips(sentences()) if not only or x[2] in only]
    if "crowd" in sys.argv:                     # everything that is on any of these screens, on one screen
        every = [(*x[:4], [s for seen in dict.fromkeys(tuple(y[4]) for y in every) for s in seen], x[5]) for x in every]
    ways = {"without": lambda a, seen: ears.read(model, a), "with": lambda a, seen: ears.read(model, a, likely.Likely(seen))}
    total, alone, whole = {}, [], likely.Likely.mend

    def timed(self, *what):                     # what the names cost, apart from the hearing itself
        t = time.perf_counter(); got = whole(self, *what); alone.append(1000 * (time.perf_counter() - t)); return got
    likely.Likely.mend = timed
    for room, noise in (("quiet", .0005), ("fan", .006)):
        for voice, name, kind, text, seen, a in every:
            a = (a * .5 + rng.normal(0, noise, len(a))).astype(np.float32); row = {}
            for way, hear in ways.items():
                t = time.perf_counter(); got = hear(a, seen); took = 1000 * (time.perf_counter() - t); n = misses(text, got)
                s = total.setdefault((kind, way), [0, 0, 0, 0, []]); s[0] += len(even(text)); s[1] += min(n, len(even(text))); s[2] += 1; s[3] += n == 0; s[4].append(took); row[way] = (n, got)
            if "show" in sys.argv and any(n for n, _ in row.values()): print(f"  {room} {voice} | {text} -> " + " || ".join(f"{n} {g}" for n, g in row.values()))
    for (kind, way), (n, bad, many, right, took) in sorted(total.items()):
        print(f"{kind:6} {way:8} words right {100 * (n - bad) / n:5.1f}%  ({n - bad} of {n})   sentences {right} of {many}   middle {statistics.median(took):.0f} ms, slowest {max(took):.0f}")
    alone.sort(); print(f"the names alone took {statistics.median(alone):.1f} ms in the middle, {alone[9 * len(alone) // 10]:.1f} ms or less in nine of ten")


if __name__ == "__main__":
    main()
