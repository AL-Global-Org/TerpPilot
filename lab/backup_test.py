"""backup.py, copies.py, scheduler.py: backups by Windows' own scheduler. Practice folders, and a folder of its own in the scheduler that is gone afterwards. No window, no model, no sound.

    python lab/backup_test.py [part ...]      parts: words files plan windows app closed wake
"""
import ctypes, datetime as dt, hashlib, json, os, random, shutil, stat, subprocess, sys, tempfile, threading, time
from pathlib import Path
from types import SimpleNamespace as Fake
os.environ["TERPPILOT_LAB"] = f"{os.environ.get('TERPPILOT_LAB') or 'lab'} backup {os.getpid()}"          # two runs at once never see each other's tasks
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]; sys.stdout.reconfigure(encoding="utf-8")
import backup, copies, host, pilot, pc, reflex, scheduler, undo
from pc import Trouble
backup.Backup.is_there = lambda s: True          # or it depends on somebody who moves the mouse

OUT, good, PARTS = Path(os.path.realpath(tempfile.mkdtemp(prefix="backup-", dir=os.environ.get("TERPPILOT_OUT") or None))), [], set(sys.argv[1:])
def check(name, ok, more=""): print(("ok    " if ok else "FAIL  ") + name + (f"   {more}" if more != "" and not ok else ""), flush=True); good.append(bool(ok))
def until(test, wait=30):
    end = time.time() + wait
    while not (r := test()) and time.time() < end: time.sleep(.05)
    return r
def refuses(f, says, kind=Trouble):
    try: f()
    except kind as e: return says in str(e) or print("   it said:", e)
def put(path, data=b"x", age=86400): path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data); t = time.time() - age; os.utime(path, (t, t)); return path
def tree(top): return {str(p.relative_to(top)): hashlib.md5(p.read_bytes()).hexdigest() for p in Path(top).rglob("*") if p.is_file()}
def plan(src, to, **more): return dict(dict(id=1, what="Documents", where=str(to), root=str(to), below="", drive=[(copies.volume(str(to)) or [0])[0], ""], bell=False, days=[6], at="19:00", **{"from": [[str(src), "Documents"]]}), **more)


class Host(host.Host):
    """The real way from his words to the step. He answers only here."""
    def __init__(s, data, places):
        s.L = Fake(past=undo.Past(), report="", check=lambda: None); s.yes, s.cards, s.spoke, s.notes, s.said_, s.addons, s.failed, s.seen, s.data, s.meanwhile = True, [], [], [], "", {}, {}, {}, Path(data), None; s.data.mkdir(parents=True, exist_ok=True)
        s.desktop = Fake(only=set(), numbers={}, front=None)
        def where(name):
            if name.casefold() in places: return places[name.casefold()]
            if os.path.isdir(name): return [Path(name)]
            raise Trouble(f"I do not know a folder {name!r}")
        s.addons["system"] = Fake(files=Fake(places=places, where=where), PROMPT="", DO=set(), quick=lambda t, w: None, around=lambda: "", stop=lambda: None, close=lambda: None, save=lambda: None, clip=Fake(past=[]), pulse=Fake(forget=lambda t: None), found=[], every=[], kept=dict(layouts={}, done=[]))
    terppilot, said, engaged = property(lambda s: s.L), property(lambda s: s.said_), False
    def approve(s, what, item="", many=()): s.cards.append((what, item)); s.meanwhile and s.meanwhile(); return s.yes
    def say(s, text, exact=False): s.spoke.append(text)
    def push(s, **m): s.notes.append(m)
    def log(s, *a, **k): print("     log", a, k) if a[0] == "note" else None
    def bell(s, kind): return None
    def ask(s, said, **step):
        s.said_, s.L.report = said, ""; step = step and dict(step, do="backup") or s.quick(said, None); assert step and step["do"] == "backup", (said, step)
        return s.addons["backup"].serve(step, None)
    def back(s): d = s.L.past.done[-1]; s.L.past.drop(d); return d.back()


class List:
    """Windows' scheduler, written down."""
    def __init__(s): s.rows, s.ran, s.broken = {}, [], ""
    def put(s, id, text):
        if s.broken == "put": raise OSError("Windows' scheduler said 0x80070005")
        s.rows[str(id)] = dict(on=True, next=dt.datetime.now() + dt.timedelta(1), last=None, running=False, trouble="", text=text)
    def list(s): return {} if s.broken == "forgets" else dict(s.rows)
    def drop(s, id): s.rows.pop(str(id), None)
    def run(s, id): s.ran.append(str(id)); return str(id) in s.rows


def rig(name, windows=None, start=True):
    top = OUT / name; places = {n: [top / n.capitalize()] for n in ("documents", "pictures", "recordings", "desktop")}; [p[0].mkdir(parents=True, exist_ok=True) for p in places.values()]; (top / "drive").mkdir(exist_ok=True)
    h = Host(top / "data", places); b = h.addons["backup"] = backup.Backup(h, windows or List(), wait=0 if start else 9999); return h, b, top


