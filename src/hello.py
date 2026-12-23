"""The first minute, and finding out what it can do.

Whoever is new gets one spoken line in the first call and three things to try, one at a time, taken from what is open in front of them.
"What can you do?" is answered for the window in front, without a model. A short command is only ever suggested when it would work there right
now: the same code that carries it out is asked first. Words of a page are never repeated, only well-known names that are on it.
"""
import ctypes
import json
import re
import threading
import time
from urllib.parse import urlsplit

import reflex
import words

LESSONS = 3
QUIET = 600                 # seconds between two hints
# What to try in a place. Short commands are checked against the window, everything else goes to the brain.
BROWSERS = {"chrome.exe", "msedge.exe", "brave.exe", "vivaldi.exe", "opera.exe", "arc.exe"}
IDEAS = {
    "youtube": ["play the second video", "search for lofi beats", "go to subscriptions", "what am I looking at?"],
    "a video": ["what is this video about?", "make it full screen", "turn it down a bit"],
    "x": ["go to notifications", "search for space news", "sum up what people say here"],
    "gmail": ["which ones need an answer?", "search for receipts", "go to starred"],
    "reddit": ["open the first post", "search for home office ideas", "sum up what people say here"],
    "github": ["go to issues", "go to pull requests", "what is this project for?"],
    "hacker news": ["tell me the top story", "go to comments", "which of these are about AI?"],
    "twitch": ["search for chess", "go to following", "what am I looking at?"],
    "amazon": ["search for desk lamps", "which of these is best?"],
    "excalidraw": ["draw how a website loads", "draw a birthday mind map"],
    "discord": ["what did I miss here?", "write hi, but don't send it"],
    "excel": ["what stands out here?", "explain the formula in this cell"],
    "word": ["sum this up in two sentences", "type everything I say"],
    "notepad": ["sum this up in two sentences", "type everything I say"],
    "visual studio code": ["explain what this code does", "what does this error mean?"],
    "spotify": ["next song", "turn it down a bit"],
    "files": ["find my last download", "find my newest screenshot"],
}
APPS = {"discord.exe": "discord", "excel.exe": "excel", "winword.exe": "word", "notepad.exe": "notepad", "code.exe": "visual studio code", "spotify.exe": "spotify", "explorer.exe": "files"}
CALLED = {"youtube": "On YouTube", "a video": "With this video", "x": "On X", "github": "On GitHub", "files": "In this folder"}
# Places that many pages and apps have. Only these names are ever offered from a page, so nothing somebody wrote there can end up in its mouth.
NAV = ("notifications", "explore", "trending", "subscriptions", "issues", "projects", "docs", "documentation", "pricing", "blog", "news", "gallery", "shop", "products", "contact", "about", "messages", "settings")
# Works anywhere. Each needs the add-on in front of it.
ANYWHERE = [("draw", "draw me how a rocket flies"), ("workers", "have an agent compare laptops"), ("system", "put this window on the left"), ("", "set a timer for ten minutes"),
            ("guide", "show me how to turn on dark mode"), ("agents", "what are my agents doing"), ("habits", "when I say stream mode, open OBS")]

YOU = r"(?: (?:terp|terppilot|terp ?pilot|terp))?"
HERE = r"(?: (?:for me|here|in here|with (?:this|it)|on this (?:page|site)|in this (?:app|window|program)|right now))"
CAN = re.compile(rf"what (?:all |kind of things |sort of things |things )?(?:can|could) (?:you do{HERE}*|i (?:do|say|ask) (?:to |with )?you{HERE}*|i (?:say|ask){HERE}+){YOU}|"
                 rf"what are you able to do{HERE}*|show me what you can do{HERE}*|i (?:don't|do not) know what to (?:say|ask) (?:to )?you|how do i (?:use|talk to) you|help(?:(?: me)? out)?{YOU}")          # "help me" alone is how "help me write an email" begins
