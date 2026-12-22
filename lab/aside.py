"""Run a test on a separate, invisible Windows desktop: nothing it opens can show up on the user's screen or take the keyboard.

    python lab/aside.py lab/web.py            same output and exit code as running it directly
    TERPPILOT_LAB=draw python lab/aside.py ...   a desktop and test browser of its own, beside other tests
"""
from here import LAB, ROOT, SCRATCH
import ctypes as c
import msvcrt
import os
import subprocess
import sys
from ctypes import wintypes as w

k, u = c.WinDLL("kernel32", use_last_error=True), c.WinDLL("user32", use_last_error=True)
NAME = "TerpPilotLab" + os.environ.get("TERPPILOT_LAB", "")        # each lane its own desktop, browser and port, so several can test at once


class Startup(c.Structure):
    _fields_ = [("cb", w.DWORD), ("r1", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR)] + [(n, w.DWORD) for n in ("x", "y", "cx", "cy", "tx", "ty", "fill", "flags")] + \
               [("show", w.WORD), ("n2", w.WORD), ("r2", c.c_void_p), ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]


class Made(c.Structure):
    _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


def sweep():
    """A test Chrome that outlives its desktop can never be read again, and the next test would attach to it."""
    try:
        sys.path[:0] = [ROOT, LAB]
        import psutil, lab_chrome
        for p in psutil.process_iter(["name", "cmdline"]):
            if p.info["name"] == "chrome.exe" and "--user-data-dir=" + lab_chrome.PROFILE in (p.info["cmdline"] or []) and not any(x.startswith("--type=") for x in p.info["cmdline"]):
                for q in p.children(recursive=True) + [p]:
                    q.kill()
    except (psutil.Error, OSError):
        pass


def main():
    sweep()
    u.CreateDesktopW.restype = w.HANDLE
    u.CreateDesktopW.argtypes = [w.LPCWSTR, c.c_void_p, c.c_void_p, w.DWORD, w.DWORD, c.c_void_p]
    desk = u.CreateDesktopW(NAME, None, None, 0, 0x10000000, None)
    if not desk:
        sys.exit(f"no separate desktop: error {c.get_last_error()}")
    s, p = Startup(), Made()
    s.cb, s.desktop, s.flags = c.sizeof(s), "WinSta0\\" + NAME, 0x100
    handles = [msvcrt.get_osfhandle(f.fileno()) for f in (sys.stdin, sys.stdout, sys.stderr)]
    for h in handles:
        k.SetHandleInformation(w.HANDLE(h), 1, 1)
    s.i, s.o, s.e = handles
    line = c.create_unicode_buffer(subprocess.list2cmdline([sys.executable, "-u"] + sys.argv[1:]))
    if not k.CreateProcessW(None, line, None, None, True, 0x08000000, None, None, c.byref(s), c.byref(p)):
        sys.exit(f"could not start: error {c.get_last_error()}")
    k.WaitForSingleObject(p.process, 0xFFFFFFFF)
    code = w.DWORD()
    k.GetExitCodeProcess(p.process, c.byref(code))
    sweep()
    u.CloseDesktop(w.HANDLE(desk))
    sys.exit(code.value)


if __name__ == "__main__":
    main()
