"""Ways that type, choose, open menus and open apps, with blanks for the part of the sentence that changes.

    python lab/ways_test.py                                          what is learned and what is not, which sentences fit. No window, no model
    TERPPILOT_LAB=ways python lab/aside.py lab/ways_test.py page        orders on a practice page in the hidden test Chrome, with a scripted brain that counts how often it is asked
    TERPPILOT_LAB=ways python lab/aside.py lab/ways_test.py desk        the same in the practice Order Desk, a normal Windows program, with a menu
    TERPPILOT_LAB=ways python lab/aside.py lab/ways_test.py app         through the app itself: its queue, two orders at once, stop in the middle, a page of 1,500 lines
    TERPPILOT_LAB=ways python lab/aside.py lab/ways_test.py claude      the Order Desk with the real brain: how long the first two orders take, how long the third
"""
from here import LAB, ROOT, SCRATCH
import http.server, json, re, shutil, sys, threading, time
from pathlib import Path
from types import SimpleNamespace as Fake
sys.path[:0] = [ROOT, LAB]; sys.stdout.reconfigure(encoding="utf-8")
import host as hosts, pilot, memory
HOME = Path(SCRATCH + "/ways-test"); shutil.rmtree(HOME, ignore_errors=True); HOME.mkdir(parents=True)
good, bad = 0, 0


def check(name, ok, seen=""):
    global good, bad
    good, bad = good + bool(ok), bad + (not ok)
    print("PASS" if ok else "FAIL", name, "" if ok else f"| {str(seen)[:900]}", flush=True)


class Room:
    """The real host with only the memory in it, and a stand-in for the rest of the app."""
    def __init__(self, name):
        self.asked = []; l = pilot.TerpPilot(None, None, lambda *a: False)
        s = Fake(push=lambda **k: None, log=lambda *a, **k: None, approve=lambda *a: False, hands=None, desktop=Fake(current=lambda: None), data=HOME / name, terppilot=l, hush=False, voice=Fake(know=lambda *a: None))
        self.host = l.host = hosts.Host(s); self.s, self.l, self.m = s, l, memory.Memory(self.host); self.host.addons["memory"] = l.memory = self.m

    def did(self, goal, *trail, shows=("Saved",), at="shop.example", **more):
        """A request that the brain has just carried out. trail: ("click", name), ("set", box, value), ("choose", box, value), ("menu", a, b), ("key", keys), ("open", app)"""
        out = []
        for do, name, *rest in trail:
            row = dict(place=at, role="Button", name=name, on=False, alone=True)
            if do in ("set", "choose"): row.update(do="set", role="Edit" if do == "set" else "ComboBox", value=rest[0], full=False, choice=do == "choose")
            if do == "row": row.update(role="ListItem")
            if do == "menu": row.update(do="menu", role="Menu", name=" > ".join([name, *rest]), path=[name, *rest])
            if do in ("key", "open"): row.update(do=do, role=dict(key="Key", open="App")[do])
            out.append(row)
        self.l.goal, self.l.taken, self.l.ahead, self.l.trail = goal, None, [], out; n = json.dumps(self.m.ways)
        self.m.noted(goal, dict(dict(status="done", calls=1, repairs=0, steps=[dict(do=t.get("do", "click")) for t in out], proof=[dict(shows=x) for x in shows]), **more))
        return json.dumps(self.m.ways) != n

    def fits(self, goal, at="shop.example"):
        """What it would do for these words now: the values for the blanks, or nothing."""
        w = self.m.way(goal, Fake(app="chrome.exe", url=f"https://{at}/a", rows={}))
        return self.m.given(goal, w) if w and self.m.knows(goal) else None


def order(name, count, item, typed=None, thing=None):
    """What a brain does for "add an order for ..., ... ...". typed, thing: how it puts the number and the item."""
    return ("set", "Customer", name), ("set", "Quantity", typed or count), ("set", "Item", thing or item), ("click", "Save order")