ELSE = re.compile(rf"what else (?:can|could) (?:you do|i (?:say|ask)(?: (?:to )?you)?){HERE}*|(?:is there )?anything else you can do{HERE}*")
MORE = re.compile(r"what else|(?:give me |show me |any )?(?:some )?(?:more|other)(?: (?:ideas|examples))?|(?:and )?anything else")      # only right after an answer: in a chat about a birthday they mean something else
SKIP = re.compile(r"(?:(?:skip|stop|no|no more|hide|drop|turn off|enough) (?:the |with the |these |those )?(?:tips?|hints?|intro|introduction|tour|examples?|suggestions)|i (?:already )?know how (?:this|you|it) works?)")
# How the planner says that it has no idea what was meant. A real question ("Which marketplace?") is not one of these.
# "I couldn't get that page" or "What would you like me to do with it?" is none either.
LOST = re.compile(r"(?i)\b(?:(?:didn't|did not|couldn't|could not|don't|do not) (?:quite |really )?(?:(?:catch|understand|make out|make sense of)\b|(?:get|follow) (?:that|it|what you \w+)(?=\W*(?:$|[.,;?!]))|know what (?:you|that) mean)|(?:what would you like(?: me)? to do|what do you want me to do)(?=\W*$)|not sure what (?:you|that)|"
                  r"(?:doesn't|does not|didn't) make sense)\b")
EDITS = {"drawing", "text", "files", "clipboard"}


def title(hwnd):
    text = ctypes.create_unicode_buffer(300)
    ctypes.windll.user32.GetWindowTextW(ctypes.c_void_p(hwnd), text, 300)
    return re.sub(r" - (?:Google Chrome|Microsoft\W+Edge|Brave)$", "", text.value)


