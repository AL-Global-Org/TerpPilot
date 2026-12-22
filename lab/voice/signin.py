"""What happens when he signs in to ChatGPT with another account while TerpPilot is open (it broke his call on 2026-12-22).

    python lab/voice/signin.py          the rules, without a call
    python lab/voice/signin.py live     also real calls with computer-made speech: first on a made-up sign-in that ChatGPT refuses, then after a switch
"""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from here import LAB, ROOT, SCRATCH
import base64, json, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
from types import SimpleNamespace as Fake
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent), str(HERE)]
sys.stdout.reconfigure(encoding="utf-8")
import app, voice; import chatgpt
SCRATCH = Path(SCRATCH + "/calls")
GONE = "unexpected status 401 Unauthorized: Encountered invalidated oauth token for user, failing request, url: https://chatgpt.com/x, auth error code: token_revoked"


def session(answers, now="new"):
    """answers: what each attempt to start a call gives."""
    s = app.Session.__new__(app.Session)
    s.logged, s.did, left = [], [], list(answers)
    def start(sdp, v, items):
        s.did.append("start"); a = left.pop(0)
        if isinstance(a, Exception): raise a
        return a
    v = Fake(signed="old", thread="t", p=Fake(poll=lambda: None), start=start, hang_up=lambda: None, know=lambda t: None)
    v.renew = lambda: (s.did.append("renew"), setattr(v, "signed", now))
    v.lost, v.switched = (lambda e: voice.Voice.lost(v, e)), lambda: v.signed != now
    s.voice, s.host = v, Fake(signed=lambda: s.did.append("told the rest"))
    s.logs, s.door, s.state, s.epoch, s.file = Path(tempfile.mkdtemp(dir=SCRATCH)), threading.Lock(), "idle", 0, None
    s.desktop, s.before, s.log = Fake(eager=True), lambda: [], lambda kind, **f: s.logged.append((kind, f))
    return s


def one_new_try():
    s = session([RuntimeError(GONE), "answer"]); return s.open("offer", None) == "answer" and s.did == ["start", "renew", "told the rest", "start"] and s.state == "live"
def never_a_third():
    s = session([RuntimeError(GONE)] * 5)
    try: s.open("offer", None)
    except RuntimeError as e: return str(e) == voice.OUT and s.did.count("start") == 2 and s.state == "idle" and s.file is None and GONE[:60] in str(s.logged)
def other_trouble_is_not_retried():
    s = session([RuntimeError("unexpected status 500, url: https://chatgpt.com/x")])
    try: s.open("offer", None)
    except RuntimeError as e: return "http" not in str(e) and s.did == ["start"]
def expired_is_said_plainly():
    return voice.plainly(RuntimeError("account/read: Your access token could not be refreshed. Please log out and sign in again.")) == voice.OUT
def switch_while_idle():
    s = session([]); s.follow_account(); s.follow_account(); return s.did == ["renew", "told the rest"]
def switch_waits_for_the_call():
    s = session([]); s.state = "live"; s.follow_account(); a = not s.did; s.state = "idle"; s.follow_account(); return a and s.did == ["renew", "told the rest"]
def signed_out_is_no_switch():
    was, chatgpt.HOME = chatgpt.HOME, SCRATCH / "nothing here"
    try: return chatgpt.account() is None and not voice.Voice.switched(Fake(signed=("a", "b")))
    finally: chatgpt.HOME = was
def opens_without_a_voice():
    v = voice.Voice(lambda *a: None)
    try: v.start("offer")
    except RuntimeError as e: return v.lost(e)
def agents_wait_for_theirs():
    import agents; closed = []; a = agents.Agents.__new__(agents.Agents); a.hub = dict(codex=Fake(close=lambda: closed.append(1))); a.open = {("codex", "1"): 1}
    a.signed(); busy = not closed; a.open = {("claude", "1"): 1}; a.signed(); return busy and closed == [1]


