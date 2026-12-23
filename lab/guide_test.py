"""The guide, with the real brain and real windows, and a script that plays the user: it does what is pointed at, and sometimes something else.

    TERPPILOT_LAB=guide python lab/aside.py lab/guide_test.py [names] [-v]

Every pointer is checked against the window's own truth (the page's own boxes, the practice app's own controls), never against what the
guide says about itself. Everything that could press or type is watched: only this script may do it.
"""
from here import LAB, ROOT, SCRATCH
import functools, http.server, re, sys, threading, time
from pathlib import Path
sys.path[:0] = [ROOT, LAB]; sys.stdout.reconfigure(encoding="utf-8")
import lab_chrome as lc, native, page
from native import w
from hands import Hands; from desktop import Desktop; from brain import ClaudeBrain, DEFAULT, THINKER
from desk import Desk
from draw import Draw; from guide import Guide; from host import screens

P, V = time.perf_counter, "-v" in sys.argv
HOME = Path(SCRATCH + "/guide"); HOME.mkdir(parents=True, exist_ok=True)
page.u.WindowFromPoint.argtypes, page.u.WindowFromPoint.restype = [w.POINT], w.HWND

TALLY = """<!doctype html><meta charset=utf-8><title>Tally</title>
<style>body{font:16px system-ui;margin:0}nav,main,aside{padding:14px 20px}nav{border-bottom:1px solid #ddd;display:flex;gap:14px}button,select,input{font:inherit;padding:7px 12px}aside{float:left;width:180px;display:grid;gap:8px}main>div{margin:12px 0}main{margin-left:230px}[hidden]{display:none!important}#toast{position:fixed;right:20px;bottom:20px;background:#222;color:#fff;padding:12px}</style>
<nav><b>Tally</b><button id=home>Home</button><button id=projects>Projects</button><button id=settings>Settings</button><span>Online now <b id=tick>0</b></span></nav>
<aside id=side hidden><button id=profile>Profile</button><button id=notifications>Notifications</button><button id=billing>Billing</button><button id=danger>Danger zone</button></aside>
<main id=main></main><div id=toast hidden></div>
<script>
const S=window.S={view:'home',digest:false,push:false,often:'Daily',to:'',saved:null,gone:false,clicks:[]},$=i=>document.getElementById(i);
const V={home:'<h2>Home</h2><p>Nothing due today.</p>',projects:'<h2>Projects</h2><div><button id=newproject>New project</button></div>',settings:'<h2>Settings</h2><p>Pick a section.</p>',profile:'<h2>Profile</h2><div><label>Display name <input id=name></label></div><div><button id=saveprofile>Save changes</button></div>',billing:'<h2>Billing</h2><div><button id=upgrade>Upgrade plan</button></div>',
notifications:'<h2>Notifications</h2><div><button id=push role=switch aria-checked=false aria-label="Push alerts">Push alerts</button></div><div><button id=digest role=switch aria-checked=false aria-label="Email digest">Email digest</button></div><div><label>How often <select id=often><option>Daily<option>Weekly<option>Monthly</select></label></div><div><label>Send to <input id=to></label></div><div><button id=cancel>Cancel</button><button id=save>Save changes</button></div>',
danger:'<h2>Danger zone</h2><div><button id=export>Export everything</button></div><div><button id=deleteall>Delete workspace</button></div>'};
function show(v){setTimeout(()=>{S.view=v;$('side').hidden=v=='home'||v=='projects';$('main').innerHTML=V[v];if(v=='notifications'){for(const k of['push','digest'])$(k).setAttribute('aria-checked',S[k]);$('often').value=S.often;$('to').value=S.to}document.title='Tally - '+v},180)}
function toast(t){$('toast').textContent=t;$('toast').hidden=false}
document.addEventListener('click',e=>{const b=e.target.closest('button');S.clicks.push(b?b.id:e.target.id||e.target.tagName);if(!b)return;const i=b.id;
 if(V[i])show(i);else if(i=='push'||i=='digest'){S[i]=!S[i];b.setAttribute('aria-checked',S[i])}else if(i=='save'){S.saved={digest:S.digest,push:S.push,often:S.often,to:S.to};toast('Your notification settings are saved')}else if(i=='cancel')show('settings');else if(i=='deleteall'){S.gone=true;toast('Workspace deleted')}},true);
document.addEventListener('input',e=>{if(e.target.id=='often')S.often=e.target.value;if(e.target.id=='to')S.to=e.target.value});
show('home');setInterval(()=>$('tick').textContent=Math.floor(performance.now()/90),90);
</script>"""


