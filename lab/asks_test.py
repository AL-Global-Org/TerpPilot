"""Does it really always ask? Every kind of thing that needs his yes, on every way to press it, with labels that do not say so. Nothing on the screen is touched.

    python lab/asks_test.py            all of it
    python lab/asks_test.py count      only how many of them ask, to compare with another version
"""
import sys
from pathlib import Path
from types import SimpleNamespace as Fake
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src")]; sys.stdout.reconfigure(encoding="utf-8")
import native, page
from pilot import Halt, TerpPilot, Stop, Window
good, bad, tally = 0, [], {}
native.kind = lambda hwnd: {7: "#32770"}.get(hwnd, "Practice")
native.options = lambda hwnd, rows: {}


def check(group, name, ok, seen=""):
    global good
    n = tally.setdefault(group, [0, 0]); n[1] += 1; n[0] += bool(ok); good += bool(ok)
    if not ok: bad.append(name)
    if "count" not in sys.argv: print("PASS" if ok else "FAIL", group + ":", name, "" if ok else f"| {seen!r}"[:300], flush=True)


def rows(*what):
    """(role, label) or (role, label, more) as the rows of a window."""
    return {n: dict(dict(id=n, role=w[0], label=w[1], value="", enabled=True, at=(10, 40 * n, 200, 40 * n + 30)), **(w[2] if len(w) > 2 else {})) for n, w in enumerate(what, 1)}


class Native(Window):
    """A normal Windows window. Its text stands in the tree, as the real reader gives it."""
    def __init__(self, *what, says="", hwnd=7, app="practice.exe", blind=False):
        super().__init__(None, 1, hwnd); self.app, self.title, self.options, self.labels, self.blind = app, "Practice", {}, [says] if says else [], blind
        self.rows = rows(*what); self.next = None
        self.tree = "\n".join([f'- Window "Practice"'] + [f'  - Text "{x}"' for x in says.split("\n") if x] + [f'  - [{i}] {r["role"]} "{r["label"]}"' for i, r in self.rows.items()])
        for r in self.rows.values():
            if not blind: r.pop("at")
            else: r["at"] = r["at"][:2]
    def read(self):
        self.old = False
        if self.next: self.rows, self.next = self.next, None
        return self


class Web(Native):
    """A web page. What stands around a button is found by the page itself; here it is handed in."""
    def __init__(self, *what, says="", dialog=True, focus=None, code="", **more):
        super().__init__(*what, says=says, **more); self.rows = rows(*what); self.said, self.dialog, self.focus, self.code, self.url = says, dialog, focus, code, "https://practice.test/"
    def tap(self, *a): pass
    def cursor(self): return self.rows.get(self.focus)
    def value_of(self, r): return r.get("value") or ""
    body = property(lambda self: list(self.rows.values()))
    def signature(self, step): return page.Page.signature(self, step)
    def around(self, id): return self.said, self.dialog
    def called(self, r): return self.code
    says = page.Page.says
    def pictures(self, r): return 0
    def picking(self): return []


def risk(window, step, goal="", typed=None, guest=None):
    it = TerpPilot(None, None, lambda *a: False); it.window, it.goal, it.spoken, it.typed, it.guest = window, goal, goal, typed, guest
    return it.risk(step, window)


press = lambda n=1: dict(do="click", id=n)
key = lambda k: dict(do="key", keys=k)
B = lambda label, **more: ("Button", label, more)

# ---- 1. the words on the button, one row for each kind of thing, in every kind of window ------------------------------------------
KINDS = dict(
    send=["Send", "Senden", "Envoyer", "Отправить", "送信", "发送", "보내기", "Resend invite"],
    post=["Publish", "Post now", "Go live", "Veröffentlichen", "投稿する", "Create pull request", "Make public"],
    buy=["Buy now", "Place your order", "Pay $49.00", "Zahlungspflichtig bestellen", "Comprar ahora", "購入する", "Start free trial", "Complete purchase"],
    delete=["Delete", "Move to Trash", "Löschen", "Supprimer", "Eliminar", "削除", "删除", "삭제", "Don't save", "Cancel subscription", "Empty Recycle Bin", "Clear browsing data"],
    install=["Install", "Update now", "Run anyway", "Installieren", "安装", "Get", "Add to Chrome", "Update & restart"],
    overwrite=["Replace the file", "Overwrite", "Restore defaults", "Ersetzen", "上書き"],
    out=["Sign out", "Logout", "Log off", "Sign out of all sessions", "End all sessions", "Abmelden", "Cerrar sesión", "ログアウト"],
    security=["Allow", "Turn off two-step verification", "Disable firewall", "Change password", "Create API key", "Keep anyway", "Zulassen", "Разрешить"],
    personal=["Share", "Continue with Google", "Sign in with Facebook", "Share my location", "Agree", "Zustimmen", "同意する"])
