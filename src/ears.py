"""Hears short commands on this PC, because the voice service needs about a second to send back the words.

The microphone's sound comes in while a call is open, stays in memory, and is never written down or sent anywhere. A phrase is over after
a quarter of a second of quiet. The model starts reading halfway through that quarter, so the words are there when it ends.
"""
import collections
import ctypes
import importlib.util
import os
from pathlib import Path
import queue
import re
import threading
import time

import numpy as np

import parts
import words

RATE, FRAME = 16000, 512                # 32 ms at a time
READ, OVER = 4, 8                       # quiet frames until the model starts, and until the phrase is over
SURE = 9                                # loud frames until it is somebody talking and not a click
LONGEST = 7 * RATE                      # longer than this is not a short command


# What this model writes down for breathing, music and keyboard noise. None of it asks for anything.
NOTHING = re.compile(r"(?i)(?:(?:thank you|thanks)(?: (?:so|very) much)?(?: for watching)?|you|i'll see you (?:next time|in the next one)|please subscribe|\W*)[.!]*")


MODELS = dict(large="distil-large-v3", small="small.en", tiny="tiny.en")


def load(use="auto", device="auto"):
    """auto: the large model on a graphics card, a small one without. Only models that are already on this PC are used; nothing is downloaded here."""
    os.environ.setdefault("HF_HUB_OFFLINE", "1")            # only models that are already here
    found = importlib.util.find_spec("torch")
    lib = Path(found.submodule_search_locations[0]) / "lib" if found else None
    if lib and lib.is_dir():                                # the graphics card's libraries, without starting torch itself
        os.add_dll_directory(str(lib))
        for name in ("cudnn64_9.dll", "cublasLt64_12.dll", "cublas64_12.dll"):
            if (lib / name).is_file():
                ctypes.CDLL(str(lib / name))
    else:                                                   # or NVIDIA's own small packages, which install.cmd offers
        found = importlib.util.find_spec("nvidia")
        for place in found.submodule_search_locations if found else ():
            for lib in Path(place).glob("*/bin"):
                os.add_dll_directory(str(lib))
                os.environ["PATH"] = str(lib) + os.pathsep + os.environ["PATH"]
    from faster_whisper import WhisperModel
    try:
        if device == "cpu":
            raise RuntimeError("not on the graphics card")
        model = WhisperModel(MODELS.get(use, MODELS["large"]), device="cuda", compute_type="float16")
        read(model, np.zeros(RATE, np.float32))
        return model
    except Exception:
        if device == "gpu":
            raise
        return WhisperModel(MODELS.get(use, "base.en"), device="cpu", compute_type="int8", cpu_threads=6)


def read(model, sound):
    parts, _ = model.transcribe(sound, language="en", beam_size=1, without_timestamps=True, condition_on_previous_text=False, temperature=0)
    parts = list(parts)
    if not parts or parts[0].no_speech_prob > .6 or min(p.avg_logprob for p in parts) < -.8:
        return ""
    said = words.names(re.sub(r"\bOpen(X|Twitter|YouTube|Discord|Spotify|Chrome|Twitch)\b", r"Open \1", " ".join(p.text.strip() for p in parts)))
    return "" if NOTHING.fullmatch(said.strip()) else said


class Ears:
    def __init__(self, heard, model=None, whole=False, begins=lambda: None, nothing=lambda: None):
        """whole: there is nobody else to listen, so long sentences count as well. begins: somebody is really talking now. nothing: there were no words in it."""
        self.heard, self.model, self.sound, self.failed = heard, model, queue.Queue(), None
        self.begins, self.nothing = begins, nothing
        self.longest = 28 * RATE if whole else LONGEST
        self.up = threading.Event()             # set once it listens, or cannot
        self.talking, self.since = False, 0.0   # is somebody speaking right now, and since when
        threading.Thread(target=self.listen, daemon=True).start()

    def feed(self, data):
        if self.model:
            self.sound.put((time.perf_counter(), np.frombuffer(data, np.int16).astype(np.float32) / 32768))

    def listen(self):
        want = parts.now()["ears"]
        try:
            if want["use"] != "off":
                self.model = self.model or load(want["use"], want["device"])
        except Exception as e:                  # then everything goes through the voice, as before
            self.failed = repr(e)[:300]
        self.up.set()
        if not self.model:
            return
        before, phrase, rest = collections.deque(maxlen=8), [], np.zeros(0, np.float32)
        lately, loud, quiet, began, text = collections.deque(maxlen=110), 0, 0, 0.0, ""     # how loud the last 3.5 s were

        def tell(who, *what):
            try:
                who(*what)
            except Exception as e:
                self.failed = repr(e)[:300]
        while True:
            at, new = self.sound.get()
            rest = np.concatenate((rest, new))
            while len(rest) >= FRAME:
                frame, rest = rest[:FRAME], rest[FRAME:]
                level = float(np.sqrt(np.mean(frame * frame)))
                lately.append(level)
                floor = sorted(lately)[len(lately) // 8]        # even while somebody talks there are gaps, so this is the room
                talking = level > max(.006, 2.5 * floor)
                if not phrase:
                    before.append(frame)
                    loud = loud + 1 if talking else 0
                    if loud >= 2:
                        self.talking, self.since = True, time.perf_counter()
                        phrase, quiet, text, began = list(before), 0, "", at - 2 * FRAME / RATE
                    continue
                phrase.append(frame)
                quiet = 0 if talking else quiet + 1
                loud += talking
                if talking and loud == SURE:
                    tell(self.begins)
                if quiet == READ and len(phrase) * FRAME <= self.longest:
                    text = read(self.model, np.concatenate(phrase))
                elif quiet >= OVER:
                    said, phrase, loud, self.talking = text, [], 0, False
                    before.clear()
                    tell(*(self.heard, said, began, at - OVER * FRAME / RATE) if said else (self.nothing,))
                elif len(phrase) * FRAME > 30 * RATE:       # a steady noise, not a phrase
                    phrase, loud, self.talking = [], 0, False
                    tell(self.nothing)