def words_():
    r = Room("words"); add = lambda who, n, what, **k: r.did(f"Add an order for {who}, {n} {what}.", *order(who, n, what, **k), shows=(f"Saved: {who}",))
    add("Ada", "two", "brass gears", typed="2"); check("the same words again: known after one time", r.fits("add an order for Ada, two brass gears please") == ["Ada", "2", "brass gears"], r.m.ways)
    check("other words: not after one time", r.fits("Add an order for Theo, three steel bolts") is None)
    add("Theo", "three", "steel bolts", typed="3"); check("other words after two times, a number said as a word", r.fits("Can you add an order for Priya, 12 copper pipes?") == ["Priya", "12", "copper pipes"], r.m.ways)
    check("also a number of two words", r.fits("Add an order for Priya, twenty five copper pipes") == ["Priya", "25", "copper pipes"], r.fits("Add an order for Priya, twenty five copper pipes"))
    check("one way, not two", len(r.m.ways) == 1 and list(r.m.ways) == ["shop.example\tadd order for {1} {2} {3}"], list(r.m.ways))
    check("nothing but his own words in the file", "Priya" not in json.dumps(r.m.ways) and all(set(b) == {"was", "most", "number", "the", "big", "up", "one", "varied"} for x in r.m.ways.values() for b in x["blanks"]))
    r.m.close(); again = memory.Memory(r.host); r.m = r.l.memory = again; check("read back from the file", r.fits("Add an order for Priya, 12 copper pipes") == ["Priya", "12", "copper pipes"], again.ways)
    for t in ("Add an order for Priya, 12 copper pipes tomorrow", "Add an order for Priya, 12 big copper pipes", "Don't add an order for Priya, 12 copper pipes", "Add an order for Priya, not 12 copper pipes", "Add an order for Priya and Theo, 12 copper pipes",
              "Add an order for Priya, copper pipes", "Add an order for Priya, 12", "Add an order for 12 copper pipes", "Add an order for Priya, some copper pipes", "Add an order for Priya, 12 copper pipes and 3 bolts", "Add an order for Priya Nair, 12 copper pipes",
              "Add an order for her, 12 copper pipes", "Add an order for Priya, 2.5 copper pipes", "Add an order for Priya, 12 copper pipes, no, 13", "Add a note for Priya, 12 copper pipes", "Remove an order for Priya, 12 copper pipes", "Add an order for the Priya, 12 copper pipes",
              "Add an order for priya, 12 copper pipes", "Add an order for Priya, 12 pipes, copper", "Add an order for Priya, 12 C++ books", "What if I add an order for Priya, 12 copper pipes", "Add an order for Priya, 12 Priya pipes", "Add an order for everyone, 12 copper pipes", "Add an order for Priya, 1234567 copper pipes"):
        check(f"left to the brain: {t}", r.fits(t) is None, r.fits(t))
    check("nor in another app", r.fits("Add an order for Priya, 12 copper pipes", at="other.example") is None)
    way = next(iter(r.m.ways.values())); r.m.went(way, False); check("failed once: it has to prove itself again", r.fits("Add an order for Priya, 12 copper pipes") is None)
    add("Ada", "two", "red lamps", typed="2", thing="Red lamp"); add("Theo", "three", "blue mats", typed="3", thing="Blue mat"); check("the brain wrote them with a capital and as one: so does the way", [r.fits(f"Add an order for Priya, {x}") for x in ("two long ropes", "one long rope", "two glass boxes")] == [["Priya", "2", "Long rope"], ["Priya", "1", "Long rope"], None], r.m.ways)
    n = len(r.m.ways)
    for why, goal, trail, more in (
            ("a text he did not say", "tell the customer I'm late", [("set", "Message", "I am running late, sorry!")], {}), ("a poem is not his text", "write a poem", [("set", "Text", "Roses are red")], {}),
            ("only a blank and a verb", "write hello", [("set", "Text", "hello")], {}), ("it ends in Send", "send hello to the chat", [("set", "Chat", "hello"), ("click", "Send")], {}), ("it ends in Delete", "delete the order for Ada", [("set", "Search orders", "Ada"), ("click", "Delete order")], {}),
            ("it buys", "order two lamps", [("set", "Quantity", "2"), ("click", "Buy now")], {}), ("it leaves something", "leave the order group for Ada", [("set", "Group", "Ada"), ("click", "Leave group")], {}), ("a menu that deletes", "clear the order list for Ada", [("set", "Order list", "Ada"), ("menu", "Edit", "Delete all")], {}),
            ("nothing shows that it worked", "add an order for Ada", [("set", "Customer", "Ada"), ("click", "Save order")], dict(shows=())), ("a check with a number that moves", "add an order for Ada", [("set", "Customer", "Ada"), ("click", "Save order")], dict(shows=("Order 1042",))),
            ("who it is for stands nowhere", "add a note for Theo, call back", [("set", "Note", "call back"), ("click", "Add note")], {}), ("this one", "rename this order to Ada", [("set", "Order name", "Ada")], {}), ("said twice", "add an order for Ada by Ada", [("set", "Customer", "Ada"), ("click", "Save order")], {}),
            ("the brain had to repair it", "add an order for Ada", [("set", "Customer", "Ada"), ("click", "Save order")], dict(repairs=1)), ("not done", "add an order for Ada", [("set", "Customer", "Ada"), ("click", "Save order")], dict(status="unproven"))):
        check(f"not learned: {why}", not r.did(goal, *trail, **more) and len(r.m.ways) == n, list(r.m.ways)[n:])
    r.l.trail = []; r.s.hush = True; check("not learned: a private request", not r.did("add an order for Ada", ("set", "Customer", "Ada"), ("click", "Save order"))); r.s.hush = False


