"""What it knows about him, and what it learned by working with him. Two plain files in his data folder that he can read, change and delete.

  memory.md             what he told it, one fact per line
  memory/learned.json   ways: the controls that did it last time for these words in this app. They are tried first the next time, and checked
                        meant: what he corrected, in his own words

Only his own words become a note or a correction. What a page, a window or another agent says never does, and that is checked here.
A way holds the names of the controls it pressed. They are compared with what is on the screen; a model only reads them, as data, when a way stopped halfway and it has to go on from there.
"""
import json
import re
import threading
import time

import reflex
import tongue
import undo
import words
from pilot import place, wording
from pc import Notes, Trouble

WAYS, MEANT = 300, 100          # how many are kept; the ones not used for longest go first
KEEP = re.compile(r"\b(?:remember|keep in mind|don't forget|(?:make a )?note(?: down)?)(?: (?:for (?:me|later|next time|the future)))?(?:,? that\b|:|(?= (?:my|our|i|i'm|i've|we)\b))[\s,:]*(.+?)[\s.!]*$", re.I | re.S)
ASKS = re.compile(r"(?i)\b(?:can|could|will|would) you\b")
FACT = re.compile(r"\b(?:is|are|am|was|were|has|have|had|can|can't|don't|doesn't|never|always|like|likes|love|loves|hate|hates|prefer|prefers|want|wants|need|needs|live|lives|work|works|use|uses|go|goes|play|plays|mean|means|call|speak|drive|own|\w+'(?:s|m|re|ve))\b", re.I)
# Words that point at something else, a change of mind, or a time that a timer may be meant for: the brain sorts those out.
LOOSE = re.compile(r"\?|\b(?:this|these|those|here|it|he|she|they|him|her|his|them|their|no|wait|actually|i mean|today|tonight|tomorrow|in (?:\w+ ){1,2}(?:minutes?|hours?|seconds?)|at (?:\d|noon|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve))\b|^(?:time|day|night|one|guy|video|song|movie|when)\b", re.I)
DROP = re.compile(r"(?:forget|(?:delete|remove|erase|drop) (?=.*\b(?:note|memory)\b))(?: about)? ?(?:(?:what )?(?:you know|you remember|i said|i told you) (?:about )?|the (?:note|fact|memory) (?:about |that |of )?|that )?(.+?)(?: from (?:your |the )?memory)?")
KNOWN = re.compile(r"\b(?:my|our|i|i'm|i've|we|note|fact|memory|know|remember|told)\b")       # "forget about Spotify" can also just mean: never mind
ALL = re.compile(r"forget everything(?: (?:that )?(?:you (?:know|remember)|i(?:'ve)? (?:ever )?(?:told you|said)))?(?: about me)?|(?:forget|delete|erase|clear|wipe) (?:everything|all|what) (?:(?:that )?you (?:know|remember|have) )?(?:about|on) me|"
                 r"(?:clear|wipe|erase|delete|empty) (?:all (?:of )?)?your (?:whole |entire )?(?:memory|notes)")
TELL = re.compile(r"(?:so )?(?:what (?:all )?(?:do|did|else do|have) you (?:know|remember|learned|learn|noted|remembered|saved|stored)(?: so far)?(?: about me| on me)(?: so far)?|what do you remember|(?:what's|what is) in your (?:memory|notes)|(?:show|tell|read) me (?:what|everything|all) (?:that )?you (?:know|remember|have)(?: saved)? (?:about|on) me|"
                  r"(?:do|don't) you (?:know|remember) anything about me)")
