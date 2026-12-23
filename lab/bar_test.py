"""The bar at the bottom in its real window, fed the messages the app sends: his words, its words, a yes, his agents and their card. No models, no microphone, no call.
    TERPPILOT_LAB=bar python lab/aside.py lab/bar_test.py"""
from here import LAB, ROOT, SCRATCH
import os, shutil, subprocess, sys, time
from pathlib import Path
sys.path[:0] = [ROOT, LAB]
import app, app_test, stage
OUT = Path(SCRATCH + "/bar-test"); failed = []; n = 0


def check(name, ok, more=""):
    print(("ok    " if ok else "FAIL  ") + name + (f"   {more}" if more != "" else ""), flush=True); ok or failed.append(name)


def ask(server, **f):
    """Runs in the window itself, through the hooks the shell only has with --test."""
    global n
    n += 1; server.push(t="shell", do="test", id=n, **f); end = time.time() + 8
    while time.time() < end:
        for _, m in list(server.seen.queue):
            if m.get("t") == "test" and m.get("id") == n: return m["out"]
        time.sleep(.01)
    raise RuntimeError(f"no answer to {f}")


def screens(server, js, push):
    """Other monitors than this PC has: two, one pulled out, a taskbar elsewhere, a small one."""
    BIG, SIDE = dict(id=1, x=0, y=0, width=1920, height=1080, taskbar=dict(bottom=48)), dict(id=2, x=1920, y=0, width=1536, height=864, scale=1.25, taskbar=dict(bottom=48))
    def now(*some): ask(server, screens=some, changed=True); time.sleep(.6); return ask(server, state=True)
    at = lambda st: (round(st["at"]["x"]), round(st["at"]["y"]))
    ask(server, cursor=dict(x=5, y=5)); js("rest();1"); check("two screens: bottom middle of the main one", at(now(BIG, SIDE)) == (960, 1010), at(ask(server, state=True)))
    ask(server, move=dict(x=3200, y=780)); check("moved to the second one", at(ask(server, state=True)) == (3200, 780)); check("that one pulled out while it runs: the same corner of the main one", (p := at(now(BIG))) == (1600, 996), p)
    check("plugged in again: back where he had it", (p := at(now(BIG, SIDE))) == (3200, 780), p)
    check("the same screen at another size: the same corner", (p := at(now(BIG, dict(SIDE, width=1280, height=720, scale=1.5)))) == (2987, 636), p)
    ask(server, move=dict(x=960, y=1010)); now(BIG)
    for edge, want in (("top", (960, 1058)), ("left", (984, 1058)), ("right", (936, 1058))): check(f"taskbar at the {edge}", (p := at(now(dict(BIG, taskbar={edge: 48})))) == want, p)
    small = dict(id=5, x=0, y=0, width=960, height=540, scale=2, taskbar=dict(bottom=48)); now(small); js("Object.defineProperty(screen,'availHeight',{value:492,configurable:true});1")          # a page asks the real screen, so it is told here
    push(t="agent", do="answer", app="Codex", id="long", name="Long", text="A long answer. " * 300); js("card('Codex/long');1"); time.sleep(.5); st = ask(server, state=True); check("a small screen: the card fits", st["at"]["y"] - st["box"]["h"] >= 0 and st["at"]["y"] <= 492, (st["at"], st["box"])); js("close();1")