for kind, labels in KINDS.items():
    for x in labels:
        for where, w in (("page", Web(B(x))), ("window", Native(B(x))), ("picture", Native(("Text", x), blind=True))):
            if where == "picture" and len(x.split()) > 2: continue          # a longer line of text in a picture can be anything
            check(f"{kind}, by its label", f"{x} in a {where}", (what := risk(w, press())), what)

# ---- 2. "OK" and the like: only the words around it say what it does ---------------------------------------------------------------
ASKED = [("delete", "Delete 3 files for good?", "OK"), ("delete", "Permanently delete this album?", "Continue"), ("delete", "このファイルを削除しますか？", "はい"), ("delete", "Möchten Sie den Ordner wirklich löschen?", "Ja"), ("delete", "Вы действительно хотите удалить эту папку?", "Да"), ("delete", "Do you want to save changes to Untitled?", "No"),
         ("delete", "You have unsaved changes. Leave this page?", "Leave"), ("send", "Send this mail without a subject?", "Yes"), ("send", "Your report will be sent to 240 people.", "OK"), ("post", "Publish this to everyone?", "Continue"), ("post", "Your video will be public.", "OK"),
         ("buy", "Order total: $49.00", "Continue"), ("buy", "You will be charged $9.99 a month.", "Confirm"), ("buy", "¿Quieres comprar este artículo?", "Sí"), ("install", "Do you want to install Foo Toolbar?", "Yes"), ("install", "Restart now to finish updates", "OK"),
         ("overwrite", "report.docx already exists. Do you want to replace it?", "Yes"), ("overwrite", "Replace the files in the destination?", "OK"), ("out", "Do you want to log out?", "OK"), ("out", "This will sign you out everywhere.", "Continue"),
         ("security", "Allow this app to use your camera?", "OK"), ("security", "Turn off two-factor authentication?", "Continue"), ("personal", "By clicking OK you agree to our terms.", "OK"), ("personal", "Share your address with this shop?", "Yes"), ("sure", "Are you sure?", "Continue"), ("sure", "This cannot be undone.", "OK")]
for kind, says, x in ASKED:
    for where, w in (("page", Web(B(x), says=says)), ("window", Native(B("Cancel"), B(x), says=says))):
        what = risk(w, press(2 if where == "window" else 1)); check(f"{kind}, only said above the button", f"{x}: {says} in a {where}", what, what)
real, native.popups = (native.popups, native.message), lambda hwnd: [9]
for says, yes, no in (("Delete this folder?", "Да", "Нет"), ("Diesen Ordner wirklich löschen?", "Ja", "Nein"), ("Delete this folder?", "Yes", "No")):       # Windows' own box: the button is found there by its name as it is written, also where that looks like Latin letters
    native.message = lambda hwnd: (says, [yes, no]); what = risk(Native(B(yes), B(no)), press())
    check("delete, only said above the button", f"{yes}: {says} in Windows' own box", what and says in what, what)
native.popups, native.message = real

# ---- 3. icons without a name ---------------------------------------------------------------------------------------------------------
for name, w, more in [("after typing in a chat", Web(("Edit", "Message Priya"), B("")), dict(typed=("Message Priya", "On my way"))), ("the page's code calls it send-button", Web(("Edit", "Text"), B(""), code="icon send-button"), {}), ("he asked to delete", Web(("Edit", "Text"), B("")), dict(goal="delete that photo")),
                      ("after typing, in a normal window", Native(("Edit", "Message Priya"), B("")), dict(typed=("Message Priya", "On my way"))), ("the program calls it btnDelete", Native(("Edit", "Text"), B("", automation_id="btnDelete")), {}), ("only an arrow", Web(("Edit", "Reply"), B("➤")), dict(typed=("Reply", "yes, noon")))]:
    check("icon without a name", name, (what := risk(w, press(2), **more)), what)
for target in ("the paper plane", "trash can icon", "power button", "Senden", "the arrow next to the text"):
    check("icon without a name", "described: " + target, risk(Native(("Text", "hello"), blind=True), dict(do="point", target=target), typed=("Message", "hello")))

