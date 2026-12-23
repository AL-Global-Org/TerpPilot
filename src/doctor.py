"""Is everything here that TerpPilot needs? Every line says PASS, or FIX with what to do.

    .venv/Scripts/python src/doctor.py            looks only. Costs nothing, opens nothing, never listens
    .venv/Scripts/python src/doctor.py --ask      also asks the chosen model one small question
    .venv/Scripts/python src/doctor.py --json     the same for a program: {"ok": ..., "checks": [{"name", "ok", "needed", "seen", "fix"}]}

Ends with 0 when nothing that is needed is missing, 2 when only a sign-in is, and 1 otherwise. A local model is always asked, because it costs nothing.
"""
import argparse
import ctypes
import importlib
import json
import os
import shutil
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows, AGAIN = [], "Run in the TerpPilot folder: .\\install.cmd -Keep"


def row(name, ok, seen="", fix="", needed=True):
    rows.append(dict(name=name, ok=bool(ok), needed=needed, seen=str(seen), fix="" if ok else fix))
    if not SHORT:
        print(f"    {'PASS' if ok else 'FIX ' if needed else 'NOTE'}  {name}{': ' + str(seen) if seen else ''}{'' if ok else chr(10) + '          ' + fix}", flush=True)
    return bool(ok)


def packages():
    missing = []
    for name in "aiohttp anthropic comtypes cv2 faster_whisper mcp numpy openai PIL psutil pycaw pynvml win32api winrt.windows.media.ocr".split():
        try:
            importlib.import_module(name)
        except Exception as e:                  # a broken one counts as missing
            missing.append(f"{name} ({type(e).__name__})")
    own = HERE.parent / ".venv"
    if missing and own.is_dir() and own != Path(sys.prefix):
        fix = r"This is another Python than TerpPilot's own. Run in the TerpPilot folder: .venv\Scripts\python src\doctor.py"
    elif not Path(os.environ.get("SystemRoot", r"C:\Windows"), "System32/msvcp140_1.dll").is_file():
        fix = "Install Microsoft's Visual C++ runtime, https://aka.ms/vs/17/release/vc_redist.x64.exe, then try again"
    else:
        fix = AGAIN + ". If they are still missing after that, delete the folder .venv first"
    return row("Python packages", not missing, ", ".join(missing), fix)


def hands():
    import hands as h
    if not row("Cua Driver, for clicks and typing", h.DRIVER.is_file(), "", AGAIN + ". Was it there before? Then security software may have taken it away. The maker's own page: https://cua.ai/docs/cua-driver"):
        return
    one = None
    try:
        one = h.Hands("doctor")
        n = len(one.call("list_windows")["data"]["windows"])
        row("Cua Driver answers", n > 0, f"sees {n} windows", "Sign in to Windows normally (not over SSH), then try again")
    except Exception as e:
        row("Cua Driver answers", False, repr(e)[:160], "Run: cua-driver doctor")
    finally:
        if one:
            one.close()


def signed_in(use):
    import accounts
    name, app = accounts.NAMES[use], accounts.PROGRAMS[use]
    how = accounts.state(use)
    if row(app, how != "missing", "", AGAIN + ". It offers to install it"):
        row(f"Signed in to {name}", how in ("in", "unknown"), "it does not say, so the first call will tell" if how == "unknown" else "",
            f"Run start.cmd and click Sign in{'. Codex uses an API key now, which costs per use' if how == 'key' else ''}")


def within(seconds, do):
    """What do() gives, or TimeoutError. Whatever still waits then holds nothing up: this program ends without asking its threads."""
    got = []

    def run():
        try:
            got.append((do(), None))
        except Exception as e:
            got.append((None, e))
    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(seconds)
    if not got:
        raise TimeoutError
    if got[0][1]:
        raise got[0][1]
    return got[0][0]