def words():
    h, b, top = rig("words", start=False); at = lambda t, *d: dict(at=t, days=list(d)); sun, every = [6], range(7); tomorrow = (dt.date.today() + dt.timedelta(1)).isoformat()
    SAID = {"Back up my Documents to the external drive every Sunday at 8 pm.": dict(what="my documents", to="the external drive", **at("20:00", 6)), "Please back up my pictures to U: every night": dict(what="my pictures", to="u", **at("22:00", *every)),
            "every Friday back up my documents and pictures to drive E": dict(what="my documents and pictures", to="drive e", **at("19:00", 4)), "copy new recordings to U: every evening": dict(what="new recordings", to="u", **at("19:00", *every)),
            "backup my photos to the usb stick weekly": dict(what="my photos", to="the usb stick", **at("19:00", *sun)), "back up everything to E on weekdays at half past six": dict(what="everything", to="e", **at("18:30", 0, 1, 2, 3, 4)),
            "back up my documents to the external drive tomorrow at 9": dict(what="my documents", to="the external drive", at="09:00", on=tomorrow), "Back up my documents to the external drive": dict(what="my documents", to="the external drive"),
            "make a backup of my desktop every monday and thursday at 18:00": dict(what="my desktop", **at("18:00", 0, 3)), "what backups do I have?": dict(act="list"), "did my backup work?": dict(act="list"), "list my scheduled jobs": dict(act="list", jobs=True)}
    got = {x: h.quick(x, None) for x in SAID}; bad = {x: got[x] for x, want in SAID.items() if got[x] != dict(want, do="backup")}; check(f"{len(SAID)} ways to ask are understood without a model", not bad, bad)
    OTHER = ["back up", "back up a little", "go back up", "back it up", "back up the video", "back up this document", "copy my pictures to E", "copy this", "copy that to my notes every time", "stop that job", "cancel my backup", "run it now", "what's scheduled", "back up my documents every hour to e", "scroll back up", "back up this page", "stop backing up", "is my inbox full", "copy the address to the form", "back up my documents to Dropbox every sunday", r"back up C:\Work to E:\folder every sunday"]
    bad = {x: s for x in OTHER if (s := h.quick(x, None))}; check("what is something else, or needs a brain, stays that", not bad, bad)
    t = time.perf_counter(); [b.quick(reflex.plain(x), None) for x in [*SAID, *OTHER] * 20]; ms = 1000 * (time.perf_counter() - t) / 20 / len([*SAID, *OTHER]); check("under 1 ms per request", ms < 1, ms); print(f"     {ms:.2f} ms")
    h.said_ = "sichere bitte jeden Sonntag meine Dokumente, als Backup"; more = b.around(); h.said_ = "open Hacker News"; check("the brain hears more about the step only when it is about that", "external drive" in more and b.around() == "", more)


def r_(i): return 1000 + 997 * i


