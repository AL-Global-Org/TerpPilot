"""One whole call through the real program, with a scripted model: opening, an order, a yes, a no, a stop, dictation, and connections that drop.

    TERPPILOT_LAB=call python lab/aside.py lab/call_test.py

Real are the app with its server, its planner and its ears, this PC's own voice, the call window (a hidden, muted Edge) and the practice window.
The microphone is computer-made clips. The model is a small server in here that knows six sentences, so nothing waits for a busy one and nothing costs anything.
"""
from here import LAB, ROOT, SCRATCH
import http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]; sys.stdout.reconfigure(encoding="utf-8")
from desk import Desk
from lab_chrome import Tab, port
OUT = Path(SCRATCH + "/call"); shutil.rmtree(OUT, ignore_errors=True); (OUT / "clips").mkdir(parents=True)
MODEL, PAGE, DEBUG = port(), port(), port()
(OUT / "setup.toml").write_text(f'[brain]\nuse = "local"\naddress = "http://127.0.0.1:{MODEL}/v1"\nmodel = "script"\n[voice]\nuse = "local"\n[addons]\nleave_out = ["agents"]\n', "utf-8"); os.environ["TERPPILOT_SETUP"] = str(OUT / "setup.toml")
import app, dictate_say, parts            # only now: the setup is read once
bad, n = [], 0


def check(name, ok, seen=""):
    global n
    n += 1; ok = bool(ok); ok or bad.append(name); print("ok   " if ok else "FAIL ", name, "" if ok else f"| {seen!r}"[:700], flush=True)


# ---- the model ------------------------------------------------------------------------
class Script(http.server.BaseHTTPRequestHandler):
    """Speaks the protocol of a local model. It knows the window from what it was sent, as a real one does."""
    rows, goals, slow, gone, done = {}, [], 0.0, False, lambda say, *shows: dict(do="done", expect=[dict(shows=s) for s in shows], say=say)
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_GET(self): self.send_error(404)

    def steps(self, text):
        for row in re.findall(r'^\{"id":.*\}$', text, re.M): r = json.loads(row); Script.rows[r["role"], r["name"]] = r["id"]
        goal = re.findall(r'(?:Goal|goal is really): ("(?:[^"\\]|\\.)*")', text); goal = json.loads(goal[-1]) if goal else ""; said = goal.casefold()
        if not goal: time.sleep(Script.slow); return [dict(do="look")]          # it reads the window while nobody talks
        Script.goals.append(goal); at = lambda name: next(i for (_, x), i in Script.rows.items() if x.startswith(name)); time.sleep(Script.slow)
        done = Script.done
        if "five" in said or "mats" in said: return [dict(do="click", id=at("Priya Nair")), dict(do="set", id=at("Quantity"), value="5"), dict(do="set", id=at("Priority"), value="Urgent"), dict(do="click", id=at("Save order")), done("Five mats for Priya, urgent.", "x5 [Urgent]")]
        if "delete" in said: return [dict(do="click", id=at("Priya Nair")), dict(do="click", id=at("Delete order")), dict(do="done", expect=[dict(shows="Deleted")], say="It is deleted.")]
        if "biggest" in said: return [dict(do="answer", say="The biggest one is the cable tray for Theo, with four of them. After that comes the standing mat for Priya, with three. The desk lamps are two, and there is one monitor arm at the very end.")]
        return [dict(do="answer", say="Hello to you.")]

    def do_POST(self):
        asked = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["messages"][-1]["content"]
        try: write = "\n".join(json.dumps(s) for s in self.steps(asked if isinstance(asked, str) else asked[-1]["text"]))
        except Exception as e: write = json.dumps(dict(do="fail", say=f"The script broke: {e!r}"))
        if Script.gone: self.close_connection = True; return self.connection.close()          # it went away in the middle of a question
        chunk = lambda delta, why=None: b"data: " + json.dumps(dict(id="1", object="chat.completion.chunk", created=0, model="script", choices=[dict(index=0, delta=delta, finish_reason=why)])).encode() + b"\n\n"
        try:
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Connection", "close"); self.end_headers(); self.wfile.write(chunk(dict(role="assistant", content=write + "\n")) + chunk({}, "stop") + b"data: [DONE]\n\n")
        except OSError: pass
        self.close_connection = True


class Model(http.server.ThreadingHTTPServer):
    daemon_threads, allow_reuse_address = True, True
    def handle_error(self, *a): pass
def model(): m = Model(("127.0.0.1", MODEL), Script); threading.Thread(target=m.serve_forever, daemon=True).start(); return m


# ---- the call -------------------------------------------------------------------------
def until(ok, wait=12):
    end = time.time() + wait
    while not (x := ok()) and time.time() < end: time.sleep(.02)
    return x


