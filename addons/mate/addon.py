"""A Minecraft teammate you talk to. The body in body/ plays by itself; this hands it goals and says what came of them.

The body lives in a made-up practice world, or in a private Minecraft server on this PC once world.json in this add-on's own data folder names one:
    {"port": 25571, "version": "26.1.2", "parts": "C:/somewhere/node_modules"}      parts: where mineflayer is, which does not come with TerpPilot
It goes to no other computer: body/real.js only knows this one."""
import json
import queue
import re
import threading
import time
from pathlib import Path

from . import state
from .link import Link

GOALS = ("get", "craft", "smelt", "give", "store", "take", "go", "come", "follow", "stay", "guard", "fight", "shelter", "sleep", "eat", "light", "find", "leave")
THING = ("get", "craft", "smelt", "give", "store", "take", "find")         # these need to know what
DOING = dict(get="Getting {n} {what}", craft="Making {n} {what}", smelt="Smelting {what}", give="Bringing you {what}", store="Putting {what} away", take="Taking {what}", go="Going there", come="Coming to you",
             follow="Following you", stay="Waiting here", guard="Standing guard", fight="Fighting", shelter="Building a shelter", sleep="Going to sleep", eat="Eating", light="Putting up a torch", find="Looking for {what}")
DONE = dict(come="I am with you", go="I am there", shelter="Walled in, nothing gets to me", eat="I ate something", light="The torch is up")
DANGER = dict(creeper="A creeper, I am running", lava="Lava, I am getting out", air="Almost out of air, going up", hurt="Badly hurt, I am taking cover")
WHY = {"no way there": "there is no way to it", "it hung": "it hung three times", "stuck": "I got stuck", "has none of it": "I have none", "there is none near": "there is none near", "has nothing to eat": "I have nothing to eat", "has no torch": "I have no torch",
       "has nothing to build with": "I have no blocks", "does not know what that is": "I do not know what that is", "does not know where that is": "I do not know where", "does not know how": "I do not know how", "no room for a table": "no room for a table",
       "no world there": "there is no Minecraft world open on this PC", "the world is gone": "the world was closed", "he is not near": "I do not see you"}
DEATH = {"a creeper": "a creeper", "an arrow": "an arrow", "lava": "lava", "fire": "fire", "a fall": "a fall", "water": "no air", "hunger": "hunger", "sand": "falling sand"}
GONE = dict(missing="Your teammate needs Node.js, and it is not on this PC.", ended="Your teammate broke off, so nobody is in the world now.",
            silent="Your teammate stopped answering, so I ended it.", deaf="Your teammate did not stop, so I ended it.")
ANGRY = ("creeper", "skeleton", "zombie", "spider")
WORDS = "no one two three four five six seven eight nine ten eleven twelve".split()
LEFT = 900              # so many seconds after its last goal nobody counts as being with it any more: a call must not stay open tomorrow because it still stands there
PAUSE = 45              # seconds between two reports. Danger, a death and the end of a goal do not wait for it
HEAD, TAIL = r"(?:(?:hey|ok|okay|please|terp|buddy|mate|teammate|now|and) )*", r"(?: (?:please|now|for now|buddy|mate|teammate|for me|a bit|a second|a minute))*"
SAYS = [(re.compile(HEAD + f"(?:{said})" + TAIL), act) for act, said in (
    ("come", r"come (?:on )?back(?: here| to me)?|come (?:over )?here|come to me"), ("follow", r"follow me|come with me"), ("stay", r"(?:wait|stay|stand) (?:right )?(?:there|here)|stay put"),
    ("how", r"how(?: is|'s|s) it going(?: out there| down there)?|how are you doing(?: out there| down there)?"))]


def many(n):
    n = state.num(n)
    return WORDS[n] if 0 <= n < len(WORDS) else str(n)


