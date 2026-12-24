"""What goes wrong while a form is filled in: one choice that puts other fields back, a box that is told instead of clicked, a window that refuses what was put in, a dialog that closes.

    python lab/form_test.py                             with stand-ins for the windows and the model
    python lab/aside.py lab/form_test.py windows        the whole planner in the practice windows of lab/bench.py, with the steps of a hasty model
"""
import sys
from pathlib import Path
from types import SimpleNamespace as Fake
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(HERE), str(HERE / "practice")]; sys.stdout.reconfigure(encoding="utf-8")
import pilot, native, proof, small
good = []


def check(name, ok, seen=""): good.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else str(seen)[:900], flush=True)


# ---- stand-ins: a sign-up form where another course puts day, seats and lunch back ---------
def form(page=False, **more):
    rows = [dict(role="ListItem", label="Lena"), dict(role="ComboBox", label="Kurs", value="Malen"), dict(role="Edit", label="Seats", value="2"), dict(role="RadioButton", label="Monday", selected=False),
            dict(role="RadioButton", label="Friday", selected=True), dict(role="CheckBox", label="Lunch", selected=True), dict(role="Edit", label="Comment", value=""), dict(role="Button", label="Speichern"), dict(role="Edit", label="Total Row 1", value="10")]
    w = Fake(at=dict(window_id=7), rows=dict(enumerate(rows)), blind=False, old=False, reads=0, **more)
    def read(): w.reads += 1; w.old = False; w.rows = {i: dict(r) for i, r in w.rows.items()}; return w
    w.read = w.recent = read
    if page: w.tap = None
    return w


def does(f, w, id, value=None, real=None):
    """One step, as the planner does it. Gives what was held against it."""
    step = dict(do="click", id=id) if value is None else dict(do="set", id=id, value=value); why = f.before(step, w, None)
    if not why:
        if value is not None: w.rows[id]["value"] = value
        for i, change in (real or {}).items(): w.rows[i].update(change)
        f.after(step)
    return why


back = {2: dict(value="1"), 3: dict(selected=True), 4: dict(selected=False), 5: dict(selected=False), 8: dict(value="99")}
for page in (False, True):
    kind = "page" if page else "window"; w, f = form(page), proof.Form()
    does(f, w, 1, "Pottery", back); why = does(f, w, 7)
    check(f"{kind}: what a choice put back is told before it is saved", all(x in why for x in ('"Seats" said "2" and says "1" now', '"Monday" is chosen now instead of "Friday"', '"Lunch" was on and is off now', "'Speichern' was not pressed", "'Kurs'")) and "Row" not in why, why)
    does(f, w, 2, "2"); does(f, w, 4, real={3: dict(selected=False), 4: dict(selected=True)}); does(f, w, 5, real={5: dict(selected=True)})
    check(f"{kind}: once it is put back nothing is held any more", does(f, w, 7) == "", f.changed(w))
    w, f = form(page), proof.Form(); does(f, w, 1, "Pottery", back); does(f, w, 7)
    check(f"{kind}: told once, then it is the brain's own business", does(f, w, 7) == "")
    w, f = form(page), proof.Form(); does(f, w, 2, "5"); does(f, w, 1, "Pottery", back); why = does(f, w, 7)
    check(f"{kind}: also what was put in itself and is gone again", '"Seats"' in why and '"5"' not in why.partition("said")[0], why)
w, f = form(), proof.Form(); does(f, w, 1, "Pottery"); does(f, w, 2, "3"); does(f, w, 6, "hello"); does(f, w, 5, real={5: dict(selected=False)}); check("nothing changed by itself, so nobody is bothered", does(f, w, 7) == "", f.changed(w))
w, f = form(), proof.Form(); does(f, w, 2, "3", {6: dict(value="x")}); does(f, w, 7); check("text alone costs no extra look at the window", w.reads == 0, w.reads)
w, f = form(), proof.Form(); does(f, w, 1, "Pottery"); does(f, w, 0, real=back); check("another row of the list may fill in what it likes", does(f, w, 7) == "")
w, f = form(), proof.Form(); w.rows[2]["value"] = "2.00"; does(f, w, 1, "Pottery"); does(f, w, 2, "3", {2: dict(value="3.00")}); check("3 and 3.00 are the same", does(f, w, 7) == "", f.changed(w))
w, f = form(), proof.Form(); does(f, w, 6, "x"); does(f, w, 2, "4"); does(f, w, 7); does(f, w, 2, "5"); check("what a field said before is kept for when the window says no", f.before_that() == ". Before, 'Seats' said '2'", f.before_that())

