"""Quick commands beyond the browser: a native window, apps by name, and tabs in another window. Practice windows only.

    python lab/aside.py lab/apps.py
"""
from here import LAB, ROOT, SCRATCH
import sys, time
sys.path[:0] = [ROOT, LAB]; sys.stdout.reconfigure(encoding="utf-8")
import lab_chrome as lc, page, reflex          # page: before anything else loads comtypes, see app.py
from hands import Hands; from desktop import Desktop; from pilot import TerpPilot
from desk import Desk
import app
from quick import NoBrain, truth

h = Hands("appslab"); h.call("set_agent_cursor_enabled", enabled=False)
p, hwnd = lc.start(h, "https://news.ycombinator.com/", "http://127.0.0.1:47746/slow.html"); time.sleep(3)
desk = Desk("quick"); d = Desktop(h, only={p.pid, desk.pid}); launched = []
d.front_of = lambda x: (setattr(d, "front", x["window_id"]), d.at(x))[1]
real_open, d.open = d.open, lambda name: launched.append(name)
real_go, d.go = d.go, lambda url, stay, page: launched.append(url)
d.front = next(x["window_id"] for x in d.windows() if x["pid"] == desk.pid)
L = TerpPilot(h, NoBrain(), lambda what, chosen: False, lambda k, **f: k == "repair" and print("   ", f["why"]))
L.services = dict(pc=app.Session.__new__(app.Session).pc); good = 0
print("controls in the practice window:", [(r["role"], r.get("label")) for r in d.current().read().rows.values() if r["role"] in reflex.PRESSABLE][:12])
def go(said, check, want="done"):
    global good
    r = L.run(said, d.current(), 8, d); time.sleep(.3); ok = r["status"] == want and check(); good += bool(ok)
    print("PASS" if ok else "FAIL", f"{said:26} {r['status']:6} first {r['first_action_ms']} total {r['total_ms']} ms | {r['say'][:70]}")
try:
    tasks = [("click new order", lambda: True), ("press duplicate", lambda: True), ("open the calculator", lambda: launched[-1:] == ["calculator"]), ("open notepad", lambda: launched[-1:] == ["notepad"]),
             ("open YouTube", lambda: launched[-1:] == ["https://www.youtube.com/"]), ("go to Hacker News", lambda: d.front == hwnd and "ycombinator" in truth(hwnd)["url"] and len(launched) == 3),
             ("open YouTube", lambda: len(launched) == 4)]
    for t in tasks: go(*t)
    go("delete the desk lamp order", lambda: True, "error"); go("click delete order", lambda: len(desk.state()["orders"] if "orders" in desk.state() else desk.state()) >= 4, "error")        # these are for the brain, which is off here
    print(f"{good}/{len(tasks) + 2}")
finally: d.watching = False; desk.close(); lc.stop(); h.close()