class Addon:
    DO, WHOLE = {"mate"}, True          # "wait there" is not "wait"
    PROMPT = """
    {"do":"mate","act":"get","what":"iron","n":10,"world":"mine"}   the user's Minecraft teammate, a player of its own, gets so many. It works on by itself and tells him what came of it
    {"do":"mate","act":"look"}   what it has, sees and does, for you to read. "how" is the same in one sentence for him
    "act" is one of get, craft, give, find (with "what"), go (with x, y, z), come, follow, stay, shelter, eat, light, leave. Names as in the game, in English.
    "world":"practice" only when he asks for practice: that one is made up. "world":"mine" is the private Minecraft server on his own PC, and he is told if none is set up. It joins no other server.
    One step for each request, then done without expect. Never a mate step for the game's own window or for questions about Minecraft.
    """

    def __init__(self, host):
        self.host, self.link = host, Link(["node", host.here + "/body/main.js"], self.heard, lambda why: self.report(GONE[why], True))
        self.last, self.at, self.told_at, self.lines, self.mouth = ("", 0.0), -LEFT, -PAUSE, queue.Queue(), None      # at: when it last had to do with him

    # ---- what TerpPilot asks ------------------------------------------------
    def serve(self, step, window):
        act, what = str(step.get("act") or "").casefold(), state.name(step["what"]) if step.get("what") else ""
        here = self.link.out is not None
        if act in ("look", "how", "leave") and not here:
            raise RuntimeError("your Minecraft teammate is not in a world right now")
        self.at = time.monotonic()
        if act == "look":
            return state.text(self.link.state, self.last[0], time.monotonic() - self.last[1])
        if act == "how":
            return self.how()
        if act == "leave":
            self.link.leave()
            return "Your teammate has left."
        if act not in GOALS:
            raise RuntimeError(f"your teammate does not know how to {state.name(act)}")
        world = str(step.get("world")).casefold()
        practice = world == "practice"
        if not here:
            self.link.extra = [] if practice else self.mine()
        elif practice and self.link.extra or world == "mine" and not self.link.extra and (self.host.data / "world.json").is_file():       # without that file there is only the one world he can mean
            raise RuntimeError(f"your teammate is still in {'your own Minecraft' if practice else 'the practice'} world, so it did nothing. If you mean {'the practice world' if practice else 'your own'}, it has to leave there first")
        if self.link.can and act not in self.link.can:
            raise RuntimeError(f"your teammate cannot {act} yet")
        if act in THING and not what:
            raise RuntimeError(f"say what your teammate should {act}")
        n = max(1, min(64, state.num(step.get("n", 1))))
        self.last = self.host.said, time.monotonic()
        self.link.send("goal", do=act, what=what, n=n, **{k: state.num(step[k], 30_000_000) for k in "xyz" if k in step})
        return DOING[act].format(n=many(n), what=what) + ("." if here else " in the practice world." if practice else " in your world.")

    def mine(self):
        """Where his own world is, for the body. Only a port of this PC: a server's address has no place in there."""
        try:
            m = json.loads((self.host.data / "world.json").read_text("utf-8"))
            port, version, parts = int(m["port"]), str(m["version"]), Path(m["parts"])
        except FileNotFoundError:
            raise RuntimeError("your teammate does not know your Minecraft world yet. It joins a private server on this PC, and that has to be set up first. The practice world works right away") from None
        except (OSError, ValueError, KeyError, TypeError):
            raise RuntimeError("world.json, which says where your Minecraft world is, cannot be read") from None
        if not (1024 <= port <= 65535 and re.fullmatch(r"\d+(\.\d+){1,2}", version)):
            raise RuntimeError("the port or the version in world.json is wrong")
        if not (parts / "mineflayer" / "package.json").is_file():
            raise RuntimeError("your teammate needs mineflayer for a real world, and it is not where world.json says")
        return ["--port", str(port), "--version", version, "--parts", str(parts)]

    def quick(self, text, window):
        if not self.link.there:
            return None
        text = " ".join(re.sub(r"[^\w']", " ", text.casefold().replace("\u2019", "'")).split())
        act = next((act for said, act in SAYS if said.fullmatch(text)), None)
        return dict(do="mate", act=act) if act and (act != "how" or self.there()) else None        # "how is it going" is asked for many reasons

    def told(self, step):
        n = f"{state.num(step['n'])} " if step.get("n") else ""
        return f"Teammate: {state.name(step.get('act'))} {n}{state.name(step['what']) if step.get('what') else ''}".strip()

    def around(self):
        return state.line(self.link.state, self.link.goal) if self.link.there else ""

    def there(self):
        return self.link.there and (self.busy() or time.monotonic() - self.at < LEFT)

    def busy(self):
        """Following counts as well: "stop" ends it. Waiting is what it does after a stop anyway."""
        goal = self.link.goal
        return bool(goal) and goal["do"] != "stay"

    def stop(self):
        """Also called when he stops something else. Then there is nothing to halt here, and nothing to say about it."""
        if self.busy():
            self.at = time.monotonic()
            self.link.send("halt")

    def close(self):
        self.lines.put(None)
        self.link.leave(wait=3)

    # ---- what he hears --------------------------------------------------------
    def how(self):
        goal, me = self.link.goal, state.part(self.link.state, "me")
        doing = "Standing still"
        if goal:
            have = self.has(goal["what"])
            doing = f"{many(have).capitalize()} of {many(goal['n'])} {goal['what']}" if goal["do"] == "get" else DOING[goal["do"]].format(n=many(goal["n"]), what=goal["what"])
        near = next((r["name"] for r in state.rows(self.link.state, "mobs") if r.get("sees") and r.get("name") in ANGRY), "")
        return f"{doing}, health {state.num(me.get('hp'), 20)} of 20{f', a {near} is near' if near else ''}." if me else "It is just coming in."

    def has(self, what):
        return state.num(state.part(self.link.state, "bag").get(state.item(what)))

    def heard(self, m, goal):
        """An event of the goal that is running. Its words are ours: of the body's only what stands in the lists above is said."""
        kind, self.at, goal = m.get("is"), time.monotonic() if goal else self.at, goal or dict(do="", what="", n=0)
        act, what, n, have = goal["do"], goal["what"], goal["n"], self.has(goal["what"])
        if kind == "halted":
            self.report("Standing still.", True)
        elif kind == "danger" and m.get("what") in DANGER:
            self.report(DANGER[m["what"]] + "!", True, 8)
        elif kind == "died":
            self.report(f"I died: {DEATH.get(m.get('why'), 'I do not know of what')}. What I had is gone.", True)
        elif kind == "progress":
            self.report(f"{many(have).capitalize()} of {many(n)} {what} so far.", False, 20)
        elif kind == "failed" or kind == "done" and act in ("get", "craft") and have < n and not re.search("pickaxe|sword", what):       # it says done, and the bag says no
            why = WHY.get(m.get("why")) or (f"I cannot {act} yet" if re.match("cannot ", str(m.get("why"))) else "nothing I need for it is near" if str(m.get("why")).startswith("no ") else "it did not work")
            self.report(f"Only {many(have)} {what}: {why}." if act == "get" and have else f"I gave up: {why}.", True)
        elif kind == "done":
            met = {k: state.num(v) for k, v in state.part(m, "met").items() if k in ANGRY}
            who, k = (next(iter(met)) if len(met) == 1 else "attacker"), sum(met.values())
            on_the_way = f", {many(k)} {who}{'s' * (k != 1)} on the way" if k else ""
            say = (f"Got {many(n)} {what}" if act == "get" else f"Made {many(n)} {what}" if act == "craft" else f"Here you are, {many(m.get('n'))} {what}" + (". It lies on the ground in front of you" if m.get("lies") else "") if act == "give" else
                   f"There is {what} {many(m.get('far'))} blocks from me" if act == "find" else DONE.get(act, "Done"))
            self.report(say + on_the_way * (act in ("get", "go", "come")) + ".", True)

    def report(self, text, must, fresh=300):
        """fresh: after so many seconds it is no news any more."""
        now = time.monotonic()
        if not must and now - self.told_at < PAUSE:
            return
        self.told_at = now
        if self.mouth is None:
            self.mouth = threading.Thread(target=self.speak, daemon=True)
            self.mouth.start()
        self.lines.put((text, now + fresh))

    def speak(self):
        """Never while a question of TerpPilot waits for his yes: "okay" to a report must not pass for the answer to it."""
        while line := self.lines.get():
            while self.host.waiting and time.monotonic() < line[1]:
                time.sleep(.1)
            if time.monotonic() < line[1]:
                self.host.say(line[0])