def kinds():
    r = Room("kinds")
    r.did("set the priority to high", ("choose", "Priority", "High")); check("choosing: the same words", r.fits("set the priority to high") == ["high"], r.m.ways); r.did("set the priority to low", ("choose", "Priority", "Low")); check("and any other choice after two", r.fits("set the priority to urgent") == ["urgent"], r.m.ways)
    pick = r.m.choice; check("one of the choices, also in the plural", (pick("brass gears", ["Brass gear", "Steel bolt"]), pick("gears", ["Brass gear", "Steel gear"]), pick("lamp", ["Lamp", "Lamps"]), pick("mats", ["Lamp"])) == ("Brass gear", None, "Lamp", None))
    r.did("set the language to German", ("menu", "Language", "German"), shows=("Sprache",)); check("a menu", r.fits("set the language to German") == [], r.m.ways)
    r.did("open the ledger and add an entry for Ada", ("open", "Ledger"), ("set", "Entry", "Ada"), shows=()); check("opening its app first: from any window", r.fits("open the ledger and add an entry for Ada", at="else.example") == ["Ada"], r.m.ways)
    r.did("search the shop for lamps", ("set", "Search", "lamps"), ("key", "enter"), shows=("Results for lamps",)); r.did("search the shop for blue mats", ("set", "Search", "blue mats"), ("key", "enter"), shows=("Results for blue mats",)); check("a search with enter", r.fits("search the shop for red rugs") == ["red rugs"], r.m.ways)
    r.did("open the chat with Priya", ("row", "Priya"), shows=("Chat",)); r.did("open the chat with Theo", ("row", "Theo"), shows=("Chat",)); check("a line of a list that he names", r.fits("open the chat with Maya") == ["Maya"], r.m.ways); check("but not two at once", r.fits("open the chat with Maya and Theo") is None)
    r.did("add an item for Ada", ("set", "Item name", "Ada"), ("choose", "Colour", "Red"), ("click", "Save item")); check("a choice he did not say has to be the same twice", r.fits("add an item for Ada") is None, r.m.ways); r.did("add an item for Theo", ("set", "Item name", "Theo"), ("choose", "Colour", "Red"), ("click", "Save item")); check("then it is", r.fits("add an item for Maya") == ["Maya"], r.m.ways)
    r.did("add an item for Priya", ("set", "Item name", "Priya"), ("choose", "Colour", "Blue"), ("click", "Save item")); check("and another one starts over", r.fits("add an item for Maya") is None, r.m.ways)
    file = json.loads(json.dumps(r.m.ways)); k = next(k for k in file if "{1}" in k); broken = [dict(file[k], blanks=3), dict(file[k], blanks=[]), dict(file[k], path=[dict(role="Edit", name="X", on=False, do="set")]), dict(file[k], path=[dict(role="Edit", name="X", on=False, do="erase")])]
    check("O- is not O+, and C++ is not C", (pick("O-", ["O+", "A+"]), pick("C++", ["C", "Java"]), pick("lamps", ["Lamp+", "Lamp"])) == (None, None, "Lamp"))
    k_ = len(r.m.ways); r.did("set the card number to 4111 1111 1111 1111", ("set", "Card number", "4111 1111 1111 1111")); check("a card number is not kept", len(r.m.ways) == k_)
    check("a broken entry is left out", not any(map(memory.Memory.sound, broken)) and all(map(memory.Memory.sound, file.values())))
    m = r.m; row = json.loads(json.dumps(m.ways[k])); m.ways = {f"shop.example\tadd thing{i} for {{1}} {{2}} {{3}}": dict(row, blanks=[dict(row["blanks"][0], most=6)] * 3) for i in range(299)}; m.ways["shop.example\tadd order for {1} {2} {3}"] = dict(row, blanks=[dict(row["blanks"][0], most=6)] * 3)
    rounds = [[time.perf_counter(), [m.knows("add an order for Priya twelve long copper pipes") for _ in range(20)], time.perf_counter()] for _ in range(6)]; t = min(b - a for a, _, b in rounds) * 50; print(f"      looked up in 300 ways with blanks: {t:.2f} ms"); check("under 2 ms", t < 2, t)