def files():
    src, to = OUT / "f/src", OUT / "f/to"; to.mkdir(parents=True); r = random.Random(3)
    for i in range(200): put(src / f"{('a', 'b/c', 'Übung 数')[i % 3]}/file {i}.bin", r.randbytes(5000 + i))
    deep = src / "/".join(["a long folder name " * 3] * 6); os.makedirs(copies.long(str(deep))); open(copies.long(str(deep / "deep.txt")), "wb").write(b"deep"); open(copies.long(str(src)) + "\\ends in a dot.", "wb").write(b"dot")
    put(src / "locked.txt", b"locked"); put(src / "ro.txt", b"one").chmod(stat.S_IREAD); put(src / "desktop.ini"); put(src / "~$letter.docx"); subprocess.run(["cmd", "/c", "mklink", "/J", str(src / "loop"), str(src)], capture_output=True, creationflags=0x08000000)
    put(to / "Documents/his own.txt", b"his", 0); put(to / "other.txt", b"other"); cloud = put(src / "cloud.txt", b"far away"); ctypes.windll.kernel32.SetFileAttributesW(str(cloud), 0x1000)
    held = ctypes.windll.kernel32; held.CreateFileW.restype = ctypes.c_void_p; h = held.CreateFileW(str(src / "locked.txt"), 0xC0000000, 0, None, 3, 0, None); p = plan(src, to); got = copies.run(p); held.CloseHandle(ctypes.c_void_p(h))
    count = 200 + 3; same = lambda: all((to / "Documents" / x).read_bytes() == (src / x).read_bytes() for i in range(200) for x in [f"{('a', 'b/c', 'Übung 数')[i % 3]}/file {i}.bin"])
    check("every file is there byte for byte, also with a long path, other letters and a dot at the end", got["new"] == count and same() and open(copies.long(str(to / "Documents" / deep.relative_to(src) / "deep.txt")), "rb").read() == b"deep" and os.path.exists(copies.long(str(to / "Documents")) + "\\ends in a dot."), got)
    check("one that is open, and one that is only in the cloud: said, not hidden", got["missing"] == 1 and got["left"][0][0].endswith("locked.txt") and "has it open" in got["left"][0][1] and got["cloud"] == 1, got)
    check("a link in a circle and the marks of other programs are left out", not (to / "Documents/loop").exists() and not (to / "Documents/~$letter.docx").exists() and not (to / copies.part(p)).exists())
    ctypes.windll.kernel32.SetFileAttributesW(str(cloud), 0x80); again = copies.run(p); check("the second run copies only what was missing", (again["new"], again["changed"], again["same"], again["missing"]) == (2, 0, count, 0), again)
    (src / "a/file 0.bin").write_bytes(b"new text"); (src / "ro.txt").chmod(stat.S_IWRITE); put(src / "ro.txt", b"two!", 50).chmod(stat.S_IREAD); (src / "a/file 3.bin").unlink(); put(to / "Documents/a/file 6.bin", b"he worked on the copy", -60); was = tree(to); got = copies.run(p); now = tree(to)
    check("changed files are brought up to date, and the version before is kept", got["changed"] == 2 and (to / "Documents/a/file 0.bin").read_bytes() == b"new text" and now[os.path.join(copies.EARLIER, "Documents", "a", "file 0.bin")] == was["Documents\\a\\file 0.bin"] and (to / copies.EARLIER / "Documents/ro.txt").read_bytes() == b"one", got)
    check("nothing is ever deleted there: his own files, the copy of a deleted one, and a copy he worked on", got["newer"] == 1 and all(now[x] == was[x] for x in ("Documents\\his own.txt", "other.txt", "Documents\\a\\file 3.bin", "Documents\\a\\file 6.bin")) and not set(was.values()) - set(now.values()), set(was) - set(now))
    (src / "ro.txt").chmod(stat.S_IWRITE); put(src / "ro.txt", b"three", 20); put(to / copies.part(p), b"half a file from a run that broke off").chmod(stat.S_IREAD); got = copies.run(p); check("read-only copies and a left-over half file are no obstacle", got["changed"] == 1 and got["missing"] == 0 and (to / "Documents/ro.txt").read_bytes() == b"three" and not (to / copies.part(p)).exists(), got)
    a, b = put(src / "hour.txt", b"one"), to / "Documents/hour.txt"; copies.run(p); a.write_bytes(b"two"); os.utime(a, (t := int(time.time()) - 86401 | 1, t)); os.utime(b, (t - 3600, t - 3600)); got = copies.run(p); check("changed exactly an hour later, with the same size: still brought up to date", b.read_bytes() == b"two", got)
    n = tree(to); check("another drive with the same letter gets nothing", refuses(lambda: copies.run(plan(src, to, drive=[12345, "Elements"], where="Elements (E:)")), "Elements (E:) was not connected", copies.Away) and tree(to) == n)
    check("a folder that is gone is not made anew somewhere", refuses(lambda: copies.run(plan(src, to / "gone")), "was not there", copies.Away) and not (to / "gone").exists()); check("and the folder to back up that is gone is said", refuses(lambda: copies.run(plan(OUT / "nowhere", to)), "folder to back up was not there", copies.Away))
    real, copies.shutil = copies.shutil, Fake(disk_usage=lambda d: Fake(free=1000)); got = copies.run(p); copies.shutil = real; check("a full drive is no trouble while there is nothing to copy", got["new"] == got["changed"] == 0, got)
    put(src / "big.bin", bytes(9000)); real, copies.shutil = copies.shutil, Fake(disk_usage=lambda d: Fake(free=(64 << 20) + 5000)); full = refuses(lambda: copies.run(p), "not enough room", copies.Away); copies.shutil = real; check("too little room: said before anything is copied", full and not (to / "Documents/big.bin").exists())
    real, seen = copies.copy, []
    def fails(*a): seen.append(a); raise ctypes.WinError(112)
    put(src / "big 2.bin", bytes(9000)); copies.copy = fails; full = refuses(lambda: copies.run(p), "was full after 0 of 2 files", copies.Away); copies.copy = real; check("full in the middle: it ends there, and says how far it came", full and len(seen) == 1, seen)
    f = OUT / "f/7.json"; f.write_text(json.dumps(plan(src, to / "gone")), "utf-8"); code = copies.main(str(f)); r = json.loads((OUT / "f/7.result.json").read_text("utf-8")); check("a run that failed writes down why", code == 2 and r["ended"] and "was not there" in r["trouble"], r)
    stay = ctypes.windll.kernel32.SetThreadExecutionState; stay(0x80000000); copies.main(str(f)); was = stay(0x80000000) & 0xFFFFFFFF; check("the PC does not go to sleep while it copies", was == 0x80000001, hex(was))
    far = put(OUT / "cloud/src/a.txt").parent; (OUT / "cloud/to").mkdir(); ctypes.windll.kernel32.SetFileAttributesW(str(far / "a.txt"), 0x1000); check("nothing but files that are only in the cloud: that is no good backup", refuses(lambda: copies.run(plan(far, OUT / "cloud/to")), "only in the cloud", copies.Away))
    two = {"from": [[str(far), "Documents"], [str(OUT / "nowhere"), "Pictures"]]}; got = copies.run(plan(far, OUT / "cloud/to", **two)); check("and with a folder that is gone as well, both are said", got["cloud"] == 1 and got["missing"] == 1 and "was not there" in got["left"][0][1], got)
    one, away, films = (put(OUT / "links" / x).parent for x in ("src/a.txt", "D/b.txt", "Films/c.txt")); (OUT / "links/to").mkdir(); two = {"from": [[str(one), "Documents"], [str(films), "Films"]]}; LINKS = {"Work": away, "My Music": away, "loop": one, "Films": films}
    for name, where in LINKS.items(): subprocess.run(["cmd", "/c", "mklink", "/J", str(one / name), str(where)], capture_output=True, creationflags=0x08000000)
    ctypes.windll.kernel32.SetFileAttributesW(str(one / "My Music"), 6); got = copies.run(plan(one, OUT / "links/to", **two)); said = backup.Backup.words(dict(what="Documents"), dict(got, began=time.time())); real = os.path.realpath
    def broken(path): raise ctypes.WinError(1231)
    os.path.realpath = broken; off = copies.run(plan(one, OUT / "links/to", **two)); os.path.realpath = real; [os.rmdir(one / x) for x in LINKS]
    check("a link to another place: left out, and said. Not Windows' own ones, nor one to what is copied anyway", got["links"] == 1 and got["new"] == 2 and "1 link in it leads somewhere else" in said, (got, said)); check("a link into a network that is not there does not end the backup", off["same"] == 2 and off["missing"] == 0, off)
    one = OUT / "f/at once"; (one / "to").mkdir(parents=True); want = {f"{n}/{i}.bin": put(one / n / f"{i}.bin", bytes([k]) * r_(i)).read_bytes() for k, n in enumerate(("Documents", "Pictures")) for i in range(150)}         # two plans, due at the same hour for the same drive
    for k, n in enumerate(("Documents", "Pictures")): (one / f"{k}.json").write_text(json.dumps(plan(one / n, one / "to", id=k + 1, **{"from": [[str(one / n), n]]})), "utf-8")
    ran = [subprocess.Popen([sys.executable, copies.__file__, str(one / f"{k}.json")]) for k in (0, 1)]; codes = [x.wait(60) for x in ran]; got = {x: (one / "to" / x).read_bytes() if (one / "to" / x).is_file() else None for x in want}
    check("two backups at the same moment to one drive: every file whole, and its own", codes == [0, 0] and got == want, (codes, sum(got[x] != want[x] for x in want)))