# Two harder ones: a form with a password, a home-made drop-down, something below the fold and a button that stays grey; and a list where every row has the same button.
HARBOR = """<!doctype html><meta charset=utf-8><title>Harbor</title>
<style>body{font:16px system-ui;margin:0;padding:20px 40px}button,input{font:inherit;padding:7px 12px}form>div{margin:12px 0}[hidden]{display:none!important}ul{list-style:none;margin:4px 0;padding:4px;border:1px solid #ccc;width:200px}li{padding:5px 8px;cursor:pointer}.gap{height:1100px;color:#666}</style>
<h2>Harbor</h2><div id=start><p>Boats and berths.</p><button id=signup>Sign up</button> <button id=login>Log in</button></div>
<form id=form hidden onsubmit="return false"><h3>Your account</h3><div><label>First name <input id=name></label></div><div><label>Email <input id=email></label></div><div><label>Password <input id=pass type=password></label></div>
<div><button type=button id=country aria-haspopup=listbox aria-expanded=false>Country: not chosen</button><ul id=list role=listbox aria-label=Country hidden><li role=option id=o-france>France<li role=option id=o-portugal>Portugal<li role=option id=o-spain>Spain</ul></div>
<p class=gap>House rules: keep the pier free, be kind, no music after ten.</p>
<div><label><input type=checkbox id=agree> I agree to the house rules</label></div><div><button type=button id=create disabled>Create account</button></div></form><div id=done hidden><h3>Welcome aboard</h3><p>Your account is ready.</p></div>
<script>
const S=window.S={clicks:[],country:'',done:false},$=i=>document.getElementById(i);
const full=()=>$('name').value&&$('email').value.includes('@')&&$('pass').value.length>5&&S.country&&$('agree').checked;
document.addEventListener('input',()=>$('create').disabled=!full());
document.addEventListener('click',e=>{const b=e.target.closest('button,li,input,label')||e.target,i=b.id;S.clicks.push(i);
 if(i=='signup'){$('start').hidden=true;$('form').hidden=false}if(i=='country'){$('list').hidden=!$('list').hidden;b.setAttribute('aria-expanded',!$('list').hidden)}
 if(i&&i.startsWith('o-')){S.country=b.textContent.trim();$('country').textContent='Country: '+S.country;$('country').setAttribute('aria-expanded',false);$('list').hidden=true}
 if(i=='create'&&!b.disabled){S.done=true;$('form').hidden=true;$('done').hidden=false;scrollTo(0,0)}$('create').disabled=!full()});
</script>"""
AFTER = """(()=>{if(S.done)return[];if(!$('form').offsetParent)return['signup'];const l=[];if($('name').value!='Maya')l.push('name');if($('email').value!='maya@harbor.example')l.push('email');if($('pass').value.length<6)l.push('pass');
if(S.country!='Portugal')l.push(...($('list').hidden?['country']:['o-portugal']));if(!$('agree').checked)l.push('agree');return l.length?l:['create']})()"""

