"""The PC itself: sound, whatever is playing, the window in front, timers, and what TerpPilot remembers.

Everything here is done and then read back by this program, so "done" is a fact and not a guess.
"""
import ctypes
import json
import os
import queue
import re
import subprocess
import threading
import time
from datetime import date
from pathlib import Path

import native
import words
from native import u, w

MEDIA = {"play", "pause", "next", "previous"}
SOUND = {"volume", "louder", "quieter", "mute", "unmute"}
FRAME = {"minimize": 6, "maximize": 3, "restore": 9}


class Trouble(Exception):
    pass


def keep(path, text):
    """Writes a small file as a whole or not at all: the old one stays until the new one is complete."""
    new = path.with_name(path.name + ".new")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        new.write_bytes(text) if isinstance(text, bytes) else new.write_text(text, "utf-8")
        for left in range(9, -1, -1):
            try:
                return new.replace(path)
            except PermissionError:             # a virus scanner or an editor is looking at it
                if not left:
                    raise
                time.sleep(.03)
    except OSError as e:
        raise Trouble("the disk is full" if e.errno == 28 or getattr(e, "winerror", 0) in (39, 112) else f"{path.name} cannot be written")


def aside(path):
    """A file that makes no sense is kept beside the new one, in case he wants to repair it."""
    try:
        path.replace(path.with_name(f"{path.stem}.unreadable{path.suffix}"))
    except OSError:
        pass


class Player:
    """A warm helper that talks to Windows' own media controls, so it works for Spotify, YouTube and anything else that plays."""

    def __init__(self):
        self.p, self.lock, self.lines = None, threading.Lock(), None

    def ask(self, what, wait=5):
        with self.lock:
            if self.p is None or self.p.poll() is not None:
                exe = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
                self.p = subprocess.Popen([str(exe), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                                           str(Path(__file__).with_name("player.ps1"))], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          stderr=subprocess.DEVNULL, creationflags=0x08000000)
                self.lines = lines = queue.Queue()
                threading.Thread(target=lambda out=self.p.stdout: [lines.put(x) for x in out], daemon=True).start()
                wait += 8
            try:
                self.p.stdin.write(what.encode() + b"\n")
                self.p.stdin.flush()
                r = json.loads(self.lines.get(timeout=wait))
            except (OSError, ValueError, queue.Empty):
                self.p.kill()
                raise Trouble("Windows' media controls did not answer")
        if not r.pop("ok"):
            raise Trouble(r.get("why") or "that did not work")
        return r

    def close(self):
        if self.p:
            self.p.kill()


player = Player()


def playing():
    """What is playing: dict(title, by, playing), or nothing."""
    try:
        return player.ask("now")
    except Trouble:
        return {}


def media(act):
    player.ask(act)


def speaker():
    import page                                 # sets up COM for this thread the same way everywhere
    page.client()
    from comtypes import COMError
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    try:
        d = AudioUtilities.GetSpeakers()
    except COMError:
        d = None
    if d is None:                               # the headphones were the only one, and they are unplugged
        raise Trouble("this PC has nothing to play sound on right now")
    if hasattr(d, "EndpointVolume"):
        return d.EndpointVolume
    return d.Activate(IAudioEndpointVolume._iid_, 23, None).QueryInterface(IAudioEndpointVolume)


def volume():
    try:
        s = speaker()
        return round(100 * s.GetMasterVolumeLevelScalar()), bool(s.GetMute())
    except Exception:
        return None


def sound(act, to=None):
    s = speaker()
    if act in ("mute", "unmute"):
        s.SetMute(act == "mute", None)
        if bool(s.GetMute()) != (act == "mute"):
            raise Trouble("the sound did not change")
        return
    now = round(100 * s.GetMasterVolumeLevelScalar())
    want = now + 10 if act == "louder" else now - 10 if act == "quieter" else int(float(to))
    want = max(0, min(100, want))
    s.SetMasterVolumeLevelScalar(want / 100, None)
    if want:
        s.SetMute(False, None)
    if abs(round(100 * s.GetMasterVolumeLevelScalar()) - want) > 1:
        raise Trouble("the volume did not change")