class Hello:
    DO, PROMPT, PAGE = {"hello"}, "", {"open"}      # no words for the planner: what is not understood here, it answers itself as before

    def __init__(self, host):
        self.host, self.file, self.closed = host, host.data / "hints.json", threading.Event()
        self.level, self.skip = lambda: LESSONS, lambda: None       # until begin(): nobody is taught anything
        self.shown, self.counts, self.given = "", False, []
        self.quiet, self.scrolls, self.typed, self.greeted, self.asked = 0.0, [], 0, 0.0, 0.0
        try:
            self.told_ = [str(x) for x in json.loads(self.file.read_text("utf-8"))]
        except (OSError, ValueError, TypeError):
            self.told_ = None                       # he was here before there were hints, and needs none

    def begin(self, level, skip):
        """The window's server knows how many of the first things have worked, and keeps that."""
        self.level, self.skip = level, skip
        if level() < LESSONS:
            if self.told_ is None:                  # something worked already: he knows who this is
                self.keep(*["welcome"] * (level() > 0))
            threading.Thread(target=self.watch, daemon=True).start()

    def keep(self, *what):
        self.told_ = (self.told_ or []) + list(what)
        try:
            self.host.data.mkdir(parents=True, exist_ok=True)
            self.file.write_text(json.dumps(self.told_), "utf-8")
        except OSError as e:                        # a full disk must not keep the rest from starting
            self.host.log("note", text=f"hints.json: {e}"[:200])

    teaching = property(lambda self: self.level() < LESSONS)
    due = property(lambda self: self.teaching and "welcome" not in (self.told_ or []))          # the voice waits for him to speak first, except this once

    # ---- what fits here ---------------------------------------------------
    def place(self, window):
        """Which of the known places this is, or nothing."""
        if window is None:
            return ""
        address, app = urlsplit(getattr(window, "url", "") or ""), (window.app or "").casefold()
        host = lambda url: (urlsplit(url).hostname or "").removeprefix("www.")
        if app in APPS:
            return APPS[app]
        if address.hostname:
            site = next((name for name in IDEAS if host(reflex.HOMES.get(name, "")) == host(address.geturl())), "")
            return "a video" if site == "youtube" and address.path == "/watch" else site
        name = title(window.at["window_id"]) if app in BROWSERS else ""         # not read yet
        return next((site for site in IDEAS if name and site in reflex.SITES and re.search(reflex.SITES[site], name)), "")

    def works(self, text, window):
        """Would this short command be carried out in this window as it is now? Longer requests are the brain's, and it takes them anywhere."""
        if not (reflex.shaped(text) or reflex.HUNT.fullmatch(reflex.plain(text))):
            return True
        if not getattr(window, "snapshot", None):       # not read yet: a search works on every site it knows, and "next song" everywhere
            hunt = reflex.HUNT.fullmatch(reflex.plain(text))
            return self.place(window) in reflex.ENGINES if hunt else getattr(reflex.find(text, window, lambda: []), "kind", "") == "pc"
        rows = lambda: list(window.body) if hasattr(window, "tap") else [dict(r, id=i, label=r.get("label") or "") for i, r in window.rows.items()]
        hit = reflex.find(text, window, rows)
        return bool(hit) and not (hit.kind == "click" and self.host.terppilot.risk(dict(do="click", id=hit.value["id"]), window))

    def ideas(self, window):
        """Everything worth trying here, the best first."""
        if window is None:
            return ["open YouTube"]
        out = [x for x in IDEAS.get(self.place(window), ()) if self.works(x, window)]
        if getattr(window, "snapshot", None) and not window.blind:
            goes = [f"go to {name}" for name in NAV if self.goes(name, window)]
            out += [x for x in goes[:2] if x not in out]
        if "draw" in self.host.addons:
            out.append("what am I looking at?")
        return list(dict.fromkeys(out))

    def goes(self, name, window):
        """A link or a tab with exactly that name. Never a button: that could do anything."""
        rows = window.body if hasattr(window, "tap") else window.rows.values()
        row = reflex.on_page(name, [r for r in rows if r.get("label") and r["role"] in ("Hyperlink", "TabItem") and r.get("web", True)], True) if name in window.text.casefold() else None
        return bool(row) and self.works("go to " + name, window)

    def anywhere(self):
        return [text for need, text in ANYWHERE if not need or need in self.host.addons]

    def three(self, window):
        """The first three things to try: one that happens at once, one that shows that it sees the screen, and one it makes for him."""
        have = self.ideas(window)
        quick = [x for x in have if reflex.shaped(x) or reflex.HUNT.fullmatch(reflex.plain(x))]
        slow = [x for x in have if x not in quick]
        return [(quick + ["open YouTube"])[0], (slow + ["set a timer for ten minutes"])[0], next(x for x in self.anywhere() if x not in slow[:1])]

    def look(self, read=True):
        """The window in front, or nothing. Before the first call it is not read: which one it is has to do. Nor is an ordinary program ever:
        the driver does one thing at a time, and one that hangs would keep his first request waiting."""
        try:
            window = self.host.desktop.current()
            return self.read(window) if read and hasattr(window, "tap") else window
        except Exception as e:
            self.host.log("note", text=f"hello: {e!r}"[:200])
            return None

    def read(self, window):
        """Only what Windows says about it. A game has no controls, and loading the eyes for a suggestion is not worth it."""
        window.eyes, eyes = None, window.eyes
        try:
            return window.read()
        finally:
            window.eyes = eyes

    # ---- the first call ---------------------------------------------------
    def watch(self):
        """Keeps the thing to try fitting to the window in front, until he has done three."""
        last, due = None, []
        while self.teaching and not self.closed.wait(.4):
            s, now = self.host.s, time.time()
            if s.active or s.pending or not s.jobs.empty():
                continue                            # never in the way of real work
            front = self.host.desktop.front
            here = front, re.sub(r"[\W\d_]+", "", title(front)) if front else "", self.host.live, self.level()       # a clock or a counter in the title is no other page
            if here != last:
                last, due = here, [now + .4, now + 3]       # a page that is still coming up is looked at once more
            if due and now >= due[0]:
                due.pop(0)
                try:
                    self.offer(self.look(self.host.live))
                except Exception as e:              # one odd page must not end the tips
                    self.host.log("note", text=f"hello: {e!r}"[:200])

    def offer(self, window):
        text = self.three(window)[min(self.level(), LESSONS - 1)]
        if text != self.shown and self.teaching:
            self.shown = text
            self.host.push(t="tip", text=text)

    def clicked(self, d):
        """The line is open. Once ever, and only if he does not talk first, it says who it is and one thing that works right here."""
        if not self.due:
            return
        s = self.host.s
        call = s.epoch
        time.sleep(.3)
        window = self.look()
        self.offer(window)
        if not self.host.live or s.epoch != call:
            return                                  # he hung up again, so the next call gets it
        self.keep("welcome")
        if s.turn or s.piece[0] or s.active or s.heard_from and s.ear is None:
            return
        self.greeted = time.time()
        line = f"Hi, I'm Terp. {self.at(window)}: {self.shown.rstrip('?')}. I do the rest."
        self.host.push(t="saying", text=line)
        s.tell("[read] " + line)                    # word for word, and once more if the voice stays silent

    # ---- "what can you do?" -----------------------------------------------
    def quick(self, text, window):
        if SKIP.fullmatch(text) or text == "skip" and time.time() - self.greeted < 25:
            return dict(do="hello", act="skip") if self.teaching else None
        return dict(do="hello", act="more") if ELSE.fullmatch(text) or MORE.fullmatch(text) and time.time() - self.asked < 40 else dict(do="hello", act="ideas") if CAN.fullmatch(text) else None

    def at(self, window):
        """How a sentence about this window begins: "On YouTube, try", "In Word, try", or just "Try"."""
        place = self.place(window)
        if window is None:
            return "Try"
        where = CALLED.get(place) or place and ("On " if place in reflex.HOMES and hasattr(window, "tap") else "In ") + place.title()
        return (where or ("On this page" if getattr(window, "url", "") else "In this window")) + ", try"

    def serve(self, step, window):
        if step["act"] == "skip":
            return self.skip()
        if window is not None and not getattr(window, "snapshot", None):
            try:
                self.read(window)
            except Exception as e:                  # closed meanwhile, or it does not answer: then what works anywhere
                self.host.log("note", text=f"hello: {e!r}"[:200])
                window = None
        have, self.asked = self.ideas(window), time.time()
        if step["act"] == "ideas":
            self.given, pool = [], have + self.anywhere()
        else:
            pool = [x for x in have if x not in self.given][:1] + [x for x in self.anywhere() if x not in self.given]
            if len(pool) < 3:
                self.given, pool = [], self.anywhere()          # once round
        some = pool[:3]
        self.given += some
        return f"{self.at(window) if step['act'] == 'ideas' else 'Also try'} {listed(some)} Or say it your way."

    def told(self, step):
        return "No more tips" if step["act"] == "skip" else "Told you what fits here"

    # ---- after each request -----------------------------------------------
    def helped(self, r):
        """It had no idea what he meant. Then the question back comes with something that works here."""
        if r.get("status") not in ("ask", "fail") or r.get("steps") or not LOST.search(r.get("say") or ""):
            return r
        window = self.host.terppilot.window
        have = self.ideas(window) if window is None or getattr(window, "snapshot", None) else []
        return dict(r, say=f"{r['say'].rstrip()} For example: {have[0].rstrip('?')}. Or ask what I can do.") if have else r

    def noted(self, goal, r):
        steps = r.get("steps") or []
        about = any(s.get("do") == "hello" for s in steps)
        # talk alone is no lesson, but the answer to something it offered itself is
        self.counts = not about and (r["status"] == "done" or r["status"] == "answer" and bool(self.shown) and words.same_start(words.clean(self.shown), words.clean(goal)))
        if self.told_ is None or self.teaching or about or r["status"] not in ("done", "answer"):
            return
        self.scrolls = [t for t in self.scrolls if time.time() - t < 60] + [time.time()] * any(s.get("do") == "scroll" for s in steps)
        self.typed += not self.host.live
        hint = self.hint(steps, r)
        if hint and hint[0] not in self.told_ and time.time() - self.quiet > QUIET:
            t = threading.Timer(3.5, self.whisper, hint)        # what came of it is read first
            t.daemon = True
            t.start()

    def lesson(self):
        """Was the request that just ended one of the first three things? Asked once per request; another program's never is."""
        was, self.counts = self.counts, False
        return was

    def hint(self, steps, r):
        """The one thing worth knowing at this moment: (its name, the line), or nothing."""
        s = self.host.s
        if len(self.scrolls) > 2:
            return "scroll", "Say \u201ckeep scrolling\u201d and it moves until you say stop"
        if self.typed > 2 and s.voice.kind != "none":
            return "talk", "You can say that too: click Talk"
        last = self.host.terppilot.past.done[-1:]
        if last and time.time() - last[0].at < 15 and last[0].kind in EDITS and last[0].back:
            return "undo", "Not right? Say \u201cundo that\u201d"
        if (r.get("total_ms") or 0) > 20000 and "workers" in self.host.addons:
            return "agent", "Say \u201chave an agent do it\u201d and keep working"

    def whisper(self, name, text):
        s = self.host.s
        if name in self.told_ or s.active or s.pending or s.speaking or s.mode or not s.jobs.empty():
            return                                  # not now; there will be another moment
        self.quiet = time.time()
        self.keep(name)
        self.host.push(t="note", text=text)

    def around(self):
        return ""

    def stop(self):
        """Nothing of it goes on by itself."""

    def close(self):
        self.closed.set()


def listed(some):
    """Out loud and on the bar: "go home", "play the second video", or "what is this about?"."""
    some = [f"\u201c{x.rstrip('?')}\u201d" for x in some]
    return ", ".join(some[:-1]) + f", or {some[-1]}."