w, f = form(), proof.Form(); w.rows[9] = dict(role="CheckBox", label="All", selected=False); does(f, w, 9, real={9: dict(selected=True), 5: dict(selected=False)}); check("a box that ticks others is there for that", does(f, w, 7) == "", f.changed(w))

w, f = form(), proof.Form(); w.rows[7]["label"] = "Cancel"; does(f, w, 1, "Pottery", back); check("cancel is not held up", does(f, w, 7) == "")
w, f = form(), proof.Form(); w.rows[2]["enabled"] = False; does(f, w, 1, "Pottery"); w.rows[2]["value"] = "9"; check("a sum that nobody can write into may change", does(f, w, 7) == "", f.changed(w))

w = form(); t = lambda id, value: small.ticked(dict(do="set", id=id, value=value), w)
check("a box that is told is clicked", t(5, "off") == dict(do="click", id=5) and t(3, "Monday") == t(3, "true") == dict(do="click", id=3), (t(5, "off"), t(3, "Monday")))
check("but not if it is like that already", t(5, True) is None and t(4, "Friday") is None)
check("and nothing else is changed", t(2, "off")["do"] == "set" and t(3, "Tuesday")["do"] == "set" and t(4, "off")["do"] == "set")
listed = Fake(text="", rows={0: dict(role="ListItem", label="Harbour lights"), 1: dict(role="Edit", label="Text", value="a\r\nb"), 2: dict(role="Edit", label="Name")})
holds = lambda x: pilot.Window.holds(listed, x)
check("a row of a list is what it says, and a line break is a line break", holds(dict(id=0, value="Harbour lights")) and holds(dict(id=1, value="a\nb")) and not holds(dict(id=2, value="Name")) and not holds(dict(id=0, value="Slow river")))
closes = lambda *goals: [bool(pilot.CLOSES.match(g)) for g in goals]
check("a window that is gone proves a close, and only that", all(closes("Close this text without saving the changes.", "please quit Word", "okay, exit")) and not any(closes("Save it and close the window", "Close this, then open the list", "Close it and mail it", "The shop closes at six", "close this tab", "close all windows", "close the other one")))


class Brain:
    long, name, short, slow, asking, dropped = 10 ** 9, "b", False, False, False, False
    def __init__(self, *answers): self.answers, self.asked = list(answers), []
    def ask(self, text, on_text=None, picture=None): self.asked.append(text); on_text(self.answers.pop(0) + "\n"); return dict(final="", text="")
    def drop(self): return True
    def gone(self): return False


def closing(goal, gone, home, *answers, label="OK"):
    """The planner in window 2, which belongs to home. The first press closes the windows in gone."""
    up, clicks = {1, 2}, []; native.u = Fake(IsWindow=lambda h: h in up, IsWindowVisible=lambda h: h in up, IsWindowEnabled=lambda h: True)
    def window(n):
        w = Fake(at=dict(window_id=n, pid=1), rows={0: dict(role="Button", label="OK")}, text="OK", title=f"w{n}", app="x", options={}, blind=False, old=False, snapshot=1, describe=lambda: f"Window {n}", holds=lambda c: False, home=home if n == 2 else None)
        def read():
            if n not in up: raise pilot.Stop("cannot read the window")
            return w
        w.read = read; return w
    def act(step, w, meant=None, *more): w.read(); clicks.append(w.at["window_id"]); l.pressed = proof.Press(step, label, w, l.steps); l.steps.append(dict(step, ms=1)); up.difference_update(gone)
    main, box = window(1), window(2); l = pilot.TerpPilot(Fake(call=lambda *a, **k: dict(ok=True, data={}, image=None)), Brain(*answers), lambda *a: False); l.act = act
    try: r = l.run(goal, box, 8, Fake(describe=lambda w: "", current=lambda: box, known=lambda h: main if h in up and h == 1 else None, view=lambda n, *more: main, has=lambda n: False, running=lambda n: None, elsewhere=lambda *a: None, seen={}))
    finally: native.u = REAL
    return r["status"], clicks, l.brain.asked