def frame(act, window_id):
    if act == "close":
        u.PostMessageW(w.HWND(window_id), 0x10, 0, 0)       # asks the app to close, so it can still offer to save
        end = time.time() + 2.5
        while time.time() < end:
            if not u.IsWindow(w.HWND(window_id)) or not u.IsWindowVisible(w.HWND(window_id)):
                return
            time.sleep(.05)
        raise Trouble("the window is still open; it may be asking something first")
    u.ShowWindowAsync(w.HWND(window_id), FRAME[act])
    end = time.time() + 1.5
    while time.time() < end:
        small, big = bool(u.IsIconic(w.HWND(window_id))), bool(u.IsZoomed(w.HWND(window_id)))
        if small if act == "minimize" else big if act == "maximize" else not small and not big:
            return
        time.sleep(.04)
    raise Trouble("the window did not change")


def screens():
    """Every monitor: (handle, whole area, area without the taskbar, is it the main one), from left to right."""
    found = []

    class Info(native.c.Structure):
        _fields_ = [("size", w.DWORD), ("all", w.RECT), ("work", w.RECT), ("flags", w.DWORD)]

    def visit(handle, *_):
        i = Info(size=native.c.sizeof(Info))
        u.GetMonitorInfoW(w.HMONITOR(handle), native.c.byref(i))
        found.append((handle, i.all, i.work, bool(i.flags & 1)))
        return True
    u.EnumDisplayMonitors(None, None, native.c.WINFUNCTYPE(w.BOOL, w.HMONITOR, w.HDC, native.c.POINTER(w.RECT), w.LPARAM)(visit), 0)
    return sorted(found, key=lambda s: s[1].left)


def screen_at(box):
    """The monitor that has the middle of this box."""
    x, y = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    return next((s for s in screens() if s[1].left <= x < s[1].right and s[1].top <= y < s[1].bottom), None)


def screen_of(window_id):
    u.MonitorFromWindow.restype = w.HMONITOR
    return u.MonitorFromWindow(w.HWND(window_id), 2)


def covers(window_id):
    """Is this window on its whole screen, taskbar and all?"""
    r, now = w.RECT(), next((s for s in screens() if s[0] == screen_of(window_id)), None)
    u.GetWindowRect(w.HWND(window_id), native.c.byref(r))
    return bool(now) and (r.left, r.top, r.right, r.bottom) == (now[1].left, now[1].top, now[1].right, now[1].bottom)


def pick_screen(all_, now, where):
    """Which monitor he means. "Over" is to the main one, or away from it if the window is already there."""
    if len(all_) < 2:
        raise Trouble("there is only one screen")
    at, main = next(i for i, s in enumerate(all_) if s[0] == now), next(i for i, s in enumerate(all_) if s[3])
    away = [i for i in range(len(all_)) if i != at]
    where = str(where or "over").split()[0]
    if where in ("main", "primary", "first") or where == "over" and at != main:
        return all_[main]
    if where == "second" and at == main:
        away = [i for i in away if i != main]
    if where == "second" and at != main and len(all_) == 2:
        return all_[at]
    if where in ("left", "right"):
        side = [i for i in away if (i < at) == (where == "left")]
        if not side:                                # already as far that way as it goes
            return all_[0 if where == "left" else -1]
        return all_[max(side) if where == "left" else min(side)]
    return all_[away[0]]