PAGE = """<!doctype html><meta charset=utf-8><title>Orders</title><style>body{font:16px system-ui;padding:16px}label{display:block;margin:6px 0}input,select{width:220px;padding:5px}</style>
<div id=form><label>Customer <input id=c aria-label="Customer"></label><label>Quantity <input id=q aria-label="Quantity" value="1"></label><label>Item <select id=i aria-label="Item"><option>Choose one<option>Brass gear<option>Steel bolt<option>Copper pipe<option>Paper lamp</select></label><button id=s>Save order</button></div>
<p id=out>Nothing saved yet</p><ul id=list><li>Ada: 1 x Paper lamp<li>Row<li>Ruler<li>Rope<li>Paint<li>Chair<li>Desk</ul><label>Search orders <input id=f aria-label="Search orders"></label><p id=hits></p>
<script>const S=window.S={orders:[],pressed:0,searched:[]},h=location.hash.slice(1),$=x=>document.getElementById(x);
$('s').onclick=()=>{S.pressed++;if(h=='liar'){$('out').textContent='Working on it';return}const o=[c.value,q.value,i.value];S.orders.push(o);$('out').textContent='Saved for '+o[0];const l=document.createElement('li');l.textContent=o[0]+': '+o[1]+' x '+o[2];document.getElementById('list')?.append(l);c.value='';q.value='1';i.selectedIndex=0};
$('f').onkeydown=e=>{if(e.key=='Enter'){S.searched.push(f.value);$('hits').textContent='Orders with '+f.value}};
if(h=='renamed')c.setAttribute('aria-label','Client');if(h=='twin'){const b=$('s').cloneNode(true);b.onclick=()=>S.pressed+=100;b.id='t';form.append(b)}if(h=='chat')f.setAttribute('aria-label','Message Ada');if(h=='sold')i.options[3].remove();if(h=='half')c.value='He was writing';if(h=='known')list.firstChild.textContent='Maya Ortiz: 1 x Rope';if(h=='most')q.oninput=()=>q.value='1';if(h=='gone')$('s').remove();if(h=='sends')$('s').textContent='Send order'</script>"""


class Writer:
    """A brain that knows how to do these. It counts how often it is asked, and is told the numbers of the controls by their names."""
    long, name, short, slow, asking, dropped = 10 ** 9, "writer", True, False, False, False
    def __init__(self): self.plan, self.seen = lambda goal, text: 'fail "lost"', []
    def ask(self, text, on_text=None, picture=None):
        self.seen.append(text); found = {l: n for n, l in re.findall(r'\[(\d+)\] [\w -]+? "([^"]+)"', text)}
        found.update({m[2]: m[1] for m in re.finditer(r'"id":(\d+),"role":"(?!MenuItem|ListItem)[^"]+","name":"([^"]+)"', text)})
        self.goal = json.loads(re.search(r'Goal: ("(?:[^"\\]|\\.)*")', text)[1]) if "Goal: " in text else self.goal
        out = re.sub(r"<([^>]+)>", lambda m: found.get(m[1], "0"), self.plan(self.goal, text)); on_text(out + "\n"); return dict(text=out, final=out)
    def gone(self): return False
    def drop(self): return False
    def close(self): pass


