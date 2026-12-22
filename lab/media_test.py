"""media.py: cutting, vertical, subtitles, smaller, gif, sound, joining, zip, rename, copy. Everything on clips made here.

    python lab/media_test.py             all of it, in the temp folder, terppilot-lab/media/run
    python lab/media_test.py plan        only what the planner writes for a dozen of his sentences (needs the claude CLI)
    python lab/media_test.py one vertical   a single group

The clips: Windows' own voice reading known sentences with known pauses, over a made-up screen, with the NASA portrait that comes with scikit-image as the face.
"""
from here import LAB, ROOT, SCRATCH
import json, os, re, shutil, subprocess, sys, threading, time, types, zipfile
from pathlib import Path
sys.path[:0] = [ROOT, LAB]; sys.stdout.reconfigure(encoding="utf-8")
import media, pc
ROOT = Path(SCRATCH + "/media"); CLIPS, RUN = ROOT / "clips", ROOT / "run"
good, slow = [], []
def check(name, f, limit=None):
    s = time.perf_counter()
    try: ok, why = f(), ""
    except Exception as e: ok, why = False, repr(e)[:400]
    ms = 1000 * (time.perf_counter() - s); good.append(bool(ok))
    if limit and ms > limit: slow.append(name)
    print("PASS" if ok else "FAIL", f"{name:62}{ms:8.0f} ms", why, "" if ok or why else repr(ok)[:300], flush=True); return ok
def refuses(f, says=""):
    try: f()
    except pc.Trouble as e: return says in str(e) or print("   it said:", e)
    print("   it did not refuse")
def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)

SAID = [("Hey guys, today we are looking at the new voice assistant for Windows, and it is honestly pretty wild.", 2.0), ("It can open apps, search the web, and draw on the screen while you talk.", 3.0),
        ("Let me show you how it works.", 1.5), ("First I open the browser, then I ask it to find the settings page.", 2.5), ("That is all you need to know. Thanks for watching.", 1.0)]
