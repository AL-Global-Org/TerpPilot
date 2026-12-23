"""Pressing at the right moment: "press Claim the moment it appears", "click it when it turns green", "hit the target every time it shows up, for thirty seconds", "play this 2048".

Asking a model at that moment would take a second or more. So his words become one exact condition first, and from then on this program watches the page and presses by itself.
- It runs as an ordinary request: stop, Escape twice or anything else he asks for ends it, and so does the time he gave. Never longer than ten minutes.
- What needs his yes anywhere else needs it here too: then he is asked at that moment, by the same card as always.
- Before every press the name is read once more, and the page is asked whether the press arrives there. What moved, changed its words or has something lying over it is not pressed.
- Only on web pages, and never in a game with other people in it.
"""
import functools
import re
import time
from collections import Counter
from urllib.parse import urlsplit

import gaming
import handover
import held
import overlay
import page as pages
import reflex
import tongue
import words
from fresh import changes
from pilot import His, No, Stop, risky
from page import comtypes
from pc import Trouble

ONCE, EACH, LONGEST, COVERED = 300, 60, 600, 3          # seconds: how long one press is waited for, "every time" without a time, what nothing goes beyond, and how long something may lie over it
PRESS = r"(?:press|click|hit|tap|push(?=.* button)|smash|whack)(?: on)?"          # "push my changes when it's live" is about something else
NOW = r"(?:the (?:very |exact )?(?:moment|second|instant)(?: that)?|(?:right |immediately |exactly )?(?:when|once)|as soon as)"
EVERY = r"(?:whenever|every time(?: that)?|each time(?: that)?|any time|as often as)"
THERE = (r"(?:appears?|shows? up|pops? up|comes? (?:up|back)|(?:is|are|'s|gets|becomes|goes)(?: (?:there|here|visible|enabled|active|available|ready|live|open|clickable|unlocked|on the (?:page|screen)))|lights? up|unlocks|"
         r"can be (?:pressed|clicked)|(?:lets|let) (?:me|you|us) (?:press|click)(?: it)?|moves|jumps(?: (?:around|somewhere else))?)")
COLOURS = dict(red=((0, 8), (172, 180)), orange=((9, 21),), yellow=((22, 34),), green=((35, 88),), blue=((89, 128),), purple=((129, 160),))      # where they lie on OpenCV's wheel of 180
TURNS = rf"(?:turns|goes|gets|becomes|changes to|is|'s|lights up) (?P<colour>{'|'.join(COLOURS)})"
SAYS = r"(?:says|reads|shows|changes to|turns into|switches to) (?P<says>(?!up\b)[^ ]+(?: [^ ]+){0,3}?)"
IT = r"(?:it|that|this|they|one|the (?:page|screen|button|light|box|square|circle|thing|text|sign|word)|there)"
SPAN = rf"(?: (?:for|during) (?:the next |about |up to )?(?P<span>{reflex.SPAN})| until i (?:say|tell you to) stop)?"
RULES = [re.compile(x) for x in (
    rf"(?:{PRESS}) (?P<name>.+?) (?:(?P<once>{NOW})|(?P<each>{EVERY})) {IT}(?: |(?='s))(?:{TURNS}|{SAYS}|(?P<there>{THERE})){SPAN}",
    rf"(?:(?P<once>{NOW})|(?P<each>{EVERY})) {IT}(?: |(?='s))(?:{TURNS}|{SAYS}) (?:then )?{PRESS} (?P<name>.+?){SPAN}",
    rf"(?:(?P<once>{NOW})|(?P<each>{EVERY})) (?P<name>.+?)(?: |(?='s))(?P<there>{THERE}) (?:then )?{PRESS} (?:it|that|them){SPAN}")]
