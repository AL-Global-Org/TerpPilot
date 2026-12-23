"""A practice app with a menu that opens the file windows Windows has. Says on its output what each one gave back.

    python lab/picker_desk.py FOLDER        commands on its input: open, many, old, folder, save NAME, quiet NAME (saves over anything without asking)
"""
import json, os, queue, sys, threading
from ctypes import POINTER, byref, c_int, c_wchar_p, windll, wintypes as w
from pathlib import Path
import comtypes, win32con as k, win32gui as g
from comtypes import COMMETHOD, GUID, HRESULT, IUnknown
from comtypes.client import CreateObject
OPEN, SAVE, HERE = "{DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7}", "{C0B4E2F3-BA21-4773-8DBA-335EC946EB8B}", str(Path(sys.argv[1]).resolve())
out = lambda **d: print(json.dumps(d), flush=True)
NAMES = [("Text files", "*.txt"), ("Pictures", "*.png;*.jpg"), ("All files", "*.*")]

class Item(IUnknown): _iid_ = GUID("{43826D1E-E718-42EE-BC55-A1E261C37BFE}"); _methods_ = [COMMETHOD([], HRESULT, n) for n in ("BindToHandler", "GetParent")] + [COMMETHOD([], HRESULT, "GetDisplayName", (["in"], w.DWORD), (["out"], POINTER(c_wchar_p)))]
class Items(IUnknown): _iid_ = GUID("{B63EA76D-1F85-456F-A19C-48159EFA858B}"); _methods_ = [COMMETHOD([], HRESULT, f"x{i}") for i in range(4)] + [COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(w.DWORD))), COMMETHOD([], HRESULT, "GetItemAt", (["in"], w.DWORD), (["out"], POINTER(POINTER(Item))))]
class Kind(comtypes.Structure): _fields_ = [("name", c_wchar_p), ("spec", c_wchar_p)]
M = {"Show": [w.HWND], "SetFileTypes": [c_int, POINTER(Kind)], "SetFileTypeIndex": [c_int], "GetFileTypeIndex": 0, "Advise": 0, "Unadvise": 0, "SetOptions": [w.DWORD], "GetOptions": [POINTER(w.DWORD)], "SetDefaultFolder": 0, "SetFolder": [POINTER(Item)], "GetFolder": 0,
     "GetCurrentSelection": 0, "SetFileName": [c_wchar_p], "GetFileName": 0, "SetTitle": 0, "SetOkButtonLabel": 0, "SetFileNameLabel": 0, "GetResult": [POINTER(POINTER(Item))], "AddPlace": 0, "SetDefaultExtension": [c_wchar_p], "Close": 0, "SetClientGuid": 0, "ClearClientData": 0, "SetFilter": 0}
class Dialog(IUnknown): _iid_ = GUID("{42F85136-DB7E-439C-85F1-E4075D135FC8}"); _methods_ = [COMMETHOD([], HRESULT, n, *[(["in"], t) for t in a or []]) for n, a in M.items()]
class Opens(Dialog): _iid_ = GUID("{D57C7288-D4AD-4768-BE02-9D969532D960}"); _methods_ = [COMMETHOD([], HRESULT, "GetResults", (["in"], POINTER(POINTER(Items))))]

def dialog(kind, name=""):
    saves = kind in ("save", "quiet"); d = CreateObject(GUID(SAVE if saves else OPEN), interface=Dialog if saves else Opens); o = w.DWORD(); d.GetOptions(byref(o)); o = o.value | 0x02000000        # and leave no trace in the list of recent files
    d.SetOptions(o & ~2 if kind == "quiet" else o | dict(many=0x200, folder=0x20).get(kind, 0))
    if kind != "folder": d.SetFileTypes(3, (Kind * 3)(*(NAMES if saves else NAMES[::-1]))); d.SetFileTypeIndex(1)
    if saves: d.SetDefaultExtension("txt"); d.SetFileName(name or "Untitled")
    at, made, all_ = POINTER(Item)(), POINTER(Item)(), POINTER(Items)(); windll.shell32.SHCreateItemFromParsingName(c_wchar_p(HERE), None, byref(Item._iid_), byref(at)); d.SetFolder(at); d.Show(ROOT)
    if saves: d.GetResult(byref(made)); return [made.GetDisplayName(0x80058000)]
    d.GetResults(byref(all_)); return [all_.GetItemAt(i).GetDisplayName(0x80058000) for i in range(all_.GetCount())]
def old():
    try: name, _, _ = g.GetOpenFileNameW(hwndOwner=ROOT, InitialDir=HERE, Filter="All files\0*.*\0", Flags=0x02000000 | 0x80000 | 0x8 | 0x1000)
    except g.error as e: raise OSError(str(e))
    return [name]
def show(kind, name=""):
    out(opened=kind)
    try: paths = old() if kind == "old" else dialog(kind, name)
    except (comtypes.COMError, OSError) as e: return out(kind=kind, paths=[], why=str(e)[:90])
    if kind in ("save", "quiet"): Path(paths[0]).write_text("the new letter", "utf-8"); g.SetWindowText(ROOT, os.path.basename(paths[0]) + " - Practice")
    out(kind=kind, paths=paths)
MENU, todo = (("&Open...\tCtrl+O", "open"), ("Attach &files...", "many"), ("&Save", ""), ("Save &As...", "save"), ("&Choose a folder...", "folder")), queue.Queue()
def listen():
    for line in sys.stdin: todo.put(line.strip().partition(" ")[::2]); g.PostMessage(ROOT, k.WM_APP, 0, 0)
    os._exit(0)
def command(h, m, a, b):
    n = (a & 0xFFFF) - 100
    if 0 <= n < len(MENU) and MENU[n][1]: show(MENU[n][1])
    return 0
bar, file = g.CreateMenu(), g.CreatePopupMenu(); [g.AppendMenu(file, k.MF_STRING, 100 + i, label) for i, (label, _) in enumerate(MENU)]; g.AppendMenu(bar, k.MF_POPUP, file, "&File")
c = g.WNDCLASS(); c.lpszClassName, c.hbrBackground, c.lpfnWndProc = "PracticeLetter", 6, {k.WM_COMMAND: command, k.WM_APP: lambda *a: show(*todo.get()) or 0, k.WM_DESTROY: lambda *a: g.PostQuitMessage(0) or 0}
ROOT = g.CreateWindow(g.RegisterClass(c), "Letter - Practice", k.WS_OVERLAPPEDWINDOW | k.WS_VISIBLE, 80, 80, 500, 300, 0, bar, 0, None); g.CreateWindow("Static", "Practice letter", k.WS_CHILD | k.WS_VISIBLE, 20, 20, 200, 30, ROOT, 0, 0, None)
threading.Thread(target=listen, daemon=True).start(); out(ready=ROOT, pid=os.getpid()); g.PumpMessages()