def mind(role, m, ask):
    """One brain. The question is as long as a real one, because that is where local servers go wrong."""
    import brain
    import configure
    import parts
    name = dict(brain="Brain", thinker="Thinker")[role] + f", {parts.called(m['model'])}"
    if m["use"] == "api" and not row(f"Key in {m['key']}", os.environ.get(m["key"]), "", configure.set_it(m["key"]) + ". Never write the key into a file here"):
        return
    if m["use"] == "local":
        have = configure.models(m["address"])
        if not row(f"Model server at {m['address']}", have is not None, "", "Start it. docs/LOCAL.md shows how for Ollama, LM Studio, llama.cpp and vLLM"):
            return
        if not row(f"It has {m['model']}", not have or m["model"] in have or m["model"] + ":latest" in have, "", f"It has: {', '.join(have) or 'nothing'}. Run .\\install.cmd -Brain local, and choose one"):
            return
    if not (ask or m["use"] == "local"):
        return
    made = []
    try:
        lines = "\n".join(f"Row {i}: nothing to see here, this only fills the space that a real request takes." for i in range(700 if m["use"] == "local" else 5))

        def talk():
            for last in False, True:
                try:
                    made.append(brain.make(role, "The word for today is MANGO. Everything after this is filler.\n" + lines, setup={role: m}))
                    first = made[-1].ask("What is the word for today? Answer with that one word.")
                    t = time.perf_counter()
                    made[-1].ask("And once more, the same word.")
                    return first, time.perf_counter() - t
                except brain.Down as e:
                    if last or "repeating itself" not in str(e):        # very small models do that now and then
                        raise
                    made.pop().close()
        if m["use"] == "local" and not SHORT:
            print(f"          Asking {parts.called(m['model'])} one long question. That takes seconds on a fast PC, and is given up after {ARGS.patience:.0f} s", flush=True)
        first, again = within(ARGS.patience, talk)
        row(name, "MANGO" in first["final"].upper(), f"first answer {first['total'] / 1000:.1f} s, next {again:.1f} s" if "MANGO" in first["final"].upper() else first["final"][:80],
            f"It did not see the start of a long request. Give it a context of {m.get('context') or 32768:,} tokens or more in its server")
        if m["use"] == "local" and again > 6:
            row("Fast enough to talk to", False, f"{again:.1f} s for one word", "Use a smaller model, or check that it runs fully on the graphics card (Ollama: ollama ps)", needed=False)
    except TimeoutError:
        while made:
            threading.Thread(target=made.pop().kill, daemon=True).start()          # so that the server stops working on it
        row(name, False, f"no answer within {ARGS.patience:.0f} s", "This PC is too slow for this model. Run .\\install.cmd and take a smaller one, one that fits on the graphics card, or a Claude or ChatGPT plan. docs/LOCAL.md says which model needs what"
            if m["use"] == "local" else "Try again in a moment")
    except Exception as e:
        row(name, False, brain.plainly(e) if not isinstance(e, ValueError) else repr(e)[:160], "Check the lines above and docs/LOCAL.md" if m["use"] == "local" else "Check the sign-in or the key, and the model name")
    finally:
        if made:
            made.pop().close()


def ears(s):
    import ears as e
    want = s["ears"]["use"]
    if want == "off" or s["voice"]["use"] == "none":
        return
    # With the live voice, short commands are heard twice, and these ears are only the quicker ones.
    try:
        t = time.perf_counter()
        model = e.load(want, s["ears"]["device"])
        where = model.model.device
        row("Speech recognition on this PC", True, f"{'on the graphics card' if where == 'cuda' else 'on the processor'}, loads in {time.perf_counter() - t:.1f} s")
        import parts
        if where != "cuda" and s["ears"]["device"] != "cpu" and shutil.which("nvidia-smi") and not parts.at_home(s["brain"]):       # a model at home needs the card more
            row("It could use your NVIDIA card", False, "", "Run in the TerpPilot folder: .\\install.cmd -Keep -Gpu on", needed=False)
    except Exception as x:
        row("Speech recognition on this PC", False, repr(x)[:160], AGAIN + ". It gets the speech models", needed=s["voice"]["use"] == "local")