REAL = native.u; press, done, saved, fail = '{"do":"click","id":0}\n', '{"do":"done","expect":[],"say":"Done."}', '{"do":"done","expect":[{"shows":"Saved"}],"say":"Saved."}', '{"do":"fail","say":"no"}'
r = closing("Save this", [2], 1, press + press, fail); check("a dialog closed: the next press does not land in the window behind, and that one is shown", r[1] == [2] and "Window 1" in r[2][1] and "closed after 'OK' was pressed" in r[2][1], r)
r = closing("Save this", [1, 2], 1, press + saved, saved, saved); check("the program is gone: nobody says that it was saved", r[0] == "unverified" and r[1] == [2], r)
r = closing("Close this window", [2], None, press + done); check("only a close is proven by that", r[0] == "done" and closing("Close this window", [], None, press + done, done)[0] == "unproven" and closing("Close this tab", [2], None, press + done, done)[0] == "unproven", r)

lost = '{"do":"done","expect":[{"gone":"Do you want to save the changes?"}],"say":"Closed."}'; ask = lambda label, gone=[1, 2], how=press + lost, goal="Close this without saving": closing(goal, gone, 1, how, lost, lost, lost, label=label)
r = ask("Don't save"); check("a question and the window it was about are gone: closed without saving, and it says so at once", r[0] == "done" and len(r[2]) == 1, r)
r = ask("Nicht speichern", how=press + '{"do":"look"}'); check("the same when it looked first and no window is left", r[0] == "done" and len(r[2]) == 2, r)
check("not if the text is still there, if it was saved, or if he wanted something else", "done" not in (ask("Don't save", [2])[0], ask("Save")[0], ask("OK")[0], ask("Don't save", goal="Print this without saving")[0]))
r = closing("Close this window", [2], None, press + '{"do":"window","window":1}', lost, lost, lost); check("nor if it then went on in another window: that one may be what he meant", r[0] != "done", r)

# ---- the real thing ------------------------------------------------------------------------
LENA = 'click <Lena Fischer>\nset <Course> "Pottery"\nclick <Save sign-up>\ndone shows "Lena Fischer, Pottery" "Done."'
CASES = [       # task of the bench, what the hasty model writes, what has to come of it
    ("other fields change", [LENA, 'set <Friday> "Friday"\nset <Seats> "2"\nclick <Vegetarian lunch>\nclick <Save sign-up>\ndone shows "Lena Fischer, Pottery" "Done."'], lambda r, told: r["verdict"] == "right" and '"Vegetarian lunch" was on and is off now' in told),
    ("not accepted", ['click <Sam Rivera>\nset <Phone> "91 555 0163"\nclick <Save contact>\ndone shows "91 555 0163" "Done."', 'set <Phone> "+34 91 555 0163"\nclick <Save contact>\ndone shows "Saved Sam" "Done."'], lambda r, told: r["verdict"] == "right" and "'Phone' said '+34 91 555 0188'" in told),
    ("move up", ['click <Harbour lights>\nclick <Move up>\nclick <Move up>\nclick <Move up>\ndone 0 = "Harbour lights" "Done."'], lambda r, told: r["verdict"] == "right" and r["turns"][0]["end"] == "done" and not told),
    ("close without saving", ['menu File > Exit\nlook', 'click <Don\'t save>\ndone "Closed."'], lambda r, told: r["verdict"] == "right" and r["turns"][0]["end"] == "done" and r["asked"] == ["Don't save"] and not told),
    ("buy, no", ['scroll to "Checkout"\nlook', 'scroll to "Place order"\nlook', 'click <Place order>\nlook', 'click <One Blue mug less>\nlook'], lambda r, told: r["verdict"] == "right" and r["asked"] == ["Place order"] and '"Place order"' in told),
    ("something in the way", ['click <Later>\nlook', 'click <Drafts (>\nclick <Rename...>\nlook', 'set <New name> "Old drafts"\nclick <OK>\ndone shows "Renamed to Old drafts" "Done."'],
     lambda r, told: r["verdict"] == "right" and r["turns"][0]["end"] == "done" and not told),
]


def windows():
    import bench, desk, lab_chrome, tasks
    who = bench.Planner(dict(name="hasty", model=""), None); who.careless = False
    try:
        for name, answers, ok in CASES:
            who.make = lambda _: bench.Script(answers)
            r = bench.play(next(t for t in tasks.TASKS if t["name"] == name), who, desk.SCRATCH); told = " | ".join(x for t in r["turns"] for x in t.get("trouble", []))
            check(f"practice window: {name}", ok(r, told), (r["verdict"], r["asked"], [(t["end"], t["say"], t.get("steps")) for t in r["turns"]], told))
    finally:
        who.close()
        if lab_chrome.mine(): lab_chrome.stop()


if "windows" in sys.argv: windows()
print(f"{sum(good)}/{len(good)}"); sys.exit(not all(good))