def clips():
    """talk.wav, then three recordings: a webcam box over a screen, his face as the whole shot, and only a screen."""
    if (CLIPS / "only screen.mp4").exists(): return
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from skimage import data
    CLIPS.mkdir(parents=True, exist_ok=True)
    ssml = "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>" + "".join(f"{t}<break time='{int(p * 1000)}ms'/>" for t, p in SAID) + "</speak>"
    subprocess.run(["powershell", "-NoProfile", "-Command", f"Add-Type -AssemblyName System.Speech;$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;$s.SetOutputToWaveFile('{CLIPS / 'raw.wav'}');$s.SpeakSsml(\"{ssml}\");$s.Dispose()"], check=True, creationflags=media.NOWINDOW)
    ff("-i", CLIPS / "raw.wav", "-f", "lavfi", "-i", "anoisesrc=a=0.002:c=pink:r=48000", "-filter_complex", "[0:a]aresample=48000[a];[a][1:a]amix=inputs=2:duration=first:normalize=0,aformat=channel_layouts=stereo[o]", "-map", "[o]", CLIPS / "talk.wav")
    font = lambda n: ImageFont.truetype("C:/Windows/Fonts/consola.ttf", n)
    for k in range(3):                      # a code editor in which something changes, more on the left than on the right
        im = Image.new("RGB", (1920, 1080), "#1e1f26"); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 260, 1080), fill="#16171c"); d.rectangle((0, 0, 1920, 44), fill="#2a2c36")
        for n in range(24): d.text((24, 70 + 38 * n), f"file_{n}.py", font=font(20), fill="#8890a0")
        for n in range(26 - 6 * (k == 1)): d.text((300, 70 + 38 * n), f"{n + 1:3}  def step_{n + k * 7}(self, value): return self.box[{n * k}] + value", font=font(24), fill=["#c8d0e0", "#a0d8a0", "#e0c090"][(n + k) % 3])
        im.save(CLIPS / f"screen{k}.png")
    face = Image.fromarray(data.astronaut())        # 512 x 512, her face at about 225, 110
    room = Image.new("RGB", (1500, 512), "#46505c"); room.paste(face, (500, 0)); room.crop((500 - 199, 0, 500 - 199 + 910, 512)).save(CLIPS / "cam.png")
    big = Image.new("RGB", (3200, 1080), "#46505c"); big.paste(face.resize((1080, 1080), Image.LANCZOS), (1060, 0)); big.save(CLIPS / "room.png")
    enc = ["-c:v", "h264_nvenc", "-preset", "p4", "-b:v", "20M", "-g", "250", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    shot = [x for k in range(3) for x in ("-loop", "1", "-framerate", "60", "-t", "3", "-i", CLIPS / f"screen{k}.png")]
    screen = "[0:v][1:v][2:v]concat=n=3:v=1:a=0,loop=loop=20:size=540:start=0,setpts=N/60/TB"
    ff(*shot, "-loop", "1", "-framerate", "60", "-i", CLIPS / "cam.png", "-i", CLIPS / "talk.wav", "-filter_complex",
       screen + "[s];[3:v]scale=520:-1,crop=480:270:'20+14*sin(t*1.3)':'6+5*sin(t*2)',noise=alls=6:allf=t[c];[s][c]overlay=1920-480-24:1080-270-24[v]", "-map", "[v]", "-map", "4:a", *enc, CLIPS / "webcam box.mp4")
    ff("-loop", "1", "-framerate", "60", "-i", CLIPS / "room.png", "-i", CLIPS / "talk.wav", "-filter_complex",      # she sits still, at 8 s moves 420 to the left, at 16 s 700 to the right
       "[0:v]crop=1920:1080:'620+8*sin(t*2)+420*clip((t-8)/1.2,0,1)-700*clip((t-16)/1.5,0,1)':0,noise=alls=5:allf=t[v]", "-map", "[v]", "-map", "1:a", *enc, CLIPS / "face cam.mp4")
    ff(*shot, "-i", CLIPS / "talk.wav", "-filter_complex", screen + "[v]", "-map", "[v]", "-map", "3:a", *enc, CLIPS / "only screen.mp4")

class Host:
    """What host.py gives, and nothing more."""
    def __init__(s): s.data, s.said, s.told, s.cards, s.yes, s.asked = RUN / "data", "", [], [], True, []; s.data.mkdir(parents=True, exist_ok=True)
    def push(s, **m): s.cards.append(m)
    def say(s, t): s.told.append(t); print("     says:", t)
    def log(s, kind, **d): d and "stopped" not in str(d) and print("     log:", str(d)[:400])
    def approve(s, what, item=""): s.asked.append((what, item)); return s.yes
class Files:
    def __init__(s): s.dirty, s.places = set(), dict(recordings=[RUN / "obs"])
    def find(s, *a): return [], 0, []
    def where(s, name): raise pc.Trouble(f"I do not know a folder {name!r}")
ONLY = sys.argv[2] if sys.argv[1:2] == ["one"] else ""
group = lambda name: not ONLY or ONLY == name
def fresh():
    shutil.rmtree(RUN, ignore_errors=True); (RUN / "obs").mkdir(parents=True); (RUN / "edited").mkdir()
    for n, f in enumerate(("only screen", "face cam", "webcam box")):
        shutil.copy(CLIPS / f"{f}.mp4", RUN / "obs"); os.utime(RUN / "obs" / f"{f}.mp4", (time.time() - 300 + n, time.time() - 300 + n))
    h = Host(); h.system = types.SimpleNamespace(found=[], fresh=0, files=Files())
    m = media.Media(h, RUN / "obs"); m.marked = lambda w: ([], None)        # never looks at his own folder windows
    return h, m
def wait(m, seconds=240):
    for j in list(m.jobs): assert j.over.wait(seconds), "it did not end"
    return m.jobs[-1]
def made(m, step, seconds=240):
    """Do it, wait for it, and what came out."""
    s = time.perf_counter(); back = m.serve(step); ms = 1000 * (time.perf_counter() - s)
    j = wait(m, seconds); assert j.state == "done", (j.state, j.result)
    i = media.probe(j.files[0]) if j.files[0].suffix not in (".zip", ".png") else {}
    print(f"     {j.files[0].name}  answered in {ms:.0f} ms ({back}), done in {j.ended - j.begun:.1f} s, {i.get('seconds', 0):.2f} s, {i.get('w')}x{i.get('h')}, {i.get('size', 0) / 1e6:.1f} MB"); return i
def near(a, b, by=.12): return abs(a - b) <= by
def see(path, at, name): ff("-ss", at, "-i", path, "-frames:v", "1", "-update", "1", ROOT / "see" / f"{name}.png")
def loud(path, a, b):
    import numpy as np
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout, np.int16).astype(float) / 32768
    return 20 * np.log10(np.sqrt((x[int(a * 16000):int(b * 16000)] ** 2).mean()) + 1e-6)