def plans():
    h, b, top = rig("plan", start=False); W = b.tasks; docs, to = str(top / "Documents"), str(top / "drive"); put(top / "Documents/a.txt"); step = dict(what="documents", to=to, days=["sun"], at="20:00")
    h.yes = False; no = refuses(lambda: h.ask("back up my documents", **step), "said no", pilot.No); what, item = h.cards[-1]
    check("the question says what, where to and when, and a no sets nothing up", no and what == f"Back up Documents to {to}, every Sunday at 8 PM" and to in item and "Nothing you have there is deleted" in item and "while TerpPilot is closed" in item and "same disk" in item and not W.rows and not list(top.rglob("*.json")), (what, item)); h.yes = True
    said = h.ask("back up my documents", **step); text = W.rows["1"]["text"]; check("a yes: it is on Windows' list, and he hears since when", "Done. Documents will be backed up every Sunday at 8 PM, the first time tomorrow" in said and "<Sunday/>" in text and "T20:00:00" in text and "copies.py" in text and "<StartWhenAvailable>true" in text and b.plans["1"]["from"] == [[docs, "Documents"]], (said, text))
    said = h.ask("back up my documents", **dict(step, days=["fri"])); check("the same with another day takes its place, and the question says so", "Until now it was every Sunday at 8 PM" in h.cards[-1][1] and len(W.rows) == 1 and "<Friday/>" in W.rows["1"]["text"], h.cards[-1]); h.back(); check("undo brings the old day back", "<Sunday/>" in W.rows["1"]["text"] and b.plans["1"]["days"] == [6])
    h.ask("and pictures", what="pictures", to=to, days="daily"); check("which one? is asked", refuses(lambda: h.ask("Stop my backup"), "which one", pilot.Unsure)); said = h.ask("What backups do I have?"); check("all of them are listed", "Documents to" in said and "Pictures to" in said and "every day at 7 PM" in said, said)
    n = len(h.cards); h.yes = False; h.ask("stop backing up my pictures"); check("stopping one asks, and a no keeps it", len(h.cards) == n + 1 and len(W.rows) == 2 and "Stop backing up Pictures" in h.cards[-1][0], h.cards[-1]); h.yes = True; h.ask("stop backing up my pictures"); check("a yes takes it off Windows' list", list(W.rows) == ["1"] and list(b.plans) == ["1"]); h.back(); check("and undo puts it back", set(W.rows) == {"1", "2"})
    twin = put(top / "Work/Documents/a.txt", b"work").parent; h.ask("and these", what=str(twin), to=to, days="daily"); check("two folders of one name, from two plans, do not end up in one, and the question says which is meant", b.plans[max(b.plans)]["from"] == [[str(twin), "Documents 2"]] and f"From {twin}" in h.cards[-1][1] and "From " not in h.cards[0][1], (b.plans, h.cards[-1])); b.drop(dict(what="work"))
    n = len(h.cards); h.ask("run the documents backup now"); h.ask("back up my documents"); check("one that is set up runs at once when he says so", W.ran == ["1", "1"] and len(h.cards) == n, W.ran)
    check("stop all my backups", (h.ask("stop all my backups"), not W.rows and not b.plans)[1])
    for broken in ("put", "forgets"): W.broken = broken; check(f"Windows does not take it ({broken}): said, and nothing half is left", refuses(lambda: h.ask("back up my documents", **step), "scheduler") and not b.plans and not list((top / "data/backups").glob("*.json")))
    W.broken = ""; W.rows.clear(); n = len(h.cards)
    for says, more in (("in one another", dict(to=docs + "\\in it")), ("in one another", dict(what=[to], to=str(top))), ("no folder", dict(to=str(top / "nowhere"))), ("belongs to Windows", dict(to=os.environ["SystemRoot"])), ("more than a backup of files", dict(what="C:\\")), ("days of the week", dict(every=60, at=None, days=None)), ("days of the week", dict(days=["someday"])), ("already over", dict(days=None, on="2020-01-01")), ("not a date", dict(days=None, on="soon")), ("a time, such as", dict(at="25:00")), ("do not know a folder", dict(what="taxes"))):
        if more.get("to") == docs + "\\in it": (Path(docs) / "in it").mkdir()
        check(f"refused before he is asked: {says}", refuses(lambda: h.ask("back up my documents", **dict(step, **more)), says))
    check("and none of these asked him", len(h.cards) == n); real, backup.outside = backup.outside, lambda: []; check("no external drive: he is told to plug it in", refuses(lambda: h.ask("back up my documents to the external drive every sunday"), "no external drive. Plug it in"))
    backup.outside = lambda: [("E", "Elements"), ("F", "")]; check("two of them: which one", refuses(lambda: h.ask("back up my documents to the external drive every sunday"), "Elements (E:) and one without a name (F:)")); backup.outside = real; check("the drives of this PC are read without rights", isinstance(backup.outside(), list) and backup.disk(os.environ["SystemDrive"][0]) and b.target("c drive")[1][0])
    # what he hears
    h.ask("back up my documents", **step); p = b.plans["1"]; res = top / "data/backups/1.result.json"; now = time.time(); row = dict(began=now - 5, new=0, changed=0, same=3, newer=0, cloud=0, bytes=0, left=[], missing=0, ended=now - 4)
    def run(windows=False, **r): h.spoke.clear(); h.notes.clear(); copies.write(res, r) if r else None; b.look(windows); b.look(windows); return h.spoke
    check("one that worked is a quiet note, once", run(**dict(row, new=212, bytes=5 << 20)) == [] and len(h.notes) == 1 and "copied 212 files, 5 MB" in h.notes[0]["text"], h.notes)
    s = run(**dict(row, ended=now - 3, trouble="Elements (E:) was not connected")); check("one that failed is said aloud, once, with the last good one", len(s) == 1 and "did not work: Elements (E:) was not connected. The last good one was today" in s[0], s)
    h.ask("back up my documents", **dict(step, days=["fri"])); h.spoke.clear(); b.look(); check("he changes only the day: the old failure is not told again", not h.spoke and b.plans["1"]["days"] == [4], h.spoke); p = b.plans["1"]
    s = run(**dict(row, ended=now - 2, new=3, missing=4, left=[["C:\\x\\a.pst", "another program has it open"]] * 4)); check("half of one too, with which files and why", len(s) == 1 and "but 4 files could not be copied: a.pst, another program has it open; a.pst" in s[0] and "and 2 more" in s[0], s)
    s = run(**dict(began=now - 900, pid=os.getpid())); check("one that broke off, although its number belongs to another program by now", len(s) == 1 and "broke off" in s[0], s); W.rows["1"]["last"] = dt.datetime.now() + dt.timedelta(minutes=-2); p["made"] = now - 9000; W.rows["1"]["trouble"] = "the program for it is gone"
    s = run(True); check("Windows started it and nothing came of it: said, once", len(s) == 1 and "nothing came of it: the program for it is gone" in s[0], s); W.rows["1"]["on"] = False; s = run(True); check("somebody switched it off in Windows' scheduler", len(s) == 1 and "switched off in Windows' scheduler" in s[0], s)
    W.rows.clear(); check("and the list says it as well", "gone from Windows' scheduler" in h.ask("what backups do I have")); (top / "data/backups/9.json").write_text("{", "utf-8"); h2 = Host(top / "data", {}); b2 = backup.Backup(h2, W, wait=9999); check("a damaged plan does not take the others with it", list(b2.plans) == ["1"], b2.plans)
    n = len(b.plans); h.ask("once", what="pictures", to=to); h.ask("once more", what="pictures", to=to); check("one that did not work the first time is not listed twice", len(b.plans) == n + 1, b.plans)
    b.forget(); check("delete everything: the plans go from Windows' list", not W.rows and not b.plans)
    h, b, top = rig("names", start=False); to = top / "drive"; ran = lambda b, top: (time.sleep(.05), copies.main(str(top / "data/backups/1.json")), b.look())
    for x, age in (("Oak", 100), ("Elm", 5000)): h.ask("back up these", what=str(put(top / x / "Invoices/1.txt", x.encode(), age).parent), to=str(to)); ran(b, top)
    got = {str(p.relative_to(to)): p.read_bytes() for p in to.rglob("*.txt")}; check("two folders of one name, the second when the first backup is long over: still not in one", not b.plans and got == {"Invoices\\1.txt": b"Oak", "Invoices 2\\1.txt": b"Elm"}, (got, h.spoke))
    h, b, top = rig("ahead", start=False); put(top / "Documents/a.txt"); h.ask("back up my documents", what="documents", to=str(top / "drive"), on=(dt.date.today() + dt.timedelta(3)).isoformat(), at="20:00"); h.ask("run the backup now", act="now", what=""); ran(b, top)
    check("one for a later day still stands on Windows' list after it ran now as well", list(b.plans) == list(b.tasks.rows) == ["1"], (b.plans, h.spoke)); [p.update(on=dt.date.today().isoformat(), at="00:00") for p in b.plans.values()]; ran(b, top); check("and it goes when its day is over", not b.plans and not b.tasks.rows, b.plans)
    h, b, top = rig("call", start=False); kept = []; h.addons["meetings"] = Fake(hold=lambda text, exact=False, of=None: kept.append(text) or text); b.tell("The backup of Documents did not work.", True); check("in his video call it is written and kept, not said", len(kept) == 1 and not h.spoke, (kept, h.spoke))
    h, b, top = rig("away", start=False); off = []; h.ask("back up my documents", what="documents", to=str(top / "drive"), days="daily"); b.bell = Fake(keep=off.append); copies.write(top / "data/backups/1.result.json", dict(began=time.time() - 5, ended=time.time(), trouble="the drive was full")); b.is_there = lambda: False; b.look()
    check("nobody there: it is not told to an empty room, and Windows' notification stays", not h.spoke and not off, h.spoke); b.is_there = lambda: True; b.look(); b.look(); check("he is back: told, once", len(h.spoke) == 1 and off == [{}], h.spoke)
    h, b, top = rig("nobody", start=False); asked = []; b.look, b.wait, b.stir = asked.append, 0, Fake(wait=lambda s: b.over.set(), clear=lambda: None, set=lambda: None)
    for here in (False, True): b.is_there = lambda: here; b.over.clear(); b.loop()
    check("what Windows' list has to tell waits for him, too", asked == [False, True], asked)
    h, b, top = rig("network", start=False); nas = r"\\nas\home\backup"; b.target = lambda to: (nas, [1, ""], nas); h.ask("back up my documents", what="documents", to=nas, days="daily"); check("a folder in the network: each PC has one of its own in it", b.plans["1"]["below"].startswith("Backup of ") and "Backup of " in h.cards[-1][1], h.cards[-1])