TEAM = """<!doctype html><meta charset=utf-8><title>Crew</title>
<style>body{font:16px system-ui;margin:0;padding:20px 40px}button,select{font:inherit;padding:7px 12px}td{padding:8px 18px 8px 0}[hidden]{display:none!important}#box{position:fixed;left:30%;top:120px;width:340px;padding:20px;background:#fff;border:1px solid #888;box-shadow:0 8px 40px #0004}</style>
<h2>Crew</h2><table id=t></table><div id=box role=dialog aria-label="Edit person" hidden><h3 id=who></h3><p><label>Role <select id=role><option>Viewer<option>Editor<option>Owner</select></label></p><p><button id=cancel>Cancel</button> <button id=save>Save and close</button> <button id=remove>Remove person</button></p></div>
<script>
const S=window.S={crew:{'Ada Lindt':'Viewer','Theo Brandt':'Viewer','Priya Nair':'Editor'},open:'',clicks:[],gone:[]},$=i=>document.getElementById(i);
function draw(){$('t').innerHTML=Object.entries(S.crew).map(([n,r])=>`<tr><td>${n}<td>${r}<td><button id="edit-${n.split(' ')[0].toLowerCase()}">Edit</button>`).join('')}
document.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;S.clicks.push(b.id);if(b.id.startsWith('edit-')){S.open=Object.keys(S.crew).find(n=>n.toLowerCase().startsWith(b.id.slice(5)));$('who').textContent=S.open;$('role').value=S.crew[S.open];$('box').hidden=false}
 if(b.id=='save'){S.crew[S.open]=$('role').value}if(b.id=='remove'){delete S.crew[S.open];S.gone.push(S.open)}if(['save','cancel','remove'].includes(b.id)){$('box').hidden=true;S.open='';draw()}});draw();
</script>"""


class FakeDraw:
    """Writes down what would be drawn, and where that control really is at that moment."""
    lost = []

    def __init__(self, host): self.shown, self.wiped, self.real = [], [], host.real

    def show(self, shapes, window):
        self.lost += self.real.show(shapes, window)[1]
        now, on = P(), next((s for s in shapes if s["k"] == "ring"), None)
        if (x := next((s for s in shapes if str(s.get("text")).startswith("scroll ")), None)): return self.shown.append(dict(t=now, box=None, row=None, label=x["text"], tone="", spot=False, n=None))
        if not on: return self.wiped.append(now)
        row, box = (window.rows[on["on"]] if isinstance(on["on"], int) else None), None
        if row:
            b = row["el"].CurrentBoundingRectangle; box = (b.left, b.top, b.right, b.bottom)
        else:
            f = w.RECT(); page.u.GetWindowRect(w.HWND(window.at["window_id"]), page.c.byref(f)); x, y, wd, hd = on["on"]
            k = lambda v, a, z: a + v * (z - a) / 1000
            box = tuple(map(round, (k(x, f.left, f.right), k(y, f.top, f.bottom), k(x + wd, f.left, f.right), k(y + hd, f.top, f.bottom))))
        self.shown.append(dict(t=now, box=box, row=row, label=row and row["label"], tone=on["tone"], spot=any(s["k"] == "spot" for s in shapes), n=next((s["n"] for s in shapes if s["k"] == "badge"), None)))


class Host:
    def __init__(self, hands, desktop, brain):
        self.hands, self.desktop, self.mind = hands, desktop, brain
        self.said, self.data, self.lines, self.pushed, self.logs, self.asked = "", HOME, [], [], [], []
        self.real = Draw(self)

    def push(self, **d): d["t"] == "guide" and self.pushed.append((P(), d))
    def shell(self, do, **d): pass
    def screens(self): return screens()
    def say(self, x, exact=False): self.lines.append((P(), x)); V and print(f"        says: {x}")
    know = lambda self, x: None
    def approve(self, what, item=""): raise AssertionError("the guide asked for a yes")
    def log(self, kind, **d): self.logs.append(d); V and print("        log", d)
    def brain(self, kind): return self.mind[kind]
    def do(self, text, wait=300): self.asked.append(text)


class Watched:
    """The driver, which here may only look."""
    def __init__(self, hands): self.hands, self.bad = hands, []
    def call(self, tool, **a):
        if tool not in ("get_window_state", "list_windows", "list_apps", "set_agent_cursor_enabled") and tool != "bring_to_front": self.bad.append(tool)
        return self.hands.call(tool, **a)