def clips():
    for name in ("edit", "delete", "yes", "no", "stop", "read", "hello"): shutil.copy(HERE / "voice" / "clips" / f"{name}.wav", OUT / "clips")
    for name, text in dict(type="Type what I say.", dear="Dear Anna, the package is here.", over="Done.").items():
        dictate_say.clip("call-" + name, text=text); shutil.copy(dictate_say.OUT / f"call-{name}-David.wav", OUT / "clips" / f"{name}.wav")


def main():
    use = parts.now(); assert use["voice"]["use"] == use["brain"]["use"] == "local" and str(MODEL) in use["brain"]["address"], use          # never a real voice service or a model that costs something
    clips(); brain = model(); only, profile = set(), Path(tempfile.mkdtemp(dir=OUT)); server = app.Server(port=PAGE, only=only, clips=OUT / "clips", logs=OUT / "data" / "calls"); server.settings["language"] = "en"
    server.run(); server.prepare(); s = server.session; window = app.edge(server.url + "&test=1", profile, "--headless=new", "--mute-audio", f"--remote-debugging-port={DEBUG}"); desk = pad = None
    check("every part started", not s.host.failed and s.ears.model and s.voice.kind == "local", (s.host.failed, s.ears.failed, s.voice.kind))
    mark = [0]; news = lambda: [m for _, m in list(server.seen.queue)[mark[0]:]]; fresh = lambda: mark.__setitem__(0, server.seen.qsize())
    came = lambda kind, **f: [m for m in news() if m.get("t") == kind and all(m.get(k) == v for k, v in f.items())]
    try:
        until(lambda: server.socket, 20); time.sleep(.5); tab = Tab(next(p for p in json.loads(urllib.request.urlopen(f"http://127.0.0.1:{DEBUG}/json").read()) if p["type"] == "page")["webSocketDebuggerUrl"]); js = tab.js
        desk = Desk("call"); only.add(desk.pid); orders = lambda: [(o["customer"], o["item"], o["qty"], o["priority"]) for o in state()]; mats = lambda: next((o for o in orders() if o[1] == "Standing mat"), None)
        def state():                                # on a busy PC the practice window can take a while over writing it
            for _ in range(9):
                try: return desk.state()["orders"]
                except RuntimeError: pass
            return desk.state()["orders"]
        bar, look = lambda: js("text[0]"), lambda: js("[B.className.split(' ')[0],text[0],text[1],$('ask').hidden,!!pc]")
        def play(name): server.push(t="play", clip=name); until(lambda: came("clip end", clip=name), 15)
        def calm(): return until(lambda: not (s.active or s.pending or s.piece[0] or s.voice.saying or s.ears.talking) and s.jobs.empty(), 15) and time.sleep(.4) is None
        said = lambda: " ".join(m["text"] for m in came("said", final=True))
        def begin(): fresh(); server.push(t="toggle"); up = until(lambda: s.state == "live" and js("live()"), 15); time.sleep(.5); return up

        # ---- opening ----
        check("Talk opens a call", begin() and look()[0] == "on" and not came("failed"), (look(), came("failed"))); check("and the microphone is open", js("!!mic&&!!near")); fresh()
        play("hello"); check("small talk gets an answer", until(lambda: "Hello to you" in said()), (Script.goals, news()[-6:])); check("which the bar shows", "Hello to you" in bar(), look()); calm()

        # ---- an order ----
        fresh(); play("edit"); check("an order is carried out", until(lambda: mats()[2:] == (5, "Urgent"), 20), (mats(), Script.goals[-2:], came("result"))); check("once, and it says that it worked", until(lambda: came("result")) and [m["status"] for m in came("result")] == ["done"] and len(came("job")) == 1, (came("result"), came("job")))
        time.sleep(.3); check("the bar shows the last thing it did and how long all of it took", bar() == "Clicked Save order" and js("$('time').textContent").endswith(" s") and look()[0] == "on", (look(), js("$('time').textContent"))); calm()          # as before the merge: what he can see is not said as well

        # ---- a question with a yes ----
        fresh(); play("delete"); check("deleting asks first", until(lambda: s.pending, 20) and mats(), (mats(), came("result"))); time.sleep(.2); check("on the bar", look()[0] == "ask" and look()[3] is False and "Delete order" in bar(), look())
        check("and out loud", until(lambda: "Should I?" in said()), said()); time.sleep(.4); play("no"); check("no: nothing is deleted", until(lambda: came("result")) and mats() and came("held", yes=False) and came("result")[0]["status"] == "declined", (mats(), came("held"), came("result"))); check("the question is gone", look()[3] is True, look()); calm()
        fresh(); play("delete"); until(lambda: s.pending, 20); until(lambda: "Should I?" in said()); time.sleep(.4); play("yes"); check("yes: it is deleted", until(lambda: not mats()) and until(lambda: came("result", status="done")) and len(orders()) == 3, (orders(), came("held"), came("result"))); calm()
        check("and the yes itself is no new request", len(came("job")) == 1, came("job"))

        # ---- a stop ----
        fresh(); play("read"); check("it answers at length", until(lambda: "cable tray" in " ".join(m["text"] for m in came("said"))), came("said")); play("stop")
        check("stop: it is quiet", until(lambda: not s.voice.saying and js("!play&&!held"), 2) and "at the very end" not in said(), said()); calm()
        Script.slow = 5; fresh(); play("edit"); until(lambda: came("working")); play("stop"); check("stop while it works: nothing more happens", until(lambda: came("result", status="stopped"), 4) and until(lambda: "Stopped" in bar(), 2), (came("result"), look())); Script.slow = 0; calm(); time.sleep(1); check("nothing of it was done", not mats(), orders())

        # ---- a connection that drops: the model ----
        desk.close(); desk = Desk("call"); only.clear(); only.add(desk.pid); Script.slow = 1.5; fresh(); play("edit"); until(lambda: came("job")); Script.gone = True; brain.shutdown(); brain.server_close()
        check("the model is gone: he is told, and the request waits", until(lambda: "Nothing answers" in bar(), 12) and s.active, (look(), came("result"), news()[-4:])); Script.slow, Script.gone = 0, False; brain = model()
        check("it is back: the request goes on, once", until(lambda: mats()[2:] == (5, "Urgent"), 20) and until(lambda: came("result", status="done")) and len(came("job")) == 1, (mats(), came("result"), came("step")[-3:])); calm()

        # ---- a connection that drops: the call, in the middle of a question ----
        fresh(); play("delete"); until(lambda: s.pending, 20); until(lambda: "Should I?" in said()); js("fail('The connection dropped');1")
        check("the call drops: the question stays open, unanswered", until(lambda: s.state == "idle") and time.sleep(.4) is None and s.pending and not s.pending["done"].is_set() and look()[3] is False and not js("!!mic"), (s.state, look()))
        check("Talk opens the next call", begin(), look()); check("which asks again before a yes counts", until(lambda: "Should I?" in said()), (said(), s.pending)); time.sleep(.4); play("yes"); check("and then it is done", until(lambda: not mats()), (orders(), came("held"))); calm()

        # ---- dictation ----
        pad = Desk("pad", "pad.ps1"); only.clear(); only.add(pad.pid); time.sleep(.5); fresh(); play("type"); check("\"type what I say\" begins to write", until(lambda: s.mode == "dictate" and s.dictation.on), (s.mode, look(), news()[-5:])); time.sleep(.5)
        play("dear"); check("his words stand in the box", until(lambda: pad.state()["plain"] == "Dear Anna, the package is here."), pad.state()["plain"]); check("the bar says so", look()[0] == "on" and js("way") == "dictate", (look(), js("way"))); play("over")
        check("done: it listens as before", until(lambda: s.mode == "" and js("way") == "") and "Done" in bar(), (s.mode, look())); check("no word of it was taken for a request", not came("job") and pad.state()["plain"] == "Dear Anna, the package is here.", (came("job"), pad.state()["plain"]))
        time.sleep(.5); fresh(); play("hello"); check("and the next words are for it again", until(lambda: "Hello to you" in said()), (said(), news()[-5:])); calm()

        # ---- the end ----
        fresh(); play("hello"); until(lambda: "Hello to you" in said()); Script.slow = 2; calm(); play("hello"); until(lambda: said().count("Hello to you") > 1); calm(); fresh(); server.push(t="toggle"); check("the key ends the call", until(lambda: s.state == "idle" and not js("!!pc||!!mic"))); time.sleep(3); Script.slow = 0; check("the bar rests, and nothing is reported that nobody asked for", bar() == "Terp" and not came("result"), (look(), came("result")))
        broken = [m for m in (json.loads(x) for p in (OUT / "data" / "calls").glob("*.jsonl") for x in p.read_text("utf-8").splitlines()) if m["kind"] == "note" and re.search(r"Error|Exception|broke", m.get("text", ""))]; check("nothing broke on the way", not broken, broken[:3])
    except Exception: import traceback; traceback.print_exc(); check("no surprises", False)
    finally:
        [d.close() for d in (desk, pad) if d]; subprocess.run(["taskkill", "/F", "/T", "/PID", str(window.pid)], capture_output=True); time.sleep(.5); shutil.rmtree(profile, ignore_errors=True)
        s.close(); print(f"{n - len(bad)} of {n}" + ("   FAILED: " + ", ".join(bad) if bad else "")); sys.stdout.flush(); os._exit(bool(bad))


if __name__ == "__main__":
    main()
