"""The video's own volume, and a page that scrolls by itself, in the separate test Chrome.    python lab/aside.py lab/moves.py"""
from here import LAB, ROOT, SCRATCH
import json, sys, time
sys.path[:0] = [ROOT, LAB]; sys.stdout.reconfigure(encoding="utf-8")
import lab_chrome as lc, page, pc
from hands import Hands
from roll import Roll

h, clock, bad = Hands("lk"), time.perf_counter, []
h.call("set_agent_cursor_enabled", enabled=False)
p, hwnd = lc.start(h, "https://www.youtube.com/watch?v=rFZHOHl-L8A", "https://en.wikipedia.org/wiki/Computer", "https://news.ycombinator.com/")
time.sleep(9)
g = page.Page(h, p.pid, hwnd); g.app = "chrome.exe"
tab = lambda s: lc.Tab(next(x for x in lc.pages() if s in x["url"])["webSocketDebuggerUrl"])


def check(what, ok, more=""):
    print("PASS" if ok else "FAIL", what, more)
    bad.append(what) if not ok else None


def show(name):
    g.click(next(t for t in page.tabs(hwnd) if name in t["label"])); time.sleep(.8); g.read()


try:
    yt = tab("youtube")
    real = lambda: json.loads(yt.js("(()=>{const v=document.querySelector('video'),s=document.querySelector('.ytp-volume-panel');return JSON.stringify([+s.getAttribute('aria-valuenow'),v.muted,v.paused])})()"))
    mine = round(100 * pc.speaker().GetMasterVolumeLevelScalar())
    g.read()
    for act, to, want in (("volume", 30, 30), ("louder", None, 40), ("quieter", None, 30), ("volume", 75, 75), ("volume", 52, 50), ("volume", 0, 0), ("volume", 30, 30)):
        t = clock(); s = g.player(); found = clock() - t
        try: got = s and g.loud(s, act, to)
        except Exception as e: got = repr(e)
        ms = round(1000 * (clock() - t)); time.sleep(.2); check(f"{act} {to or ''}", abs(real()[0] - want) <= 2, f"{ms} ms (slider found in {round(1000 * found)}), says {got}, the page says {real()}")
    for act, want in (("mute", True), ("unmute", False)):
        t = clock()
        try: g.loud(g.player(), act)
        except Exception as e: print(repr(e))
        ms = round(1000 * (clock() - t)); time.sleep(.2); check(act, real()[1] == want, f"{ms} ms {real()}")
    check("the PC's own volume is as it was", round(100 * pc.speaker().GetMasterVolumeLevelScalar()) == mine)
    show("Computer - Wikipedia"); check("no slider on a page without a video", g.player() is None)
    wiki, y, ends = tab("wikipedia"), None, []
    y = lambda: wiki.js("scrollY")
    r = Roll(ends.append); t = clock(); r.start(g, "down"); check("it starts", r.on, f"seen moving after {round(1000 * (clock() - t))} ms")
    marks = [(clock(), y())]
    for _ in range(30): time.sleep(.1); marks.append((clock(), y()))
    speed = (marks[-1][1] - marks[0][1]) / (marks[-1][0] - marks[0][0]); steps = [b[1] - a[1] for a, b in zip(marks, marks[1:])]
    check("it keeps going, evenly", min(steps) > 0 and max(steps) < 3 * speed * .1 + 5, f"{speed:.0f} points a second, least and most in a tenth of a second {min(steps):.0f} {max(steps):.0f}")
    a = y(); r.start(g, "down", "faster"); time.sleep(2); check("faster", y() - a > 2 * speed * 1.2, f"{(y() - a) / 2:.0f} a second")
    t = clock(); r.stop(); time.sleep(.35); a = y(); time.sleep(.6); check("stop stops it", y() == a and not r.on, f"at {a:.0f}")
    r.start(g, "up"); time.sleep(.8); check("up", y() < a); r.stop()
    r.start(g, "down"); show("Hacker News"); time.sleep(1); check("another tab ends it", not r.on and ends[-1:] == ["the page is no longer showing"], str(ends))
    r.start(g, "down"); time.sleep(11); check("the end of the page ends it", not r.on and "end of the page" in ends[-1], str(ends))
finally:
    lc.stop(); h.close()
print("all good" if not bad else f"{len(bad)} wrong"); sys.exit(bool(bad))