def windows():
    """The whole way with Windows' real scheduler: set up, run by Windows, found again at the next start."""
    r = random.Random(5); W = scheduler.Tasks(OUT / "windows/data", "Backup"); h, b, top = rig("windows", W); to = top / "drive"; [put(top / f"Documents/{'sub/' * (i % 3)}{i}.bin", r.randbytes(20_000)) for i in range(300)]; put(to / "Documents/planted.txt", b"his")
    try:
        said = h.ask("back up my documents every sunday", what="documents", to=str(to), days=["sun"], at="20:00"); row = W.list().get("1"); check("it stands in Windows' scheduler, for the next Sunday at eight", row and row["on"] and row["next"].weekday() == 6 and row["next"].hour == 20 and "the first time" in said, (said, row))
        t = time.time(); print("    ", h.ask("run it now")); s = until(lambda: h.spoke); took = time.time() - t; check("Windows runs it, and he hears when it is done", s and "copied 300 files, 6 MB" in s[0], s); print(f"     told after {took:.1f} s")
        a, z = tree(top / "Documents"), tree(to / "Documents"); check("all 300 are there by hash, and the planted file is still there", all(z.get(x) == v for x, v in a.items()) and (to / "Documents/planted.txt").read_bytes() == b"his", len(z))
        b.close(); to.rename(top / "unplugged"); W.run(1); res = top / "data/backups/1.result.json"; bad = until(lambda: json.loads(res.read_text("utf-8")).get("trouble")); check("with the program closed and the drive gone it still runs, and writes down why it failed", bad and "was not there" in bad, bad)
        h2 = Host(top / "data", {}); b2 = h2.addons["backup"] = backup.Backup(h2, W, wait=0); s = until(lambda: h2.spoke); check("the next start tells it, with the last good one", s and "did not work" in s[0] and "The last good one was today" in s[0], s); time.sleep(.2); b2.close()
        h3 = Host(top / "data", {}); b3 = h3.addons["backup"] = backup.Backup(h3, W, wait=0); time.sleep(.5); check("and the one after that does not say it again", not h3.spoke, h3.spoke); (top / "unplugged").rename(to)
        said = h3.ask("When was my last backup?"); check("he can ask", "did not work" in said and "The next one is" in said, said); h3.ask("cancel my backup"); check("cancelled by voice: gone from Windows' scheduler, the copies stay", not W.list() and len(tree(to / "Documents")) == 301); b3.close()
        h4 = Host(top / "data", {"documents": [top / "Documents"]}); b4 = h4.addons["backup"] = backup.Backup(h4, W, wait=0); put(top / "Documents/late.txt", b"late"); h4.ask("back up my documents", what="documents", to=str(to)); s = until(lambda: h4.spoke); check("once, now: the question says so, it runs, and leaves nothing behind", "once, now" in h4.cards[-1][0] and s and "copied 1 file" in s[0] and until(lambda: not W.list(), 5) is True and not b4.plans, (h4.cards, s)); b4.close()
    finally: [W.drop(i) for i in list(W.list())]
    code = subprocess.run(["schtasks", "/query", "/tn", "\\" + W.folder + "\\"], capture_output=True, creationflags=0x08000000).returncode; check("nothing of this test is left in the scheduler, not even the folder", code != 0, code)


