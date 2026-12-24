"""40 made-up files into the bin and out again, many times: what goes wrong, and with which error. SRC ROUNDS"""
import os, sys, time, collections
from pathlib import Path
sys.path.insert(0, sys.argv[1]); os.environ["TERPPILOT_LAB"] = "x"
import system
D = Path(sys.argv[3] if len(sys.argv) > 3 else "files").resolve(); D.mkdir(exist_ok=True); wrong = collections.Counter(); slow = 0
came = system.came_from
def watched(note):
    try: return came(note)
    except OSError as e: wrong[f"note: {type(e).__name__} {e.winerror}"] += 1; raise
system.came_from = watched; move = os.rename
def moves(a, b):
    try: return move(a, b)
    except OSError as e: wrong[f"move: {type(e).__name__} {e.winerror}"] += 1; raise
os.rename = moves; lost = 0
for n in range(int(sys.argv[2])):
    paths = [str(D / f"made up {i}.txt") for i in range(40)]
    for i, p in enumerate(paths): Path(p).write_bytes(os.urandom(3000 + i))
    notes = {}
    try: system.recycle(*paths, notes=notes)
    except system.Trouble as e: wrong[f"recycle: {e}"] += 1
    wrong["without a note"] += sum(p not in notes for p in paths)
    for p in reversed(paths):
        try: ok = system.unbin(p, system.binned(p, notes.get(p)))
        except OSError: ok = False
        if not ok:
            lost += 1; time.sleep(.5)
            again = system.binned(p, notes.get(p)); wrong["half a second later it is there"] += bool(again)
            again and system.unbin(p, again)
    wrong["never came back"] += sum(not os.path.exists(p) for p in paths)
print(f"{lost} of {40 * int(sys.argv[2])} did not come back at once;", dict(wrong))
