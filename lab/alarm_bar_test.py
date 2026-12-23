"""What rings, on the bar in its real window: the two answers, the chime again and again until one of them, and the question that stays on top. The chime is counted, never heard.

    python lab/aside.py lab/alarm_bar_test.py"""
from here import LAB, ROOT, SCRATCH
import os, shutil, subprocess, sys, time
from pathlib import Path
sys.path[:0] = [ROOT, LAB]
import app, app_test, bar_test, pc, stage, type_test
LAB = os.environ.get("TERPPILOT_LAB", "alarms"); OUT = Path(SCRATCH + "/alarm-bar") / LAB; failed = []
check = lambda name, ok, more="": (print(("ok    " if ok else "FAIL  ") + name + (f"   {more}" if not ok else ""), flush=True), ok or failed.append(name))


def main():
    shutil.rmtree(OUT, ignore_errors=True); (OUT / "data/calls").mkdir(parents=True); ran = []
    server = app.Server(port=47900 + sum(map(ord, LAB)) % 90, logs=OUT / "data/calls"); server.run(); s = type_test.session(server, ran); s.timers = pc.Timers(OUT / "data/timers.json", s.ring, waits=True); s.timers.thread.start()
    p = stage.shell(server.port, server.key, OUT / "data/shell.json", "--show-in-captures=1", "--test"); js = lambda code: bar_test.ask(server, window="capsule", js=code)
    push = lambda **m: (server.push(**m), time.sleep(.15)); shot = lambda name: (app_test.picture(server.windows["capsule"], "x"), shutil.move(app_test.OUT / "x.png", OUT / f"{name}.png"))
    until = lambda test, wait=4: next((True for _ in range(int(wait / .05)) if test() or time.sleep(.05)), False)
    def ring(what, kind=None): s.timers.add(1, what, kind); time.sleep(1.2)
    try:
        until(lambda: getattr(server, "windows", None) and server.socket, 15); server.session = s
        js("window.beeps=[];chime=v=>{beeps.push([Math.round((now()-window.zero)/100)/10,v||.16])};window.zero=now();1"); push(t="ready")
        check("a window under test makes no sound", bar_test.ask(server, window="capsule", state=True).get("silent") is True)
        # an alarm: every five seconds, louder, until Okay
        js("window.zero=now()+1000;1"); ring("Alarm", "alarm"); check("an alarm is on the bar with Snooze and Okay", js("!$('rang').hidden&&/^It.s \\d/.test($('bell').textContent)&&!$('okay').hidden") is True, js("$('bell').textContent")); shot("alarm")
        js("asking=now();$('okay').click();1"); time.sleep(.2); check("a click the moment it opens does not count", s.timers.ringing)
        time.sleep(10.4); b = js("beeps"); check("the chime comes again after 5 and 10 seconds, louder each time", len(b) == 3 and [round(x[0] / 5) for x in b] == [0, 1, 2] and b[0][1] < b[1][1] < b[2][1], b)
        js("$('okay').click();1"); check("Okay: gone, here and in the program", until(lambda: not s.timers.ringing) and until(lambda: js("$('rang').hidden") is True) and not s.timers.list); n = len(js("beeps")); time.sleep(5.5); check("and quiet", len(js("beeps")) == n)
        # a reminder: after 5, 10, 20, 40 and 60 seconds, by a clock that runs ahead
        js("window.beeps=[];1"); ring("to call my mom", "reminder"); check("a reminder says what for", js("$('bell').textContent") == "Time to call your mom.")
        steps = []
        for _ in range(8): steps.append(js("Math.round((ringer.at-now())/1000)")); js("ringer.at=0;strike();1")
        check("a reminder rings after 5, 10, 20, 40 and 60 seconds, then once a minute", steps == [5, 5, 10, 20, 20, 60, 60, 60], steps); js("ringer.end=now()-1;ringer.at=0;window.beeps=[];strike();1"); check("after ten minutes it is silent, and still there", js("beeps.length") == 0 and js("$('rang').hidden") is False)
        # the question comes first
        js("say('','','quiet');1"); push(t="hold", what="Post", item="Hello world", who=""); check("a question covers it", js("$('rang').hidden&&!$('ask').hidden") is True); push(t="held", yes=False); check("and it is back after that", js("!$('rang').hidden&&$('ask').hidden") is True); time.sleep(.8)
        js("$('later').click();1"); check("Snooze: it is set again for ten minutes later", until(lambda: not s.timers.ringing) and len(s.timers.list) == 1 and 590 < s.timers.list[0]["at"] - time.time() <= 600 and until(lambda: "again at" in js("$('line').textContent")), (s.timers.list, js("$('line').textContent")))
        s.timers.list[0]["at"] = time.time(); pc.k.SetEvent(s.timers.poke); check("then it rings once more", until(lambda: js("$('rang').hidden") is False))
        # typed, over a film, while it works, and in a window that opens late
        time.sleep(.3); js("write(true);$('box').value='snooze 20 minutes';$('type').requestSubmit();1"); check("typed: snooze 20 minutes", until(lambda: not s.timers.ringing) and 1190 < s.timers.list[0]["at"] - time.time() <= 1200 and not ran, (s.timers.list, ran)); s.timers.put([])
        js("full=true;rest();1"); check("over a film the bar is gone", js("$('wrap').hidden") is True); ring("tea"); check("but not when something rings", js("$('wrap').hidden") is False and "tea" in js("$('bell').textContent")); shot("film"); js("full=false;1")
        push(t="job", text="Collect the prices"); push(t="step", text="Opening the shop"); check("while it works both are there", js("!$('rang').hidden&&$('main').textContent==='Stop'&&/shop/.test($('line').textContent)") is True, js("$('line').textContent")); shot("works"); push(t="result", status="done", text="Done: All of them.", ms=900)
        js("{const old=ws;old.onclose=null;ringer=null;paint();connect();setTimeout(()=>old.close(),400)}1"); time.sleep(1); check("a page that connects anew shows it as well", until(lambda: js("$('rang').hidden") is False, 6))       # not loaded anew: that would bring the real chime back
        js("$('okay').focus();dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));1"); check("Escape in the bar is an okay", until(lambda: not s.timers.ringing))
        trouble = [m for _, m in list(server.seen.queue) if m.get("t") in ("shell trouble", "shell crash")]; check("no trouble in the window", not trouble, trouble[:2])
    finally:
        s.timers.close(); subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
    print(f"{len(failed)} failed: {failed}" if failed else "all good", flush=True); os._exit(bool(failed))


if __name__ == "__main__": main()