PLAY = re.compile(rf"(?:play|solve|beat|win|finish)(?: (?P<what>this|it|2048|the game|this game|(?:this |the |a |a game of |a round of |some )2048)(?: (?:game|page))?)?(?: (?:until|till|up to|to)(?: (?:you (?:get|reach|have|hit)|i have|we have))?(?: (?:the|a))? (?P<goal>\d+)(?: tile)?)?{SPAN}")
ASKS = re.compile(r"\b(?:moment|instant|second|as soon as|whenever|(?:every|each) time|when (?:it|the|that)|once (?:it|the|that)|2048|reaction)\b", re.I)
POINTS = {"it", "that", "this", "there", "here", "the screen", "screen", "anywhere", "the page", "them", "one"}
KEYS = re.compile(r"(?:me|him|her|us)\b.*|(?:the )?(?:enter|return|space(?: ?bar)?|esc(?:ape)?|tab|backspace|f\d+|(?:ctrl|control|alt|shift|windows?)\b.*|(?:(?:up|down|left|right) )?arrow)(?: key)?|(?:first|last|other|\w+ one)\b.*")      # "hit me up when it's ready", "press enter when ...": no name of a button
VIDEO = re.compile(r"(?:^|\.)(?:youtube\.com|youtu\.be|twitch\.tv|vimeo\.com|netflix\.com)$")
MOVING = re.compile(r"\b(?:targets?|dots?|circles?|balls?|bubbles?|balloons?|moles?|squares?)$")
MORE = {"later", "all", "over", "not", "no", "without", "off", "again", "back"}        # "Claim now" is Claim, "Claim later" is not
STAKES = re.compile(r"(?i)\b(?:bets?|wager|stake|gamble|bid|trade|deposit|tickets?|reserve|swap)\b")                    # money or a place that somebody else then does not get
SHARED = re.compile(r"(?i)(?:^|\.)(?:lichess\.org|chess\.com|typeracer\.com|nitrotype\.com|kahoot\.it|boardgamearena\.com|jklm\.fun|1v1\.lol|roblox\.com|crazygames\.com/game/.*-io|(?:agar|slither|diep|krunker|skribbl|gartic|paper|shellshock|surviv|zombsroyale|hole|wormate|bonk|venge|smashkarts|evowars)\.io)$")
OTHERS = ("players online", "opponent", "multiplayer", "matchmaking", "find match", "find a match", "other players", "players joined", "waiting for players")
TOGETHER = "there are other people in this game, so I don't press anything in it"
LOST = comtypes.COMError, ValueError            # the page is being loaded anew, or gone


def site(url):
    return urlsplit(url or "").netloc.casefold().removeprefix("www.")


def signs(text):
    """The words alone would take "-1" for "+1"."""
    return re.sub("[−–]", "-", "".join(re.findall(r"(?<!\w)[+−–-](?=\d)", text)))


def called(want, label):
    """Is this what he named? One more word behind it is fine, because he names a button he cannot see yet: "Claim" for "Claim reward"."""
    a, b = words.clean(want), words.clean(label)
    return bool(a) and signs(want) == signs(label) and (a == b or b[:-1] == a and b[-1] not in MORE)


def has(text, label):
    """Does it say that? A long text in which the words turn up as well does not."""
    a, b = words.clean(text), words.clean(label)
    return bool(a) and len(b) < len(a) + 8 and any(b[i:i + len(a)] == a for i in range(len(b) - len(a) + 1))


def meant(text):
    """"Press claim the moment it appears" as a step, or nothing. text: his words, small and without punctuation."""
    m = next((m for rule in RULES for m in [rule.fullmatch(text)] if m), None)
    if not m:
        return None
    g = {k: v for k, v in m.groupdict().items() if v}
    name = re.sub(r"^(?:on )?(?:(?:the|a|an|my|every|each|any) )?(?!$)", "", g["name"]) if g["name"] not in POINTS else ""
    name = re.sub(r"(?<=\w) (?:button|link)$", "", name)
    if name in POINTS or name in ("button", "link") or name in COLOURS and "colour" in g:
        name = ""
    if len(name.split()) > 5 or KEYS.fullmatch(name) or reflex.JOINED.search(m[0]) or "says" in g and g["says"].split()[-1] in reflex.UNFINISHED | {"something", "anything", "that"} or not name and "there" in g:
        return None                             # "press it when it appears": what?
    span = reflex.seconds(g["span"]) if "span" in g else None
    if "span" in g and not span:
        return None
    step = dict(do="react", **({"press": name} if name else {}), **{k: g[k] for k in ("says", "colour") if k in g})
    if "each" in g:
        step["each"] = "moves" if MOVING.search(name) or re.search(r"\b(?:moves|jumps)", g.get("there", "")) else True
        if not span and "until i" not in text:
            step["more"] = True                 # "... for thirty seconds" may still come
    return dict(step, **({"for": span} if span else {}), **({"for": LONGEST} if "until i" in text else {}))


# ---- 2048 -----------------------------------------------------------------------
@functools.lru_cache(None)
def slid(row):
    """One row pushed to its beginning."""
    out, last = [], 0
    for x in row:
        if x and x == last:
            out[-1], last = 2 * x, 0
        elif x:
            out.append(x)
            last = x
    return tuple(out) + (0,) * (len(row) - len(out))