def app_():
    """The app itself: his words, the planner with a scripted brain, the card, his click, Windows, the answer."""
    import soak_test as S
    S.how(); S.parts.NOW = S.parts.read("none"); S.parts.NOW["voice"]["use"], S.parts.NOW["ears"]["use"], S.parts.NOW["addons"]["use"] = "none", "off", ["backup"]; top = OUT / "app"; docs, to = top / "Documents", top / "drive"; put(docs / "a.txt", b"a"); to.mkdir()
    s = S.app.Session(S.push, set(), OUT / "app/data/calls"); s.desktop.current = lambda: None; b = s.host.addons.get("backup")
    try:
        check("the app loads it", isinstance(b, backup.Backup), s.host.failed); s.host.addons["system"] = Host(top / "x", {"documents": [docs]}).addons["system"]; step = [dict(do="backup", what="documents", to=str(to), days=["sun"], at="20:00"), dict(do="done", say="All backed up.")]
        for yes in (False, True):
            S.how(steps=step); S.seen.clear(); r = S.later(s, "Keep a safe copy of my papers over there, once a week"); card = S.until(lambda: next((m for m in S.seen if m["t"] == "hold"), None)); check("the card names what, where and when, and nothing is set up yet", card and card["what"] == f"Back up Documents to {to}, every Sunday at 8 PM" and str(to) in card["item"] and not b.tasks.list(), card)
            s.answer(yes, "click"); r = r(20); check("yes: he hears what Windows has, not what the brain expected" if yes else "no: nothing", r and (r[1].startswith("Done. Documents will be backed up every Sunday at 8 PM") and list(b.tasks.list()) == ["1"] if yes else not b.tasks.list() and "backed up" not in r[1]), r)
        S.how(); r = S.ask(s, "What backups do I have?"); check("the list, without a model", r[1].startswith("Documents to ") and "The first one is" in r[1], r)
        r = S.ask(s, "run the backup now"); t = S.until(lambda: next((m["text"] for m in S.seen if m["t"] == "saying" and "copied" in m.get("text", "")), None), 30); check("run now, by Windows, and told", "has started" in r[1] and t and "copied 1 file" in t and (to / "Documents/a.txt").read_bytes() == b"a", (r, t))
        S.seen.clear(); r = S.later(s, "stop my backup"); S.until(lambda: any(m["t"] == "hold" for m in S.seen)); s.answer(True, "click"); r = r(20); check("stop my backup: asked, and gone", r and r[1].startswith("Done. No more backups") and not b.tasks.list(), r)
        r = S.later(s, "undo that")(20); check("undo that: back in Windows' scheduler", list(b.tasks.list()) == ["1"] and "as before" in r[1], r)
        S.seen.clear(); r = S.later(s, "Delete everything you have on me"); card = S.until(lambda: next((m for m in S.seen if m["t"] == "hold"), None)); s.answer(True, "click"); r = r(20); check("delete everything: the question names the backups, and they stop", card and "backups" in card["item"] and r and r[1].startswith("Done") and not b.tasks.list() and not list((OUT / "app/data").rglob("backups/*")) and (to / "Documents/a.txt").exists(), (card, r))
    finally: [b.tasks.drop(i) for i in list(b.tasks.list())]; s.close(); shutil.rmtree(S.OUT, ignore_errors=True)