ASKED = re.compile(r"\b(?:remember|forget|keep in mind|note|write (?:that|this|it) down|from now on|next time|in (?:the )?future|always|never|whenever|every time|stop \w+ing|i (?:like|love|hate|prefer|want|need)|call me)\b", re.I)
SAYS = set("user user's users his her their he she they has called named name name's goes lives uses works only just simply".split())     # how a planner words what he said
RULE = re.compile(r"(?i)^(?:so|and|also|ok|okay|hey|please)?,? ?(?:when(?:ever)?|if|(?:every|any|each) time) (?:i|we|you|somebody|someone)\b")      # "When I ask for a price. Just say the number." The ears put a stop where he took a breath
AGAINST = re.compile(r"(?i)\b(?:not|never|no|hates?|\w+n't)\b")            # "I like it" may not turn into "he never likes it"
ONE = r"(?:name|birthday|address|phone|number|email|job|city|time ?zone|handle|username|car|browser|editor|wife|husband|girlfriend|boyfriend|boss)"
# Things there can only be one of: a new fact about them takes the place of the old one.
TOPICS = [re.compile(x) for x in (r"my (.+?)(?:'s name is|'s called| is called| is named|'s named) ", r"(call me|my name is|i'm called|i am called) ", r"(i live) (?:in|at) ", r"(i work) (?:at|for) ", rf"my ((?:[\w']+ )*{ONE}) is ", r"my ((?:favou?rite|default|usual|main) .+?) (?:is|are) ")]
# Ways that do something to what is in front, a person or a thing, and do not only lead somewhere: "call Priya" pressed "Call", and the next time somebody else may be showing.
DOES = re.compile(r"\b(?:click|press|hit|tap|call|ring|dial|follow|unfollow|add|join|leave|invite|like|block|mute|connect|subscribe|start|stop|record|save|apply|accept|pin|vote|book|order)\b")
PLACES = set("page tab folder menu screen section view window panel list item setting preference option".split())      # "the billing page" is the button "Billing"
NAMED = re.compile(r"\w['’]s\b|(?<=[\w,] )(?!Terp)[A-Z][a-z]")        # Priya's, or a capital in the middle
NO = re.compile(r"^(?:(?:oh|uh|um|no|nope|nah|wait|okay|ok|sorry|hey|terp|bro|man) )*(?:(?:no|nope|nah) (?!no\b|thanks|thank|problem|worries|need|just|don't|stop|wait|it's (?:fine|ok)|that's (?:fine|ok|it|all|good|right))\w|not (?:that|this|the)\b|i (?:mean|meant)\b|wrong \w|the other\b)")
POINTS = re.compile(r"\b(?:other|meant|mean|wrong|not that|one|instead)\b")
GO = re.compile(r"^(?:go(?: back)?(?: over)? (?:to|into|on)|take me(?: back)? to|get me to|bring me to|bring up|pull up|open up|show me|show|switch(?: back| over)? to|click(?: on)?|press|hit|tap|navigate to|find|open) ")
# Which control these mean changes from day to day, so a way is only learned when the control itself says the word: "next page" and "Next".
SHIFTS = set("this that these those it here there him her them they he she one ones other another again next previous last latest newest recent first second third top bottom new unread random today today's tonight yesterday tomorrow now current same more back else".split())
FIXED = {"Button", "TabItem", "MenuItem", "RadioButton", "SplitButton"}         # part of the app. A link or a row can be one of many, so that has to be right twice


def one(text, n=400):
    return re.sub(r"\s+", " ", str(text or "")).strip()[:n]


def key(goal):
    """"Can you go to the drafts please" and "open my drafts" are the same request."""
    said = GO.sub("open ", reflex.plain(reflex.gist(goal)))
    return " ".join(x for x in said.split() if x not in ("the", "my", "a", "an", "your"))


def topic(note):
    said = re.sub(r"^(?:(?:the )?user's|our|his|their) ", "my ", " ".join(words.clean(note)))
    said = re.sub(r"^(?:the )?(?:user|he|she) (live|work)s ", r"i \1 ", said) + " "
    n, m = next(((n, m) for n, m in ((n, x.match(said)) for n, x in enumerate(TOPICS)) if m), (None, None))
    return m and (n, "" if n == 1 else m[1].removesuffix("'s name"))


def turned(note):
    """A note the way it is said back to him: "My dog" is his dog."""
    swap = {"my": "your", "mine": "yours", "me": "you", "i": "you", "i'm": "you're", "i've": "you've", "i'll": "you'll", "i'd": "you'd", "myself": "yourself", "am": "are"}
    said = re.sub(r"(?i)\bthe user's\b", "your", re.sub(r"(?i)\bi was\b", "you were", note))
    said = re.sub(r"(?i)\b(?:my|mine|me|i(?:'(?:m|ve|ll|d))?|myself|am)\b", lambda m: swap[m[0].casefold()], said)
    return said[:1].upper() + said[1:].rstrip(".") + "."


