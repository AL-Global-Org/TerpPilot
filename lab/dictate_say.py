"""Computer-made speech for the dictation tests, written to files once. Nothing is played. A | is a pause of 0.6 s, || one of 1.6 s."""
from here import LAB, ROOT, SCRATCH
import sys, threading, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, ROOT)
OUT = Path(SCRATCH + "/say"); OUT.mkdir(parents=True, exist_ok=True)
# what is said, and what should stand in the box at the end
SAID = dict(
    plain=("Hi Sam, thanks for the notes. I will read them tonight and send you my thoughts tomorrow.", "Hi Sam, thanks for the notes. I will read them tonight and send you my thoughts tomorrow."),
    breath=("I think we should | go to the office on Monday | and look at the new screens.", "I think we should go to the office on Monday and look at the new screens."),
    long=("The first thing I want to say is that the team did a really good job this week and the second thing is that we still have a lot of work to do before the launch because the page is slow and the pictures are too big and nobody has tested it on a phone yet.",
          "The first thing I want to say is that the team did a really good job this week and the second thing is that we still have a lot of work to do before the launch because the page is slow and the pictures are too big and nobody has tested it on a phone yet."),
    day=("Let's meet on Tuesday, no, make that Thursday, at the coffee place.", "Let's meet on Thursday at the coffee place."),
    scratch=("I love this idea. | I hate this idea. | Scratch that. | Let's build it.", "I love this idea. Let's build it."),
    line=("Dear Anna, new line, the package is here. New paragraph. Best regards.", "Dear Anna,\nthe package is here.\n\nBest regards."),
    caps=("This is all caps urgent, please call me.", "This is URGENT, please call me."),
    quotes=("He called it, quote, a small problem, unquote, and left.", "He called it \"a small problem\" and left."),
    fillers=("Um, so I was, uh, thinking that we could, um, start on Friday.", "So I was thinking that we could start on Friday."),
    ask=("Can you send me the file question mark", "Can you send me the file?"),
    product=("We have a new line of products for the spring.", "We have a new line of products for the spring."),
    pause=("The train leaves at nine. || Please bring the tickets and your passport.", "The train leaves at nine. Please bring the tickets and your passport."),
    number=("We need five chairs, no, make that six chairs, and two tables.", "We need six chairs and two tables."),
    names=("I showed Terp Pilot to Yavuz and he drew it in Excalidraw.", "I showed TerpPilot to Yavuz and he drew it in Excalidraw."),
)
VOICES = ("David", "Zira")


def clip(name, voice="David", text=None):
    """16 kHz, one channel, as numbers between -1 and 1."""
    path = OUT / f"{name}-{voice}.wav"
    def make():
        import comtypes, comtypes.client; comtypes.CoInitialize()
        v = comtypes.client.CreateObject("SAPI.SpVoice"); known = v.GetVoices()
        v.Voice = next(known.Item(i) for i in range(known.Count) if voice in known.Item(i).GetDescription())
        f = comtypes.client.CreateObject("SAPI.SpFileStream"); f.Format.Type = 18; f.Open(str(path), 3)
        v.AudioOutputStream = f; v.Speak("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>" + (text or SAID[name][0]).replace("||", "<break time='1600ms'/>").replace("|", "<break time='600ms'/>") + "</speak>", 8); f.Close()
    if not path.exists(): t = threading.Thread(target=make); t.start(); t.join()          # on a thread of its own: Windows' voices want it one way, and whoever asks may have set it the other way
    with wave.open(str(path)) as f:
        a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    loud = np.where(np.abs(a) > .01)[0]; return a[loud[0]:loud[-1]]


if __name__ == "__main__":
    for n in SAID:
        for v in VOICES: print(n, v, round(len(clip(n, v)) / 16000, 1), "s")