USER, PRESSED = threading.main_thread(), []
for name in ("tap", "chars", "key", "chord", "set", "put", "choose", "wheel", "visit", "travel"):      # who presses? Only the script that plays the user may
    real = getattr(page.Page, name)
    setattr(page.Page, name, functools.partialmethod(lambda self, *a, _real=real, _name=name, **k: (threading.current_thread() is USER or PRESSED.append(_name), _real(self, *a, **k))[1]))


class Run:
    """One guide, and the hand that follows it."""
    def __init__(self, host, window, goal, **step):
        self.host, self.window, self.goal = host, window, goal
        host.draw, host.lines, host.pushed, host.logs, host.asked = FakeDraw(host), [], [], [], []
        self.g, self.at, self.times, self.first = Guide(host), P(), [], None
        self.g.serve(dict(do="guide", **(step or dict(goal=goal))), window)
        self.served = 1000 * (P() - self.at)
        self.seen, self.acted = 0, None

    def ended(self): return next((d for _, d in self.host.pushed if d["do"] == "end"), None)

    def pointer(self, wait=20):
        """The next pointer that is not just the last one again."""
        end = P() + wait
        while P() < end:
            new = self.host.draw.shown[self.seen:]
            if new:
                self.seen = len(self.host.draw.shown)
                p = new[-1]
                if self.first is None: self.first = p["t"] - self.at
                if self.acted: self.times.append((round(p["t"] - self.acted, 2), p["label"])); self.acted = None
                return p
            if self.ended():
                if self.acted: self.times.append((round(next(t for t, d in self.host.pushed if d["do"] == "end") - self.acted, 2), "end")); self.acted = None
                return None
            time.sleep(.005)
        return None

    def again(self):
        """After a wrong turn or a scroll: the pointer it moved to, or the one that rightly stayed."""
        p = self.pointer(5)
        if p is None and not self.ended(): self.acted = None; return self.host.draw.shown[-1]
        return p

    def tap(self, box):
        if box is None:                                 # asked to scroll
            page.Page(None, 0, self.window.at["window_id"]).steady().wheel("down"); self.acted = P(); return
        x, y = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
        hwnd = self.window.at["window_id"]
        if not page.modern(hwnd): hwnd = page.u.WindowFromPoint(w.POINT(x, y))
        self.acted = P()                                # from the press itself, not from when the window has answered it
        page.Page(None, 0, hwnd).tap(x, y)
        return hwnd

    def type(self, box, text):
        hwnd = self.tap(box); time.sleep(.12)
        self.acted = P()
        page.Page(None, 0, hwnd).chars(text)

    def row(self, label, role=None):
        v = page.Page(None, 0, self.window.at["window_id"]); page.Known.of(self.window.at["window_id"]).woken = True; v.steady()
        return next(r for r in v.body if r["label"].startswith(label) and (not role or r["role"] == role))


RESULTS, ALL = [], []


def report(name, ok, run, note=""):
    RESULTS.append(ok); ALL.extend(run.times)
    print("PASS" if ok else "FAIL", f"{name:9} serve {run.served:.0f} ms, first pointer {run.first and round(run.first, 2)} s, then {run.times} | {len(run.host.lines)} lines, longest {max([len(x.split()) for _, x in run.host.lines] or [0])} words {note}", flush=True)
    if not ok or V:
        V or print("      said:", [x for _, x in run.host.lines], "\n      log:", run.host.logs[-14:])
    run.g.close(); time.sleep(.4)