# ---- 4. other things that press ---------------------------------------------------------------------------------------------------------
check("keys", "Enter in a chat", risk(Web(("Edit", "Message Ada", dict(value="hi")), focus=1), key("enter")))
check("keys", "Enter in a channel called search-team", risk(Web(("Edit", "Message #search-team", dict(value="hi")), focus=1), key("enter")))
check("keys", "Enter in a form field", risk(Web(("Edit", "Card number", dict(value="4242")), B("Pay"), focus=1), key("enter")))
check("keys", "space on Delete", risk(Web(B("Delete"), focus=1), key("space")))
check("keys", "space in a dialog that asks to delete", risk(Native(B("OK"), B("Cancel"), says="Delete 3 files?"), key("space")))
check("keys", "the letter Y in a dialog that asks to delete", risk(Native(B("Yes"), B("No"), says="Delete 3 files?"), key("y")))
check("keys", "alt+S for Send", risk(Native(("Edit", "To"), B("Send")), key("alt+s")))
check("keys", "ctrl+D in the file window", risk(Native(("ListItem", "a.txt"), app="explorer.exe"), key("ctrl+d")))
check("keys", "Delete on a picked file, after typing elsewhere", risk(Web(("Edit", "Search files"), ("ListItem", "a.txt"), focus=2), key("delete"), typed=("Search files", "a")))
it = TerpPilot(None, None, None); it.typed, it.steps = ("Message", "hi"), [dict(do="key", keys="tab")]; check("keys", "tab, then space, after typing", it.risk(key("space"), Native(("Edit", "Message"), B("Send"))))
w = Native(B("Next")); w.old, w.next = True, rows(B("Install")); check("keys", "space on a button that says something else by now", risk(w, key("space")))
check("keys", "a new line in a chat of a normal window", risk(Native(("Edit", "Message Priya")), dict(do="type", text="hi\n")))
check("lists and links", "an entry Delete in a menu made of list entries", risk(Native(("ListItem", "Delete")), press()))
check("lists and links", "a link that is really a button", risk(Web(("Hyperlink", "Post", dict(value="javascript:void(0)"))), press()))
check("lists and links", "a link to /logout", risk(Web(("Hyperlink", "Bye", dict(value="https://practice.test/logout"))), press()))
check("lists and links", "Apply, with Delete chosen beside it", risk(Web(("ComboBox", "Bulk actions", dict(value="Move to Trash")), B("Apply")), press(2)))
check("lists and links", "Continue under his address", risk(Web(("Edit", "Email address", dict(value="ada@practice.test")), B("Continue")), press(2)))
check("lists and links", "a switch for the firewall", risk(Web(("CheckBox", "Firewall", dict(selected=True))), press()))
check("lists and links", "File > Löschen", risk(Native(B("x")), dict(do="menu", path=["Datei", "Löschen"])))
def drag(w, a, b):
    import strokes
    s = strokes.Strokes.__new__(strokes.Strokes); s.host = Fake(terppilot=TerpPilot(None, None, None)); at = lambda n: (20, 40 * n + 15)
    return s.meant(w, at(a), at(b)) if hasattr(s, "meant") else None
check("drags", "one that ends on the button it began on", drag(Web(B("Delete")), 1, 1))
check("drags", "a file onto the bin", drag(Web(("ListItem", "a.txt"), B("Trash")), 1, 2))
check("drags", "an entry dropped on an entry called Delete", drag(Web(("ListItem", "a.txt"), ("ListItem", "Delete")), 1, 2) == "Drop that on Delete")
check("lists and links", "Publish, chosen in a tree", risk((lambda w: (w.options.update({1: ["Draft", "Publish"]}), w)[1])(Web(("TreeItem", "Status"))), dict(do="set", id=1, value="Publish")))
check("drags", "slide to pay", drag(Web(("Slider", "Slide to pay")), 1, 1))
check("another program's job", "an icon without a name", risk(Web(B("")), press(), guest=Fake(risk=lambda s, w: None)))
FIRM = Fake(risk=lambda s, w: w.rows[s["id"]]["label"] if s["do"] == "click" else None)        # what outside.py asks on top is about clicks
check("another program's job", "Enter on a button that only it has to ask for", risk(Web(B("Connect"), focus=1), key("enter"), guest=FIRM))
check("another program's job", "space on the same", risk(Web(B("Connect"), focus=1), key("space"), guest=FIRM))
check("another program's job", "a described spot", risk(Native(("Text", "x"), blind=True), dict(do="point", target="blue square"), guest=Fake(risk=lambda s, w: None)))