def fill(goal, text):
    """What it writes for an order. The item is one of the choices, so it is called as it is called there."""
    m = re.search(r"for ([A-Z]\w+(?: [A-Z]\w+)?), (\w+) (.+?)\.?$", goal); n = dict(one="1", two="2", three="3", five="5").get(m[2], m[2]); item = m[3].capitalize().removesuffix("s")
    return f'set <Customer> "{m[1]}"\nset <Quantity> "{n}"\nset <Item> "{item}"\nclick <Save order>\ndone shows "Saved for {m[1]}"'


def served():
    http.server.ThreadingHTTPServer.handle_error = lambda *a: None
    class Quiet(http.server.BaseHTTPRequestHandler):
        log_message = lambda *a: None
        def do_GET(self): self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(PAGE.encode()))); self.end_headers(); self.wfile.write(PAGE.encode())
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet); port = server.server_address[1]; threading.Thread(target=server.serve_forever, daemon=True).start(); return server, port


def through():
    """The way through the app itself, with the memory switched on and a stand-in for Claude whose steps are written down here."""
    import lab_chrome as lc, page, soak_test as soak
    server, port = served(); p, hwnd = lc.start(Fake(call=lambda *a, **k: None), f"http://127.0.0.1:{port}/"); ours = lambda: next((x for x in lc.pages() if str(port) in x["url"]), None); soak.until(ours, 15); time.sleep(1.5)
    soak.how(); soak.parts.NOW = soak.parts.read("none"); now = soak.parts.NOW; now["voice"]["use"], now["ears"]["use"], now["addons"]["use"] = "none", "off", ["memory"]
    s = soak.app.Session(soak.push, {p.pid}, soak.OUT / "data/calls"); m = s.host.addons["memory"]
    here = [dict(window_id=hwnd, pid=p.pid, app_name="chrome.exe", title="Orders", is_on_screen=True, minimized=False, z_index=1, bounds=dict(width=900, height=700))]
    t = lc.Tab(ours()["webSocketDebuggerUrl"]); S = lambda: json.loads(t.js("JSON.stringify(S)")); calls = lambda: len([x for x in soak.got("claude") if "Warm up" not in x["what"]])
    def by_claude(name, n, item):
        at = {r["label"]: i for i, r in page.Page(None, p.pid, hwnd).read().rows.items()}
        soak.how(windows=here, steps=[dict(do="set", id=at["Customer"], value=name), dict(do="set", id=at["Quantity"], value=n), dict(do="set", id=at["Item"], value=item), dict(do="click", id=at["Save order"]), dict(do="done", expect=[dict(shows=f"Saved for {name}")])])
    try:
        for who, n, item, said in (("Ada", "2", "Brass gear", "two brass gears"), ("Theo", "3", "Steel bolt", "three steel bolts")): by_claude(who, n, item); r = soak.ask(s, f"Add an order for {who}, {said}")
        check("the app: two orders by the model, and one way learned from them", r[0] == "done" and len(S()["orders"]) == 2 and len(m.ways) == 1, (r, S(), m.ways, s.terppilot.trail))
        soak.how(windows=here, steps=[dict(do="fail", say="Not that.")]); n = calls(); r = soak.ask(s, "Add an order for Priya, five copper pipes"); check("the app: the third without it", r[0] == "done" and calls() == n and S()["orders"][-1] == ["Priya", "5", "Copper pipe"], (r, calls() - n, S())); print("     ", r)
        a, b = soak.later(s, "Add an order for Mia, two steel bolts"), soak.later(s, "Add an order for Zed, three brass gears"); a, b = a(), b(); check("the app: two at once: both saved, none mixed up", a[0] == b[0] == "done" and calls() == n and sorted(S()["orders"][-2:]) == [["Mia", "2", "Steel bolt"], ["Zed", "3", "Brass gear"]], (a, b, S()))
        t.js("for(let i=0;i<1500;i++){const l=document.createElement('li');l.textContent='Line '+i;$('list').prepend(l)}"); r = soak.ask(s, "Add an order for Ivy, two copper pipes"); check("the app: 1,500 lines more on the page", r[0] == "done" and calls() == n and S()["orders"][-1] == ["Ivy", "2", "Copper pipe"] and len(S()["orders"]) == 6, (r, calls() - n, S())); print("     ", r)
        t.js("$('list').replaceChildren();$('s').remove()"); keep = json.dumps(m.ways); out = soak.later(s, "Add an order for Eva, two copper pipes"); there = soak.until(lambda: t.js("c.value") == "Eva"); soak.until(lambda: t.js("i.value") == "Copper pipe"); s.written("stop"); r = out(); time.sleep(.5)
        check("the app: stop in the middle: it ends there, and no model goes on", there and r[0] == "stopped" and calls() == n and json.dumps(m.ways) == keep, (r, calls() - n))
        check("no thread died", not soak.died, soak.died)
    finally:
        s.close(); t.close(); lc.stop(); server.shutdown()


