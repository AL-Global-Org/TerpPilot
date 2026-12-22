"""Which programs are running, from one snapshot: a few ms, where `tasklist` takes 400."""
from __future__ import annotations

import os
import subprocess


def is_running(pid: int, name: str) -> bool:
    """Is this process id alive, and still that program? Well under a millisecond."""
    if os.name != "nt":
        return pid in pids(name)
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = w.HANDLE
    k.QueryFullProcessImageNameW.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD))
    k.WaitForSingleObject.argtypes = (w.HANDLE, w.DWORD)
    k.CloseHandle.argtypes = (w.HANDLE,)
    h = k.OpenProcess(0x101000, False, pid)         # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        buf, size = ctypes.create_unicode_buffer(1024), w.DWORD(1024)
        return (k.WaitForSingleObject(h, 0) == 258 and bool(k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)))
                and os.path.basename(buf.value).lower() == name.lower())
    finally:
        k.CloseHandle(h)


def pids(*names: str) -> set:
    """Process ids of every running program with one of these file names."""
    want = {n.lower() for n in names}
    if os.name != "nt":
        try:
            out = subprocess.run(["ps", "-eo", "pid=,comm="], capture_output=True, text=True, timeout=8).stdout
        except (OSError, subprocess.SubprocessError):
            return set()
        bare = want | {n[:-4] for n in want if n.endswith(".exe")}
        return {int(l.split()[0]) for l in out.splitlines()
                if len(l.split()) > 1 and os.path.basename(l.split(None, 1)[1]).lower() in bare}
    import ctypes
    from ctypes import wintypes as w

    class Entry(ctypes.Structure):
        _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t),
                    ("module", w.DWORD), ("threads", w.DWORD), ("parent", w.DWORD), ("prio", ctypes.c_long),
                    ("flags", w.DWORD), ("exe", w.WCHAR * 260)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = w.HANDLE
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = (w.HANDLE, ctypes.POINTER(Entry))
    k.CloseHandle.argtypes = (w.HANDLE,)
    snap = k.CreateToolhelp32Snapshot(2, 0)
    found, e = set(), Entry(size=ctypes.sizeof(Entry))
    try:
        more = k.Process32FirstW(snap, ctypes.byref(e))
        while more:
            if e.exe.lower() in want:
                found.add(e.pid)
            more = k.Process32NextW(snap, ctypes.byref(e))
    finally:
        k.CloseHandle(snap)
    return found
