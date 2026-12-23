"""The practice pages in lab/pages and a small server for them, for tests on the web. Two addresses, so that a frame can come from another site.
/slow/3/x.html answers after three seconds. EDGE=1 in the environment takes Edge instead of Chrome."""
from here import LAB, ROOT, SCRATCH
import functools, http.server, os, sys, threading, time
sys.path[:0] = [ROOT, LAB]; sys.stdout.reconfigure(encoding="utf-8")
import lab_chrome as lc, page
if os.environ.get("EDGE"): lc.CH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
APP = "msedge.exe" if os.environ.get("EDGE") else "chrome.exe"


class Files(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith("/slow/"):
            _, _, wait, rest = self.path.split("/", 3); time.sleep(float(wait)); self.path = "/" + rest
        try: super().do_GET()
        except OSError: pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Files, directory=LAB + "/pages"))
threading.Thread(target=server.serve_forever, daemon=True).start()
AT = f"http://127.0.0.1:{server.server_address[1]}/"


class Site:
    """The test browser with one tab that is shown one practice page after the other, and the page's own truth beside it."""
    def __init__(self, hands):
        p, self.hwnd = lc.start(hands, AT + "arrived.html"); self.pid = p.pid; time.sleep(1.5); self.hands = hands
        for _ in range(40):                     # on a busy PC its port opens late
            try: lc.pages(); break
            except OSError: time.sleep(.25)
        self.tab = lc.Tab(next(x for x in lc.pages() if AT in x["url"])["webSocketDebuggerUrl"])
        self.js = self.tab.js
    def show(self, name):
        self.tab.call("Page.navigate", url=AT + name)
        end = time.time() + 8
        while time.time() < end and self.js("document.readyState") != "complete": time.sleep(.05)
        g = page.Page(self.hands, self.pid, self.hwnd); g.app = APP; time.sleep(.4)
        return g.read()
    did = property(lambda self: self.js("did"))
