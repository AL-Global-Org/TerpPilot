"""Where the marks on a page end up: what the guide shows for a step, at the edge of the screen too. No window, no model.

    python lab/marks_test.py
"""
import math, sys, types
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import draw, scene
bad = []


def check(name, ok, more=""):
    print(("ok    " if ok else "FAIL  ") + name + (f"   {more}" if not ok else "")); ok or bad.append(name)


def step(box, *also, k=1.0, on="#it", **more):
    """The ring, arrow and number of one step, by kind, on a screen of 1920 x 1080 at this scale."""
    shapes = [*also, dict(k="ring", on=on), dict(k="point", on=on, text="Click it", **more), dict(k="badge", on=on, n=2)]
    return {g["k"]: g for g in scene.Scene({"screen": (0, 0, 1920 * k, 1080 * k)}, k).place(shapes, find=lambda _: [tuple(v * k for v in box)])}


def ends(group): return [tuple(line[-2:]) for p in group["parts"] if p["k"] == "ink" for line in p["p"]] + [tuple(line[:2]) for p in group["parts"] if p["k"] == "ink" for line in p["p"]]


for k in (1.0, 1.5):
    for name, box in (("in the middle", (900, 500, 1000, 540)), ("top right", (1810, 4, 1912, 44)), ("bottom left", (6, 1036, 90, 1074))):
        m = step(box, k=k); x0, y0, x1, y1 = m["ring"]["box"]
        check(f"{name}, {k:.0%}: the ring is all on the screen", x0 >= 0 and y0 >= 0 and x1 <= 1920 * k and y1 <= 1080 * k, m["ring"]["box"])
        check(f"{name}, {k:.0%}: and around it", x0 <= box[0] * k and y0 <= box[1] * k and x1 >= box[2] * k and y1 >= box[3] * k, m["ring"]["box"])
m = step((900, 500, 1000, 540)); x0, y0, x1, y1 = m["ring"]["box"]
check("the arrow ends at the ring, not inside it", not any(x0 + 2 < x < x1 - 2 and y0 + 2 < y < y1 - 2 for x, y in ends(m["point"])), (m["ring"]["box"], ends(m["point"])))
alone = scene.Scene({"screen": (0, 0, 1920, 1080)}).place([dict(k="point", on="#it")], find=lambda _: [(900, 500, 1000, 540)])[0]
check("without a ring it goes right up to it", min(min(abs(x - 900), abs(x - 1000)) for x, y in ends(alone)) < 12, ends(alone))
check("lit up and ringed: one frame, not two", step((900, 500, 1000, 540), dict(k="spot", on="#it"))["spot"]["parts"][0].get("bare") is True)
lit = scene.Scene({"screen": (0, 0, 1920, 1080)}).place([dict(k="spot", on="#it")], find=lambda _: [(900, 500, 1000, 540)])[0]
check("lit up alone: it has its frame", not lit["parts"][0].get("bare"))
for way, sign in (("down", 1), ("up", -1)):
    p = scene.Scene({"screen": (0, 0, 1920, 1080)}).place([dict(k="point", on=[500, 500], way=way, text="scroll " + way)])[0]
    line = max((l for q in p["parts"] if q["k"] == "ink" for l in q["p"]), key=lambda l: math.dist(l[:2], l[-2:])); dx, dy = line[-2] - line[0], line[-1] - line[1]
    check(f"scroll {way}: the arrow goes {way}", dy * sign > 60 and abs(dx) < 12, (dx, dy))
away = scene.Scene({"screen": (0, 0, 1920, 1080)}).place([dict(k="ring", on="#it")], find=lambda _: [(900, 1500, 1000, 1540)])[0]["box"]
check("what is still out of sight keeps a whole ring", away[1] < 1500 and away[3] > 1540, away)
# the way the app does it: one mark after the other, and each again when the page has moved
draw.frame = lambda hwnd: (0, 0, 1920, 1080)
host = types.SimpleNamespace(screens=lambda: [dict(id=0, x=0, y=0, w=1920, h=1080, scale=1.0)], shell=lambda *a, **k: None, push=lambda **k: None, log=lambda *a, **k: None)
pen = draw.Draw(host); pen.screen, pen.follow = lambda window: host.screens()[0], lambda: None
window = types.SimpleNamespace(at=dict(window_id=1), body=None, rows={7: dict(id=7, label="Save", role="Button", frame=dict(x=900, y=500, w=100, h=40))})
step_ = [dict(k=k, on=7, **{"in": "window"}) for k in ("spot", "ring", "point")]
pen.show(step_, window); made = lambda: {m["k"]: m for m in pen.made}
for when in ("in the app", "in the app, after the page moved"):
    m = made(); x0, y0, x1, y1 = scene.box_of_all(m["ring"]["parts"]); tips = ends(m["point"])
    check(f"{when}: the arrow ends at the ring", not any(x0 + 2 < x < x1 - 2 and y0 + 2 < y < y1 - 2 for x, y in tips), ((x0, y0, x1, y1), tips))
    check(f"{when}: one frame, not two", m["spot"]["parts"][0].get("bare") is True, m["spot"]["parts"])
    for one in list(pen.made): pen.redo(one, [(700, 300, 800, 340)])
check("and it did move", scene.box_of_all(made()["ring"]["parts"])[0] < 700)
print(f"{len(bad)} wrong"); sys.exit(bool(bad))