def closed():
    """Something planned "even when you're closed": Windows starts the program shortly before."""
    import habits, socket
    there = OUT / "installed"; there.mkdir(); free = socket.create_server(("127.0.0.1", 0)); port = free.getsockname()[1]; free.close(); source = Path(scheduler.__file__).read_text("utf-8")         # a copy, with a port nothing listens on, that has a program of its own to start
    (there / "scheduler.py").write_text(source.replace("PORT = Path(__file__).resolve().parent, 47615", f"PORT = Path(__file__).resolve().parent, {port}"), "utf-8"); (there / "start.py").write_text("open('started', 'a').write('1')", "utf-8"); scheduler.__file__, was = str(there / "scheduler.py"), scheduler.__file__
    h = Host(OUT / "closed", {}); x = habits.Habits(h); W, S = x.starter, lambda: x.state["schedules"]; day = dict(act="schedule", request="open my calendar", at="09:00", days="weekdays")
    def ask(said, **step): h.said_ = said; return x.serve(dict(do="habit", **step), None)
    xml = lambda id: subprocess.run(["schtasks", "/query", "/xml", "/tn", f"\\{W.folder}\\{W.name(id)}"], capture_output=True, text=True, creationflags=0x08000000).stdout
    try:
        ask("every weekday at nine open my calendar", **day); time.sleep(.3); check("without those words Windows' scheduler hears of nothing, and nobody is asked", not W.list() and not h.cards)
        SAYS = "every weekday at nine open my calendar, even when you're closed"; h.yes = False; check("a no: nothing changes", refuses(lambda: ask(SAYS, **day), "nothing is scheduled", pilot.No) and not W.list() and len(S()) == 1 and "every weekday" not in h.spoke, h.cards)
        h.yes = True; said = ask(SAYS, **day); what, item = h.cards[-1]; id = str(S()[0]["id"]); row = W.list().get(id); text = xml(id)
        check("a yes that names what and when", "start TerpPilot by itself" in what and "weekdays at 9:00 AM" in what and item == "open my calendar" and "Windows starts me two minutes before" in said, (what, item, said))
        check("one task, two minutes early, Monday to Friday, in place of the one from before", len(S()) == 1 and list(W.list()) == [id] and (row["next"].hour, row["next"].minute) == (8, 58) and "<Monday" in text and "<Friday" in text and "<Saturday" not in text and "scheduler.py" in text and "wake" in text, text)
        W.run(id); check("Windows starts the program", until((there / "started").exists) and (there / "started").read_text() == "1")
        check("the same twice is said", refuses(lambda: ask(SAYS, **day), "already scheduled")); check("every ten minutes is refused", refuses(lambda: ask("every ten minutes check my mail even if you are closed", act="schedule", request="check my mail", every=10), "time of day only") and len(W.list()) == 1)
        ask("on mondays at midnight open the news even if you are closed", act="schedule", request="open the news", at="00:01", days=["mon"]); two = str(S()[1]["id"]); check("a minute past midnight on Monday is Sunday, 23:59", W.list()[two]["next"].weekday() == 6 and W.list()[two]["next"].minute == 59, W.list()[two])
        ask("cancel the scheduled news", act="unschedule", what="open the news"); check("off the schedule: off Windows' list", until(lambda: list(W.list()) == [id], 5), W.list()); h.back(); check("and undo puts it back", until(lambda: set(W.list()) == {id, two}, 5), W.list())
        script = next(p for p in (scheduler.HERE / "release/public/src/remove.ps1", scheduler.HERE / "remove.ps1") if p.is_file()).read_text("utf-8-sig"); part = script[script.index("try {                           # backups"):script.index("} catch {}                      # there is none") + 10].replace("TerpPilot", W.folder)
        remove = lambda root: subprocess.run(["powershell", "-NoProfile", "-Command", "function Note($t) { $t }; $Root = '" + str(root) + "'; " + part], capture_output=True, text=True, creationflags=0x08000000).stdout
        b = scheduler.Tasks(OUT / "removed", "Backup"); b.put(1, scheduler.xml([scheduler.quiet(), str(OUT / "removed & gone/src/copies.py"), "1.json"], "practice")); out = remove(OUT / "removed & gone"); check("remove.cmd takes the tasks of its own copy off, and no other", "Off Windows' schedule: Backup 1" in out and not b.list() and set(W.list()) == {id, two}, out)
        x.starter.put(99, scheduler.xml([scheduler.quiet(), str(there / "scheduler.py"), "wake"], "left over", [6], dt.datetime.now() + dt.timedelta(1))); x.close(); time.sleep(.3); check("closed: they stay there", set(W.list()) == {id, two, "99"}); x = habits.Habits(h); time.sleep(.5); check("the next start finds them and leaves them, but one for something he took off before goes", set(W.list()) == {id, two}, W.list())
        with x.lock: x.state.update(schedules=[])
        pc.k.SetEvent(x.wake); check("everything deleted: Windows has none of them", until(lambda: not W.list(), 5), W.list())
    finally: scheduler.__file__ = was; x.close(); time.sleep(.3); [W.drop(i) for i in list(W.list())]


