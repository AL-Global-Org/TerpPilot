"""The local ears against room noise and longer talk. Computer-made clips from files; no microphone.    python lab/ears_test.py"""
from here import LAB, ROOT, SCRATCH
import sys, time, wave; sys.path.insert(0, ROOT); sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
import numpy as np
import ears, reflex, words
CLIPS = Path(LAB + "/voice/clips")
want = dict(home="go to home", xtab="open the twitter tab", tube="open up youtube from chrome", stop="stop", yes="yes do it", no="no leave it", other="open the calculator", quiet="turn the volume down to 30", timer="set a timer for 8 seconds for the pasta")


def clip(name):
    with wave.open(str(CLIPS / f"{name}.wav")) as f: a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    loud = np.where(np.abs(a) > .01)[0]; return a[loud[0]:loud[-1]]


model, rng, bad = ears.load(), np.random.default_rng(1), 0
for label, noise, gain in (("quiet room", .0005, 1), ("fan", .004, 1), ("fan, speaking softly", .004, .3), ("loud room", .015, 1)):
    got, right = [], 0; e = ears.Ears(lambda text, began, ended: got.append((text, time.perf_counter() - ended)), model); time.sleep(.05); late = []
    for name, said in want.items():
        got.clear(); a = np.concatenate((np.zeros(16000), clip(name) * gain, np.zeros(9600))).astype(np.float32); a += rng.normal(0, noise, len(a)).astype(np.float32)
        for i in range(0, len(a), 512): e.feed((np.clip(a[i:i + 512], -1, 1) * 32767).astype(np.int16).tobytes()); time.sleep(.012)
        time.sleep(.25); text = " ".join(" ".join(words.clean(g[0])) for g in got); ok = text == said; right += ok; 
        if not ok: print("    ", label, "|", name, "->", [g[0] for g in got])
    print(f"{label:22} {right}/{len(want)}"); bad += right < len(want) and label != "loud room"
    got.clear(); a = rng.normal(0, noise * 4, 16000 * 6).astype(np.float32)          # only noise, four times as loud, coming up out of nowhere
    for i in range(0, len(a), 512): e.feed((np.clip(a[i:i + 512], -1, 1) * 32767).astype(np.int16).tobytes()); time.sleep(.001)
    time.sleep(.3); acted = [g[0] for g in got if reflex.shaped(g[0]) or words.has_order(g[0]) or words.is_stop(g[0])]; bad += bool(acted); print("      noise alone:", [g[0] for g in got], "acted on:", acted)
print("good" if not bad else "not good"); sys.exit(bool(bad))