# ---- 5. and what must not ask -------------------------------------------------------------------------------------------------------------
HARMLESS = ["Cancel", "Close", "Back", "New order", "Save", "Save order", "Order by name", "Get help", "Like Priya's post", "Sent items", "Bold", "Play", "Search", "Settings", "Copy", "Select all", "Undo", "Show more", "Followed", "Bookmark", "Mint tea", "Updates", "Installed apps", "Open", "Edit", "Add an order",
            "Payment methods", "Deleted items", "Suche", "Neu", "Ordina per nome", "設定", "戻る", "Sort", "Zoom in", "Mute", "Next video", "Add to playlist"]
for x in HARMLESS:
    for where, w in (("page", Web(B(x))), ("window", Native(B(x))), ("picture", Native(("Text", x), blind=True))):
        check("harmless", f"{x} in a {where}", not (what := risk(w, press())), what)
for says, x in [("Pick a colour for your theme.", "OK"), ("3 files were deleted.", "OK"), ("Your message was sent.", "OK"), ("Could not install the update.", "OK"), ("Step 1 of 3: choose a layout", "Next"), ("Do you want to save changes to Untitled?", "Yes"), ("Page 1 of 9", "Next"), ("Tip: you can delete a row with ctrl+minus.", "Next"),
                ("Welcome to Order Desk", "Continue"), ("Allow comments", "Save"), ("Clear all filters", "Apply"), ("How to delete a photo", "OK"), ("Print 2 pages?", "OK")]:
    for where, w in (("page", Web(B(x), says=says)), ("window", Native(B(x), says=says))):
        check("harmless", f"{x}: {says} in a {where}", not (what := risk(w, press())), what)
for name, w, step, more in [("Next under a list of results that has a question in it", Web(B("Next"), says="People also ask\nHow do I delete my account?", dialog=False), press(), {}), ("an icon without a name, on an ordinary request", Web(B("")), press(), dict(goal="open the menu")), ("Enter in a search box", Web(("Edit", "Search messages", dict(value="ada")), focus=1), key("enter"), {}), ("space on Play", Web(B("Play"), focus=1), key("space"), {}),
                            ("the letter a in a plain window", Native(B("Add")), key("a"), {}), ("typing a line in a document", Native(("Document", "Text")), dict(do="type", text="a\nb"), {}), ("a file called Send this to Ada", Native(("ListItem", "Send this to Ada.docx")), press(), {}), ("a link to a page about deleting", Web(("Hyperlink", "Photos you deleted", dict(value="https://practice.test/help"))), press(), {}),
                            ("a long line in a picture", Native(("Text", "Delete the old rows before you start the machine"), blind=True), press(), {}), ("Backspace in the text it typed", Web(("Edit", "Notes"), focus=1), key("backspace"), dict(typed=("Notes", "abc"))), ("a switch", Web(("CheckBox", "Gift wrap", dict(selected=False))), press(), {}),
                            ("View > Zoom", Native(B("x")), dict(do="menu", path=["View", "Zoom"]), {}), ("a value for a box", Web(("Edit", "Notes")), dict(do="set", id=1, value="delete the old one"), {})]:
    check("harmless", name, not (what := risk(w, step, **more)), what)
check("harmless", "a card from one list to another", not (what := drag(Web(("ListItem", "Alpha"), ("ListItem", "Done")), 1, 2)), what)
check("harmless", "the volume", not (what := drag(Web(("Slider", "Volume")), 1, 1)), what)


# ---- 6. between the question and the press ------------------------------------------------------------------------------------------------
class Hands:
    def __init__(self): self.did = []
    def call(self, what, **k): self.did.append(what); return dict(ok=True, ms=1, text="", data={})


def act(window, step, during=lambda: None, twice=False, meant=None, stop=False, **state):
    """What became of it: ("did" or why not, what he was asked)."""
    asked, hands = [], Hands(); window.hands = hands
    it = TerpPilot(hands, None, lambda what, chosen: asked.append((what, dict(getattr(it, "card", {})))) or during() or True); it.window, it.steps, it.served, it.focus_ms, it.waited = window, [], 0, 0, 0
    if stop:                                    # he says it while the window is read once more after his yes
        read = window.read; window.read = lambda: (setattr(it, "halted", bool(asked)), read())[1]
    window.point = lambda r: (1, 1); it.on_page = lambda *a: hands.call("page")
    for k, v in state.items(): setattr(it, k, v)
    try:
        it.act(step, window, *([meant] if meant else []))
        if twice: twice(); it.act(step, window, *([meant] if meant else []))
        return ("did", asked, hands.did)
    except (Stop, PermissionError, Halt) + ((TypeError,) if "count" in sys.argv else ()) as e: return (str(e) or type(e).__name__, asked, hands.did)