def wake():
    import http.server
    started, here = [], http.server.ThreadingHTTPServer(("127.0.0.1", 0), type("H", (http.server.BaseHTTPRequestHandler,), dict(do_GET=lambda s: (s.send_response(200), s.end_headers()), log_message=lambda *a: None))); threading.Thread(target=here.serve_forever, daemon=True).start()
    check("TerpPilot runs already: nothing is started and nothing comes to the front", scheduler.wake(here.server_port, lambda *a, **k: started.append(a)) is False and not started); port = here.server_port; here.shutdown(); here.server_close()
    check("it does not run: it is started, once", scheduler.wake(port, lambda *a, **k: started.append(a[0])) is True and len(started) == 1 and started[0][1].endswith(("app.py", "start.py")), started)


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") and not PARTS: PARTS = {"words", "files", "plan", "wake"}; print("left out: windows app closed   nobody is signed in there, and Windows runs these only for somebody who is")
    try:
        for name, part in dict(words=words, files=files, plan=plans, windows=windows, app=app_, closed=closed, wake=wake).items():
            if not PARTS or name in PARTS: part()
    finally:
        (OUT / "f/src/loop").exists() and os.rmdir(OUT / "f/src/loop")          # only the link
        shutil.rmtree(copies.long(str(OUT)), onerror=lambda f, path, e: (os.chmod(path, stat.S_IWRITE), f(path)))
    print(f"{sum(good)}/{len(good)}", flush=True); os._exit(not (good and all(good)))