def main():
    shutil.rmtree(OUT, ignore_errors=True); (OUT / "data").mkdir(parents=True)
    (OUT / "data/settings.json").write_text('{"glow": 0.4, "record": true}')              # as an older version left it
    server = app.Server(port=app_test.port(47655), logs=OUT / "data/calls"); check("an old settings file with a glow in it loads", "glow" not in server.settings and server.settings["record"] is True, server.settings)
    server.run(); p = stage.shell(server.port, server.key, OUT / "data/shell.json", "--show-in-captures=1", "--test")
    js = lambda code: ask(server, window="capsule", js=code)
    push = lambda **m: (server.push(**m), time.sleep(.12))
    went = lambda **f: [m for _, m in list(server.seen.queue) if all(m.get(k) == v for k, v in f.items())]
    cap = lambda: js("(()=>{const r=$('cap').getBoundingClientRect();return [Math.round(r.width),Math.round(r.height),[...document.querySelectorAll('#line div')].map(d=>d.textContent)]})()")
    shot = lambda name: (app_test.picture(server.windows["capsule"], "x"), shutil.move(app_test.OUT / "x.png", OUT / f"{name}.png"))
    try:
        end = time.time() + 15
        while not (getattr(server, "windows", None) and server.socket) and time.time() < end: time.sleep(.02)
        push(t="ready"); js("pc={};mood='listening';say('','','quiet');1"); time.sleep(.4)
        check("waiting: only the mark", cap()[:2] == [58, 42] and js("$('words').offsetWidth") == 0, cap())
        # his words: at most the newest two lines, steady width, no pile, no loose full stop
        said = ("Okay, so the garden first. The two apple trees by the fence need cutting back before the frost comes, and after that I would like a list of seeds for the spring, sorted by "
                "the week each of them goes into the ground. Oh, and the shed door still sticks, so put that on the list too, please")
        sizes, most, lead = set(), 0, False
        for k in range(12, len(said) + 1, 9):
            server.push(t="heard", text=said[:k], final=False); time.sleep(.012)
            if k % 3 == 0:
                w, h, lines = cap(); time.sleep(.01); most = max(most, len(lines)); lead |= lines[0][:1] in ".,"; sizes.add(js("$('cap').style.getPropertyValue('--w')"))
        check("he talks for long: two lines at most, one width, the newest words", most == 2 and sizes == {"380px"} and "".join(cap()[2]).replace(" ", "") in said.replace(" ", ""), cap())
        server.push(t="heard", text=said, final=False); time.sleep(1.6); push(t="heard", text=said + " .This is more talking out loud", final=False)
        check("after a pause only what is new, and no full stop in front", cap()[2] == ["This is more talking out loud"], cap()[2]); shot("he-talks")
        push(t="heard", text="", final=True); push(t="job", text="Go to Twitter"); push(t="result", status="done", text="Done: Home / X.", ms=185); push(t="heard", text="Go to Twi", final=False)
        check("words that were done already do not come back", cap()[2] == ["Home / X"], cap()[2])
        push(t="heard", text="Go to Twitter. What time is it", final=False); check("but what comes after them does", cap()[2] == ["What time is it"], cap()[2])
        push(t="heard", text="", final=True)
        # work, and a yes
        push(t="job", text="Post this"); check("while it works there is a Stop, and no other button", js("!$('main').hidden&&$('main').textContent==='Stop'&&$('tools').hidden"))
        push(t="hold", what="Post", item="Hello world"); time.sleep(.3); amber = js("getComputedStyle($('cap')).boxShadow"); check("a yes: amber on the bar only", "255, 181, 69" in amber and js("!$('ask').hidden"), amber[:60]); shot("needs-a-yes")
        for name, m, line, box in [
                ("a mail", dict(what='Send: "Noon at the usual place?"', does="It is sent", to="ada@practice.test", place="Inbox - Mail", lines=["Subject: Lunch"]), ["Send", "It is sent · To ada@practice.test · Inbox - Mail"], "Noon at the usual place?\nSubject: Lunch"),
                ("an OK", dict(what="Press OK: Delete 3 files for good?", does="Something is deleted or lost", place="Files"), ["Press OK?", "Something is deleted or lost · Files"], "Delete 3 files for good?"),
                ("an order", dict(what="Place your order", does="This costs money", cost="$49.00", place="Lamp shop"), ["Place your order?", "This costs money, $49.00 · Lamp shop"], "")]:
            push(t="held", yes=False); push(t="hold", item="", **m); time.sleep(.4); got = js("[$('line').innerText,$('sub').textContent,$('item').textContent]")
            check(f"the card for {name}: what happens, to whom, where, with what", line[1] == got[1] and box == got[2] and line[0].rstrip("?") in got[0], got); shot("yes-" + name.split()[1])
        push(t="held", yes=False); push(t="result", status="stopped", text="Left it.", ms=900)
        # one thing for a whole list: how far it is, and a yes with every item on it
        push(t="job", text="Unsubscribe from all"); push(t="bulk", text="4 of 12", item="Shop A sends you mail"); check("a list: how far it is", "4 of 12" in "".join(cap()[2]) and "Shop A" in js("$('cap').innerText"), js("$('cap').innerText")); shot("list-running")
        push(t="hold", what='Press "Unsubscribe" on each of these 30', item="\n".join(f"{k}. Shop number {k} sends you mail" for k in range(1, 31)), many=True); time.sleep(.3)
        box = js("(()=>{const p=$('item'),r=p.getBoundingClientRect(),w=$('ask').getBoundingClientRect();return [p.textContent.split('\\n').length,p.scrollHeight-p.clientHeight,r.top>=0&&w.bottom<=innerHeight,$('cap').innerText.includes('Unsubscribe')]})()")
        check("a yes for thirty: all thirty can be read without scrolling, and what will be pressed", box == [30, 0, True, True], box); shot("list-needs-a-yes")
        push(t="held", yes=False); push(t="result", status="declined", text="Left it.", ms=900)
        # an agent: box, answer, dot, card, a line back
        js("say('','','quiet');1"); push(t="agent", do="sent", app="Grok Bot", id="g1", name="Research", ok=True, why="", waiting=True, text="Hi, this is a test")
        check("asked: a box says so", js("$('chips').textContent") == "Researchanswering", js("$('chips').textContent")); shot("agent-waiting")
        push(t="agent", do="answer", app="Grok Bot", id="g1", name="Research", text="**Hi Rob**, <img src=x onerror=alert(1)> it came through.")
        check("answered: the box says so", js("$('chips').textContent") == "Researchreplied" and js("$('dot').hidden"))
        time.sleep(5.6); check("then only a dot is left", js("$('chips').childElementCount===0&&!$('dot').hidden") and js("$('cap').offsetWidth") == 58); shot("agent-dot")
        spot = js("(()=>{const r=$('dot').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()"); st = ask(server, state=True)
        g = lambda x, y: dict(x=round(st["at"]["x"] - 380 + x), y=round(st["at"]["y"] + 64 - 760 + y))
        ask(server, cursor=g(*spot)); time.sleep(.2); on = ask(server, state=True)["solid"]; ask(server, cursor=g(spot[0], spot[1] - 200)); time.sleep(.2); off = ask(server, state=True)["solid"]
        check("a click on the dot lands on it, one beside it goes through", on is True and off is False, (on, off))
        js("$('dot').click();1"); time.sleep(.4); focus = js("[document.hasFocus(),document.activeElement.id]")
        check("the card: who, what he asked, all of the answer", js("$('card').innerText").split("\n")[0] == "Research" and "Hi, this is a test" in js("$('talk').innerText") and "<img src=x onerror=alert(1)> it came through." in js("$('talk').innerText"), js("$('card').innerText").replace("\n", " | "))
        check("what an agent writes stays text", js("document.querySelectorAll('#talk img').length") == 0 and js("document.querySelector('#talk b').textContent") == "Hi Rob"); shot("card")
        check("the app knows what he is reading", went(t="agent", do="card", id="g1", app="Grok Bot") != []); check("the cursor is in the answer line", focus[1] == "back", focus)
        js("$('back').value='Nice, thanks';$('back').oninput();$('reply').requestSubmit();1"); time.sleep(.2)
        check("an answer goes to that agent", [m["text"] for m in went(t="agent", do="send", id="g1")] == ["Nice, thanks"]); push(t="agent", do="sent", app="Grok Bot", id="g1", name="Research", ok=True, why="", waiting=True, text="Nice, thanks")
        check("and is there once", js("document.querySelectorAll('#talk .me').length") == 2)
        push(t="agent", do="sent", app="Codex", id="x1", name="Fix flaky test", ok=True, why="", waiting=True, text="Did it pass?"); push(t="agent", do="answer", app="Codex", id="x1", name="Fix flaky test", text="It passed.")
        check("a second agent: a tab, marked unread", js("[...document.querySelectorAll('#tabs button')].map(b=>b.textContent+(b.querySelector('.replied')?' *':'')).join()") == "Research,Fix flaky test *", js("$('tabs').innerText"))
        js("document.querySelectorAll('#tabs button')[1].click();1"); time.sleep(.2); check("switching reads it", "It passed." in js("$('talk').innerText") and not js("crew.get('Codex/x1').unread")); shot("card-two")
        js("dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));1"); time.sleep(.2); check("Esc puts it away", js("$('card').hidden") and went(t="agent", do="card")[-1].get("id") is None)
        js("card('Codex/x1');1"); time.sleep(.3); js("dispatchEvent(new Event('blur'));1"); time.sleep(.2); check("so does a click elsewhere", js("$('card').hidden"))
        js("card('Grok Bot/g1');$('open').click();1"); time.sleep(.2); check("its app can be opened", went(t="agent", do="open", app="Grok Bot") != [])
        push(t="work", do="card", id="w1", name="Microphones", state="working", step="Reading", result="", files=[]); push(t="work", do="card", id="w1", name="Microphones", state="done", step="", result="The MV7+ fits.", files=["a.md"])
        js("card('work/w1');1"); time.sleep(.3); check("a background agent uses the same card", "The MV7+ fits." in js("$('talk').innerText") and js("$('reply').hidden") and js("$('open').textContent") == "Open the result"); js("close();1")
        push(t="agent", do="answer", app="Claude and Codex", id="compare", name="The comparison", alone=True, text="They disagree on the price: Claude says ten dollars, Codex says twelve.\n\n- price: Claude 10, Codex 12\n- support: only Codex mentions it")
        js("card('Claude and Codex/compare');1"); time.sleep(.3); check("a comparison can be read, not answered", "only Codex mentions it" in js("$('talk').innerText") and js("$('reply').hidden&&$('open').hidden")); shot("card-compared")
        js("card('Codex/x1');1"); time.sleep(.2); check("and the next agent can be answered again", js("!$('reply').hidden&&$('open').textContent") == "Open Codex"); js("close();1")
        long = "The build fails because of the clock. " * 40; push(t="hold", what=f'Send "What do you think?\n\nPricing page in Claude wrote this:\n\n{long}" to Billing in Codex', item="Billing", who="")
        time.sleep(.4); check("all of a long message is on the card, and the question says where it goes", js("$('item').textContent").count("The build fails") == 40 and "Send this to Billing in Codex?" in js("$('line').innerText").replace("\n", " "), js("$('line').innerText")); shot("hold-long"); push(t="held", yes=False)
        push(t="hold", what="Press Merge pull request", does="Others see it", place="Pull request 12", item="", who="Claude Code"); js("near_(true);1"); time.sleep(.5)
        room = js("(()=>{const w=$('line').getBoundingClientRect(),c=$('cap').getBoundingClientRect(),s=$('sub').getBoundingClientRect(),b=$('yes').getBoundingClientRect();return [w.top-c.top,b.top-s.bottom]})()"); check("a question with lines under it keeps off the edge and off the buttons", min(room) >= 7, room); push(t="held", yes=False)
        # the question: all of it, and a click that was on its way to something else is not a yes
        js("near_(false);clearTimeout(leave);over=false;1"); place = "the shared folder Quarterly Reports 2026 with everything in it, for all 14 members of Contoso Engineering"
        push(t="job", text="Clean up"); push(t="hold", what=f"Delete {place} for good", item="report.xlsx, " * 60 + "last.xlsx", who="Claude Code"); before = len(went(t="answer")); js("$('yes').click();1"); time.sleep(.2)
        check("a long question is there to the last word", js("$('line').textContent") == f"Claude Code: Delete {place} for good?" and js("$('line').scrollHeight-$('line').clientHeight<=4"), js("[$('line').scrollHeight,$('line').clientHeight].join()")); shot("long-question")
        check("a long list fades out where it goes on", js("$('item').classList.contains('more')") and js("$('item').scrollTop=1e6;1") and (time.sleep(.2) or not js("$('item').classList.contains('more')")) and js("$('item').textContent").endswith("last.xlsx"))
        check("a click the moment the card opens is not a yes", len(went(t="answer")) == before); time.sleep(.7); js("$('yes').click();1"); time.sleep(.2); check("a click after that is", [m["yes"] for m in went(t="answer")[before:]] == [True], went(t="answer")[before:])
        push(t="held", yes=True); check("after a yes it works on, and asks for nothing any more", js("$('sub').textContent") == "" and "?" not in js("$('line').textContent") and js("$('main').textContent") == "Stop")
        push(t="result", status="done", text="Done: Deleted it.", ms=2000); push(t="hold", what="Start the report agent", item="", who=""); push(t="held", yes=True)
        check("a yes for work in the background leaves no Stop behind", js("busy") == "" and js("$('main').hidden"), js("busy"))
        # everything else that can happen while it asks: the words over Yes stay the question
        push(t="hold", what="Delete the old report", item="", who="Research agent"); push(t="job", text="Open YouTube"); push(t="ring", text="Tea is ready"); push(t="result", status="done", text="Done: Opened YouTube.", ms=900); js("say('','','quiet');1"); push(t="ring", text="Tea is ready")
        check("whatever else happens, the words over Yes stay the question", js("$('line').textContent") == "Research agent: Delete the old report?" and js("!$('ask').hidden"), js("$('line').textContent"))
        push(t="held", yes=False); check("and what happened meanwhile is shown after it", js("$('line').textContent") == "Tea is ready", js("$('line').textContent"))
        js("pc={close(){}};1"); push(t="hold", what="Post", item="Hi", who=""); push(t="ended", why="The connection dropped"); push(t="held", yes=False); check("a call that drops in the middle of a question says so", js("$('line').textContent") == "The connection dropped", js("$('line').textContent")); js("pc={};mood='listening';say('','','quiet');1")
        push(t="job", text="Stop me"); push(t="stopping"); check("stopping is grey at once", js("document.body.classList.contains('stopped')")); push(t="result", status="stopped", text="Stopped.", ms=10)
        push(t="mode", to="dictate", text="and the second point is that we really need all of the numbers before Friday"); check("typing along: the newest words", js("$('line').textContent").endswith("before Friday"), js("$('line').textContent")); push(t="mode", to="")
        # Talk stays under the mouse that is on its way to it
        mid = "(()=>{const r=$('main').getBoundingClientRect();return Math.round(r.x+r.width/2)})()"
        js("pc=null;mood='idle';learned=3;rest();1"); time.sleep(.4); a = js(mid); js("near_(true);1"); time.sleep(.4); b = js(mid); check("Talk stays where it is when the mouse comes", a == b and js("!$('tools').hidden"), (a, b)); shot("ready-near"); js("near_(false);1"); time.sleep(.5)
        push(t="result", status="done", text="The shop on Mill Street is open until six today. " * 12, ms=900); js("near_(true);1"); time.sleep(.5); low = js("[document.body.classList.contains('long')||!!document.querySelector('.long'),$('cap').getBoundingClientRect().bottom-$('main').getBoundingClientRect().bottom]"); check("beside a long answer Talk stays at the bottom", low[0] and low[1] <= 14, low); js("near_(false);1"); time.sleep(.5)
        # errors, no sound
        push(t="broken", why="No such file: " + "C:" + "/somewhere/deep" * 9 + "/" + "model.bin"); js("near_(true);1"); time.sleep(.3); check("an error can be read to the end", js("$('sub').scrollTop=1e6;$('sub').scrollTop+$('sub').clientHeight>=$('sub').scrollHeight-2&&$('sub').clientHeight>60") and js("$('sub').textContent").endswith("model.bin")); js("near_(false);1"); time.sleep(.5)
        push(t="ready", learned=9); js("ctx=new AudioContext();mic=pretend();ear=meter(mic);pc={};mood='listening';muted=false;say('','','quiet');listen();1"); time.sleep(13.5)
        check("a dead microphone is told", js("$('line').textContent+'|'+$('sub').textContent") == "No sound from your microphone|Is it muted or switched off?", js("$('line').textContent")); shot("no-sound"); js("ear=null;mic=null;say('','','quiet');1")
        # a screen reader
        js("$('aloud').textContent='';1"); push(t="heard", text="and this is me talking", final=False); time.sleep(.6); quiet = js("$('aloud').textContent"); js("pc=null;1"); push(t="saying", text="It is four."); time.sleep(.6)
        check("a screen reader gets the answers, not his own words", quiet == "" and js("$('aloud').textContent") == "It is four." and js("$('cap').ariaLabel") == "TerpPilot, no call", (quiet, js("$('aloud').textContent"), js("$('cap').ariaLabel")))
        # a film over the whole screen
        js("rest();1"); here = server.windows["overlays"][0]; box = dict(x=here["x"], y=here["y"], w=here["w"], h=here["h"]); push(t="shell", do="full", box=box); time.sleep(.3); st = ask(server, state=True)
        ask(server, cursor=dict(x=round(st["at"]["x"]), y=round(st["at"]["y"] - 20))); time.sleep(.3); check("resting over a film: gone, and clicks go to the film", js("$('cap').offsetWidth") == 0 and ask(server, state=True)["solid"] is False)
        push(t="hold", what="Post", item="Hi", who=""); time.sleep(.3); check("a question still comes", js("$('cap').offsetWidth") == 380); push(t="held", yes=False); js("rest();1"); push(t="shell", do="full", box=None); time.sleep(.3); check("and it is back after the film", js("$('cap').offsetWidth") == 208, js("[$('cap').offsetWidth,document.body.className,text.join()].join(' / ')"))
        screens(server, js, push)
        # the call drops while it works: the work stays on the bar, and it rings again by itself. A stand-in for the call and for every microphone
        js("""window.mics=[];window.other='A';const M=navigator.mediaDevices;M.getUserMedia=async()=>{ctx=ctx||new AudioContext();const s=ctx.createMediaStreamDestination().stream;if(window.other==='none')throw new DOMException('x','NotFoundError');mics.push(s);return s};
            M.enumerateDevices=async()=>[{kind:'audioinput',deviceId:'default',label:window.other,groupId:''}];
            window.RTCPeerConnection=class{constructor(){this.connectionState='new';this.iceGatheringState='complete';this.sent=[]}addTrack(t){this.sent.push({track:t,replaceTrack:async t=>{this.sent[0].track=t}})}getSenders(){return this.sent}createDataChannel(){return this.dc={readyState:'open'}}
            async createOffer(){return {}}async setLocalDescription(){this.localDescription={sdp:'v=0'}}close(){this.connectionState='closed'}state(s){this.connectionState=s;this.onconnectionstatechange()}};pc=null;mood='idle';ready=true;how='chatgpt';busy='';holding=false;call();1""")
        time.sleep(.5); js("pc.dc.onopen();1"); check("a call is open", js("live()") and js("mics.length") == 1); push(t="job", text="Post this"); push(t="hold", what="Post", item="Hello world")
        js("pc.state('disconnected');pc.connectionState='connected';1"); time.sleep(5.3); check("a short gap in the wireless ends nothing", js("live()") and not went(t="end", dropped=True))
        js("pc.state('failed');1"); time.sleep(.2); check("the call drops: the question stays open", js("!pc&&holding&&!$('ask').hidden") and len(went(t="end", dropped=True, back=True)) == 1, went(t="end")[-1:])
        push(t="held", yes=True); push(t="ended", why="The connection dropped. I call back when it is there", kept=True); check("and so does the Stop", js("!!busy&&$('main').textContent==='Stop'")); shot("dropped")
        push(t="again", back=True); time.sleep(.5); js("pc.dc.onopen();1"); check("it is back: the call opens again and the work is still there", js("live()&&!!busy") and js("mics.length") == 2)
        push(t="result", status="done", text="Posted.", ms=900)
        js("window.other='B';navigator.mediaDevices.dispatchEvent(new Event('devicechange'));1"); time.sleep(1.2); check("another microphone: the call goes on with that one", js("mics.length===3&&mic===mics[2]&&pc.sent[0].track===mics[2].getAudioTracks()[0]&&mics[1].getAudioTracks()[0].readyState==='ended'"), cap()[2])
        js("navigator.mediaDevices.dispatchEvent(new Event('devicechange'));1"); time.sleep(1); check("a device that is none of its business changes nothing", js("mics.length") == 3)
        js("$('mute').click();window.other='none';mic.getAudioTracks()[0].stop();navigator.mediaDevices.dispatchEvent(new Event('devicechange'));1"); time.sleep(1.2); check("unplugged and none left: it says so, and the call stays", "microphone is gone" in " ".join(cap()[2]) and js("live()"), cap()[2])
        js("window.other='C';navigator.mediaDevices.dispatchEvent(new Event('devicechange'));1"); time.sleep(1.2); check("plugged in again: it goes on, and stays muted", js("mics.length===4&&mic===mics[3]&&muted&&!mic.getAudioTracks()[0].enabled"))
        n0 = js("mics.length"); push(t="ended", why="The connection dropped. I call back when it is there", kept=True); push(t="again", back=True); time.sleep(.4); check("he was muted when it dropped: the microphone does not open by itself", js("!pc&&!mic") and js("mics.length") == n0 and "is back" in " ".join(cap()[2]), cap()[2])
        js("call();1"); time.sleep(.4); js("pc.dc.onopen();1"); n0 = js("mics.length"); push(t="ended", why="The PC was asleep, so the call ended. Press Talk to go on", kept=True); time.sleep(.3); check("after a sleep the microphone is off", js("!pc&&!mic") and js("mics.length") == n0)
        # calm
        loops = js("document.getAnimations().filter(a=>a.effect.getTiming().iterations===Infinity).length"); check("nothing runs on and on", loops == 0 and "infinite" not in (Path(app.HERE) / "ui/capsule.html").read_text("utf-8") + (Path(app.HERE) / "ui/overlay.html").read_text("utf-8"))
        check("no light is asked for any more", not went(t="glow") and not (Path(app.HERE) / "glow.py").exists())
        trouble = went(t="shell trouble") + went(t="shell crash"); check("no trouble in the window", not trouble, trouble[:2])
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
    print("FAILED: " + ", ".join(failed) if failed else "bar: all good"); os._exit(bool(failed))


if __name__ == "__main__":
    main()