def microphone(s):
    """Only asks Windows whether there is one and whether programs may use it. It is never opened here."""
    if s["voice"]["use"] == "none":
        return
    import winreg
    place, off = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone", []
    for root, sub in (winreg.HKEY_LOCAL_MACHINE, ""), (winreg.HKEY_CURRENT_USER, ""), (winreg.HKEY_CURRENT_USER, r"\NonPackaged"):
        try:
            with winreg.OpenKey(root, place + sub) as key:
                off += [1] if winreg.QueryValueEx(key, "Value")[0] == "Deny" else []
        except OSError:
            pass
    if row("Programs may use the microphone", not off, "", "Windows Settings, Privacy and security, Microphone: switch on 'Microphone access' and 'Let desktop apps access your microphone'"):
        row("Microphone", ctypes.windll.winmm.waveInGetNumDevs() > 0, "", "Windows sees none. Plug one in, or a headset, and start the call again", needed=False)


def voice():
    try:
        import speech
        why = []
        one = speech.choose(why.append)
        row("Voice on this PC", len(one.wav("Ready.")) > 2000, one.title, "Windows Settings, Time and language, Speech: add an English voice")
        if why:
            row("The better voice", False, "; ".join(why)[:300], "python src/configure.py --speaker kokoro", needed=False)
    except Exception as e:
        row("Voice on this PC", False, repr(e)[:160], "Windows Settings, Time and language, Speech: add an English voice")


def main():
    v = sys.version_info
    row("Windows", sys.platform == "win32" and sys.getwindowsversion().build >= 19041, f"build {sys.getwindowsversion().build}" if sys.platform == "win32" else sys.platform, "TerpPilot needs Windows 10 (2004) or newer. It was built on Windows 11")
    row("Python", v >= (3, 11) and sys.maxsize > 2 ** 32, sys.version.split()[0], "Delete the folder .venv and run install.cmd. It brings a Python that fits")
    if packages():
        import parts
        try:
            s = parts.now()
            told = parts.told(s)
            row("Settings", True, f"{told['brain']}; voice: {told['voice']}")
        except parts.Wrong as e:
            row("Settings", False, e, "Correct data/setup.toml, or run .\\install.cmd and choose again")
            s = None
        hands()
        import stage
        row("Window", stage.ELECTRON.is_file(), "" if stage.ELECTRON.is_file() else "it will open in Edge, without drawing on the screen", AGAIN, needed=False)
        if s:
            minds = {json.dumps(m, sort_keys=True, default=str): (r, m) for r, m in (("thinker", s["thinker"]), ("brain", s["brain"]))}
            for use in sorted({m["use"] for _, m in minds.values()} & {"claude", "chatgpt"} | ({"chatgpt"} if s["voice"]["use"] == "chatgpt" else set())):
                signed_in(use)
            for r, m in minds.values():
                mind(r, m, ARGS.ask)
            microphone(s)
            ears(s)
            if s["voice"]["use"] == "local":
                voice()
    ok = all(r["ok"] for r in rows if r["needed"])
    if ARGS.json:
        sys.stdout = OUT
        print(json.dumps(dict(ok=ok, checks=rows), indent=1, ensure_ascii=False))
    sys.stdout.flush()
    only = all(r["ok"] or r["name"].startswith("Signed in to ") for r in rows if r["needed"])
    os._exit(0 if ok else 2 if only else 1)                    # some libraries keep a thread running


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ask", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--patience", type=float, default=180, metavar="SECONDS", help="how long a model may take for its first two answers")
    ARGS = p.parse_args()
    SHORT, OUT = ARGS.json, sys.stdout
    sys.stdout.reconfigure(encoding="utf-8")
    if SHORT:
        sys.stdout = sys.stderr                 # nothing but the answer on the way out
    main()