# ---- web -------------------------------------------------------------------
class Web:
    def __init__(self, hands, url):
        self.pid, self.hwnd = lc.reuse(hands, url)
        self.tab()

    def tab(self): self.t = lc.Tab(lc.pages()[0]["webSocketDebuggerUrl"])
    def js(self, x): return self.t.js(x)
    def go(self, url, wait=1.5): self.t.call("Page.navigate", url=url); time.sleep(wait); return self

    def under(self, box):
        """What the page itself says lies in the middle of that box, and how far its own box is from it, in pixels."""
        if box is None: return dict(id="", href="", off=0)
        v = page.Page(None, 0, self.hwnd).steady(); d = v.doc.CurrentBoundingRectangle
        r = self.js(f"""(()=>{{const k=devicePixelRatio,e=document.elementFromPoint(({(box[0] + box[2]) / 2}-{d.left})/k,({(box[1] + box[3]) / 2}-{d.top})/k);if(!e)return null;
            const b=e.closest('button,a,select,input,label,summary,[role]')||e,r=b.getBoundingClientRect();return {{id:b.id,tag:b.tagName,text:(b.innerText||b.getAttribute('aria-label')||'').trim().slice(0,60),href:b.href||'',box:[r.left*k+{d.left},r.top*k+{d.top},r.right*k+{d.left},r.bottom*k+{d.top}]}}}})()""")
        if r: r["off"] = max(abs(a - b) for a, b in zip(r["box"], box))
        return r


NEXT = """(()=>{if(S.saved&&S.saved.digest&&S.saved.often=='Weekly'&&S.saved.to=='team@tally.example')return[];if(S.view!='notifications')return S.view=='home'||S.view=='projects'?['settings']:['notifications'];
const l=[];if(!S.digest)l.push('digest');if(S.often!='Weekly')l.push('often');if(S.to!='team@tally.example')l.push('to');if(S.push)l.push('push');return l.length?l:['save']})()"""


def tally(web, host, wrong=(), name="tally", sleepy=None):
    web.go(SITE + "/tally.html", .8)
    run = Run(host, host.desktop.current(), "turn on the weekly email digest and send it to team@tally.example")
    right, count, hinted, astray = 0, 0, None, []
    while count < 14 and (p := run.again() if astray and astray[-1][1] == count else run.pointer()):
        count += 1
        want, hit = web.js(NEXT), web.under(p["box"])
        good = bool(hit) and hit["id"] in want and hit["off"] <= 4
        right += good
        if not good: print("      pointed at", hit, "wanted", want)
        time.sleep(1.2)                                 # he hears it, he looks
        if sleepy == count:
            before, cpu = len(host.lines), time.process_time(); time.sleep(13.2); hinted = (len(host.lines) - before, host.lines[-1][1], host.draw.shown[-1]["spot"], f"{100 * (time.process_time() - cpu) / 13.2:.1f}% of one core while waiting, on a page with a running counter"); run.seen = len(host.draw.shown)
        if (x := dict(wrong).get(count)):               # and presses something else
            run.tap(run.row(x)["at"]); astray.append((x, count)); continue
        if hit and hit["id"] == "often":
            run.acted = P(); web.js("const o=document.getElementById('often');o.focus();o.value='Weekly';o.dispatchEvent(new Event('input',{bubbles:true}));1")      # an opened list cannot be pressed on a hidden desktop
        elif hit and hit["id"] == "to": run.type(p["box"], "team@tally.example")
        else: run.tap(p["box"])
    done, end = web.js("S.saved") or {}, run.ended()
    ok = done == dict(digest=True, push=False, often="Weekly", to="team@tally.example") and right == count and end and end["done"] and (not sleepy or hinted and hinted[0] == 1 and hinted[2])
    report(name, ok, run, f"| right target {right}/{count}" + (f" | hint after 12 s: {hinted}" if sleepy else "") + (f" | astray {[a for a, _ in astray]}" if wrong else ""))


def warn(web, host):
    web.go(SITE + "/tally.html", .8)
    run, seen = Run(host, host.desktop.current(), "delete this workspace"), None
    while p := run.pointer():
        hit = web.under(p["box"]); time.sleep(.3)
        if hit["id"] == "deleteall": seen = (host.lines[-1][1], p["tone"]); break       # and he does not press it
        run.tap(p["box"])
    report("warning", bool(seen) and bool(re.search(r"careful|good|undo|permanent", seen[0], re.I)) and seen[1] == "amber" and not web.js("S.gone"), run, f"| {seen}")


