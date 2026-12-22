"""The voice without a voice service: Windows' own voices talk, and this PC's own ears listen. No sound leaves the PC.

It has the same few methods as the live voice in voice.py, so the rest of the program does not care which one it has. What he says comes
from ears.py straight to the session, so here is only the talking. The call window plays the sound, because only then can it keep the
microphone from hearing it.
"""
import base64
import queue
import re
import struct
import threading

import parts

ONECORE = r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices"
OFF = "The voice is off in the setup. Type to me instead."


class Silent:
    """Typing only."""
    kind, sure, live, about = "none", True, False, ""

    def __init__(self, on_event=None, push=None):
        pass

    def start(self, sdp, voice=None, items=()):
        raise RuntimeError(OFF)

    def nothing(self, *_):
        """No connection to make, nothing to tell anybody, nothing to close."""
    connect = renew = say = know = hang_up = close = hush = spoke = nothing

    def switched(self):
        return False

    def lost(self, e):
        return False


class LocalVoice(Silent):
    """Talks sentence by sentence, so it starts at once however long the answer is."""
    kind = "local"

    def __init__(self, on_event, push):
        self.on_event, self.push, self.live, self.n = on_event, push, False, 0
        self.lines, self.lock, self.saying = queue.Queue(), threading.Lock(), []      # saying: [number, text, has it begun] of what is on its way or being said
        self.name = parts.now()["voice"].get("name", "")
        threading.Thread(target=self.talk, daemon=True).start()

    def start(self, sdp, voice=None, items=()):
        self.hush()
        self.live = True
        return "local"

    def say(self, text):
        text = text.removeprefix("[read] ").strip()
        if not self.live or not text:
            return
        for line in sentences(text):
            with self.lock:
                self.n += 1
                n = self.n
                self.saying.append([n, line, False])
            self.lines.put((n, line))

    def talk(self):
        engine = None
        while True:
            n, line = self.lines.get()
            if not any(s[0] == n for s in self.saying):         # hushed meanwhile
                continue
            try:
                engine = engine or Engine(self.name)
                self.push(t="speak", n=n, wav=base64.b64encode(engine.wav(line)).decode())
            except Exception as e:
                self.on_event("note", f"could not say that: {e!r}"[:300])
                self.spoke(n, True)

    def spoke(self, n, over):
        """The window began a sentence, or finished it. What is on the screen and what counts as said goes by that."""
        with self.lock:
            at = next((i for i, s in enumerate(self.saying) if s[0] == n), None)
            if at is None:
                return
            self.saying[at][2] = True
            text, last = " ".join(s[1] for s in self.saying if s[2]), over and at == len(self.saying) - 1
            if last:
                self.saying = []
        self.on_event("said", dict(text=text, final=last))

    def hush(self):
        """He talks, so it does not."""
        with self.lock:
            was, self.saying = self.saying, []
        if was:                                 # what it had begun to say counts as said
            self.push(t="speak", stop=True)
            text = " ".join(s[1] for s in was if s[2])
            if text:
                self.on_event("said", dict(text=text, final=True))
        return bool(was)

    def hang_up(self):
        self.live = False
        self.hush()
    close = hang_up


def sentences(text):
    """In pieces that sound right on their own: whole sentences, and never a scrap of two words by itself."""
    out = []
    for s in re.split(r"(?<=[.!?:;])\s+", " ".join(text.split())):
        if out and (len(out[-1]) < 25 or len(s) < 12):
            out[-1] += " " + s
        else:
            out.append(s)
    return out


class Engine:
    """Windows' speech. It belongs to the thread that made it."""

    def __init__(self, name=""):
        import comtypes
        import comtypes.client
        comtypes.CoInitialize()
        self.new = comtypes.client.CreateObject
        self.voice = self.new("SAPI.SpVoice")
        known = self.voice.GetVoices()
        found = [known.Item(i) for i in range(known.Count)]
        try:                                    # the newer ones, that Windows keeps in a place of their own
            more = self.new("SAPI.SpObjectTokenCategory")
            more.SetId(ONECORE)
            more = more.EnumerateTokens()
            found = [more.Item(i) for i in range(more.Count)] + found
        except comtypes.COMError:
            pass
        self.names = [v.GetDescription() for v in found]
        wanted = [v for v, n in zip(found, self.names) if name and name.lower() in n.lower()] or [v for v, n in zip(found, self.names) if "english" in n.lower()]
        if wanted:
            self.voice.Voice = wanted[0]
        self.voice.Rate = 1

    def wav(self, text):
        out = self.new("SAPI.SpMemoryStream")
        out.Format.Type = 22                    # 22 kHz, 16 bit, one channel
        self.voice.AudioOutputStream = out
        self.voice.Speak(text, 16)              # as plain text: nothing in it is a command for the voice
        sound = bytes(bytearray(out.GetData()))
        return b"RIFF" + struct.pack("<I", 36 + len(sound)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 22050, 44100, 2, 16) + b"data" + struct.pack("<I", len(sound)) + sound


def make(on_event, push):
    """The voice that the setup asks for."""
    use = parts.now()["voice"]["use"]
    if use == "chatgpt":
        from voice import Voice
        return Voice(on_event)
    return dict(local=LocalVoice, none=Silent)[use](on_event, push)