def made_up():
    """A sign-in with the right shape and nothing real in it."""
    part = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    auth = {"chatgpt_account_id": "00000000-0000-0000-0000-000000000000", "chatgpt_plan_type": "pro", "chatgpt_user_id": "nobody"}
    word = ".".join((part(dict(alg="RS256", typ="JWT")), part({"email": "nobody@example.com", "iat": int(time.time()), "exp": int(time.time()) + 86400, "https://api.openai.com/auth": auth}), "bm90IHJlYWw"))
    home = Path(tempfile.mkdtemp(prefix="signin-", dir=SCRATCH))
    (home / "auth.json").write_text(json.dumps(dict(auth_mode="chatgpt", OPENAI_API_KEY=None, last_refresh=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                    tokens=dict(id_token=word, access_token=word, refresh_token="none", account_id=auth["chatgpt_account_id"]))))
    return home


def live():
    from calls import Call
    from desk import Desk
    home, profile = made_up(), Path(tempfile.mkdtemp(prefix="window-", dir=SCRATCH))
    os.environ["CODEX_HOME"], was, chatgpt.HOME = str(home), chatgpt.HOME, home
    look, chatgpt.checked = chatgpt.checked, lambda rpc: None             # Codex asks ChatGPT there since December, and it has to look good until the call
    server = app.Server(port=47716, only=set(), clips=HERE / "clips", logs=SCRATCH / time.strftime("signin-%H%M%S") / "logs")
    server.run(); server.prepare(); del os.environ["CODEX_HOME"]; chatgpt.checked = look
    server.session.voice.signed, chatgpt.HOME = chatgpt.account_of(was), was           # so only the refusal can tell it, not the changed file
    server.session.voice.new_thread()                       # as if it had connected while the sign-in was still good
    window, desk, good = app.edge(server.url + "&test=1", profile, "--headless=new", "--mute-audio"), Desk("call"), []
    try:
        time.sleep(2.5)
        def call(name):
            c = Call(server, desk); a = time.perf_counter(); server.push(t="toggle")
            up = c.until(lambda m: m["t"] in ("open", "failed"), 25); opened = bool(c.last("open"))
            if opened: c.play("hello"); c.silence()
            ok = opened and bool(c.last("said")); good.append(ok)
            print("PASS" if ok else "FAIL", name, f"connected in {round(1000 * (up - a)) if up else None} ms", c.last("failed").get("why", ""))
            if opened: server.push(t="toggle"); c.until(lambda m: m["t"] == "ended", 10)
        call("ChatGPT refuses the old sign-in"); time.sleep(1)
        v = server.session.voice; old, v.signed = v.p.pid, ("another account", None); t = time.time()
        while (v.p is None or v.p.pid == old or v.switched()) and time.time() < t + 15: time.sleep(.1)
        time.sleep(1.5); print("   new connection after", round(time.time() - t, 1), "s"); good.append(v.p.pid != old)
        call("after a switch of accounts")
        log = "".join(p.read_text("utf-8") for p in server.logs.glob("*.jsonl")); good.append("401" in log); print("   refused for real:", "401" in log)
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(window.pid)], capture_output=True); desk.close(); server.session.close(); time.sleep(1)
        shutil.rmtree(profile, ignore_errors=True); shutil.rmtree(home, ignore_errors=True)
    return all(good) and len(good) == 4


if __name__ == "__main__":
    SCRATCH.mkdir(parents=True, exist_ok=True); bad = 0
    for f in (one_new_try, never_a_third, other_trouble_is_not_retried, expired_is_said_plainly, switch_while_idle, switch_waits_for_the_call, signed_out_is_no_switch, opens_without_a_voice, agents_wait_for_theirs, *((live,) if "live" in sys.argv else ())):
        try: ok = bool(f())
        except Exception: import traceback; traceback.print_exc(); ok = False
        bad += not ok; print("PASS" if ok else "FAIL", f.__name__, flush=True)
    os._exit(bool(bad))