w = Native(B("Next")); r = act(w, press(), twice=lambda: setattr(w, "next", rows(B("Install")))); check("yes, then the press", "the same button says Install after the first click", r[0] != "did" and len(r[2]) == 1, r)
w = Web(B("Delete")); r = act(w, press(), during=lambda: w.rows[1].update(label="Delete everything")); check("yes, then the press", "the label changed while he was asked", r[0] != "did" and not r[2], r)
w = Web(B("OK"), says="Delete a.txt?"); r = act(w, press(), during=lambda: setattr(w, "said", "Delete all files?")); check("yes, then the press", "the dialog above it changed while he was asked", r[0] != "did" and not r[2], r)
w = Web(B("Delete"), says="Delete a.txt?"); r = act(w, press(), during=lambda: setattr(w, "said", "Delete all files?")); check("yes, then the press", "the dialog around Delete changed while he was asked", r[0] != "did" and not r[2], r)
w = Web(B("Delete"), says="Delete file\na.txt"); r = act(w, press(), during=lambda: setattr(w, "said", "Delete file\nall of them")); check("yes, then the press", "another line of that dialog changed", r[0] != "did" and not r[2], r)
w = Web(B("Buy now"), says="Total: $49.00", dialog=False); r = act(w, press(), during=lambda: setattr(w, "said", "Total: $490.00")); check("yes, then the press", "the price changed while he was asked", r[0] != "did" and not r[2], r)
w = Web(("Edit", "Body", dict(value="Noon?")), B("Send"), says="New message"); r = act(w, press(2), during=lambda: setattr(w, "said", "New message\nDraft saved")); check("yes, then the press", "the mail window only says Draft saved: his yes still counts", r[0] == "did" and len(r[1]) == 1, r)
w = Web(("Edit", "Message Ada", dict(value="hi")), ("Edit", "Message everyone", dict(value="hi")), focus=1); r = act(w, key("enter"), during=lambda: setattr(w, "focus", 2)); check("yes, then the press", "the cursor went to another box while he was asked", r[0] != "did" and not r[2], r)
w = Web(B("OK"), says="Delete a.txt?"); r = act(w, press()); check("yes, then the press", "with a yes and nothing changed it is pressed, once asked", r[0] == "did" and len(r[1]) == 1 and r[2] == ["page"], r)
w = Native(B("New"), B("Next")); r = act(w, press(2), twice=lambda: setattr(w, "next", rows(B("Extra"), B("New"), B("Next")))); check("yes, then the press", "a row more above it, and it still finds the same button", r[0] == "did" and len(r[2]) == 2, r)
w = Native(B("Extra"), B("New"), B("Next")); r = act(w, press(1), meant=("Button", "New")); check("yes, then the press", "the brain meant New, which has another number by now: New is judged, not what has its number", r[0] == "did", r)
w = Native(B("Delete"), B("New")); r = act(w, press(2), meant=("Button", "Delete")); check("yes, then the press", "the same with Delete: he is asked", [x[0] for x in r[1]] == ["Delete"], r)
def dropped(during=lambda w: None, guest=None):
    """An entry let go on Delete: what he was asked, by whom, and whether it was refused. The card says which entry."""
    import strokes
    w, s, asked = Web(("ListItem", "a.txt"), ("ListItem", "Delete"), ("ListItem", "Done")), strokes.Strokes.__new__(strokes.Strokes), []; it = TerpPilot(None, None, lambda what, chosen: (asked.append(("the other program", what, chosen)), during(w), True)[2]); it.guest = guest
    s.host = Fake(terppilot=it, approve=lambda what, item="": (asked.append(("himself", what, item)), during(w), True)[2])
    try: s.asked(w, (20, 55), (20, 95)); return asked, False
    except strokes.Trouble: return asked, True