@functools.lru_cache(None)
def worth(row):
    """How good one row or column is: room, neighbours that can still join, and numbers that only go one way."""
    n = [x.bit_length() - 1 if x else 0 for x in row]
    up, down = sum(max(0, a ** 3 - b ** 3) for a, b in zip(n, n[1:])), sum(max(0, b ** 3 - a ** 3) for a, b in zip(n, n[1:]))
    return 270 * row.count(0) + 600 * sum(a == b != 0 for a, b in zip(n, n[1:])) - 2 * min(up, down) - 8 * sum(abs(a - b) ** 2 for a, b in zip(n, n[1:]) if a and b)


flip = lambda grid: tuple(zip(*grid))
back = lambda grid: tuple(r[::-1] for r in grid)
WAYS = dict(left=lambda g: tuple(map(slid, g)), right=lambda g: back(map(slid, back(g))), up=lambda g: flip(map(slid, flip(g))), down=lambda g: flip(back(map(slid, back(flip(g))))))


def moves(grid):
    return {way: new for way, go in WAYS.items() if (new := go(grid)) != grid}


def hope(grid, deep):
    """What this position is worth when the next number may come up anywhere."""
    free = [(y, x) for y, r in enumerate(grid) for x, v in enumerate(r) if not v]
    if not deep or not free:
        return sum(map(worth, grid)) + sum(map(worth, flip(grid)))
    total = 0
    for y, x in free:
        for n, share in ((2, .9), (4, .1)):
            new = tuple(r if i != y else r[:x] + (n,) + r[x + 1:] for i, r in enumerate(grid))
            total += share * max((hope(g, deep - 1) for g in moves(new).values()), default=-50_000)
    return total / len(free)


def best(grid):
    """Which way to push, or nothing when the game is over."""
    can = moves(grid)
    deep = 2 if sum(r.count(0) for r in grid) < 4 else 1
    return max(can, key=lambda way: hope(can[way], deep), default=None)


def lattice(seen):
    """Where the four by four fields are, from the places numbers were seen in: (left, top, step). The score is a number as well, but does not stand on it."""
    spots, top = sorted({(round(x / 3) * 3, round(y / 3) * 3) for shot in seen for x, y, _ in shot}), (0, None)
    for step in {round((b - a) / k) for a in {s[0] for s in spots} for b in {s[0] for s in spots} for k in (1, 2, 3) if b - a > 30}:
        for x0 in {s[0] for s in spots}:
            for y0 in {s[1] for s in spots}:
                at = [((x - x0) / step, (y - y0) / step) for x, y in spots]
                on = {(round(a), round(b)) for a, b in at if -.4 < a < 3.4 and -.4 < b < 3.4 and abs(a - round(a)) < .12 and abs(b - round(b)) < .12}
                if len({a for a, _ in on}) == len({b for _, b in on}) == 4:
                    off = sum(-.4 < a < 3.4 and -.4 < b < 3.4 and (abs(a - round(a)) >= .12 or abs(b - round(b)) >= .12) for a, b in at)
                    top = max(top, (len(on) - 2 * off, (x0, y0, step)))
    return top[1]