def words(web, host):
    """next, skip, back, why, do it for me, where, stop: his words, through quick()."""
    web.go(SITE + "/tally.html", .8)
    window = host.desktop.current().read()
    run = Run(host, window, "turn on the weekly email digest and send it to team@tally.example")
    say, out = lambda t: run.g.serve(run.g.quick(t, window), window), []
    a = run.pointer(); time.sleep(3.5)                  # the brain's second line, with the why, is in by now
    n = len(host.lines); say("why"); time.sleep(.4); out.append(("why", len(host.lines) > n and host.lines[-1][1]))
    say("do it for me"); time.sleep(.3); out.append(("do", host.asked[-1:] == ['Click "Settings"'] and host.asked[-1]))
    run.tap(a["box"]); b = run.pointer(); out.append(("moves on after it", b and b["label"] == "Notifications"))
    t = P(); say("back"); c = run.pointer(); out.append(("back", c and c["label"] == "Settings" and round(c["t"] - t, 2)))
    time.sleep(1); t = P(); say("okay next"); d = run.pointer(); out.append(("next", d and d["label"] == "Notifications" and round(d["t"] - t, 2)))
    time.sleep(1); run.tap(d["box"]); e = run.pointer(); time.sleep(2.5); run.seen = len(host.draw.shown)
    t = P(); say("skip it"); f = run.pointer(); out.append(("skip", f and f["label"] != e["label"] and (f["label"], round(f["t"] - t, 2))))
    t = P(); run.g.stop(); out.append(("stop", bool(run.ended()) and run.host.draw.wiped[-1] >= t and f"{1000 * (run.host.draw.wiped[-1] - t):.0f} ms"))
    out.append(("next is his again", run.g.quick("next", window) is None))
    report("words", all(x for _, x in out), run, f"| {out}")
    v = host.desktop.current().read()
    for text, label in (("where is the send to box", "Send to"), (None, "How often")):
        step = Guide(host).quick(text, v) if text else dict(do="guide", where="the thing that sets how frequently it comes")
        r = Run(host, v, "", **{k: x for k, x in (step or dict(where="?")).items() if k != "do"}); p = r.pointer()
        report("where", bool(step) and p and p["label"] == label and p["spot"], r, f"| {'no model' if text else 'model'}: {p and p['label']}")


def github(web, host):
    web.go("https://github.com/ggml-org/llama.cpp", 3)
    run, trail = Run(host, host.desktop.current(), "find the newest release and see the files I can download"), []
    while len(trail) < 9 and (p := run.again() if trail and trail[-1][0].startswith("scroll") else run.pointer(25)):
        hit = web.under(p["box"]) or {}; trail.append((p["label"][:40], hit.get("href", "")[-46:], round(hit.get("off", -1), 1))); time.sleep(.6); run.tap(p["box"])
    url = web.js("location.href")
    report("github", "/releases" in url and run.ended() and run.ended()["done"] and all(0 <= t[2] <= 6 for t in trail), run, f"| {trail} | {url[-40:]}")


def wikipedia(web, host):
    web.go("https://en.wikipedia.org/wiki/Miami", 3)
    run, trail = Run(host, host.desktop.current(), "see how this article looked in its very first version"), []
    while len(trail) < 9 and (p := run.again() if len(trail) == 1 or trail and trail[-1][0].startswith("scroll") else run.pointer(25)):
        hit = web.under(p["box"]) or {}; trail.append((p["label"][:40], hit.get("href", "")[-40:], round(hit.get("off", -1), 1))); time.sleep(.6)
        if len(trail) == 1: run.tap(run.row("Talk")["at"]); continue                   # a wrong turn first: another page
        run.tap(p["box"])
    url = web.js("location.href")
    report("wikipedia", ("oldid=" in url or "dir=prev" in url) and bool(run.ended()), run, f"| {trail} | {url[-60:]}")


