"""How long does it wait after his last word, and does it cut in before that? With the local voice, over new sentences that nothing was made for.

    python lab/lastword_test.py [tune | aside | names | names2 | all] [seconds the brain thinks, 0.3] [-v]     tune: two thirds of them, the rules were made with these. aside: the rest, only for the end.
        names, names2: sentences from voice/names.txt, half of them with a pause at a place drawn by lot. names2 was first said when everything was finished

Four of Windows' voices say them, with a pause to think in the middle of about half (made by the voice itself, so the word before it does not sound like an end).
Everything goes through the real ears and the real session at normal speed, as in turns_test.py; no microphone, no loudspeaker, and a stand-in for the brain. A wait counts from the
last sound until the first step may run: he is done, and the brain has one. A step before he has said it all is a cut-in.
When the PC was too busy for its ears to keep up, a sentence is said again.
"""
import os, queue, random, sys, threading, time
from pathlib import Path
from types import SimpleNamespace
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import numpy as np
import turns_test as turns
import ears, speech, words
from xml.sax.saxutils import escape

VOICES = "Zira", "David", "Mark", "Eva"
# |9 is a pause of 0.9 s. Every third one of a kind is kept aside.
SAY = dict(
    order="""Open the calculator.
Send the invoice to Karen.
Move the second card to the done column.
Rename this file to budget draft.
Turn the brightness down a bit.
Put a meeting with Omar on my calendar for Thursday at four.
Close all the tabs except the first one.
Archive the newsletter from this morning.
Find the cheapest flight to Lisbon in March.
Change the title to spring sale.
Mark the last three messages as read.
Copy the phone number from this page into my notes.""",
    question="""How many people signed up yesterday?
What does the second paragraph say?
Is there anything from Karen in my inbox?
Which of these laptops has the longest battery life?
Can you tell me why this page is so slow?
When does the shop close on Sunday?
Do I have to answer this today?
Who wrote the last comment?
Where did I save that contract?""",
    tell="""I need a hotel near the station for two nights.
The total in the last row looks wrong.
My landlord wants the form back by Monday.
I would like to see only the red ones.
There is a typo in the first heading.
We moved the workshop to the big room.
This picture is too dark.
It should say twenty percent and not thirty.
Nobody has paid the March invoice yet.""",
    lists="""Add milk, eggs, butter and two lemons to the shopping list.
Write to Omar, Karen and Louise that lunch is at one.
I want the name, the price and the size in a table.
Select the first, the third and the last row.
Open the mail, the calendar and the notes.
Sort them by date, then by name.""",
    fixes="""No, I meant the other window.
Actually, make it blue.
Not Thursday, Friday.
Send it to Omar instead.
Sorry, the one below that.
Make that seven, not eleven.""",
    ends="""What is this folder for?
Tell me who that came from.
Turn the captions on.
Show me what you are working on.
Which list is she in?
Play the song I was listening to.""",
    pause="""Send the invoice |7 to Karen.
Open the calculator |6 and type nineteen times four.
Find me a flight |9 to Lisbon in March.
Put the meeting with Omar |12 on Thursday at four.
What is the difference |8 between these two contracts?
Write an email to Louise |10 that the workshop is moved to the big room.
I need a table |7 with the name, the price and the size.
Rename the file |14 to budget draft.
Can you look up |6 when the shop closes on Sunday?
Add milk, |6 eggs, |8 butter |7 and two lemons to the shopping list.
Move the second card |5 to the done column.
Delete the old backups |9 but keep the one from March.
The customer called this morning |8 and she wants her money back.
Copy the first three rows |11 into a new sheet.
Set an alarm for seven |7 thirty.
Search for a used bike |10 under two hundred dollars.
Remind me tomorrow |6 to water the plants.
Show me the photos |9 from the trip to Norway.
I think we should |8 move the button |6 to the left.
Close the browser |7 when the download is done.
Make the heading |5 a little bigger |9 and dark green.
Tell Omar |6 the keys are |10 under the mat.
Is there a train |8 that gets there before nine?
Turn the volume |5 down to twenty.
Reply to Karen |13 and say that Friday works for me.
Go to the settings |6 and switch off the notifications.
The second paragraph |7 sounds too formal.
Which of these |9 is the cheapest?
Post the picture |8 with the caption |12 first day of spring.
Book the room |6 for Monday |6 from ten to twelve.
Take the numbers from the last column |10 and add them up.
Play something calm |7 for about an hour.
Put this |5 next to the logo.
If the price is under fifty |9 put it in the cart.
Read me the message |8 from my landlord.
Change the date |6 to the ninth of April.""")