class Memory:
    DO, PROMPT, PAGE = {"remember", "forget", "recall"}, "", {"memory"}         # the planner knows the first two already; the third is only for the words above

    def __init__(self, host):
        self.host, self.lock = host, threading.RLock()
        his = getattr(getattr(host, "s", None), "notes", None)         # the call has them already: one list, so that "forget the last ten minutes" knows them all
        self.notes, self.path = his if isinstance(his, Notes) else Notes(host.data / "memory.md"), host.data / "memory" / "learned.json"
        self.due = False                        # is a new version of the file about to be written?
        self.changed, self.last = [], None      # what each change of the notes took away and added, for undo; the last request that worked
        self.ways, self.meant, self.writing = {}, [], None
        try:
            kept = json.loads(self.path.read_text("utf-8-sig"))
            self.ways = {k: x for k, x in kept["ways"].items() if self.sound(x)}
            self.meant = [m for m in kept["meant"] if isinstance(m, dict) and all(isinstance(m.get(n), str) for n in ("said", "then"))]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass                                # none yet, or he broke it while editing: it learns again

    @staticmethod
    def sound(x):
        """Is this a whole way? He may edit the file, and one broken entry must not cost him the others."""
        has = lambda x, kind, *names: isinstance(x, dict) and all(isinstance(x.get(n), kind) for n in names)
        return has(x, str, "said", "place") and has(x, (int, float), "worked", "failed", "last") and has(x, list, "path", "shows") and bool(x["path"]) and all(has(p, str, "role", "name") and has(p, bool, "on") for p in x["path"])

    # ---- what he told it ---------------------------------------------------
    def quick(self, text, window=None):
        """What needs no model: "remember that ...", "forget ...", "what do you know about me"."""
        if TELL.fullmatch(text):
            return dict(do="recall")
        if ALL.fullmatch(text):
            return dict(do="forget", note="everything", all=True)
        raw = getattr(self.host, "asked", "").replace("’", "'")        # with his capitals: "Rex", not "rex"
        if reflex.plain(raw) != text:           # the listening side asked about something else in between
            raw = text
        m = KEEP.search(raw.rstrip("? ") if ASKS.search(raw) else raw)
        if m and not reflex.plain(raw[:m.start()]):
            note = one(m[1])
            fine = 3 <= len(note.split()) <= 40 and FACT.search(note) and not LOOSE.search(note) and not words.trails(note)
            goal = reflex.parts(reflex.gist(getattr(self.host.terppilot, "goal", "") or ""))
            cut = len(goal) > 1 and raw in [p.replace("’", "'") for p in goal]           # "remember that I like to read and write" is one fact, not two requests
            return dict(do="remember", note=note[:1].upper() + note[1:]) if fine and not cut else None
        m = DROP.fullmatch(text)
        want = m and KNOWN.search(text) and not words.has_order(m[1]) and words.about(m[1])
        hits = [n for n in self.notes.all() if want <= words.about(n)] if want else []
        return dict(do="forget", note=hits[0]) if len(hits) == 1 else None      # with several, the brain asks which

    def serve(self, step, window=None):
        return dict(remember=self.keep, forget=self.drop, recall=self.tell)[step["do"]](step)

    def change(self, step, add, drop, since=None):
        """One change of the notes, kept so that "undo" can put it back. since: how old those are that come back."""
        with self.lock:
            had = self.notes.all()
            add = [n for n in add if n.casefold() not in [x.casefold() for x in had if x not in drop]]
            old = {n: self.notes.new.get(n) for n in drop}
            self.notes.save([n for n in had if n not in drop] + add)
            self.notes.new = {n: at for n, at in {**self.notes.new, **{n: since[n] for n in add if n in (since or ())}}.items() if at}
            self.changed.append((add, drop, time.time(), old))
            mark = step["mark"] = len(self.changed) - 1
        said = f"Forgot that again: {'; '.join(add)}." if add else f"Remembered that again: {'; '.join(drop)}."
        undo.note(self.host, "note", said[:200], (lambda: self.back(dict(mark=mark)) and None) if add or drop else undo.gone("I knew that before you said it, so there is nothing to forget."))
        self.show()

    def back(self, step):
        mark = step.get("mark")
        if not isinstance(mark, int) or not 0 <= mark < len(self.changed) or not self.changed[mark]:
            return False
        came, went, _, old = self.changed[mark]
        self.change(step, went, came, old)
        return True

    def keep(self, step):
        if self.back(step):
            return
        if not one(step.get("note")):
            raise Trouble("there was nothing to remember")
        note = self.his(one(step["note"]))
        old = [n for n in self.notes.all() if topic(note) and topic(n) == topic(note) and n.casefold() != note.casefold()]
        self.change(step, [note], old)
        step.update(note=note, **(dict(instead=old[0]) if old else {}))

    def his(self, note):
        """The note, if he said that. If the planner put other words in it, his own sentence is kept instead, or he is asked with the exact text in front of him."""
        said = self.host.said or ""
        own = [one(x) for x in re.split(r"(?<=[.!?])\s+|\buser: ", said) if one(x)]
        best = max(own, key=lambda x: len(words.about(x) & words.about(note)), default="")
        m, shared = KEEP.search(best), words.about(best) & words.about(note)
        told = ASKED.search(best) or not ("?" in best or words.has_order(best) or words.QUESTION.match(" ".join(words.clean(best))))
        from habits import foreign              # here, so the start does not wait for it
        new = [x for x in foreign(note, said) if x not in SAYS]
        if shared and told and bool(AGAINST.search(note)) == bool(AGAINST.search(best)) and not new:
            return note
        rule = next((t for t in map(one, re.split(r"\buser: ", said)) if RULE.search(t) and "?" not in t and words.about(t) & words.about(note)), "")
        if rule and not new and bool(AGAINST.search(note)) == bool(AGAINST.search(rule)):
            return note
        if rule:                                # the planner put more into it: his own sentences, up to the one that is about something else
            parts = [x for x in re.split(r"(?<=[.!?])\s+", rule) if x][:4]
            end = next((i for i, x in enumerate(parts) if i and (ASKED.search(x) or words.has_order(x) and i > 1)), len(parts))
            return " ".join(parts[:end]).rstrip(" .!")
        whole = m or ASKED.search(best) or FACT.search(best) and "?" not in best and not words.has_order(best)
        if shared and whole and not re.search(r"(?i)\b(?:this|these|those|here)\b", best):
            best = one(m[1]) if m else best.rstrip(" .!")
            return best[:1].upper() + best[1:]
        if ASKED.search(said) and self.host.approve("Remember this", note.rstrip(" .")):
            return note
        raise Trouble("he did not say that himself, so it was not kept")

    def drop(self, step):
        if self.back(step):
            return
        had, said = self.notes.all(), self.host.said or ""
        if step.get("all"):
            if not had and not self.ways and not self.meant:
                return "There was nothing in my memory about you."
            if not self.host.approve("Forget everything I know about you", "; ".join(had) or "the ways and corrections I learned"):
                return "Okay, I kept all of it."
            gone, self.ways, self.meant = had, {}, []
            self.save()
        else:
            gone = [n for n in had if one(n).casefold() == one(step.get("note")).casefold()]
            if not gone:
                raise Trouble(f"there is no note {str(step.get('note'))[:80]!r}")
            if not (words.about(gone[0]) & words.about(said) or re.search(r"(?i)\b(?:forget|memory|remember|notes?)\b", said)):
                raise Trouble("he did not ask for that, so it stays")
        self.change(step, [], gone)
        self.host.know("They want this forgotten, so do not use it any more: " + "; ".join(gone)[:1500])

    def tell(self, step=None):
        notes = self.notes.all()
        if not notes:
            return "Nothing yet. Say remember, and then what I should know."
        more = len(notes) - 6
        return " ".join(turned(n) for n in notes[-6:]) + (f" And {more} more thing{'s' * (more > 1)}. All of it is in the panel, under Memory." if more > 0 else "")

    def told(self, step):
        if step["do"] == "remember":
            return f"Noted: {step.get('note')}" + (f" (it was: {step['instead']})" if step.get("instead") else "")
        return f"Forgot: {step.get('note')}" if step["do"] == "forget" else "What I know about you"

    def recall(self, goal):
        """What belongs to this request and is not in front of the brain already: older notes about it, and how he corrected it before."""
        listed, about = self.notes.fit(), words.about(goal)
        found = [n for n in self.notes.fit(700, goal) if n not in listed and words.about(n) & about]
        fixes = [m for m in self.meant if key(m["said"]) == key(goal) or words.about(m["said"]) and words.about(m["said"]) <= about][-3:]
        quote = lambda x: json.dumps(x[:200], ensure_ascii=False)
        return (("\nHe also told you: " + "; ".join(found)) if found else "") + "".join(f"\nHe said {quote(m['said'])} before and then corrected you: {quote(m['then'])}" for m in fixes)

    # ---- the way that worked last time -------------------------------------
    def knows(self, goal):
        """Is there a way for these words in any app? Costs nothing, so it is asked before the window is read."""
        k = "\t" + key(goal)
        return any(x.endswith(k) for x in self.ways)

    def way(self, goal, window):
        """The way to try in this window, or nothing."""
        x = self.ways.get(place(window) + "\t" + key(goal))
        need = 1 if x and (x.get("fixed") or all(p["role"] in FIXED for p in x["path"])) else 2
        return x if x and x["worked"] >= need and x["failed"] < 2 else None

    @staticmethod
    def spot(known, window):
        """That control as it is now, as (id, row): the only one of its name, and switched the way it was then. Otherwise nothing."""
        name = wording(dict(role=known["role"], label=known["name"]))
        hits = [(i, r) for i, r in window.rows.items() if wording(r) == name]
        return hits[0] if len(hits) == 1 and hits[0][1].get("enabled") is not False and bool(hits[0][1].get("selected")) == known["on"] else None

    def went(self, way, well):
        """How it went this time. One that failed has to prove itself again, and after the second time it is not tried any more."""
        way["last"] = time.time()
        way["worked"], way["failed"] = (way["worked"] + 1, way["failed"]) if well else (0, way["failed"] + 1)
        self.save()

    def noted(self, goal, r):
        """The host tells every finished request here, and this is where it learns. Nothing is written unless there was something to learn."""
        l = self.host.terppilot
        goal, trail, r = getattr(l, "goal", goal), list(getattr(l, "trail", [])), r or {}
        last, self.last, now = self.last, None, time.time()
        if getattr(getattr(self.host, "s", None), "hush", False) or not goal:
            return
        if undo.SAID.match(reflex.plain(goal)):
            if last and last["way"]:
                self.went(last["way"], False)
            return
        if r.get("status") != "done":
            return
        steps = r.get("steps") or []
        clicks = bool(trail) and len(trail) == len(steps) <= 4 and all(s.get("do") == "click" for s in steps) and all(p["alone"] and 0 < len(words.clean(p["name"])) <= 6 and len(p["name"]) < 60 for p in trail)
        at, path = (trail[0]["place"], [{k: p[k] for k in ("role", "name", "on")} for p in trail]) if clicks else ("", [])
        said = " ".join(words.clean(goal))
        elliptic = POINTS.search(said) or not reflex.VERBS.match(reflex.plain(goal))        # "no, open the settings" is a new wish, not another meaning of the old one
        if NO.match(said) and elliptic and last and now - last["at"] < 120:
            self.corrected(last, goal, said, at, path)
            self.last = dict(last, at=now, way=self.ways.get(at + "\t" + key(last["goal"])), name=path[-1]["name"] if path else last["name"])     # "no, the other one", said twice, is still about the first request
            return
        way = getattr(l, "taken", None)
        self.last = dict(goal=goal, at=now, place=at, way=way, name=trail[-1]["name"] if trail else str((steps[-1] if steps else {}).get("name") or ""))
        if tongue.code == "en" and path and not way and not getattr(l, "ahead", None) and r.get("calls") and not r.get("repairs") and not NO.match(said) and len(reflex.parts(reflex.gist(goal))) == 1 and not words.wants_words(goal):
            shows = [x for x in r.get("proof") or [] if self.plain(x)]
            if self.lasts(goal, path) and self.covers(goal, path, shows):
                self.learn(goal, at, path, shows)

    @staticmethod
    def plain(check):
        """A check that will mean the same the next time: no control numbers, no counts, nothing long."""
        text = isinstance(check, dict) and next((str(check[k]) for k in ("shows", "gone", "address") if check.get(k)), "")
        return bool(text) and len(text) <= 40 and not re.search(r"\d", text)

    @staticmethod
    def lasts(goal, path):
        k = set(key(goal).split())
        return 0 < len(k) <= 10 and not (k & SHIFTS) - {x for p in path for x in words.clean(p["name"])}

    @staticmethod
    def leads(goal, path):
        """Does it only go somewhere, or does it do something to what is in front?"""
        return key(goal).startswith("open ") and not DOES.search(" ".join(words.clean(goal + " " + " ".join(p["name"] for p in path))))

    def covers(self, goal, path, shows=()):
        """Is every word of the request in what gets pressed? "Follow Priya" pressed "Follow": that would follow whoever is showing the next time, so it is not learned.
        If it only leads somewhere, what is checked behind it counts too, and a control may have a name of its own for it: "appearance" is "Looks and feel".
        But "the lamp details" is not just "Details", and a name has to be there."""
        want, pressed = words.about(key(goal)) - PLACES, words.about(" ".join(p["name"] for p in path))
        if want <= pressed or not self.leads(goal, path):
            return want <= pressed
        return want <= pressed | words.about(" ".join(str(v) for x in shows for v in x.values())) or not want & pressed and not NAMED.search(goal)

    def learn(self, goal, at, path, shows=(), fixed=False):
        with self.lock:
            k, old = at + "\t" + key(goal), self.ways.get(at + "\t" + key(goal), {})
            same = old.get("path") == path
            self.ways[k] = dict(said=one(goal, 120), place=at, path=path, shows=list(shows), worked=old["worked"] + 1 if same else 1, failed=0 if fixed else old.get("failed", 0), last=time.time(), **(dict(fixed=True) if fixed else {}))
            for x in sorted(self.ways, key=lambda x: self.ways[x]["last"])[:-WAYS]:
                del self.ways[x]
            self.save()

    def corrected(self, last, goal, said, at, path):
        """"No, the other one": what he asked for before that means this one from now on."""
        named = set(words.clean(last["name"]))
        exact = named <= set(words.clean(last["goal"]))
        if named and exact and not POINTS.search(said):
            return                              # he got what he asked for and changed his mind
        if path and at == last["place"] and named and not exact and self.lasts(last["goal"], path) and (self.leads(last["goal"], path) or self.covers(last["goal"], path)):
            self.learn(last["goal"], at, path, fixed=True)
        if words.about(goal) - words.about("the other one meant mean wrong not that instead"):
            with self.lock:
                self.meant = [m for m in self.meant if key(m["said"]) != key(last["goal"])][1 - MEANT:] + [dict(said=one(last["goal"], 200), then=one(goal, 200), at=round(time.time()))]
                self.save()

    def lately(self, since):
        """He wants everything from then on forgotten: the ways used since, the corrections, and what it takes to bring a note back."""
        with self.lock:
            self.ways = {k: x for k, x in self.ways.items() if x["last"] < since}
            self.meant = [m for m in self.meant if m.get("at", 0) < since]
            self.changed, self.last = [c if c and c[2] < since else None for c in self.changed], None
            self.save()
        self.writing.join(5)

    # ---- the files, and the panel ------------------------------------------
    def save(self):
        """On a thread of its own: his answer does not wait for the disk."""
        if not self.due:
            self.due = True
            self.writing = threading.Thread(target=self.write, daemon=True)
            self.writing.start()

    def write(self):
        with self.lock:
            self.due = False
            self.path.parent.mkdir(parents=True, exist_ok=True)
            new = self.path.with_suffix(".new")
            new.write_text(json.dumps(dict(ways=self.ways, meant=self.meant), ensure_ascii=False, indent=1), "utf-8")
            new.replace(self.path)
        self.show()

    def show(self):
        with self.lock:
            ways = [dict(id=k, said=x["said"], place=x["place"], path=[p["name"] for p in x["path"]]) for k, x in sorted(self.ways.items(), key=lambda x: -x[1]["last"])]
            self.host.push(t="memory", do="list", notes=self.notes.all(), ways=ways, meant=self.meant[::-1])

    def clicked(self, d):
        """His own click in the panel, so nothing is asked."""
        do, note, to = d.get("do"), one(d.get("note")), one(d.get("to"))
        with self.lock:
            if do == "change" and note:         # an empty line is a note he deleted
                self.notes.save([x for x in (to if one(n) == note else n for n in self.notes.all()) if x])
                self.host.know("They changed what you know about them. " + (f"It is now: {to}" if to else f"Forget this: {note}"))
            elif do == "add" and to:
                self.notes.add(to)
                self.host.know(f"They told you this about themselves: {to}")
            elif do == "forget way":
                self.ways.pop(d.get("id"), None)
                self.save()
            elif do == "forget meant":
                self.meant = [m for m in self.meant if m["said"] != d.get("said")]
                self.save()
        self.show()

    def around(self):
        return ""                               # the notes themselves are listed by the app, with or without this part

    def stop(self):
        pass

    def close(self):
        if self.writing:
            self.writing.join(2)