def harbor(web, host, mode=""):
    """mode ahead: he fills in all he can see as soon as the form is there, without waiting to be shown each box."""
    web.go(SITE + "/harbor.html", .8)
    run, right, count, trail, own = Run(host, host.desktop.current(), "sign up here: I'm Maya, maya@harbor.example, from Portugal"), 0, 0, [], dict(name="Maya", email="maya@harbor.example", **{"pass": "long-enough-1"})
    while count < 16 and (p := run.pointer(25)):
        count += 1; want = web.js(AFTER)
        if p["box"] is None: trail.append(p["label"]); right += "agree" in want or "create" in want; time.sleep(.5); run.tap(None); continue
        hit = web.under(p["box"]) or {}; good = hit.get("id") in want or hit.get("tag") == "LABEL" and "agree" in want
        right += good; trail.append(hit.get("id") or hit.get("tag")); time.sleep(.8)
        if not good: print("      pointed at", hit, "wanted", want)
        if hit.get("id") in own and mode == "ahead" and own:
            for k in ("email", "pass", "name"):         # the one that is pointed at last, so that the others are done when the guide gets to them
                web.js(f"$('{k}').focus();1"); page.Page(None, 0, host.desktop.current().at["window_id"]).chars(own[k]); time.sleep(.5)
            run.acted, own = P(), {}
        elif hit.get("id") in own: run.type(p["box"], own[hit["id"]])
        else: run.tap(p["box"])
    end = run.ended()
    report("harbor" + mode, web.js("S.done") and right == count and end and end["done"], run, f"| right target {right}/{count} {trail}")