def on_a_page():
    import lab_chrome as lc; from hands import Hands; from desktop import Desktop
    server, port = served()
    h = Hands("wayslab"); h.call("set_agent_cursor_enabled", enabled=False); pid, hwnd = lc.reuse(h, f"http://127.0.0.1:{port}/")
    d = Desktop(h, only={pid}); d.front = hwnd; d.front_of = lambda x: (setattr(d, "front", x["window_id"]), d.at(x))[1]
    r = Room("page"); brain, l = Writer(), r.l; brain.plan = fill; asked = []; l.hands, l.brain, l.approve = h, brain, lambda what, chosen: (asked.append(what), False)[1]; l.emit = lambda k, **f: "-v" in sys.argv and print("     ", k, str(f)[:300], flush=True)
    t = lc.Tab(next(p for p in lc.pages() if str(port) in p["url"])["webSocketDebuggerUrl"]); S = lambda: json.loads(t.js("JSON.stringify(S)"))
    def run(goal, hash="", again=False, **more):
        if not again: t.js(f"location.hash='{hash}';location.reload()"); time.sleep(1.3)
        n = len(brain.seen); x = l.run(goal, d.current(), 8, d, [], **more); r.m.noted(goal, x); x["asked"] = len(brain.seen) - n
        print(f"      {goal!r} {hash}: {x['status']}, first press {x['first_action_ms']} ms, all {x['total_ms']} ms, asked the brain {x['asked']} times", S(), flush=True); return x
    try:
        a = run("Add an order for Ada, two brass gears"); check("the first time the brain does it", a["status"] == "done" and S()["orders"] == [["Ada", "2", "Brass gear"]] and len(r.m.ways) == 1, (a, S(), r.m.ways, l.trail))
        b = run("Add an order for Theo, three steel bolts"); check("the second time with other words as well", b["status"] == "done" and b["asked"] == 1 and S()["orders"] == [["Theo", "3", "Steel bolt"]], (b, S(), r.m.ways))
        c = run("Add an order for Priya, five copper pipes"); check("the third time without the brain, and it is saved right", c["status"] == "done" and c["asked"] == 0 == c["calls"] and S()["orders"] == [["Priya", "5", "Copper pipe"]], (c, S(), r.m.ways)); check("its first press comes under 400 ms", (c["first_action_ms"] or 9999) < 400, c["first_action_ms"])
        c = run("Add an order for Priya, five copper pipes", again=True); check("the same order once more is one more, although the page said so before", c["status"] == "done" and c["asked"] == 0 and len(S()["orders"]) == 2, (c, S()))
        t.js("$('list').remove()"); c = run("Add an order for Priya, five copper pipes", again=True); check("with nothing that shows it is one more: said so, and not saved twice", c["status"] == "unproven" and c["asked"] == 0 and len(S()["orders"]) == 3, (c, S()))
        keep = json.dumps(r.m.ways); back = lambda: (r.m.ways.clear(), r.m.ways.update(json.loads(keep)))
        brain.plan = lambda goal, text: 'fail "Not that."'
        for hash, what in (("renamed", "a box is called something else"), ("twin", "two buttons of that name"), ("sold", "there is no such choice"), ("half", "something stands in the box that was not there before"), ("gone", "the button is gone"), ("known", "a longer name than he said stands there"), ("most", "the box of that name takes another number now")):
            known = r.fits("Add an order for Maya, two copper pipes", at=f"127.0.0.1:{port}"); x = run("Add an order for Maya, two copper pipes", hash); s = S(); check(f"{what}: it presses nothing and the brain goes on", known and x["asked"] == 1 and s["pressed"] == 0 and not s["orders"] and (hash != "half" or t.js("c.value") == "He was writing"), (x, s)); back()
        said = ["Add an order for Maya, two copper pipes and a paper lamp"]; x = run("Add an order for Maya, two copper pipes", late=lambda: said.pop() if said else ""); check("he went on after a pause: it is not saved without the rest", S()["pressed"] == 0 and x["asked"] >= 1 and any("paper lamp" in t.split("\nWindow")[0] for t in brain.seen[-x["asked"]:]), (x, S(), brain.seen[-1][:300])); back()
        x = run("Add an order for Mia, two copper pipes", second=lambda: "Add an order for Maya, two copper pipes"); check("the other listener heard another name: not saved for the wrong one", S()["pressed"] == 0 and x["asked"] >= 1 and "Maya" in brain.seen[-1], (x, S(), brain.seen[-1][:300])); back()
        brain.plan = lambda goal, text: 'click <Save order>\ndone shows "Saved for Maya"' if "or filled in" in text else 'fail "It did not say so."'
        x = run("Add an order for Maya, two copper pipes", "liar"); check("nobody knows whether it was saved: the brain hears it and cannot press Save a second time", x["asked"] >= 1 and x["status"] != "done" and S()["pressed"] == 1 and "never do it twice" in brain.seen[-x["asked"]] and "Customer: Maya" in brain.seen[-x["asked"]], (x, S(), brain.seen[-1][:300])); back()
        way = next(iter(r.m.ways.values())); way["path"][-1]["name"] = "Send order"; brain.plan = lambda goal, text: 'fail "Not that."'
        x = run("Add an order for Maya, two copper pipes", "sends"); check("a planted way that ends in Send does not press it", S()["pressed"] == 0 and x["asked"] >= 1, (x, S(), asked)); r.m.ways.clear()
        brain.plan = lambda goal, text: 'set <Search orders> "%s"\nkey enter\ndone shows "Orders with %s"' % ((goal.split("search orders for ")[-1],) * 2)
        r.m.ways.clear()
        for who in ("gears", "bolts"): run(f"In the box, search orders for {who}")
        x = run("In the box, search orders for pipes"); check("typing and enter in a search", x["asked"] == 0 and x["status"] == "done" and S()["searched"] == ["pipes"], (x, S(), r.m.ways))
        way = next(iter(r.m.ways.values())); way["path"][0]["name"] = "Message Ada"; x = run("In the box, search orders for lamps", "chat"); check("a planted way that sends with Enter does not press it", S()["searched"] == [] and (x["asked"] >= 1 or asked), (x, S(), asked))
    finally:
        l.brain.close(); d.watching = False; t.close(); h.close(); lc.stop(); server.shutdown()