class React:
    DO, PROMPT, WHOLE = {"react"}, "", True         # WHOLE: quick() gets his words as they came, because "the second it's there" loses its end otherwise
    LINE = ('To press something at a moment still to come on this web page: {"do":"react","press":"Claim"} waits until it can be pressed; "says":"Go" or "colour":"green" waits for that instead, "each":true presses every time, '
            '"for":30 seconds. {"do":"react","act":"play"} plays 2048. It waits and presses by itself: then done, no expect.')

    def __init__(self, host):
        self.host, self.outcome, self.took, self.had, self.before = host, "", [], True, None         # took: ms from the look that saw it to the press. had: was what he waits to read there at the last look

    # ---- words -------------------------------------------------------------
    def quick(self, said, window):
        if not (hasattr(window, "tap") and str(window.app).casefold() in reflex.BROWSERS) or len(said) > 160:
            return None
        if signs(said):
            return None                         # they are lost in text
        text = reflex.plain(said)
        if re.search(r"(?:'s| is)$", text) and re.search(r"\b(?:there|here|on (?:the|this) (?:page|screen))$", " ".join(words.clean(said))):
            text += " there"
        if m := PLAY.fullmatch(text):
            if text.startswith("play this 2048") or m["what"] and not VIDEO.search(site(getattr(window, "url", ""))) and re.search(r"(?<!\d)2048(?!\d)", f"{getattr(window, 'title', '')} {getattr(window, 'url', '')}"):
                span = reflex.seconds(m["span"]) if m["span"] else None
                return dict(do="react", act="play", **({"goal": int(m["goal"])} if m["goal"] else {}), **({"for": span} if span else {}))
            return None
        return meant(text)

    def around(self):
        """These lines are only there when he may want it: every request pays for every word in the standing ones."""
        w = self.host.terppilot.window
        return self.LINE if hasattr(w, "tap") and (tongue.code != "en" or ASKS.search(self.host.said or "")) else ""

    def told(self, step):
        return self.outcome.rstrip(".") or "Watched the page"

    # ---- may it be done here --------------------------------------------------
    def may(self, page):
        if shut := gaming.closed(page.at["window_id"], page.url):
            raise Trouble(shut)
        if handover.above(page.at.get("pid")):
            raise His("admin")
        if SHARED.search(site(page.url)) or self.together(page):
            raise Trouble(TOGETHER)
        if overlay.puzzle(page.body):
            raise His("human")

    def together(self, page):
        """Does the page itself say that others are playing? Only short lines count: an article about chess is no game."""
        a = pages.client()
        found = page.doc.FindAllBuildCache(4, self.crowd, a.glimpse)
        return any(len((found.GetElement(i).CachedName or "").split()) < 7 for i in range(min(found.Length, 40)))

    @functools.cached_property
    def crowd(self):
        a = pages.client()
        return functools.reduce(a.CreateOrCondition, [a.CreatePropertyConditionEx(pages.NAME, x, 3) for x in OTHERS])

    # ---- doing it -----------------------------------------------------------
    def serve(self, step, page):
        self.outcome, self.took, self.had = "", [], True
        if not hasattr(page, "tap"):
            raise Trouble("there is no web page in front")
        if self.host.terppilot.guest:
            raise Trouble("other programs may not use this")
        page.steady()
        if not page.doc:
            raise Trouble("there is no page here")
        self.may(page)
        try:
            most, goal = float(step.get("for") or 0), int(step.get("goal") or 0)
        except (TypeError, ValueError, OverflowError):
            raise Trouble('"for" and "goal" are numbers')
        held.let_go(page.at["window_id"])       # a key that stays down there would go on beside it
        most = min(LONGEST, most if most > 0 else EACH if step.get("each") else ONCE)
        getattr(getattr(self.host, "s", None), "under_way", bool)()
        self.host.shown = time.time() + most    # he knows what it waits for, so nobody says "one moment"
        try:
            self.outcome = self.play(page, goal, most) if step.get("act") == "play" else self.watch(step, page, most)
        except LOST:
            raise Trouble("the page went away while I was watching it")
        finally:
            self.host.shown = 0.0               # after a while he may look elsewhere, so the end of it is said
            if self.took:
                self.host.log("react", presses=len(self.took), ms=sorted(self.took)[len(self.took) // 2])
        return self.outcome

    def wants_else(self):
        """He asked for something else meanwhile. What he only calls out while he looks on is not that."""
        s = getattr(self.host, "s", None)
        on = getattr(s, "going", None)
        return bool(on and on.added and words.has_order(on.added)) or any(job[1] and not getattr(job[3], "waits", False) for job in list(getattr(getattr(s, "jobs", None), "queue", ())))

    def finder(self, page, text):
        """Everything on the page with this in its name, asked for in one question that takes less than a millisecond on a small page."""
        a = pages.client()
        part = max(re.split(r"[\W_ß]+|ss", text), key=len) or text     # "Schließen" is "schliessen" in his words, and an apostrophe has two forms
        same = a.CreateAndCondition(a.kinds, a.CreatePropertyConditionEx(pages.NAME, part, 3))       # 3: any part of the name, whatever its capitals
        return lambda: pages.rows_of(page.doc.FindAllBuildCache(4, same, a.wanted), page.known_page, True)

    @staticmethod
    def outer(rows):
        """What can be pressed, without the words that only stand inside it. Words alone count when nothing else is called that."""
        real = [r for r in rows if r["role"] in reflex.PRESSABLE | {"CheckBox", "Image"}]
        rows = real or [r for r in rows if r["role"] in ("Text", "Group")]
        return [r for n, r in enumerate(rows) if not any(m != n and pages.inside(r["at"], o["at"]) and (o["at"] != r["at"] or m < n) for m, o in enumerate(rows))]

    def eye(self, step, page):
        """look() gives what is there to press now, by something that stays the same for as long as it is the same one."""
        want, says, colour, moving = (" ".join(str(step.get(k) or "").split())[:80] for k in ("press", "says", "colour", "each"))
        colour, named = colour.casefold(), self.finder(page, want) if words.clean(want) else None

        def target(ready=True):
            rows = [r for r in named() if called(want, r["label"])]
            return [r for r in self.outer([r for r in rows if words.clean(r["label"]) == words.clean(want)] or rows) if r["enabled"] or not ready]
        if colour:
            if colour not in COLOURS:
                raise Trouble(f"I know {', '.join(COLOURS)}, not {colour}")
            return self.painted(page, colour, target if named else None)
        if says:
            if not words.clean(says):
                raise Trouble("say which words to wait for")
            found = self.finder(page, says)
            key = lambda r: re.sub(r"\d+", "", r["label"])         # "Go in 3" and "Go in 2" are the same words still, and a page writes them as a new piece of text each time: so they are counted
            look = lambda: [r for r in found() if has(says, r["label"])]
            there = look() if self.had else []
            before, ids, own = Counter(map(key, there)), {r["id"] for r in there}, {r["id"] for r in target(False)} if named else set()

            def new():
                nonlocal before, ids
                now = look()
                many, self.had = Counter(map(key, now)), bool(now)
                before, ids = before & many, ids & {r["id"] for r in now}       # what stopped saying it can say it again
                fresh = [r for r in now if many[key(r)] > before[key(r)] and r["id"] not in ids]
                if not named:
                    nth, out = Counter(), {}
                    for r in self.outer(fresh):
                        out[key(r), nth[key(r)]], nth[key(r)] = r, nth[key(r)] + 1
                    return out
                return {("says", r["id"]): r for r in (target() or [r for r in fresh if r["id"] in own and r["enabled"]])} if fresh else {}       # "press start when it says go": then it may no longer be called start
            return new
        if not named:
            raise Trouble('"press" needs the name of what to press')
        return lambda: {(r["id"], r["at"] if moving == "moves" else None): r for r in target()}

    def painted(self, page, colour, target):
        """The page's picture, for what has no words: a light, a square. Only what was not that colour before counts."""
        import cv2
        import numpy as np
        import strokes

        def mask():
            image, (x, y) = strokes.picture(page.at["window_id"])
            l, t, r, b = pages.box_of(page.doc)
            view = np.ascontiguousarray(image[max(0, t - y):b - y, max(0, l - x):r - x][::2, ::2])
            part = cv2.cvtColor(view, cv2.COLOR_BGR2HSV)
            out = functools.reduce(cv2.bitwise_or, [cv2.inRange(part, (a, 90, 70), (z, 255, 255)) for a, z in COLOURS[colour]])
            return out, view, (max(l, x), max(t, y))
        (first, last, _), deep, still_at = mask(), pages.depth(page.doc), 0.0

        def look():
            nonlocal first, last, deep, still_at
            old, was = last, deep
            (now, last, (x, y)), deep = mask(), pages.depth(page.doc)
            if was != deep:                     # scrolled, and the picture may only show it in a moment
                still_at = time.perf_counter() + .4
            if now.shape != first.shape or time.perf_counter() < still_at:
                first = now                     # another size, or scrolled: what is that colour now was not seen to turn
                return {}
            new, still = cv2.bitwise_and(now, cv2.bitwise_not(first)), cv2.bitwise_and(now, first)
            if 2 * cv2.countNonZero(still) < cv2.countNonZero(first):
                first = still                   # most of it is another colour now, so it can turn back
            n, _, boxes, middles = cv2.connectedComponentsWithStats(new)
            big = max(range(1, n), key=lambda i: boxes[i][4], default=0)
            if not big or boxes[big][4] < 60:   # of every fourth point: a light of 16 by 16
                return {}
            left, top, wide, high = map(int, boxes[big][:4])
            if deep is not None:                # it may only have scrolled, and a page tells of that later than its picture shows it. Then more has changed than this field
                rest = cv2.absdiff(last, old).max(2) > 40
                rest[top:top + high, left:left + wide] = False
                if rest.sum() > 40 or (top == 0) != (top + high == len(now)):
                    time.sleep(.3)
                    if pages.depth(page.doc) != deep:
                        return {}
            if target:
                return {("painted", r["id"]): r for r in target()}
            return {("painted",): dict(spot=(x + 2 * round(middles[big][0]), y + 2 * round(middles[big][1])), at=(x + 2 * left, y + 2 * top, x + 2 * (left + wide), y + 2 * (top + high)))}
        look.slow = True
        return look

    def watch(self, step, page, most):
        terppilot, hwnd, home = self.host.terppilot, page.at["window_id"], site(page.url)
        each, begun = step.get("each"), time.perf_counter()
        what = str(step.get("press") or "it")
        look, over = self.eye(step, page), set()
        end, checked, looked, count, heard, listened, covered, lost, hid = begun + most, begun, 0.0, 0, None, 0.0, None, 0, False
        self.host.push(t="step", text=f"Waiting to press {what}"[:120], ok=True)
        while (now := time.perf_counter()) < end:
            pilot.check()
            if now - listened > 20:             # nobody is listened to for longer than a minute without being asked for
                listened = now
                changes.mark(hwnd)
            asks = now - checked > .5
            if asks and self.wants_else():
                return self.sums(what, each, count, begun, "you asked for something else")
            news = changes.count.get(hwnd, 0), changes.count.get(0, 0)
            if not asks and news == heard and now - looked < .1 and not hasattr(look, "slow"):       # the page announces what changes on it, so in between nobody asks
                time.sleep(.002)
                continue
            heard, looked = news, now
            try:
                if page.doc.CurrentIsOffscreen:         # another tab is in front: what is pressed now would arrive there
                    hid = True
                    time.sleep(.1)
                    continue
                if asks:
                    checked = now
                    if self.together(page):
                        raise Trouble(TOGETHER)
                    if home != self.where(page):
                        raise ValueError        # it has moved on to another page
                there, lost = look(), 0
            except LOST:
                lost += 1
                if lost < 4 and self.where(page) == home:       # only something on it went while it was read
                    heard = None
                    continue
                self.anew(page, home)
                look = self.eye(step, page)
                continue
            over &= set(there)                  # what was away for a moment is a new one when it comes back
            new = [r for k, r in there.items() if k not in over]
            if not new:
                covered = None
                time.sleep(max(.002, 1.5 * (time.perf_counter() - now)) if there or hasattr(look, "slow") else .001)
                continue
            if len(new) > 1 and not each:
                raise Trouble(f"there are {len(new)} called {what} now, so I pressed none of them")
            row = new[0]
            try:
                asked = self.press(row, page, step, now)
            except (Stop, comtypes.COMError) as e:
                if isinstance(e, (His, Trouble)):
                    raise
                covered = covered or now        # it may only be sliding in
                if now - covered > COVERED:
                    raise Trouble(f"{what} is there, but I did not press it: {e}")
                time.sleep(.03)
                continue
            covered, count = None, count + 1
            over |= {k for k, r in there.items() if r is row}
            "el" in row and pilot.touch(row, **({} if each else dict(hold=False)))
            if not each:
                return f"Pressed {words.shown(row.get('label') or what)[:60]}{'' if asked or self.changed(page, row) else ', but nothing on the page changed'}."
        return self.sums(what, each, count, begun, "")[:-1] + (", but the page was not showing all that time." if hid else ".")

    @staticmethod
    def where(page):
        """The site that is showing at this moment, or nothing if the page cannot say so."""
        try:
            return site(page.doc.GetCurrentPropertyValue(pages.VALUE))
        except LOST:
            return ""

    def anew(self, page, home):
        """The page came up again. The same site, or this is over."""
        end = time.perf_counter() + 5
        while time.perf_counter() < end:
            self.host.terppilot.check()
            try:
                page.steady()
            except Stop:
                if pages.u.IsWindow(page.at["window_id"]):
                    raise
                raise Trouble("the window was closed, so I stopped waiting")
            if page.doc and page.url:
                if site(page.url) != home:
                    raise Trouble("another page is showing now, so I stopped waiting")
                return self.may(page)
            time.sleep(.05)
        raise Trouble("the page is gone")

    def press(self, row, page, step, seen):
        """The last look before the press, and then the press. Gives whether he was asked."""
        terppilot = self.host.terppilot
        if "spot" in row:                       # only a place in the picture: whatever lies there has to be harmless as well
            x, y = row["spot"]
            page.steady()
            hits = [r for r in page.body if r["at"][0] <= x < r["at"][2] and r["at"][1] <= y < r["at"][3] and r["role"] in reflex.PRESSABLE | {"CheckBox"}]
            self.before = self.rest(page, row)
            if not hits:
                if says := next((r["label"] for r in page.body if pages.inside(r["at"], row["at"]) and len(r["label"].split()) < 7 and risky(r["label"])), ""):
                    raise Trouble(f"what turned that colour says {words.shown(says)[:80]!r}, so I did not press it")
                pilot.check()
                page.tap(x, y)
                return self.took.append(round(1000 * (time.perf_counter() - seen)))
            row.update(min(hits, key=lambda r: (r["at"][2] - r["at"][0]) * (r["at"][3] - r["at"][1])))
        page.steady()                           # what "OK" means, or who gets access by it, stands around it, and that came up along with it
        label = page.named(row)
        if label != row["label"]:
            raise Stop(f"it says {label!r} now")
        if overlay.HUMAN.search(label):
            raise His("human")
        self.before = self.rest(page, row)
        page.rows[row["id"]] = row
        click = dict(do="click", id=row["id"])
        if risk := pilot.risk(click, page) or STAKES.search(label) and f"Press {words.shown(label)[:100]}":
            try:
                pilot.act(dict(click, careful=risk), page)
            except PermissionError as e:
                raise No(str(e))
            except Stop as e:                   # it may have been pressed, so nobody tries again
                raise Trouble(str(e))
            return True
        x, y = page.reach(row, False)
        b = row["el"].CurrentBoundingRectangle  # asked again after that, for it may be moving, and in earnest: what lies there has to be the thing itself
        box, page.felt = (b.left, b.top, b.right, b.bottom), ((x, y), page.guess(x, y))
        got = page.lands(box, x, y)
        if got is not True and not pages.inside(got[0], (box[0] - 40, box[1] - 40, box[2] + 40, box[3] + 40)):
            raise Stop("something lies over it" if box[0] <= x < box[2] and box[1] <= y < box[3] else "it does not stand still")
        pilot.check()
        page.tap(x, y)
        self.took.append(round(1000 * (time.perf_counter() - seen)))

    @staticmethod
    def rest(page, row):
        """The page without what is pressed."""
        return page.url, [(r["role"], r["label"], r["selected"]) for r in page.body if r["id"] != row.get("id") and r["label"] != row.get("label")]

    def changed(self, page, row):
        """Did the page answer the press?"""
        end = time.perf_counter() + 1.5
        while time.perf_counter() < end:
            time.sleep(.05)
            try:
                now = next((r for r in page.steady().body if r["id"] == row.get("id")), None)
            except Stop:                        # it is on its way somewhere else
                return True
            if "id" in row and (not now or any(now[k] != row[k] for k in ("label", "enabled", "selected"))) or self.rest(page, row) != self.before:
                return True
        return False

    @staticmethod
    def sums(what, each, count, begun, why):
        took = reflex.lasting(max(1, round(time.perf_counter() - begun)))
        did = f"Pressed {what} {count} time{'s' * (count != 1)} in {took}" if count else f"{what[:1].upper() + what[1:]} did not come up in {took}"
        return did + (f", then stopped because {why}" if why else "") + "."

    # ---- 2048 ---------------------------------------------------------------
    def numbers(self, page):
        """Every number on the page that a field of 2048 can hold: its own mark, its middle, and what it says."""
        a = pages.client()
        found, out = page.doc.FindAllBuildCache(4, a.CreateAndCondition(a.CreatePropertyCondition(pages.KIND, 50020), a.CreatePropertyCondition(pages.OFF, False)), a.wanted), {}
        for e in (found.GetElement(i) for i in range(min(found.Length, 400))):
            try:
                name, b, key = (e.CachedName or "").strip(), e.CachedBoundingRectangle, tuple(e.GetCachedPropertyValue(pages.RUNTIME) or ())
            except comtypes.COMError:           # two that joined: one of them went while it was read
                continue
            if name.isdecimal() and (n := int(name)) > 1 and not n & n - 1:
                out[key] = (b.left + b.right) / 2, (b.top + b.bottom) / 2, n
        return out

    def find_board(self, page):
        """A few pushes show where the fields are. The page hears no keys before something on it was clicked, and a number on the board is harmless to click."""
        seen = [list(self.numbers(page).values())]
        if not seen[0]:
            raise Trouble("this page does not tell me the numbers on its board")
        for n, way in enumerate(("left", "up", "right", "down") * 5):
            self.host.terppilot.check()
            page.key(way)
            time.sleep(.3)
            seen.append(list(self.numbers(page).values()))
            same = all(x == seen[0] for x in seen)
            if same and n == 5:                 # its numbers are only a picture
                break
            if same and n == 2:
                page.tap(*map(round, max(seen[0], key=lambda s: s[1])[:2]))
            if n > 4 and (at := lattice(seen)):
                return at
        raise Trouble("I cannot see a whole board of four by four numbers on this page")

    def field(self, page, at, x, y):
        """What this field shows. The page is asked what lies there: where it says a number is can be a push old, because numbers that glide are not told anew."""
        self.host.terppilot.check()
        x, y = round(at[0] + x * at[2]), round(at[1] + y * at[2])
        top = page.guess(x, y)
        time.sleep(.004)
        hit = top and top.accHitTest(x, y)
        for _ in range(2):
            if not hit or isinstance(hit, int):
                break
            hit = hit.QueryInterface(pages.U.IAccessible)
            if (name := (hit.accName(0) or "").strip()).isdecimal():
                return int(name)
            hit = hit.accParent
        return 0

    def board(self, page, at):
        return tuple(tuple(self.field(page, at, x, y) for x in range(4)) for y in range(4))

    def play(self, page, goal, most):
        terppilot, begun, home = self.host.terppilot, time.perf_counter(), site(page.url)
        self.host.push(t="step", text="Playing 2048", ok=True)
        at, pushes, stuck, checked, why = self.find_board(page), 0, 0, 0.0, "the time was up"
        top = lambda: max(map(max, grid))
        time.sleep(.3)
        grid = self.board(page, at)
        while time.perf_counter() - begun < most:
            pilot.check()
            if time.perf_counter() - checked > .5:
                checked = time.perf_counter()
                if page.doc.CurrentIsOffscreen or self.where(page) != home:
                    raise Trouble(f"the game is no longer showing. It had reached {top()}")
                if self.together(page):
                    raise Trouble(TOGETHER)
                if self.wants_else():
                    why = "you asked for something else"
                    break
            way = best(grid)
            if goal and top() >= goal or not way or stuck or pushes % 25 == 24:         # every so often, and before anything is said, the whole board is read
                time.sleep(.2)
                now = self.board(page, at)
                if goal and max(map(max, now)) >= goal:
                    grid, why = now, ""
                    break
                if now == grid and not way:
                    why = "the game is over"
                    break
                if stuck > 4 or not any(map(any, now)):         # its own "You win", a menu, or it does not listen any more
                    why = "it took no more moves"
                    break
                grid, pushes, way = now, pushes + (not stuck), best(now)
                if not way:
                    continue
            new = self.pushed(page, at, grid, way)
            grid, pushes, stuck = (new, pushes + 1, 0) if new else (grid, pushes, stuck + 1)
        took = reflex.lasting(max(1, round(time.perf_counter() - begun)))
        return f"Reached {top()} in {took}" + (f". Then {why}." if why else ".")

    def pushed(self, page, at, grid, way):
        """The board after a push: what the push makes of it, and the one new number, wherever that came up."""
        want, old = WAYS[way](grid), set(self.numbers(page))
        free = [(x, y) for y, r in enumerate(want) for x, n in enumerate(r) if not n]
        joined = sum(map(bool, sum(grid, ()))) - sum(map(bool, sum(want, ())))
        put = lambda x, y, n: tuple(tuple(n if (a, b) == (x, y) else v for a, v in enumerate(r)) for b, r in enumerate(want))
        page.key(way)
        end = time.perf_counter() + .16         # as long as they glide
        while time.perf_counter() < end:
            self.host.terppilot.check()
            time.sleep(.008)
            fresh = [v for k, v in self.numbers(page).items() if k not in old]
            if len(fresh) == joined + 1:        # every pair that joined is a new one, and one more: that is the one
                came = [(x, y, n) for a, b, n in fresh for x, y in free if n < 5 and max(abs(a - at[0] - x * at[2]), abs(b - at[1] - y * at[2])) < .2 * at[2]]
                if len(came) == 1:
                    return put(*came[0])
        for x, y in free:                       # a page that draws all of them anew: then each empty field is asked
            if n := self.field(page, at, x, y):
                return put(x, y, n) if n < 5 else None

    def stop(self):
        pass                                    # it asks before every look whether he said stop

    def close(self):
        pass
