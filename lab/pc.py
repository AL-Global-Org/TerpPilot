"""Sound, media and window controls, for real, but only on things this test opened itself.

    python lab/pc.py
"""
from here import LAB, ROOT, SCRATCH
import functools, http.server, io, math, struct, sys, tempfile, threading, time, wave
from pathlib import Path
sys.path[:0] = [ROOT, LAB]; sys.stdout.reconfigure(encoding="utf-8")
import pc, native        # native: real pixels, before a window opens
good = []
def check(name, f):
    s = time.perf_counter()
    try: ok, why = bool(f()), ""
    except Exception as e: ok, why = False, repr(e)[:160]
    good.append(ok); print("PASS" if ok else "FAIL", f"{name:34}{1000 * (time.perf_counter() - s):6.0f} ms", why)
def refuses(f, *a):
    try: f(*a)
    except pc.Trouble: return True

# memory and timers, in a scratch folder
T = Path(tempfile.mkdtemp(dir=SCRATCH)); n = pc.Notes(T / "memory.md")
check("remember, once", lambda: (n.add("Likes  short\nanswers"), n.add("likes short answers"), n.add("Dog is Biscuit"))[0] is None and n.all() == ["Likes short answers", "Dog is Biscuit"])
check("forget only an exact note", lambda: refuses(n.drop, "dog") and (n.drop("dog is biscuit"), n.all() == ["Likes short answers"])[1])
rang = []; t = pc.Timers(T / "timers.json", lambda what, late: rang.append((what, round(late, 1))))
check("timer rings on time", lambda: (t.add(1.2, "tea"), t.add(600, "oven"), time.sleep(1.7), rang)[3] and rang[0][0] == "tea" and rang[0][1] < .6)
check("kept for the next start", lambda: pc.Timers(T / "timers.json", print).describe()[0].startswith("oven"))
check("cancel, and nonsense times refused", lambda: (t.cancel("oven"), not t.list)[1] and refuses(t.cancel, "oven") and refuses(t.add, 0, "x") and refuses(t.add, 1e9, "x"))

# volume: set to exactly what it already is, so nothing is heard to change
v, m = pc.volume()
check("volume, read back", lambda: m or (pc.sound("volume", v), pc.volume() == (v, m))[1])

# window controls, on the practice window
from desk import Desk
d = Desk("pc"); from hands import Hands; h = Hands("pc")
wid = next(x["window_id"] for x in h.call("list_windows")["data"]["windows"] if x["pid"] == d.pid)
for act in ("maximize", "restore", "minimize", "restore"): check("window " + act, lambda: pc.frame(act, wid) is None)
check("window close", lambda: pc.frame("close", wid) is None); d.close()

# media, on a silent song in the test browser
now = pc.playing()
if now.get("playing"): print("SKIP media: something of the owner's is playing")
else:
    import lab_chrome as lc
    b = io.BytesIO(); f = wave.open(b, "wb"); f.setnchannels(1); f.setsampwidth(2); f.setframerate(8000)
    f.writeframes(b"".join(struct.pack("<h", int(300 * math.sin(i / 3))) for i in range(8000 * 60))); f.close()
    www = T / "www"; www.mkdir(); (www / "song.wav").write_bytes(b.getvalue())
    (www / "song.html").write_text('''<title>songs</title><button id=b aria-label="Start">Start</button><audio id=a src=song.wav loop></audio><script>
let n=1;const M=navigator.mediaSession,meta=()=>M.metadata=new MediaMetadata({title:'Lab song '+n,artist:'Lab'});
b.onclick=()=>{a.play();meta()};M.setActionHandler('play',()=>a.play());M.setActionHandler('pause',()=>a.pause());M.setActionHandler('nexttrack',()=>{n++;meta()});M.setActionHandler('previoustrack',()=>{n--;meta()})</script>''', "utf-8")
    q = type("Quiet", (http.server.SimpleHTTPRequestHandler,), dict(log_message=lambda *a: None))
    threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 47746), functools.partial(q, directory=str(www))).serve_forever, daemon=True).start()
    import page; pid, hwnd = lc.reuse(h, "http://127.0.0.1:47746/song.html"); g = lc.Guard(); P = page.Page(None, pid, hwnd); time.sleep(1); P.read()
    P.click(next(r for r in P.body if r["label"] == "Start")); time.sleep(1.5); mine = lambda: pc.playing().get("title", "").startswith("Lab song")
    if not mine(): print("SKIP media: the test song did not become the current one, so nothing was pressed")
    else:
        title = lambda: pc.playing()["title"]
        check("pause", lambda: (pc.media("pause"), not pc.playing()["playing"])[1]); check("play", lambda: mine() and (pc.media("play"), pc.playing()["playing"])[1])
        check("next", lambda: mine() and (pc.media("next"), title() == "Lab song 2")[1]); check("previous", lambda: mine() and (pc.media("previous"), time.sleep(.2), title() == "Lab song 1")[2])
    print(g.stop()); lc.stop()
pc.player.close(); h.close(); print(f"{sum(good)}/{len(good)}")
import os; os._exit(0)
