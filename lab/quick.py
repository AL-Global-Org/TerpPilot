"""Short commands on real public sites, with no model at all. The tabs are cold: nobody has read them before the first command,
the way it was when "go to home" opened X in a new tab. Each page's true state comes from its debugging port.

    python lab/aside.py lab/quick.py
"""
from here import LAB, ROOT, SCRATCH
import functools, http.server, statistics as st, sys, threading, time
sys.path[:0] = [ROOT, LAB]; sys.stdout.reconfigure(encoding="utf-8")
import lab_chrome as lc, page
from hands import Hands; from desktop import Desktop; from pilot import TerpPilot; from record import record
import app

SITES = ["https://news.ycombinator.com/", "https://www.youtube.com/results?search_query=lofi+hip+hop", "https://github.com/microsoft/vscode/issues", "https://docs.python.org/3/library/re.html", "http://127.0.0.1:47745/slow.html"]
# what is said, and what must be true of the page that is showing afterwards
TASKS = [
 ("next tab", lambda s: "youtube.com/results" in s["url"]),
 ("go to home", lambda s: s["url"].rstrip("/") == "https://www.youtube.com"),
 ("go back", lambda s: "youtube.com/results" in s["url"]),
 ("scroll down", lambda s: s["top"] > 100),
 ("scroll to the top", lambda s: s["top"] < 20),
 ("open shorts", lambda s: "youtube.com/shorts" in s["url"]),
 ("go to the GitHub tab", lambda s: "github.com/microsoft/vscode/issues" in s["url"]),
 ("click on pull requests", lambda s: s["url"].endswith("/vscode/pulls")),
 ("go to actions", lambda s: "/vscode/actions" in s["url"]),
 ("back", lambda s: s["url"].endswith("/vscode/pulls")),
 ("okay, now refresh the page", lambda s: s["url"].endswith("/vscode/pulls") and s["age"] < 6000),
 ("switch to Hacker News", lambda s: "news.ycombinator.com" in s["url"]),
 ("click on past", lambda s: "ycombinator.com/front" in s["url"]),
 ("Can you go to new for me", lambda s: "ycombinator.com/newest" in s["url"]),
 ("click comments", lambda s: "newcomments" in s["url"]),
 ("go to the documentation tab", lambda s: "library/re.html" in s["url"]),
 ("click index", lambda s: "genindex" in s["url"]),
 ("go back", lambda s: "library/re.html" in s["url"]),
 ("scroll down a little more", lambda s: s["top"] > 100),
 ("open the Twitter tab", lambda s: "slow.html" in s["url"]),
 ("Go to home", lambda s: s["url"].endswith("slow.html#home")),              # the tab stays blank for 1.5 s; it must wait, not open another
 ("check my DMs", lambda s: s["url"].endswith("#messages")),
 ("close this tab", lambda s: s["tabs"] == len(SITES) - 1),
]


def truth(window_id):
    """The page that is showing, by asking each page whether it is."""
    for p in lc.pages():
        t = lc.Tab(p["webSocketDebuggerUrl"])
        try:
            if t.js("document.visibilityState") == "visible":
                return dict(url=t.js("location.href"), top=t.js("Math.max(document.documentElement.scrollTop,document.body.scrollTop)") or 0, age=t.js("performance.now()"), tabs=len(lc.pages()))
        finally: t.close()
    return dict(url="", top=0, age=0, tabs=len(lc.pages()))


class NoBrain:
    def ask(self, prompt, on_text=None, picture=None): raise RuntimeError("the model was needed")


def main():
    h = Hands("quicklab"); h.call("set_agent_cursor_enabled", enabled=False)
    quiet = type("Quiet", (http.server.SimpleHTTPRequestHandler,), dict(log_message=lambda *a: None))
    threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 47745), functools.partial(quiet, directory=LAB)).serve_forever, daemon=True).start()
    p, hwnd = lc.start(h, *SITES); time.sleep(7)
    d = Desktop(h, only={p.pid}); d.front = hwnd; d.front_of = lambda x: d.at(x)
    L = TerpPilot(h, NoBrain(), lambda what, chosen: False, lambda k, **f: k == "repair" and print("   ", f["why"])); s = app.Session.__new__(app.Session); L.services = dict(pc=s.pc)
    good, times, rows = 0, [], []
    try:
        for said, check in TASKS:
            r = L.run(said, d.current(), 8, d); end = time.time() + 2.5
            while not (ok := check(now := truth(hwnd))) and time.time() < end: time.sleep(.1)
            tidy = len(lc.pages()) <= len(SITES); good += ok and tidy and r["status"] == "done"; times.append(r["first_action_ms"] or 0)
            rows.append(dict(task=said, ok=bool(ok and tidy and r["status"] == "done"), say=r["say"], first_action_ms=r["first_action_ms"], total_ms=r["total_ms"]))
            print("PASS" if ok and tidy and r["status"] == "done" else "FAIL", f"{said:30} pressed after {r['first_action_ms']} ms, seen after {r['total_ms']} ms | {r['say'][:70]}" + ("" if ok else f" | {now} | tabs {[t['label'][:40] for t in page.tabs(hwnd)]}"))
        print(f"{good}/{len(TASKS)} | median press {st.median(times):.0f} ms, slowest {max(times)} ms"); record("quick", rows, test="lab/quick.py", model="none")
    finally: d.watching = False; lc.stop(); h.close()


if __name__ == "__main__":
    main()