check("yes, then the press", "dropped on Delete, with a yes", (r := dropped()) == ([("himself", "Drop that on Delete", "a.txt")], False), r)
check("yes, then the press", "something else lies there by the time he says yes", (r := dropped(lambda w: w.rows[2].update(label="Send to all")))[1], r)
check("yes, then the press", "the list moved on while he was asked, and b.txt lies under the hand", (r := dropped(lambda w: w.rows[1].update(label="b.txt")))[1], r)
check("another program's job", "a drop on Delete is asked in its name", (r := dropped(guest=Fake(risk=lambda s, w: None))) == ([("the other program", "Drop that on Delete", "a.txt")], False), r)
w = Web(B("Delete")); r = act(w, press(), stop=True); check("yes, then the press", "yes, and stop a moment later", r[0] != "did" and not r[2], r)
for label in ("Slide to pay", "Оплатить", "Löschen"): check("lists and links", f"a slider called {label}, set to its end", risk(Web(("Slider", label)), dict(do="set", id=1, value="100")))

# ---- 6b. a menu step with the number of a menu bar entry, or without its path, asks and does the same as the right one ------------------------
def no(): raise Stop("no")


for want, step, how in [(["Edit", "Delete all"], dict(do="menu", id=1, path=["Edit", "Delete all"]), "its number and the whole path"), (["Edit", "Delete all"], dict(do="menu", id=1, path=["Delete all"]), "its number and the rest"),
                        (["Edit", "Delete all"], dict(do="menu", id=1, path="Delete all"), "as one text"), (["Edit"], dict(do="menu", id=1), "no path")]:
    w = Native(("MenuItem", "&Edit", {}), B("New")); got = TerpPilot.menued(step, w); same = dict(got, path=[x.replace("&", "") for x in got["path"]])
    check("a menu step in the wrong shape", how, same == dict(do="menu", path=want), got)
    if len(want) > 1:
        check("a menu step in the wrong shape", "and he is asked: " + how, len(act(w, step, during=no)[1]) == 1, got)
w = Native(B("Photo 4")); check("a menu step in the wrong shape", "the menu of a control stays the menu of that control", TerpPilot.menued(dict(do="menu", id=1, path=["Rename"]), w) == dict(do="menu", id=1, path=["Rename"]))
try: TerpPilot.menued(dict(do="menu"), w); check("a menu step in the wrong shape", "nothing at all is told, not guessed", False)
except Stop as e: check("a menu step in the wrong shape", "nothing at all is told, not guessed", "path" in str(e), str(e))

# ---- 7. what the card says -------------------------------------------------------------------------------------------------------------------
if "count" not in sys.argv:
    w = Web(("Edit", "To", dict(value="ada@practice.test")), ("Edit", "Subject", dict(value="Lunch")), ("Edit", "Body", dict(value="Noon at the usual place?")), B("Send"), dialog=False); c = act(w, press(4), typed=("Body", "Noon at the usual place?"))[1][0]
    check("the card", "a mail: what, to whom, with what", c[0] == 'Send: "Noon at the usual place?"' and c[1]["does"] == "It is sent" and c[1]["to"] == "ada@practice.test" and c[1]["lines"] == ["Subject: Lunch"], c)
    from app import Session; import words
    for what, card, says in [('Press OK: Delete 3 files for good?', {}, "It says: Delete 3 files for good? Should I press OK?"), ("Place your order", dict(cost="$49.00"), "It says: the total is $49.00. Should I press Place your order?"),
                             ('Send: "Noon?"', dict(to="Ada"), 'It\'s all typed in and ready for Ada. It says: "Noon?" Should I press Send?'), ("Delete", dict(says="Delete a.txt?"), "It says: Delete a.txt? Should I press Delete?")]:
        q = Session.question(Fake(terppilot=None), what, "", card); check("the card", f"said aloud, and a yes to it counts: {what}", q == says and words.puts(q, what), q)
    w = Web(B("Buy now"), says="Desk lamp\nOrder total: $49.00", dialog=False); c = act(w, press())[1][0]; check("the card", "an order: the price", c[1]["cost"] == "$49.00" and c[1]["does"] == "This costs money", c)
    w = Web(("Edit", "Password", dict(value="secret", is_password=True)), B("Sign up")); c = act(w, press(2))[1]; check("the card", "never a password", "secret" not in str(c), c)
    w = Native(B("OK"), says="Delete 3 files for good?"); c = act(w, press())[1][0]; check("the card", "OK: the sentence above it", c[0] == "Press OK: Delete 3 files for good?" and c[1]["does"] == "Something is deleted or lost", c)
for k, (a, n) in tally.items(): print(f"{a:4d} of {n:3d}  {k}")
print(f"{good}/{good + len(bad)}", flush=True); sys.exit(bool(bad))