def shift(window_id, where):
    """Put a window on another monitor. It keeps being full size if it was, and the keyboard stays where it is."""
    h, to = w.HWND(window_id), pick_screen(screens(), screen_of(window_id), where)
    if screen_of(window_id) == to[0] and not u.IsIconic(h):
        return
    full, r, area = bool(u.IsZoomed(h)), w.RECT(), to[2]
    if full or u.IsIconic(h):
        u.ShowWindow(h, 4)                          # to its normal size, without making it the active one
    rect = lambda: (u.GetWindowRect(h, native.c.byref(r)), (r.right - r.left, r.bottom - r.top))[1]
    wide, high = rect()
    u.SetWindowPos(h, None, area.left + 40, area.top + 40, 0, 0, 0x11)          # there first: with another scaling it may change its own size
    time.sleep(.05)
    wide, high = (min(a, b) for a, b in zip(rect(), (area.right - area.left, area.bottom - area.top)))
    u.SetWindowPos(h, None, (area.left + area.right - wide) // 2, (area.top + area.bottom - high) // 2, wide, high, 0x10)
    if full:
        u.ShowWindowAsync(h, 3)
    end = time.time() + 1.5
    while time.time() < end:
        if screen_of(window_id) == to[0] and bool(u.IsZoomed(h)) == full:
            return
        time.sleep(.03)
    raise Trouble("the window did not move")


class Notes:
    """Short facts, one per line, in a plain file the user can read and edit."""

    def __init__(self, path):
        self.path, self.new = Path(path), {}        # new: what was noted since the start, and when, for "forget the last ten minutes"

    def all(self):
        try:
            raw = self.path.read_bytes()
        except OSError:
            return []
        try:                                    # he may write in it himself: with any editor, and without the dash
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", "replace")
        return [x for x in (re.sub(r"^\s*[-*]\s+", "", line).strip() for line in text.splitlines() if not line.startswith("# ")) if x and x != "-"]

    def fit(self, room=1500, text=""):
        """As many as there is room for, in letters, so that a long memory never makes a request slower: first what the text is about, then the newest."""
        notes, want, out = self.all(), words.about(text), []
        for n, note in sorted(enumerate(notes), key=lambda x: (len(want & words.about(x[1])) if want else 0, x[0]), reverse=True):
            room -= len(note) + 3
            if room < 0:
                break
            out.append(n)
        return [notes[n] for n in sorted(out)]

    def save(self, notes):
        import privacy                          # here, because it needs this file
        old = self.all()
        fresh = [n for n in notes if n not in old]
        if any(map(privacy.secret, fresh)):
            raise Trouble("that looks like a password, a key or a card number, and I never keep those")
        keep(self.path, "".join(f"- {n}\n" for n in notes))
        self.new = {**{n: at for n, at in self.new.items() if n in notes}, **dict.fromkeys(fresh, time.time())}

    def add(self, note):
        note = re.sub(r"\s+", " ", str(note)).strip()[:400]
        if not note:
            raise Trouble("there was nothing to remember")
        old = self.all()
        new = note.casefold() not in [n.casefold() for n in old]
        if new:
            self.save(old + [note])
        return note if new else None

    def drop(self, note):
        """Forget one note, given word for word."""
        old = self.all()
        left = [n for n in old if n.casefold() != str(note).strip().casefold()]
        if len(left) == len(old):
            raise Trouble(f"there is no note {str(note)[:80]!r}")
        self.save(left)
        return next(n for n in old if n not in left)


k = ctypes.WinDLL("kernel32", use_last_error=True)
for f, args, out in ((k.CreateWaitableTimerW, [ctypes.c_void_p, w.BOOL, w.LPCWSTR], w.HANDLE), (k.CreateEventW, [ctypes.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR], w.HANDLE), (k.SetEvent, [w.HANDLE], w.BOOL),
                     (k.SetWaitableTimer, [w.HANDLE, ctypes.POINTER(ctypes.c_int64), w.LONG, ctypes.c_void_p, ctypes.c_void_p, w.BOOL], w.BOOL), (k.CancelWaitableTimer, [w.HANDLE], w.BOOL),
                     (k.WaitForMultipleObjects, [w.DWORD, ctypes.POINTER(w.HANDLE), w.BOOL, w.DWORD], w.DWORD), (k.CloseHandle, [w.HANDLE], w.BOOL)):
    f.argtypes, f.restype = args, out


class Alarm:
    """A moment on the clock that Windows wakes us at. Waiting for it costs nothing, and it also holds when the PC slept meanwhile or its clock was set."""

    def __init__(self):
        self.handle = k.CreateWaitableTimerW(None, False, None)

    def set(self, at=None):
        k.SetWaitableTimer(self.handle, ctypes.byref(ctypes.c_int64(int((at + 11644473600) * 10 ** 7))), 0, None, None, False) if at else k.CancelWaitableTimer(self.handle)

    def close(self):
        k.CloseHandle(self.handle)


def clock(at):
    """"6:10 PM", with the day if that is not today."""
    t, days = time.localtime(at), (date.fromtimestamp(at) - date.today()).days
    return time.strftime("%I:%M %p", t).lstrip("0") + ("" if days == 0 else " tomorrow" if days == 1 else time.strftime(" on %A" if -7 < days < 7 else " on %B %d", t))


def lasting(seconds):
    """Roughly, as one says it: "50 seconds", "7 minutes", "1 hour 20 minutes"."""
    m = round(seconds / 60)
    some = lambda n, one: f"{n} {one}{'s' * (n != 1)}"
    return some(max(1, round(seconds)), "second") if seconds < 90 else some(m, "minute") if m < 90 else some(round(m / 1440), "day") if m >= 2880 else some(m // 60, "hour") + (" " + some(m % 60, "minute") if m % 60 else "")


class Timers:
    """Timers and reminders. Kept in a file, so closing this program does not lose them. While it is closed Windows rings instead, see bell.py."""
    AFTER = 5       # seconds Windows waits longer than we do: it only rings if nobody took the timer off its list by then

    def __init__(self, path, ring, bell=None):
        self.path, self.ring, self.bell, self.lock, self.up = Path(path), ring, bell, threading.RLock(), time.time()
        self.list, self.closed, self.changed, self.trouble = [], False, lambda: None, None          # trouble: what he should know about the last change
        try:
            self.list = [dict(at=float(t["at"]), what=str(t["what"])) for t in json.loads(self.path.read_text("utf-8"))]
        except OSError:
            pass
        except (ValueError, TypeError, KeyError):
            aside(self.path)
        self.poke, self.alarm = k.CreateEventW(None, False, False, None), Alarm()
        self.thread = threading.Thread(target=self.watch, daemon=True, name="timers")
        self.thread.start()

    def save(self):
        """Gives what he should know, if anything: a timer runs and rings whether or not it can be written down."""
        try:
            keep(self.path, json.dumps(self.list, ensure_ascii=False))
        except Trouble as e:
            return f"The timer runs, but {e}, so it is lost if I am closed before it rings."

    def put(self, new):
        """The new list."""
        with self.lock:
            more, self.list = len(new) > len(self.list), new
            said = self.save()
            self.trouble = said if more else None
        k.SetEvent(self.poke)
        self.changed()

    def add(self, seconds, what):
        seconds = float(seconds)
        if not 1 <= seconds <= 30 * 86400:
            raise Trouble("that is not a time I can set")
        return self.again(dict(at=time.time() + seconds, what=str(what or "Timer")[:120].encode("utf-8", "ignore").decode()))

    def again(self, t):
        """One more, or one that was taken off comes back."""
        with self.lock:
            self.put(self.list + [t])
        return t

    def drop(self, t):
        """This very one, whatever it is called. False if it has rung already."""
        with self.lock:
            had = t in self.list
            if had:
                self.put([x for x in self.list if x != t])
        return had

    def cancel(self, what):
        with self.lock:
            hit = [t for t in self.list if str(what).casefold() in t["what"].casefold()] or (self.list if len(self.list) == 1 else [])
            if len(hit) != 1:
                raise Trouble("I could not tell which timer you mean" if self.list else "no timer is running")
            self.put([t for t in self.list if t is not hit[0]])
        return hit[0]

    def describe(self):
        return [f"{t['what']} at {clock(t['at'])}, in {lasting(t['at'] - time.time())}" for t in sorted(self.list, key=lambda t: t["at"])]

    def said(self, some=None):
        """How long is left, for the ear."""
        rows = sorted(self.list if some is None else some, key=lambda t: t["at"])
        name = lambda t: f"The reminder {t['what']}" if t["what"].startswith("to ") else "The timer" if t["what"] == "Timer" else t["what"][:1].upper() + t["what"][1:]
        return ". ".join(f"{name(t)} rings in {lasting(t['at'] - time.time())}, at {clock(t['at'])}" for t in rows) + "." if rows else "No timer is running."

    @staticmethod
    def name(t):
        """What it is called on Windows' list. 16 letters is the most an older Windows takes."""
        return f"{round(1000 * t['at'])}"[-16:]

    def watch(self):
        while not self.closed:
            now = time.time()
            with self.lock:
                due = [t for t in self.list if t["at"] <= now]
                if due:
                    self.list = [t for t in self.list if t not in due]
                    self.save()                 # first, so that a crash can never make it ring twice
                left = list(self.list)
            shown = self.bell.shown() if self.bell and any(now - t["at"] > self.AFTER for t in due) else ()
            for t in due:
                if self.name(t) not in shown:   # otherwise Windows rang, while this program was closed or the PC asleep
                    try:
                        self.ring(t["what"], now - t["at"])
                    except Exception:           # the timers after this one still have to ring
                        pass
            if self.bell:
                self.bell.keep({self.name(t): (t["at"] + self.AFTER, "Time " + t["what"] if t["what"].startswith("to ") else t["what"][:1].upper() + t["what"][1:],
                                               f"Time's up. It was set for {clock(t['at'])}.", True) for t in left})
            if due:
                self.changed()
            self.alarm.set(min([t["at"] for t in left], default=None))
            k.WaitForMultipleObjects(2, (w.HANDLE * 2)(self.poke, self.alarm.handle), False, 0xFFFFFFFF)

    def close(self):
        self.closed = True
        k.SetEvent(self.poke)
        self.thread.join(2)
