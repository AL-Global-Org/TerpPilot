"""What he sees around his work: the Electron windows (capsule, panel, drawing)."""
import ctypes
import os
import subprocess
from ctypes import wintypes as w
from pathlib import Path

HERE = Path(__file__).resolve().parent
ELECTRON = Path(os.environ.get("TERPPILOT_ELECTRON") or HERE / "shell/node_modules/electron/dist/electron.exe")


def shell(port, key, data, *extra):
    """The windows. The key goes over stdin, so no other program can read it from the command line."""
    if not ELECTRON.is_file() or not (HERE / "shell/main.js").is_file():
        return None
    env = {k: v for k, v in os.environ.items() if k != "ELECTRON_RUN_AS_NODE"}
    p = subprocess.Popen([str(ELECTRON), str(HERE / "shell"), f"--port={port}", "--key-stdin", f"--data={data}", *extra],
                         stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, creationflags=0x08000000)
    p.stdin.write(key.encode() + b"\n")
    p.stdin.flush()
    return p


u = ctypes.WinDLL("user32")
u.GetForegroundWindow.restype = u.MonitorFromWindow.restype = ctypes.c_void_p


class Monitor(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("all", w.RECT), ("work", w.RECT), ("flags", w.DWORD)]


# the desktop, the Start menu and search, Alt+Tab: as big as the screen too, but nothing he watches
SHELL = ("Progman", "WorkerW", "Windows.UI.Core.CoreWindow", "XamlExplorerHostIslandWindow", "MultitaskingViewFrame")


def film(was=None, front=None):
    """(window, box) of an app that has a whole screen to itself: a film, a game, slides. It stays that one while he works on another screen. No app: None."""
    def fills(h):
        if not h or not u.IsWindowVisible(w.HWND(h)) or u.IsIconic(w.HWND(h)):
            return None
        name, r, m = ctypes.create_unicode_buffer(64), w.RECT(), Monitor(ctypes.sizeof(Monitor))
        u.GetClassNameW(w.HWND(h), name, 64)
        u.GetWindowRect(w.HWND(h), ctypes.byref(r))
        u.GetMonitorInfoW(ctypes.c_void_p(u.MonitorFromWindow(w.HWND(h), 2)), ctypes.byref(m))
        a = m.all
        if name.value in SHELL or u.GetWindowLongW(w.HWND(h), -16) & 0x40000 or (r.left, r.top, r.right, r.bottom) != (a.left, a.top, a.right, a.bottom):
            return None                                     # Windows' own, or a window with an edge to pull: only maximised
        return h, dict(x=a.left, y=a.top, w=a.right - a.left, h=a.bottom - a.top)
    front = front or u.GetForegroundWindow()
    if now := fills(front):
        return now
    if was and (still := fills(was[0])) and (not front or u.MonitorFromWindow(w.HWND(front), 2) != u.MonitorFromWindow(w.HWND(was[0]), 2)):
        return still
    return None