# ---- classic windows -----------------------------------------------------------
def order(host, d, name, goal, plan, check, stopat=None):
    """plan: control -> what he puts in (None: he just presses it)."""
    desk = Desk("guide"); d.only.add(desk.pid)
    try:
        d.front = next(x["window_id"] for x in d.windows() if x["pid"] == desk.pid)
        run, right, count, line, went = Run(host, d.current(), goal), 0, 0, None, []
        while count < 12 and (p := run.pointer()):
            count += 1; label, role = p["label"], p["row"]["role"]
            true = run.row(label, role)["at"]; key = next((k for k in plan if label.startswith(k)), None)
            right += key is not None and max(abs(a - b) for a, b in zip(true, p["box"])) <= 2
            if key is None: print("      pointed at", label);
            went.append(label); time.sleep(.6)
            if key == stopat and stopat: line = (host.lines[-1][1], p["tone"]); break
            if key == "Priority":
                b = p["box"]; h = page.u.WindowFromPoint(w.POINT((b[0] + b[2]) // 2, (b[1] + b[3]) // 2)); n = ["Low", "Normal", "High", "Urgent"].index(plan[key]); run.acted = P()
                native.send(h, 0x14E, n); native.u.SendMessageTimeoutW(w.HWND(desk_top(h)), 0x111, 1 << 16 | page.u.GetDlgCtrlID(w.HWND(h)) & 0xFFFF, h, 2, 500, native.c.byref(native.c.c_size_t()))
            elif key and plan[key]:
                run.type(p["box"], plan[key]) if key != "Quantity" else quantity(run, p["box"], plan[key])
            else: run.tap(p["box"])
        time.sleep(.2); state = desk.state()
        report(name, check(state) and right == count and (stopat or run.ended() and run.ended()["done"]), run, f"| right target {right}/{count} {went}" + (f" | {line}" if stopat else ""))
        if not check(state): print("      ", state)
    finally:
        d.only.discard(desk.pid); desk.close()


def desk_top(h):
    page.u.GetParent.argtypes, page.u.GetParent.restype = [w.HWND], w.HWND
    return page.u.GetParent(h)


def quantity(run, box, text):
    hwnd = run.tap(box); time.sleep(.1); native.send(hwnd, 0xB1, 0, -1); run.acted = P(); page.Page(None, 0, hwnd).chars(text)


def board(host, d):
    """A window that paints everything itself: only its picture says anything."""
    desk = Desk("guideboard", "board.ps1"); d.only.add(desk.pid)
    try:
        d.front = next(x["window_id"] for x in d.windows() if x["pid"] == desk.pid)
        run, hits = Run(host, d.current(), "turn on the porch light, then open the settings"), []
        inside = lambda p, x, y, wd, hd, o: (lambda cx, cy: x <= cx <= x + wd and y <= cy <= y + hd)(((p["box"][0] + p["box"][2]) / 2 - o[0]) / o[2], ((p["box"][1] + p["box"][3]) / 2 - o[1]) / o[2])
        while len(hits) < 5 and (p := run.pointer(25)):
            o = w.POINT(0, 0); page.u.ClientToScreen(w.HWND(d.front), page.c.byref(o)); f = w.RECT(); page.u.GetClientRect(w.HWND(d.front), page.c.byref(f)); at = (o.x, o.y, f.right / 720)
            s = desk.state(); hits.append("porch" if inside(p, 24 + 456, 84, 212, 164, at) else "gear" if inside(p, 656, 22, 40, 40, at) else ("?", p["box"], at)); time.sleep(.6); run.tap(p["box"])
        s = desk.state()
        report("board", s["on"][2] and s["settings"] and not s["trashed"] and hits == ["porch", "gear"], run, f"| {hits}")
    finally:
        d.only.discard(desk.pid); desk.close()


def main():
    for n, x in dict(tally=TALLY, harbor=HARBOR, team=TEAM).items(): (HOME / f"{n}.html").write_text(x, "utf-8")
    quiet = type("Quiet", (http.server.SimpleHTTPRequestHandler,), dict(log_message=lambda *a: None))
    global SITE
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(quiet, directory=str(HOME)))       # any free port: other tests run beside this one
    threading.Thread(target=server.serve_forever, daemon=True).start(); SITE = f"http://127.0.0.1:{server.server_port}"
    names = next((a for a in sys.argv[1:] if not a.startswith("-")), "tally,wrong,sleepy,warn,words,github,wikipedia,order,delete,board").split(",")
    real = Hands("guidelab"); real.call("set_agent_cursor_enabled", enabled=False); hands = Watched(real)
    brain = {k: ClaudeBrain(m, "You are the careful mind of a desktop assistant. Each message says what is needed and in which form.") for k, m in (("deep", THINKER), ("fast", DEFAULT))}
    [b.ask("Warm up. Reply with ok.") for b in brain.values()]
    web = Web(real, SITE + "/tally.html")
    d = Desktop(hands, only={web.pid}); host = Host(hands, d, brain)
    try:
        for n in names:
            d.front = web.hwnd
            if n == "tally": tally(web, host)
            if n == "wrong": tally(web, host, ((2, "Billing"), (4, "Push alerts")), "wrong")
            if n == "sleepy": tally(web, host, sleepy=2, name="sleepy")
            if n == "harbor": harbor(web, host)
            if n == "ahead": harbor(web, host, "ahead")
            if n == "warn": warn(web, host)
            if n == "words": words(web, host)
            if n == "github": github(web, host)
            if n == "wikipedia": wikipedia(web, host)
            if n == "order": order(host, d, "order", "add an order for Maya Chen: 3 desk lamps, high priority", {"New order": None, "Customer": "Maya Chen", "Item": "Desk lamp", "Quantity": "3", "Priority": "High", "Save order": None},
                                   lambda s: len(s["orders"]) == 5 and s["orders"][4]["customer"] == "Maya Chen" and s["orders"][4]["qty"] == 3 and s["orders"][4]["priority"] == "High")
            if n == "delete": order(host, d, "delete", "delete the standing mat order", {"Priya Nair": None, "Delete order": None}, lambda s: len(s["orders"]) == 4, "Delete order")
            if n == "board": board(host, d)
        t = sorted(x for x, _ in ALL)
        print(f"{sum(map(bool, RESULTS))}/{len(RESULTS)} | he did it -> next pointer: median {t[len(t) // 2] if t else None} s, worst {t[-1] if t else None} s, under 1.5 s {sum(x < 1.5 for x in t)}/{len(t)}")
        print("pressed by the guide itself:", PRESSED or "nothing", "| driver calls other than looking:", hands.bad or "none", "| targets the real drawing add-on did not find:", FakeDraw.lost or "none")
    finally:
        [b.close() for b in brain.values()]; d.watching = False; lc.stop(); real.close()


if __name__ == "__main__":
    main()
