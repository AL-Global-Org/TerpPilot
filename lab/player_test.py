"""What is playing is asked before every request that needs thought. When Windows does not answer, that must not cost him anything.
    python lab/player_test.py"""
import sys, tempfile, time
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parents[1] / "src")]
import pc
failed, real, starts = [], pc.subprocess.Popen, []


def check(name, ok, more=""): print(("ok    " if ok else "FAIL  ") + name + (f"   {more}" if more != "" else ""), flush=True); ok or failed.append(name)


def helper(code):
    """A stand-in for the helper: this little program in its place."""
    f = Path(tempfile.mkdtemp(prefix="player-")) / "p.py"; f.write_text("import sys, time, json\nsay = lambda **r: print(json.dumps(r), flush=True)\n" + code, "utf-8"); starts.clear()
    pc.subprocess.Popen = lambda cmd, **k: (starts.append(1), real([sys.executable, str(f)], **k))[1]; return pc.Player()


def timed(f):
    t = time.perf_counter()
    try: r = f()
    except pc.Trouble as e: r = str(e)
    return r, time.perf_counter() - t


def main():
    P = helper("time.sleep(1.2)\nsys.exit(1)")                          # as on 2026-12-23: Windows gives no answer, and the helper ends
    r, t = timed(P.glance); check("Windows does not answer: a request waits less than half a second", r == {} and t < .55, f"{t:.2f} s")
    time.sleep(1.5); r, t = timed(P.glance); check("and the next one not at all", r == {} and t < .02 and len(starts) == 1, (f"{t:.3f} s", len(starts)))
    r, t = timed(lambda: P.ask("pause")); check("he says pause: told as soon as the helper has ended, not after 13 seconds", "did not answer" in r and t < 2.5, f"{t:.2f} s"); P.REST = 0
    n = len(starts); P.glance(0); time.sleep(.1); check("after a while it is tried again", len(starts) == n + 1); time.sleep(1.5); P.close()
    P = helper("for x in sys.stdin: say(ok=False, why='no answer')"); P.ask and timed(lambda: P.ask("now")); check("a helper that lives but gets no answer counts as well", P.quiet()); P.close()
    P = helper("time.sleep(.8)\nfor x in sys.stdin: say(ok=True, title='Slow river', by='Mara', playing=True)")
    r, t = timed(P.glance); check("it still wakes up: not waited for", r == {} and t < .55, f"{t:.2f} s"); time.sleep(.8)
    r, t = timed(P.glance); check("awake it tells at once what is playing", r.get("title") == "Slow river" and t < .2, (r, f"{t:.3f} s"))
    r, t = timed(lambda: P.ask("now")); check("and whoever asks directly gets it, too", isinstance(r, dict) and r["playing"], r); check("one helper for all of it", len(starts) == 1, len(starts)); P.close()
    P = helper("for x in sys.stdin: time.sleep(.7); say(ok=True, title='Slow river', by='Mara', playing=True)")
    timed(lambda: P.ask("now")); r, t = timed(P.glance); check("a PC that always takes too long: nothing yet", r == {} and t < .55, (r, f"{t:.2f} s")); time.sleep(.6)
    r, t = timed(P.glance); check("the next request gets what the last one did not wait for", r.get("title") == "Slow river" and t < .55, (r, f"{t:.2f} s")); time.sleep(.6)
    P.GOOD = 0; r, t = timed(P.glance); check("but nothing old", r == {}, r); time.sleep(.5); P.close()
    P = helper("for x in sys.stdin: say(ok=False, why='nothing is playing')"); timed(lambda: P.ask("pause")); check("that nothing plays is an answer", not P.quiet()); P.close()
    pc.subprocess.Popen = real; print("all good" if not failed else f"{len(failed)} failed: {failed}"); sys.exit(bool(failed))


if __name__ == "__main__": main()