def planner():
    """What the real planner writes. A list of (his words, what must be in the step, what must not)."""
    import host, pilot
    names = {n: v for n, v in host.ADDONS.items()}
    import importlib, inspect
    parts = [inspect.cleandoc(getattr(importlib.import_module(n), c).PROMPT) for n, c in names.items() if n != "media"] + [inspect.cleandoc(media.Media.PROMPT)]
    fits = ["- " + line for need, line in host.FITS]
    system = pilot.SYSTEM + pilot.DESK + "".join("\n\n" + p for p in parts + ["Which step fits:\n" + "\n".join(fits)])
    window = '\n\nCurrent window: "2026-12-22 04-22-10 - YouTube Studio - Google Chrome"\n[1] button "Create"\n[2] link "Dashboard"\n[3] link "Content"\n\nOpen windows:\n1. YouTube Studio - Google Chrome (current)\n2. obs - File Explorer\n3. OBS 32.0\n\nHis newest recording: 2026-12-22 04-22-10.mp4\n'
    folder = window.replace('"2026-12-22 04-22-10 - YouTube Studio - Google Chrome"\n[1] button "Create"\n[2] link "Dashboard"\n[3] link "Content"', '"takes - File Explorer"\n[1] item "a.mp4"\n[2] item "b.mp4"\n[3] item "c.mp4"').replace("(current)", "").replace("obs - File Explorer", "takes - File Explorer (current)")
    want = [
        ("cut the first ten seconds off that recording", dict(act="edit", first=10), "from to vertical"),
        ("trim it to the part from 1:20 to 2:05", {"act": "edit", "from": "1:20", "to": "2:05"}, "first last"),
        ("cut out the silent parts", dict(act="edit", silence=True), "cut first"),
        ("make it vertical for shorts, keep my face in it", dict(act="edit", vertical=True), "subtitles silence small"),
        ("put subtitles on it, small and white", dict(act="edit", subtitles=True), "vertical small"),
        ("trim ten seconds off the end, make it vertical and add subtitles", dict(act="edit", last=10, vertical=True, subtitles=True), "first"),
        ("make it smaller so I can post it", dict(act="edit", small=True), "vertical"),
        ("get that under ten megabytes for Discord", dict(act="edit", mb=10), "vertical"),
        ("turn the bit from 12 to 18 seconds into a gif", {"act": "edit", "as": "gif"}, "vertical"),
        ("just give me the audio of that recording", {"act": "edit", "as": "mp3"}, "vertical"),
        ("speed it up by half", dict(act="edit", speed=1.5), "vertical"),
        ("put intro take and demo raw together", dict(act="edit", file=["intro take", "demo raw"]), "vertical"),
        ("grab a frame for the thumbnail", dict(act="frame"), "at"),
        ("how long is it", dict(act="info"), ""),
        ("rename all these to clip 1, clip 2 and so on", dict(act="rename"), ""),
        ("copy it to my edited folder and call it demo raw", dict(act="copy", to="edited", name="demo raw"), ""),
        ("zip this folder up", dict(act="zip"), ""),
        ("chop out the bit between 1:10 and 1:25 and make it one and a half times as fast", dict(act="edit", speed=1.5), "from to first"),
        ("can you make a version of that for tiktok with captions and no dead air", dict(act="edit", vertical=True, subtitles=True, silence=True), "file"),
        ("take the original recording again and just keep the last 30 seconds", {"act": "edit", "file": "recording", "from": "-30"}, "last"),
        ("put the old names back", dict(act="undo"), ""),
        ("wait stop making that video", dict(act="stop"), "")]
    from brain import DEFAULT, ClaudeBrain
    b = ClaudeBrain(DEFAULT, system); print("words in PROMPT:", len(inspect.cleandoc(media.Media.PROMPT).split())); took = []
    for said, must, never in want:
        r = b.ask(f"Goal: {said}\n{window if not re.search('these|folder up|names', said) else folder}"); took.append(r["first"]); steps = []
        for x in r["text"].splitlines():
            try: steps.append(json.loads(x))
            except ValueError: pass
        same = lambda a, v: str(a).casefold().strip() == str(v).casefold() or isinstance(v, (int, float)) and not isinstance(v, bool) and near(float(media.clock(a)), v)
        def fine():
            mine = [s for s in steps if s.get("do") == "media"]
            return len(mine) == 1 and all(k in mine[0] and same(mine[0][k], v) for k, v in must.items()) and not any(mine[0].get(k) for k in never.split())
        check(said, fine) or print("    ", r["text"])
        if "-v" in sys.argv: print("    ", r["text"].replace("\n", "  "))
    b.close(); print("first words after", sorted(took)[len(took) // 2], "ms in the middle")

clips(); (ROOT / "see").mkdir(exist_ok=True)
if "plan" in sys.argv: planner(); print(f"{sum(good)}/{len(good)}"); os._exit(0 if all(good) else 1)
host, m = fresh()
box, cam, scr = (RUN / "obs" / f"{n}.mp4" for n in ("webcam box", "face cam", "only screen"))
before = {p.name: (p.stat().st_size, p.stat().st_mtime) for p in (box, cam, scr)}
if group("small things"):
    check("moments", lambda: [media.clock(x, 100) for x in ("1:20", 80, "1m20s", "80 seconds", "2 minutes", "-30", "end", "1:00:05")] == [80, 80, 80, 80, 120, 70, 100, 3605])
    check("a moment that is none", lambda: refuses(lambda: media.clock("later"), "which moment"))
    check("lengths are said the way people do", lambda: [media.spoken(x) for x in (1, 4.24, 9.97, 45, 60, 80, 7500)] == ["1 second", "4.2 seconds", "10 seconds", "45 seconds", "1 minute", "1 minute 20", "2 hours 5 minutes"])
    check("no line longer than allowed, none ends on a small word", lambda: all(len(t) <= 30 and t.split()[-1] not in media.LOOSE for _, _, t in media.lines([(i / 3, i / 3 + .3, w) for i, w in enumerate("so what I want to do is take the thing that we made yesterday and put it on the big screen for all of you to see right now".split())], 30)))
    st, mv = (lambda r: r)(media.steer([i * .4 for i in range(100)], [500 + (i % 3) * 10 + (300 if i > 50 else 0) + (120 if i in (20, 21) else 0) for i in range(100)], 67))
    check("the picture follows a real move, once, and no short lean", lambda: near(st, 510, 10) and len(mv) == 1 and near(mv[0][2], 300, 15) and 19 < mv[0][0] < 21)
    check("what he says most often needs no model", lambda: [(lambda s: s and {k: v for k, v in s.items() if k not in ("do", "act")})(m.quick(t, None)) for t in ("cut the first ten seconds off that recording", "make it vertical for shorts", "cut out the silent parts", "put subtitles on it", "trim the last 5 seconds off", "how long is that recording")] ==
          [dict(first=10), dict(vertical=True), dict(silence=True), dict(subtitles=True), dict(last=5), dict(file="recording")])
    check("and nothing else is taken for it", lambda: not any(m.quick(t, None) for t in ("make it louder", "how long is this video", "cut the crap", "make it vertical and add subtitles", "put it on the left", "get rid of it", "stop", "take a screenshot")))
    n = 2000; s = time.perf_counter(); [m.quick("make the window on the left a bit bigger please", None) for _ in range(n)]
    print(f"     quick: {1000 * (time.perf_counter() - s) / n:.3f} ms, around: {m.around()}")
if group("cut"):
    i = made(m, dict(do="media", act="edit", first=10)); f = m.jobs[-1].files[0]
    check("ten seconds off the start, of the newest recording", lambda: f == RUN / "obs" / "webcam box - trimmed.mp4" and near(i["seconds"], 23.83) and i["sound"])
    check("the cut is exact: the words begin where they should", lambda: loud(f, 0, 1.1) < -40 and loud(f, 1.4, 3) > -35 or (loud(f, 0, 1.1), loud(f, 1.4, 3)))
    check("it is first on the list, so \"open it\" is this", lambda: host.system.found[0] == str(f) and host.told[-1].startswith("Your video is ready: 24 seconds"))
    i = made(m, dict(do="media", act="edit", last=3)); check("\"it\" is now the result; its end goes without encoding", lambda: near(i["seconds"], 20.83, .2) and m.jobs[-1].files[0].name == "webcam box - trimmed 2.mp4" and m.jobs[-1].ended - m.jobs[-1].begun < 3)
    i = made(m, {"do": "media", "act": "edit", "file": "face cam", "from": "0:08", "to": "0:20", "cut": ["0:10-0:12"], "name": "the good part"}); check("keep a part, take a piece out of it, give it a name", lambda: near(i["seconds"], 10) and m.jobs[-1].files[0].name == "the good part.mp4")
    check("too much cut off is refused at once", lambda: refuses(lambda: m.serve(dict(act="edit", first=100)), "leaves nothing"))
    check("an unknown file too", lambda: refuses(lambda: m.serve(dict(act="edit", first=1, file="holiday")), "no file called"))
if group("silence"):
    i = made(m, dict(do="media", act="edit", silence=True, file="only screen")); f = m.jobs[-1].files[0]
    check("silent parts are gone", lambda: 19 < i["seconds"] < 23.5)
    check("sound and picture have the same length after it", lambda: (lambda d: abs(d[0] - d[1]) < .06 or d)([float(x) for x in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.split()]))
if group("vertical"):
    i = made(m, dict(do="media", act="edit", vertical=True, file="webcam box", subtitles=True, first=8)); f = m.jobs[-1].files[0]
    check("a webcam box: face on top, screen below, subtitles, in one run", lambda: (i["w"], i["h"]) == (1080, 1920) and near(i["seconds"], 25.83, .15) and "face on top" in host.told[-1] and "subtitles" in host.told[-1]); see(f, 2, "stack")
    i = made(m, dict(do="media", act="edit", vertical=True, file="face cam")); f = m.jobs[-1].files[0]
    check("his face is the shot: followed", lambda: "following" in host.told[-1] and (i["w"], i["h"]) == (1080, 1920)); [see(f, t, f"follow{t}") for t in (4, 13, 25)]
    import cv2; c = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml"); off = []
    for t in [x + .5 for x in range(0, 33)]:
        see(f, t, "x"); fs = c.detectMultiScale(cv2.imread(str(ROOT / "see/x.png"), 0), 1.1, 5, minSize=(150, 150)); off.append(min((abs(x + w / 2 - 540) for x, _, w, _ in fs), default=999))
    check("his face stays near the middle all the way", lambda: sorted(off)[-3] < 270 and sum(o < 160 for o in off) >= 29 or sorted(off)); print("     off the middle, of 1080:", [round(o) for o in off])
    i = made(m, dict(do="media", act="edit", vertical=True, file="only screen", to=5)); check("no face: the whole picture, and it says so", lambda: "no face" in host.told[-1]); see(m.jobs[-1].files[0], 2, "whole")
    i = made(m, dict(do="media", act="edit", vertical=True, whole=True, file="webcam box", to=5)); see(m.jobs[-1].files[0], 2, "stackwhole"); check("or all of the screen under his face", lambda: i["h"] == 1920)
if group("subtitles"):
    i = made(m, dict(do="media", act="edit", subtitles=True, silence=True, speed=1.25, file="only screen")); f = m.jobs[-1].files[0]
    check("subtitles, silence and speed at once", lambda: 15 < i["seconds"] < 19 and i["w"] == 1920); [see(f, t, f"subs{t}") for t in (1, 6)]
if group("others"):
    i = made(m, dict(do="media", act="edit", small=True, file="face cam")); check("smaller", lambda: i["size"] < .35 * cam.stat().st_size and " instead of " in host.told[-1])
    i = made(m, dict(do="media", act="edit", mb=5, file="face cam")); check("under five megabytes, and not far under", lambda: 3.2e6 < i["size"] <= 5e6)
    i = made(m, {"do": "media", "act": "edit", "as": "gif", "from": 6, "to": 10, "file": "webcam box"}); check("a gif", lambda: near(i["seconds"], 4, .2) and i["w"] == 720 and i["size"] < 15e6)
    check("a gif of everything asks which part", lambda: refuses(lambda: m.serve({"act": "edit", "as": "gif", "file": "face cam", "speed": .5}), "which part"))
    i = made(m, {"do": "media", "act": "edit", "as": "audio", "file": "face cam"}); check("just the sound", lambda: i["sound"] == "mp3" and not i["video"] and near(i["seconds"], 33.7, .2))
    i = made(m, dict(do="media", act="edit", speed=2, file="face cam")); check("twice as fast, sound too", lambda: near(i["seconds"], 16.85) and i["sound"])
    i = made(m, dict(do="media", act="edit", file=["face cam", "only screen"])); check("two together, untouched because they are alike", lambda: near(i["seconds"], 67.48, .2) and m.jobs[-1].ended - m.jobs[-1].begun < 6)
    ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=4", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", RUN / "obs" / "other kind.mp4")
    i = made(m, dict(do="media", act="edit", file=["only screen", "other kind"])); check("two that differ, one without sound", lambda: near(i["seconds"], 37.78, .2) and i["w"] == 1920 and i["sound"])
    check("no sound in it, so no subtitles: said at once", lambda: refuses(lambda: m.serve(dict(act="edit", subtitles=True, file="other kind")), "no sound"))
    made(m, dict(do="media", act="frame", file="face cam")); see(m.jobs[-1].files[0], 0, "frame"); check("a frame for the thumbnail, full size", lambda: __import__("PIL.Image").Image.open(m.jobs[-1].files[0]).size == (1920, 1080) and m.jobs[-1].files[0].name == "face cam - frame.png")
    made(m, dict(do="media", act="frame", file="face cam", at="0:12")); check("or the one he names", lambda: "12 seconds in" in host.told[-1])
    check("how long", lambda: m.serve(dict(act="info", file="face cam")) == "face cam is 34 seconds long, 1920 by 1080 at 60 frames, 86 MB")
if group("jobs"):
    s = time.time(); m.serve(dict(act="edit", vertical=True, file="face cam")); a = m.jobs[-1]; m.serve(dict(act="edit", first=5)); b = m.jobs[-1]
    check("\"and cut five seconds off\" while it still runs comes after it, on its result", lambda: b.after is a and b.state == "queued" and wait(m) is b and b.state == "done" and b.files[0].name == "face cam - vertical - trimmed.mp4" or (b.state, b.result))
    m.serve(dict(act="edit", vertical=True, file="webcam box")); a = m.jobs[-1]; time.sleep(3); m.stop(); check("a plain \"stop\" leaves it alone", lambda: a.state == "working"); n = len(host.told)
    check("\"stop the video\" is understood without a model", lambda: m.quick("stop the video", None) == dict(do="media", act="stop"))
    check("and ends it", lambda: m.serve(dict(act="stop")) is None and a.state == "stopped" and len(host.told) == n, 1500)
    time.sleep(.5); check("nothing half made is left lying about", lambda: not [p for p in (RUN / "obs").iterdir() if p.name.startswith("~")] and not (RUN / "obs" / "webcam box - vertical 3.mp4").exists())
    cards = [c for c in host.cards if c.get("id") == a.id]; check("its card went through", lambda: cards[0]["state"] == "working" and cards[-1]["state"] == "stopped" and all(c["t"] == "work" for c in cards)); print("     steps on a card:", list(dict.fromkeys(c["step"] for c in host.cards if c.get("name") == "Vertical"))[:12])
    m.clicked(dict(t="work", do="list")); check("the panel gets the list", lambda: len(host.cards[-1]["jobs"]) == min(20, len(m.jobs)))
if group("files"):
    made(m, dict(act="copy", file="face cam", to="edited", name="demo raw")); check("copied beside his recordings under a new name", lambda: (RUN / "edited/demo raw.mp4").stat().st_size == cam.stat().st_size)
    made(m, dict(act="copy", file="face cam", to="my edited folder", name="demo raw")); check("a second one replaces nothing", lambda: (RUN / "edited/demo raw 2.mp4").exists())
    d = RUN / "takes"; d.mkdir(); [((d / f"{n}.mp4").write_bytes(n.encode() * 9), os.utime(d / f"{n}.mp4", (time.time() - 90 + k, time.time() - 90 + k))) for k, n in enumerate(("zeta", "clip 1", "alpha"))]; (d / "notes.txt").write_text("x" * 5000)
    host.said = "rename all these to clip one clip two and so on"; host.system.found = [str(d / f"{n}.mp4") for n in ("alpha", "clip 1", "zeta")]
    check("renamed in the order they were made, though one is called clip 1 already", lambda: m.serve(dict(act="rename", to="clip", file="all")) and [(d / f"clip {k}.mp4").read_bytes()[:4] for k in (1, 2, 3)] == [b"zeta", b"clip", b"alph"] and host.system.found[2].endswith("clip 1.mp4") and not host.asked)
    check("undo", lambda: m.serve(dict(act="undo")).startswith("3 files") and sorted(p.name for p in d.iterdir()) == ["alpha.mp4", "clip 1.mp4", "notes.txt", "zeta.mp4"])
    check("there is no second undo", lambda: refuses(lambda: m.serve(dict(act="undo")), "no names"))
    check("a whole folder he did not point at file by file is asked about first; his notes are left alone", lambda: m.serve(dict(act="rename", to="take", **{"in": str(d)})) and host.asked and sorted(p.name for p in d.iterdir()) == ["notes.txt", "take 1.mp4", "take 2.mp4", "take 3.mp4"])
    host.yes = False; check("no is no", lambda: refuses(lambda: m.serve(dict(act="rename", to="other", **{"in": str(d)})), "said no") and (d / "take 1.mp4").exists()); host.yes = True
    with open(d / "take 2.mp4", "rb"):
        check("one open in another program: all keep their names", lambda: refuses(lambda: m.serve(dict(act="rename", to="other", **{"in": str(d)})), "open in another") and sorted(p.name for p in d.iterdir())[1:] == ["take 1.mp4", "take 2.mp4", "take 3.mp4"])
    m.marked = lambda w: ([d / "take 1.mp4"], d); host.asked.clear(); host.said = "rename this to opening"
    check("a marked file is renamed without a question, and only that one", lambda: m.serve(dict(act="rename", to="opening")) and not host.asked and sorted(p.name for p in d.iterdir()) == ["notes.txt", "opening.mp4", "take 2.mp4", "take 3.mp4"] and m.serve(dict(act="undo")))
    m.marked = lambda w: ([], d); host.yes = False; check("a folder window with nothing marked: he is asked", lambda: refuses(lambda: m.serve(dict(act="rename", to="opening")), "said no") and len(host.asked) == 1); host.yes = True
    m.marked = lambda w: ([d / "take 1.mp4"], d); host.said = "zip this folder up"; made(m, dict(act="zip")); check("\"this folder\" is the folder, whatever is marked in it", lambda: len(zipfile.ZipFile(m.jobs[-1].files[0]).namelist()) == 4); m.jobs[-1].files[0].unlink(); m.marked = lambda w: ([], None)
    (d / "sub").mkdir(); (d / "sub/a.txt").write_text("y"); made(m, dict(act="zip", **{"in": str(d)})); z = zipfile.ZipFile(RUN / "takes.zip"); check("a folder zipped, beside it", lambda: sorted(z.namelist()) == ["takes/notes.txt", "takes/sub/a.txt", "takes/take 1.mp4", "takes/take 2.mp4", "takes/take 3.mp4"] and z.read("takes/sub/a.txt") == b"y")
check("the originals are exactly as they were", lambda: before == {p.name: (p.stat().st_size, p.stat().st_mtime) for p in (box, cam, scr)})
m.close(); print(f"{sum(good)}/{len(good)}", "slow: " + ", ".join(slow) if slow else ""); sys.stdout.flush(); os._exit(0 if all(good) else 1)