def lines(part="all"):
    """name, the voice, the sentence. The same ones are kept aside every time."""
    out = []
    if part.startswith("names"):
        lot = random.Random(5); block = sorted({x for g in (HERE / "voice/names.txt").read_text("utf-8").split("\n== ")[1:] if not g.startswith("tune") for x in g.split("\n")[1:] if x.strip()})
        first = lot.sample(block, 60)
        for n, text in enumerate([x for x in block if x not in first] if part == "names2" else first):
            said = text.split(); at = lot.randrange(1, len(said)) if n % 2 and len(said) > 2 else 0
            out.append((f"{'pause' if at else 'order'}{n + 1}", VOICES[n // 2 % 4], " ".join(said[:at] + [f"|{lot.randrange(5, 15)}"] + said[at:]) if at else text))
        return out
    for kind, block in SAY.items():
        for n, text in enumerate(block.split("\n")):
            if part == "all" or (n % 3 == 2) == (part == "aside"):
                out.append((f"{kind}{n + 1}", VOICES[(n + n // 4) % 4], text))
    return out


ENGINES = {}
def spoken(voice, text):
    """The sentence as sound. The voice makes the pauses, so it knows that more is to come."""
    e = ENGINES[voice] = ENGINES.get(voice) or speech.Engine(voice)
    out = e.new("SAPI.SpMemoryStream"); out.Format.Type = 18; e.voice.AudioOutputStream = out        # 16 kHz
    parts = [p.partition(" ") if n else ("0", "", p) for n, p in enumerate(text.split("|"))]
    e.voice.Speak(" ".join((f'<silence msec="{int(g) * 100}"/> ' if int(g) else "") + escape(p.strip()) for g, _, p in parts), 8)
    a = np.frombuffer(bytes(bytearray(out.GetData())), "<i2").astype(np.float32) / 32768; loud = np.where(np.abs(a) > .01)[0]
    return turns.as_loud(a[loud[0]:loud[-1]], .08)


def arrived(jobs, text):
    """One request with the end of the sentence in it. The ears may write "$200" for two hundred dollars, so nearly as many words will do."""
    said, got = words.numbers(text.replace("|", "")), words.numbers(jobs[0][1]) if len(jobs) == 1 else []
    said = [w for w in said if not w.isdigit() or w in got]
    return bool(got) and (got[-1] == said[-1] or len(got) >= .8 * len(said))


class Room(turns.Room):
    """The brain has its first step after so many seconds, and the session can see that it is there, as with the real planner."""
    thinks = .3

    def brain(self):
        s, since = self.s, [9e9]; s.terppilot.coming = lambda: dict(do="click", id=1) if time.perf_counter() - since[0] > self.thinks else None
        while True:
            _, text, _, head = s.jobs.get(); s.terppilot.halted, s.active, sure = False, text, head is None; since[0] = time.perf_counter()
            while not sure:
                now, sure = s.all_said(head, text, SimpleNamespace(start=lambda: None))
                if now != text: text = now; since[0] = time.perf_counter()
            while text:
                time.sleep(max(0, since[0] + self.thinks - time.perf_counter()))
                more = s.went_on(head) if head else None
                if not more: break
                text = more; since[0] = time.perf_counter()
            with s.lane: s.active, s.going, since[0] = None, None, 9e9
            if text: self.jobs.append((self.t, text))
            if head and head.added: s.jobs.put((s.epoch, head.added, [], None))       # the real loop does that as well


def talk(todo, crew=6):
    """Says them all, a few at a time. Gives for each the wait, whether something was done too early, and the requests that came of it."""
    out, line, model = {}, queue.Queue(), ears.load()
    make = threading.Thread(target=lambda: [turns.SAID.__setitem__(("you", text), spoken(voice, text)) for _, voice, text in todo]); make.start(); make.join()     # Windows' voices belong to one thread
    [line.put(x) for x in todo]

    def worker():
        while True:
            try: name, voice, text = line.get_nowait()
            except queue.Empty: return
            for _ in range(4):
                r = Room(model, [("you", 0, text)], long=4.5); r.run(); end = r.ends[-1]
                late = [k["ms"] for _, kind, k in r.lines if kind == "here"]
                if late and max(late) < 300: break
            steps = [t for t, _ in r.jobs]; out[name] = (steps[-1] - end if steps and steps[-1] > end else None), any(t < end for t in steps), r.jobs, r
    crew = [threading.Thread(target=worker) for _ in range(crew)]; [t.start() for t in crew]; [t.join() for t in crew]
    return out


def main():
    more = [a for a in sys.argv[1:] if a != "-v"]; Room.thinks = next((float(a) for a in more if a[0] in ".0123456789"), .3); part = next((a for a in more if a.isalnum() and a[0].isalpha()), "all"); todo = lines(part); out = talk(todo)
    for name, voice, text in todo:
        wait, early, jobs, r = out[name]
        if "-v" in sys.argv or early or wait is None or not arrived(jobs, text): print(f"{name:11}{voice:6}{'  none' if wait is None else f'{wait:6.2f}'}  {'EARLY' if early else '     '}", [t for _, t in jobs])
    waits = lambda kinds: sorted(w for n, (w, *_) in out.items() if w is not None and n.rstrip("0123456789") in kinds)
    middle = lambda a: a[len(a) // 2] if a else 0
    print("the middle wait:", *(f"{k} {middle(waits([k])):.2f}" for k in SAY))
    whole, every = waits([k for k in SAY if k != "pause"]), waits(SAY)
    early, split = [n for n in out if out[n][1]], [n for n, _, text in todo if not arrived(out[n][2], text)]
    print(f"{part}: {len(out)} sentences. Wait after a sentence said in one go: middle {middle(whole):.2f} s, nine in ten under {whole[len(whole) * 9 // 10]:.2f} s; all: middle {middle(every):.2f} s")
    print(f"with a brain that thinks for {Room.thinks} s: something done before the end: {len(early)}. Did not reach the brain as one request: {len(split)}", *split); return out


if __name__ == "__main__":
    main(); sys.stdout.flush(); os._exit(0)