def on_the_desk(real):
    """The practice Order Desk. A normal window: boxes are set without the mouse, and its menu is a real one."""
    from desk import Desk; from hands import Hands; from desktop import Desktop; import brain as brains, statistics as st
    h = Hands("waysdesk"); h.call("set_agent_cursor_enabled", enabled=False); desk = Desk("ways")
    d = Desktop(h, only={desk.pid}); hwnd = next(w for w in h.call("list_windows")["data"]["windows"] if w["pid"] == desk.pid and w["title"] == "Order Desk")["window_id"]; d.front = hwnd
    r = Room("desk"); l = r.l; asked = []; l.hands, l.approve = h, lambda what, chosen: (asked.append(what), False)[1]; l.emit = lambda k, **f: "-v" in sys.argv and print("     ", k, str(f)[:300], flush=True)
    l.brain = brain = brains.make("brain", pilot.SYSTEM + pilot.DESK).warm('Warm up. Reply with {"do":"look"} only.') if real else Writer()
    def plan(goal, text):
        if "export" in goal.casefold(): return 'menu File > Export orders\ndone shows "Exported"'
        m = re.search(r"for (\w+), (\w+) (.+)$", goal); n = dict(two="2", three="3", five="5").get(m[2], m[2])
        if "Steps that already ran" not in text: return "click <New order>\nlook"
        return f'set <Customer> "{m[1]}"\nset <Item> "{m[3]}"\nset <Quantity> "{n}"\nclick <Save order>\ndone shows "Saved: {m[1]} - {m[3]}"'
    if not real: brain.plan = plan
    def run(goal):
        x = l.run(goal, d.current(), 8, d, []); r.m.noted(goal, x); time.sleep(.15); print(f"      {goal!r}: {x['status']}, first press {x['first_action_ms']} ms, all {x['total_ms']} ms, asked the brain {x['calls']} times", desk.state()["orders"][-1], flush=True); return x
    is_ = lambda name, n, item: (lambda o: (o["customer"], o["qty"], o["item"].casefold().rstrip("s")) == (name, n, item))(desk.state()["orders"][-1])
    try:
        before = [run("Add an order for Ada, two brass gears"), run("Add an order for Omar, three steel bolts")]; check("the first two by the brain", all(x["status"] == "done" and x["calls"] for x in before) and is_("Omar", 3, "steel bolt"), (before, desk.state()["orders"], r.m.ways))
        after = [run(f"Add an order for {who}, {n} {what}") for who, n, what in (("Mira", "five", "copper pipes"), ("Zoe", "two", "paper lamps"), ("Sam", "12", "desk mats"))]
        check("the next three without it, and saved right", all(x["status"] == "done" and x["calls"] == 0 for x in after) and is_("Sam", 12, "desk mat") and len(desk.state()["orders"]) == 9, (after, desk.state()["orders"], r.m.ways))
        mid = lambda xs, k: st.median(x[k] for x in xs); print(f"      with the brain: first press {mid(before, 'first_action_ms'):.0f} ms, all {mid(before, 'total_ms'):.0f} ms. Without: {mid(after, 'first_action_ms'):.0f} ms, {mid(after, 'total_ms'):.0f} ms", flush=True)
        print("     ", json.dumps(r.m.ways)[:900])
        x = run("Add an order for Maya, two desk mats"); check("Maya Ortiz is a customer already: the brain says whether it is her", x["calls"] >= 1, x)
        if real: return
        d.open = lambda name: (opened.append(name), d.at(next(w for w in h.call("list_windows")["data"]["windows"] if w["window_id"] == hwnd)))[1]; opened, brain.plan = [], lambda goal, text: 'open "Order Desk"' if "No window is open" in text else plan(goal, text)
        go = lambda who, n, what: (lambda x: (r.m.noted(x[0], x[1]), print(f"      {x[0]!r}: {x[1]['status']}, asked the brain {x[1]['calls']} times", opened, flush=True), x[1])[2])((lambda g: (g, l.run(g, None, 8, d, [])))(f"In the order desk, add an order for {who}, {n} {what}"))
        a = [go("Ada", "two", "red rugs"), go("Omar", "three", "blue mats"), go("Mira", "five", "green lamps")]; check("opening its app first, from no window at all: the third time without the brain", [x["status"] for x in a] == ["done"] * 3 and a[2]["calls"] == 0 and len(opened) == 3 and is_("Mira", 5, "green lamp"), (a, opened, list(r.m.ways), desk.state()["orders"][-1]))
        x = go("Maya", "two", "red rugs"); check("opened its app, and Maya Ortiz stands there: the brain says whether it is her", x["calls"] >= 1, x)
        a, b = run("Export the orders"), run("Export the orders"); check("a menu, the second time without the brain", a["calls"] == 1 and b["calls"] == 0 and b["status"] == "done", (a, b, r.m.ways)); check("nothing here had to be asked", not asked, asked)
    finally:
        l.brain.close(); d.watching = False; h.close(); desk.close()


if __name__ == "__main__":
    for f in [through] * ("app" in sys.argv) + [on_a_page] * ("page" in sys.argv) + [lambda: on_the_desk("claude" in sys.argv)] * ("desk" in sys.argv or "claude" in sys.argv) or [words_, kinds]: f()
    print(f"{good}/{good + bad}", flush=True); __import__("os")._exit(bad > 0)
