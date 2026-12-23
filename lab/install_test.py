"""The first ten minutes, on PCs that are not this one: no Python, no winget, no internet, a full folder name, somebody who stops halfway. All with stand-ins:
nothing is downloaded or installed, no window opens, and nothing outside the temp folder is written.

    python lab/install_test.py            everything, about three minutes
    python lab/install_test.py getting    only the parts with that word in their name
"""
import builtins
import contextlib
import functools
import hashlib
import http.server
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
PUBLIC = Path(__file__).resolve().parents[1]                    # the public tree, or release/public in the project itself
FLAT = PUBLIC.parents[1] if PUBLIC.name == "public" else None
HOME = Path(tempfile.mkdtemp(prefix="install-", dir=os.environ.get("INSTALL_TEST")))
WINDOWS = os.environ["SystemRoot"]
SYSTEM = WINDOWS + r"\System32"
POWERSHELL = SYSTEM + r"\WindowsPowerShell\v1.0\powershell.exe"
HIDDEN = dict(capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=0x08000000)
LOCAL = ("-Brain", "claude", "-Voice", "none")
good = bad = 0


def check(name, ok, seen=""):
    global good, bad
    good, bad = good + bool(ok), bad + (not ok)
    print("PASS" if ok else "FAIL", name, "" if ok else f"| {seen}"[-1800:], flush=True)


def tree(name, venv=None, needs="# nothing to install in a test\n"):
    """A fresh copy, as somebody has it who just unpacked the ZIP. venv: take the Python from that other copy."""
    to = HOME / name
    to.mkdir(parents=True, exist_ok=True)
    for f in ("install.cmd", "start.cmd", "update.cmd", "remove.cmd", "get.ps1", "README.md"):
        if (PUBLIC / f).is_file():
            shutil.copyfile(PUBLIC / f, to / f)
    shutil.copytree(PUBLIC / "src", to / "src", ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
    for f in ("parts.py", "accounts.py") if FLAT else ():
        (to / "src" / f).write_text((FLAT / f).read_text("utf-8").replace('or HERE / "data" / "setup.toml"', 'or HERE.parent / "data" / "setup.toml"'), "utf-8")
    script = (to / "src/install.ps1").read_text("utf-8")            # it would find the programs of this PC again
    (to / "src/install.ps1").write_text(re.sub(r"(?s)function Update-Path \{.*?\n\}", "function Update-Path {}", script, count=1), "utf-8")
    (to / "src/shell").mkdir(exist_ok=True)
    (to / "src/shell/package.json").write_text('{"devDependencies": {"electron": "44.13.3"}}', "utf-8")
    (to / "src/app.py").write_text('import sys, pathlib; pathlib.Path(__file__).with_name("started").write_text(sys.argv[0], "utf-8")\n', "utf-8")
    (to / "src/doctor.py").write_text('import os, sys; print("    PASS  stand-in"); sys.exit(int(os.environ.get("DOCTOR", 0)))\n', "utf-8")
    (to / "requirements.txt").write_text(needs, "utf-8")
    if venv:
        shutil.copytree(venv / ".venv", to / ".venv")
    return to


# Everything that could reach the internet or change this PC, as a function that only writes down that it was called. Functions win over programs.
STAND = r"""
function global:Log($t) { [IO.File]::AppendAllText($env:STAND_LOG, "$t`n") }
function global:winget { Log "winget $args"; $global:LASTEXITCODE = 1 }
function global:npm { Log "npm $args"; $global:LASTEXITCODE = 1 }
function global:npm.cmd { Log "npm $args"; $global:LASTEXITCODE = 1 }
function global:cmd { Log "cmd $args"; $global:LASTEXITCODE = 1 }
function global:powershell { Log "powershell $args"; $global:LASTEXITCODE = 1 }
function global:nvidia-smi { $env:STAND_CARD }
function global:Start-Process { Log "start $args" }
function global:Invoke-RestMethod { throw 'nothing answers here' }
function global:Invoke-WebRequest { param([switch]$UseBasicParsing, $Uri, $OutFile, $ErrorAction)
    if ("$Uri" -like 'http://127.0.0.1:*') { return Microsoft.PowerShell.Utility\Invoke-WebRequest -UseBasicParsing $Uri -OutFile $OutFile -ErrorAction Stop }
    Log "web $Uri"
    if ($env:STAND_OFFLINE) { throw 'The remote name could not be resolved' }
    if ("$Uri" -like '*.zip') { Copy-Item -LiteralPath $env:STAND_ZIP $OutFile } else { [IO.File]::WriteAllText($OutFile, "# $Uri`nparam([switch]`$NoAutoStart, [switch]`$NoConnect)") } }
function global:New-Object { param($TypeName, $ArgumentList, $ComObject)
    if (-not $ComObject) { if ($null -ne $ArgumentList) { return Microsoft.PowerShell.Utility\New-Object $TypeName -ArgumentList $ArgumentList } else { return Microsoft.PowerShell.Utility\New-Object $TypeName } }
    [pscustomobject]@{} | Add-Member ScriptMethod CreateShortcut { param($p) Log "icon $([IO.Path]::GetFileName($p))"; (Microsoft.PowerShell.Utility\New-Object -ComObject WScript.Shell).CreateShortcut($env:STAND_ICON) } -PassThru }
function global:Get-Command { param($Name, $ErrorAction)
    if ($env:STAND_AWAY -and $Name -in ($env:STAND_AWAY -split ',')) { return }
    Microsoft.PowerShell.Core\Get-Command $Name -ErrorAction SilentlyContinue }
"""


def quoted(path):
    return "'" + str(path).replace("'", "''") + "'"


def run(script, *args, more="", answers="", home="home", **env):
    """(what it said, exit code, which programs it called)."""
    log, me, file = HOME / "log.txt", HOME / home, HOME / "run.ps1"
    log.write_text("", "utf-8")
    for d in ("AppData/Local/Temp", "AppData/Roaming"):
        (me / d).mkdir(parents=True, exist_ok=True)
    env = {**dict(SystemRoot=WINDOWS, SystemDrive="C:", ComSpec=SYSTEM + r"\cmd.exe", PATHEXT=".COM;.EXE;.BAT;.CMD", ProgramFiles=str(me / "programs"), ProgramData=str(me / "all"),
                  PATH=f"{SYSTEM};{WINDOWS};{SYSTEM}\\WindowsPowerShell\\v1.0", USERNAME=os.environ["USERNAME"], USERPROFILE=str(me), HOMEDRIVE="Z:", HOMEPATH="\\",
                  LOCALAPPDATA=str(me / "AppData/Local"), APPDATA=str(me / "AppData/Roaming"), TEMP=str(me / "AppData/Local/Temp"), TMP=str(me / "AppData/Local/Temp"),
                  STAND_LOG=str(log), STAND_ICON=str(HOME / "icon.lnk"), STAND_CARD="0", STAND_ZIP=str(HOME / "main.zip"),
                  # and should something real be started after all, it reaches nothing
                  HTTPS_PROXY="http://127.0.0.1:9", HTTP_PROXY="http://127.0.0.1:9", NO_PROXY="127.0.0.1,localhost", PIP_RETRIES="1", PIP_DEFAULT_TIMEOUT="3", ELECTRON_MIRROR="http://127.0.0.1:9"), **env}
    file.write_text(f"{STAND}\n{more}\n& {quoted(script)} {' '.join(args)}\nexit $LASTEXITCODE", "utf-8-sig")
    r = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(file)], input=answers, env=env, timeout=300, cwd=HOME, **HIDDEN)
    return r.stdout + r.stderr, r.returncode, log.read_text("utf-8")


def setup(root, *args, **more):
    return run(root / "src/install.ps1", *args, **more)


def cmd(file, *args, answers="", **more):
    """One of the .cmd files, as a double-click starts it."""
    line = f'"{SYSTEM}\\cmd.exe" /c ""{file}" {" ".join(args)}"'
    return subprocess.run(line, input=answers, **more, **HIDDEN)


def clean_install():
    """A folder with everything in its name that a name can have."""
    global first
    first = tree("Zoë & José [new] (1) 100% don't!")
    said, code, called = setup(first, *LOCAL, "-Yes", "-Shortcut", home="Zoë Müller")
    check("a folder with spaces, accents, brackets, & and an apostrophe", code == 0 and "Ready." in said, said)
    check("  the settings are there", 'use = "claude"' in (first / "data/setup.toml").read_text("utf-8"))
    check("  Cua Driver: its maker's script, saved first and run from the file, without starting with Windows",
          "web https://cua.ai/driver/install.ps1" in called and re.search(r"powershell .*-File .*cua-driver\.ps1 -NoAutoStart", called) and (first / "data/installers/cua-driver.ps1").is_file(), called)
    check("  and without adding it to other programs. A switch that the script does not have is left out", "-NoConnect" in called and "-NoTest" not in called, called)
    check("  Claude Code: its maker's package first, its script only after that", 0 < called.find("Anthropic.ClaudeCode") < called.find("claude.ai/install.ps1"), called)
    check("  nothing is downloaded and run in one line", not re.search(r"(?i)-Command|\biex\b|Invoke-Expression", called), called)
    check("  what did not arrive is said, with another way", "It is not there yet" in said and "https://code.claude.com/docs/en/setup" in said, said)
    out = subprocess.run([POWERSHELL, "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $l=(New-Object -ComObject WScript.Shell).CreateShortcut($env:L); $l.TargetPath; $l.Arguments"],
                         env=dict(os.environ, L=str(HOME / "icon.lnk")), **HIDDEN).stdout
    check("  the icon starts this copy", str(first / ".venv/Scripts/pythonw.exe") in out and str(first / "src/start.py") in out, out)
    said, code, called = setup(first, "-Keep")
    check("twice: only what is missing is asked for, and it ends well", code == 0 and "Making a Python" not in said, said)
    check("  without -Yes and with nobody there, nothing is installed", not re.search("winget|npm|powershell|web", called) and "nobody is here to answer" in said, called + said)


def by_hand():
    """Somebody who double-clicks install.cmd and answers."""
    root = tree("by hand", first)
    said, code, called = setup(root, *LOCAL, answers="n\nn\ny\ny\n", DOCTOR="2")
    check("every question comes before the long wait", 0 < said.rfind("official installer") < said.find("Python packages"), said)
    check("a no is taken, and it says what that costs", "Left out. Without it" in said and "Left out. TerpPilot cannot start" in said and "web" not in called, said + called)
    check("only the sign-in missing: ready, an icon, and it starts when you say so", code == 0 and "Ready, except for signing in" in said and "icon TerpPilot.lnk" in called and "start " in called and "start.py" in called, said + called)


def cut_off():
    root = tree("cut off", first)
    (root / ".venv/unfinished").write_text("")
    said, code, _ = setup(root, *LOCAL, "-Yes")
    check("stopped while packages went in: a fresh Python, then on", code == 0 and "cut off halfway" in said and not (root / ".venv/unfinished").exists(), said)
    shutil.rmtree(root / ".venv/Lib/site-packages/pip")
    said, code, _ = setup(root, "-Keep", "-Yes")
    check("stopped while its Python was made: made again", code == 0 and "cut off halfway" in said, said)
    cfg = root / ".venv/pyvenv.cfg"
    cfg.write_text(re.sub(r"(?m)^(home|executable|command) = .*", r"\1 = nowhere", cfg.read_text("utf-8")), "utf-8")
    said, code, _ = setup(root, "-Keep", "-Yes")
    check("the Python it came from was uninstalled: made again", code == 0 and "is gone" in said, said)
    check("  the settings are still there", (root / "data/setup.toml").is_file())


def no_python():
    root = tree("no python")
    said, code, called = setup(root, *LOCAL, "-Yes", STAND_AWAY="py,python,winget")
    check("no Python and no winget: says exactly which one to get", code == 1 and "python-3119" in said and "winget" not in called, said)
    said, code, called = setup(root, *LOCAL, "-Yes", STAND_AWAY="py,python")
    check("no Python, winget fails: for this user first, then for all", called.count("Python.Python.3.11") == 2 and called.find("--scope user") > 0 and code == 1, called)
    said, code, called = setup(root, *LOCAL, answers="n\n", STAND_AWAY="py,python")
    check("no Python and a no: winget is left alone", "winget" not in called and code == 1, called)
    said, code, called = setup(root, *LOCAL, "-Yes", more="function global:py { $global:LASTEXITCODE = 0; '' }", STAND_AWAY="python,winget")          # what it says for one that does not fit
    check("only a Python that does not fit: not taken", code == 1 and "next to any other Python" in said and not (root / ".venv").exists(), said)


def no_way_through():
    root = tree("offline", first, "a-package-that-is-not-there==1.0\n")
    said, code, _ = setup(root, *LOCAL, "-Yes")
    check("no way to the packages: in plain words, and it stops there", code == 1 and ("HTTPS_PROXY" in said or "internet connection" in said) and "Health check" not in said, said)
    check("  that does not count as cut off", not (root / ".venv/unfinished").exists())
    script = (PUBLIC / "src/install.ps1").read_text("utf-8")
    body = script[script.index("$Stopped ="):script.index("$env:PYTHONUTF8")] + script[script.index("function Get-Why"):script.index("function Update-Path")]
    for text, want in [("ERROR: Could not install packages due to an OSError: [WinError 5] Access is denied", "Another program holds"), ("OSError: [Errno 28] No space left on device", "disk is full"),
                       ("ProxyError('Cannot connect to proxy.', OSError('Tunnel connection failed: 407 Proxy Authentication Required'))", "proxy"),
                       ("SSLError(SSLCertVerificationError(1, 'CERTIFICATE_VERIFY_FAILED", "encrypted"), ("NewConnectionError: getaddrinfo failed\nERROR: No matching distribution found for x", "internet"),
                       ("ERROR: No matching distribution found for x", "Python 3.11"), ("(from versions: none)\nERROR: No matching distribution", "pypi.org did not answer"), ("NameResolutionFailure Der Remotename", "internet"), ("[WinError 225] the file contains a virus", "security software"), ("what is this", "lines above")]:
        r = subprocess.run([POWERSHELL, "-NoProfile", "-Command", body + "\nGet-Why $env:SAID"], env=dict(os.environ, SAID=text), **HIDDEN)
        check(f"  {text[:46]!r}: {want}", want in r.stdout, r.stdout + r.stderr)
    said, _, _ = setup(first, "-Keep", "-Yes", more="function global:powershell { Remove-Item -LiteralPath $args[[array]::IndexOf($args, '-File') + 1]; 'gone' }")          # what it looks like when a virus scanner takes the script
    check("security software stops a step: said, with the maker's own page", "security software on this PC stopped" in said and "https://cua.ai/docs/cua-driver" in said, said)
    every = "\n".join(p.read_text("utf-8") for p in [*PUBLIC.glob("*.cmd"), PUBLIC / "get.ps1", *(PUBLIC / "src").glob("*.ps1"), PUBLIC / "src/doctor.py", PUBLIC / "src/configure.py"])
    check("  and nowhere is anybody told to weaken it", not re.search(r"(?i)exclusion|whitelist|allow ?list|(?:turn|switch) off (?:your |the )?(?:antivirus|defender|security)|allow what", every))


def wrong_places():
    long = tree("a" * 60 + "/" + "b" * 60)
    said, code, _ = setup(long, *LOCAL, "-Yes", more="function global:Get-ItemProperty { [pscustomobject]@{ LongPathsEnabled = 0 } }")
    check("a folder name that is too long: said before anything is loaded", code == 1 and "too long for Windows" in said and not (long / ".venv").exists(), said)
    root, me = tree("read only"), os.environ["USERNAME"]
    subprocess.run(["icacls", str(root), "/deny", f"{me}:(WD,AD)"], **HIDDEN)
    try:
        said, code, _ = setup(root, *LOCAL, "-Yes")
        check("no right to write there: where to put it instead", code == 1 and "Nothing can be written" in said, said)
    finally:
        subprocess.run(["icacls", str(root), "/remove:d", me], **HIDDEN)
    said, _, _ = setup(tree("cloud/TerpPilot", first), *LOCAL, "-Yes", OneDrive=str(HOME / "cloud"))
    check("inside OneDrive: a word about it", "OneDrive copies" in said, said)
    alone = HOME / "Temp1_TerpPilot-main.zip"
    alone.mkdir()
    shutil.copyfile(PUBLIC / "install.cmd", alone / "install.cmd")
    r = cmd(alone / "install.cmd", "-Yes")
    check("run from inside the ZIP: unpack it first", r.returncode == 1 and "Extract All" in r.stdout, r.stdout + r.stderr)
    root = tree("R&D (2)")
    (root / "src/install.ps1").write_text('param($A) "got $A in $PSScriptRoot"; exit 7', "utf-8-sig")
    r = cmd(root / "install.cmd", "hello", env=dict(os.environ, PSModulePath=r"C:\Program Files\PowerShell\7\Modules"))
    check("install.cmd in a folder with & and brackets: runs, and hands the result on", r.returncode == 7 and f"got hello in {root}" in r.stdout and "recognized" not in r.stderr, (r.returncode, r.stdout, r.stderr))


def running():
    root = tree("running", first)
    for name, words, want in ("the app", [], "choose Quit"), ("an agent's connection", ["terppilot.py", "mcp"], "Close that app"), ("another setup", [r"src\configure.py"], "in another window"):
        p = subprocess.Popen([str(root / ".venv/Scripts/python.exe"), "-c", "import time; time.sleep(60)", *words], creationflags=0x08000000)
        try:
            said, code, _ = setup(root, "-Keep", "-Yes")
            check(f"while {name} is running: says what to close", code == 1 and want in said, said)
        finally:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], **HIDDEN)


def the_card():
    root = tree("card", first)
    said, _, _ = setup(root, "-Brain", "claude", "-Voice", "local", answers="n\n" * 9, STAND_CARD="8192")
    check("8 GB card, brain elsewhere: it asks about hearing with it", "Hear with your NVIDIA card?" in said, said)
    (root / "data/setup.toml").write_text('[brain]\nuse = "local"\nmodel = "m"\n[voice]\nuse = "local"\n', "utf-8")
    said, _, _ = setup(root, "-Voice", "local", answers="n\n" * 9, STAND_CARD="8192")
    check("8 GB card with the model on it: the processor hears, without a question", "the model needs all of it" in said and "Hear with" not in said, said)
    said, _, _ = setup(root, "-Keep", "-Yes", STAND_CARD="24576")
    check("an update does not switch the card on by itself", "NVIDIA card (about" not in said, said)
    said, _, _ = setup(root, "-Brain", "claude", "-Voice", "local", "-Yes", STAND_CARD="")
    check("no NVIDIA card: not a word about one", "NVIDIA" not in said, said)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def the_window():
    """Electron, from a server on this PC that has a very small one."""
    site, name = HOME / "mirror/v44.13.3", "electron-v44.13.3-win32-x64.zip"
    site.mkdir(parents=True)
    with zipfile.ZipFile(site / name, "w") as z:
        z.writestr("electron.exe", "x")
        z.writestr("version", "44.13.3")
    right = hashlib.sha256((site / name).read_bytes()).hexdigest()
    sums = "0" * 64 + " *electron-v44.13.3-win32-arm64.zip\n{} *" + name + "\n"
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(site.parent)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root, at = tree("window [x]", first), f"http://127.0.0.1:{server.server_port}/"
    dist = root / "src/shell/node_modules/electron/dist"
    (site / "SHASUMS256.txt").write_text(sums.format("1" * 64))
    said, _, _ = setup(root, *LOCAL, "-Yes", ELECTRON_MIRROR=at)
    check("a window that is not what was published: not used", "not what Electron published" in said and not dist.exists(), said)
    (site / "SHASUMS256.txt").write_text(sums.format(right))
    said, _, _ = setup(root, *LOCAL, "-Yes", ELECTRON_MIRROR=at)
    check("the window, without Node", (dist / "electron.exe").is_file() and not (dist.parent / "new").exists(), said)
    said, _, _ = setup(root, "-Keep", "-Yes", ELECTRON_MIRROR=at)
    check("  the second time it is not fetched", "The window" not in said, said)
    (dist / "version").write_text("44.0.0")
    said, _, _ = setup(root, "-Keep", "-Yes", ELECTRON_MIRROR=at)
    check("  an update brings the newer one", (dist / "version").read_text() == "44.13.3", said)
    (dist / "version").write_text("44.0.0")
    said, _, _ = setup(root, "-Keep", "-Yes")
    check("  and without internet the old one stays", (dist / "electron.exe").is_file() and "Not there" not in said, said)
    server.shutdown()


def starting():
    root = tree("start me & go", first)
    r, end = cmd(root / "start.cmd"), root / "src/started"
    for _ in range(100):
        if end.exists() and end.read_text("utf-8"):
            break
        time.sleep(.1)
    check("start.cmd starts the app", r.returncode == 0 and end.exists() and end.read_text("utf-8").endswith("app.py"), r.stdout + r.stderr)
    (root / ".venv/unfinished").write_text("")
    r = cmd(root / "start.cmd")
    check("start.cmd after a cut-off setup: says what to run", r.returncode == 1 and "Run install.cmd" in r.stdout, r.stdout)
    (root / "src/app.py").write_text("import a_package_that_is_missing\n", "utf-8")
    code = "import ctypes, runpy, sys; ctypes.windll.user32.MessageBoxW = lambda *a: print(a[1]); runpy.run_path(sys.argv[1], run_name='__main__')"
    r = subprocess.run([sys.executable, "-c", code, str(root / "src/start.py")], **HIDDEN)
    check("a missing package is said, not swallowed", "a_package_that_is_missing" in r.stdout and "install.cmd" in r.stdout, r.stdout + r.stderr)


def getting():
    """The one line from the README, and update.cmd. The project on GitHub is a folder here."""
    here = HOME / "github/TerpPilot-main"
    shutil.copytree(first, here, ignore=shutil.ignore_patterns(".venv", "data", "node_modules", "__pycache__"))
    shutil.make_archive(str(HOME / "main"), "zip", here.parent)
    me, to = "someone new", HOME / "someone new/TerpPilot"
    said, code, called = run(PUBLIC / "get.ps1", home=me, STAND_AWAY="git", STAND_OFFLINE="1")
    check("no internet: says so, and leaves nothing half behind", code == 1 and "internet connection" in said and not to.exists() and not to.with_name("TerpPilot.part").exists(), said)
    to.with_name("TerpPilot.part").mkdir(parents=True)
    said, code, called = run(PUBLIC / "get.ps1", home=me, STAND_AWAY="git")
    check("without git: the ZIP, into the user folder, then the installer", (to / "src/app.py").is_file() and "-Shortcut" in called and str(to) in called, said + called)
    check("  no leftovers", not to.with_name("TerpPilot.part").exists() and not list((HOME / me / "AppData/Local/Temp").glob("terppilot-*")))
    check("  a setup that failed ends as failed", code == 1, said)
    (to / "data").mkdir()
    (to / "data/setup.toml").write_text('[brain]\nuse = "claude"\n', "utf-8")
    (to / "README.md").write_text("old", "utf-8")
    said, code, called = run(to / "get.ps1", home=me, STAND_AWAY="git")
    check("an update by ZIP: new files, same settings", (to / "README.md").read_text("utf-8") != "old" and (to / "data/setup.toml").is_file(), said)
    check("  it keeps the settings and does not say yes for anybody", "-Keep" in called and "-Yes" not in called, called)
    other = HOME / "mine"
    other.mkdir()
    (other / "thesis.txt").write_text("x")
    said, code, called = run(PUBLIC / "get.ps1", home=me, TERPPILOT_HOME=str(other), STAND_AWAY="git")
    check("somebody else's folder is not touched", code == 1 and [p.name for p in other.iterdir()] == ["thesis.txt"], said)
    git = shutil.which("git")
    if not git:
        return
    alone = dict(os.environ, GIT_CONFIG_GLOBAL=str(HOME / "gitconfig"), GIT_CONFIG_NOSYSTEM="1")
    (HOME / "gitconfig").write_text("[user]\nname = t\nemail = t@example.com\n[core]\nautocrlf = false\n", "utf-8")

    def commit(text):
        (here / "README.md").write_text(text, "utf-8")
        for a in (["add", "."], ["commit", "-qm", text]):
            subprocess.run([git, *a], cwd=here, env=alone, check=True, **HIDDEN)
    subprocess.run([git, "init", "-qb", "main"], cwd=here, env=alone, check=True, **HIDDEN)
    commit("one")
    source = dict(GIT_CONFIG_GLOBAL=str(HOME / "gitconfig"), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0=f"url.{here.as_uri()}.insteadOf",
                  GIT_CONFIG_VALUE_0="https://github.com/OnlyTerp/TerpPilot.git", PATH=f"{Path(git).parent};{SYSTEM};{WINDOWS}")
    me, to = "with git", HOME / "with git/TerpPilot"
    said, code, called = run(PUBLIC / "get.ps1", home=me, **source)
    check("with git: a clone", (to / ".git").is_dir() and "web " not in called, said + called)
    commit("two")
    said, code, called = run(to / "get.ps1", home=me, **source)
    check("  and an update", (to / "README.md").read_text("utf-8") == "two", said)
    commit("three")
    (to / "README.md").write_text("my own", "utf-8")
    said, code, called = run(to / "get.ps1", home=me, **source)
    check("  a file you changed yourself: kept, and it says how to go on", code == 1 and "git stash" in said and (to / "README.md").read_text("utf-8") == "my own", said)
    source["GIT_CONFIG_KEY_0"] = "url.file:///nowhere/.insteadOf"
    said, code, called = run(to / "get.ps1", home=me, **source)
    check("  an update without internet: says that, and nothing about your changes", code == 1 and "internet connection" in said and "git stash" not in said, said)
    said, code, called = run(PUBLIC / "get.ps1", home="blocked", **source)
    check("  git cannot get out: the ZIP instead", (HOME / "blocked/TerpPilot/src/app.py").is_file() and "web " in called, said)


def removing():
    root, me = tree("remove me", first), HOME / "goer"
    hub = me / ".cache/huggingface/hub"
    for p in (root / "data/calls", root / "addons/dice", hub / "models--Systran--faster-whisper-base.en/x", hub / "models--someone--else"):
        p.mkdir(parents=True)
    (root / "src/start.py").chmod(0o444)
    (root / "holiday.jpg").write_text("x")
    keep = HOME / "elsewhere"
    keep.mkdir()
    (keep / "precious.txt").write_text("x")
    subprocess.run([SYSTEM + r"\cmd.exe", "/c", "mklink", "/J", str(root / "lab"), str(keep)], **HIDDEN)
    said, code, _ = run(root / "src/remove.ps1", home="goer")
    check("nobody there to say yes: nothing is removed", (root / "src/app.py").is_file() and "Nothing was removed" in said, said)
    said, code, called = run(root / "src/remove.ps1", home="goer", answers="y\nn\ny\n")
    check("remove: the program is gone", not any((root / n).exists() for n in (".venv", "src", "install.cmd")), said)
    check("  what is yours stays when you say no", (root / "data/calls").is_dir() and (root / "addons/dice").is_dir() and (root / "holiday.jpg").is_file(), said)
    check("  a link is taken away, not what is behind it", not (root / "lab").exists() and (keep / "precious.txt").is_file())
    check("  its speech models go, others stay", [p.name for p in hub.iterdir()] == ["models--someone--else"], [p.name for p in hub.iterdir()])
    # remove.ps1 looks at the desktop, and only reads there: an icon that starts another copy is not its own
    root = tree("remove all")
    (root / "data").mkdir()
    r = cmd(root / "remove.cmd", answers="y\ny\n" + "n\n" * 6, cwd=root, env=dict(os.environ, USERPROFILE=str(me), LOCALAPPDATA=str(me / "nothing"), HF_HOME=str(me / "nothing")))
    check("remove.cmd: everything, itself included", not (root / "remove.cmd").exists() and not (root / "data").exists() and "Done" in r.stdout and "cannot be found" not in r.stderr, r.stdout + r.stderr)


def choosing():
    """configure.py, in this Python, with servers that are not there."""
    os.environ["TERPPILOT_SETUP"] = str(HOME / "chosen.toml")
    os.environ.pop("OPENROUTER_API_KEY", None)
    sys.path.insert(0, str(first / "src"))
    import configure
    import parts
    asked, said, file, ollama = [], [], parts.FILE, ("Ollama", "http://127.0.0.1:11434/v1")

    def go(*args, answer=(), found=(), card=0, sizes=None):
        """found: what each look for servers sees."""
        answer, found, real = list(answer), list(found), builtins.input
        asked.clear(), said.clear()
        configure.servers, configure.card, configure.quick = lambda: found.pop(0) if found else [], lambda: card, lambda *a: False
        configure.ollama, configure.sizes, configure.can, configure.roomy = lambda a: "x" if sizes else None, lambda r: sizes, lambda *a: [], lambda r, m: m
        configure.print = lambda *a, **k: said.append(" ".join(map(str, a)))

        def ask(question=""):
            asked.append(question)
            if not answer:
                raise EOFError
            return answer.pop(0)
        builtins.input, sys.argv = ask, ["configure.py", *args]
        try:
            configure.main()
            return parts.read()
        except (SystemExit, EOFError, parts.Wrong) as e:
            return e
        finally:
            builtins.input = real
    s = go(answer=["", ""])
    check("Enter twice: Claude and the live voice", s["brain"]["use"] == "claude" and s["voice"]["use"] == "chatgpt", said)
    had = '[brain]\nuse = "local"\nmodel = "m"\neffort = "none"\n\n[thinker]\nuse = "claude"\n\n[voice]\nuse = "local"\nname = "Zira"\n\n[ears]\nuse = "large"\n\n[addons]\nleave_out = ["media"]\n'
    file.write_text(had, "utf-8")
    go(answer=[""])
    check("run again and just press Enter: nothing changes", file.read_text("utf-8") == had, said)
    s = go("--voice", "none", "--yes")
    check("only another voice: the brain, thinker and add-ons stay", s["brain"]["effort"] == "none" and s["voice"]["use"] == "none" and s["thinker"]["use"] == "claude" and s["addons"]["leave_out"] == ["media"], s)
    file.write_text(had, "utf-8")
    s = go("--brain", "chatgpt", "--yes")
    check("only another brain: the voice does not move to the cloud by itself", s["voice"] == dict(use="local", name="Zira") and s["brain"]["use"] == "chatgpt" and s["ears"]["use"] == "large", s)
    check("  and it says that the thinker went", any("setup.before.toml" in x for x in said) and s["thinker"]["use"] == "chatgpt", said)
    s = go("--brain", "local", "--voice", "local", answer=[""], found=[[], [(*ollama, ["m"])]])
    check("no model server yet: it waits and looks again", isinstance(s, dict) and s["brain"]["use"] == "local" and len(asked) == 1, (s, said))
    s = go("--brain", "local", "--yes")
    check("  with -Yes it stops instead", isinstance(s, SystemExit) and not asked, s)
    s = go("--brain", "local", "--voice", "local", answer=["9", "2"], found=[[(*ollama, ["big:27b", "small:4b"])]], card=8, sizes={"big:27b": 17.0, "small:4b": 3.0})
    check("8 GB card: it says which model is too big, and a wrong number is asked again", s["brain"]["model"] == "small:4b" and any("big:27b, 17 GB. Too big for your 8 GB card" in x for x in said) and len(asked) == 2, said)
    s = go("--brain", "api", "--voice", "none", answer=["OPENROUTER_API_KEY", "a/b"])
    check("an OpenRouter key goes to OpenRouter", s["brain"].get("address") == "https://openrouter.ai/api/v1" and any("not set on this PC" in x for x in said), (s, said))
    s = go("--brain", "api", "--voice", "none", answer=["sk-or-v1-0123"])
    check("a key itself is never taken", isinstance(s, SystemExit) and "sk-or" not in file.read_text("utf-8"), s)
    file.write_text("[brain\n", "utf-8")
    s = go("--yes")
    check("a settings file with a mistake is not written over", isinstance(s, parts.Wrong) and file.read_text("utf-8") == "[brain\n", s)
    file.write_text('[brain]\nuse = "claude"\n\n[voice]\nuse = "local"\n\n[ears]\nuse = "small"\n', "utf-8")
    got = []
    sys.modules["faster_whisper"] = types.SimpleNamespace(download_model=got.append)
    s = go("--ears", "gpu")
    check("the card is switched on: the better model", s["ears"]["use"] == "auto" and got[:1] == ["distil-large-v3"], (s, got))
    s = go("--ears", "cpu", "--device")
    check("-Gpu off really means off", s["ears"]["device"] == "cpu", s)

    def nothing(name):
        raise OSError("We couldn't connect to huggingface.co\nmore")
    sys.modules["faster_whisper"].download_model = nothing
    s = go("--ears", "cpu")
    check("no way to the speech models: in plain words, no traceback", isinstance(s, SystemExit) and any("install.cmd -Keep" in x for x in said), said)


def the_health_check():
    """doctor.py, with the parts that look at this PC taken out."""
    sys.path[:0] = [str(PUBLIC / "src"), str(first / "src")]
    import parts
    parts.FILE, parts.NOW = HOME / "none.toml", None
    spec = importlib.util.spec_from_file_location("doctor", PUBLIC / "src/doctor.py")           # the stand-in has the same name
    d = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d)
    d.SHORT, d.ARGS, d.HERE = True, types.SimpleNamespace(json=False, ask=False, patience=.3), first / "src"
    real = d.importlib.import_module
    d.importlib.import_module = lambda name: (_ for _ in ()).throw(ImportError("x"))
    d.packages()
    check("started with another Python: says which one to use", r".venv\Scripts\python src\doctor.py" in d.rows[-1]["fix"], d.rows[-1])
    d.HERE = HOME
    d.packages()
    d.importlib.import_module = real
    check("packages that stay missing: the way out is not the same again", "delete the folder .venv" in d.rows[-1]["fix"], d.rows[-1])
    import winreg
    had = winreg.OpenKey, winreg.QueryValueEx
    winreg.OpenKey, winreg.QueryValueEx = lambda *a: contextlib.nullcontext(), lambda *a: ("Deny", 1)
    d.microphone(dict(voice=dict(use="chatgpt")))
    check("Windows keeps the microphone from programs: said before the first call", d.rows[-1]["needed"] and not d.rows[-1]["ok"] and "Let desktop apps" in d.rows[-1]["fix"], d.rows[-1])
    winreg.QueryValueEx = lambda *a: ("Allow", 1)
    n = len(d.rows)
    d.microphone(dict(voice=dict(use="none")))
    check("  typing only: not asked about", len(d.rows) == n)
    d.microphone(dict(voice=dict(use="local")))
    winreg.OpenKey, winreg.QueryValueEx = had
    check("  allowed: fine, and no microphone at all is only a note", d.rows[n]["ok"] and not d.rows[n + 1]["needed"], d.rows[n:])

    ended, had = [], {n: sys.modules.get(n) for n in ("brain", "configure")}
    slow = types.SimpleNamespace(ask=lambda text: time.sleep(30), kill=lambda: ended.append("kill"), close=lambda: ended.append("close"))
    quick = types.SimpleNamespace(ask=lambda text: dict(final="MANGO", total=900), kill=lambda: ended.append("kill"), close=lambda: ended.append("close"))
    sys.modules["configure"] = types.SimpleNamespace(models=lambda address: ["tiny"])
    seen, tiny = [], dict(use="local", address="http://127.0.0.1:9/v1", model="tiny", context=32768)
    for one in slow, quick:
        sys.modules["brain"], t = types.SimpleNamespace(make=lambda *a, one=one, **k: one, Down=RuntimeError, plainly=str), time.time()
        d.mind("brain", tiny, False)
        time.sleep(.2)
        seen.append((d.rows[-1]["ok"], round(time.time() - t) < 5, ended[:]))
        ended.clear()
    check("a model that is there but takes for ever: given up in time, called too slow, and its question ended", seen[0] == (False, True, ["kill"]) and any("too slow for this model" in r["fix"] for r in d.rows), seen)
    check("  a quick one passes", seen[1] == (True, True, ["close"]), seen)
    for n, m in had.items():
        sys.modules.pop(n) if m is None else sys.modules.update({n: m})

    def ends(**wrong):
        """How it ends when only this is wrong."""
        d.rows.clear()
        d.packages, d.hands, d.microphone, d.ears, d.mind = lambda: True, lambda: None, lambda s: None, lambda s: None, lambda *a: None
        d.signed_in = lambda use: d.row(f"Signed in to {use}", not wrong.get("sign"))
        d.hands = lambda: d.row("Cua Driver", not wrong.get("hands"))
        sys.modules["stage"], out, end = types.SimpleNamespace(ELECTRON=HOME / "x"), [], os._exit
        os._exit = out.append
        try:
            d.main()
        finally:
            os._exit = end
        return out[0]
    check("it ends with 0, with 2 when only a sign-in is missing, else with 1", (ends(), ends(sign=1), ends(sign=1, hands=1)) == (0, 2, 1), (ends(), ends(sign=1), ends(sign=1, hands=1)))


def the_proxy():
    """A company's proxy: this PC itself is reached directly, everything else is looked for behind it."""
    sys.path.insert(0, str(first / "src"))
    import parts
    names = ("HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY")
    had = {k: os.environ.pop(k, None) for k in names}
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(HOME / "models")))
    (HOME / "models/v1").mkdir(parents=True)
    (HOME / "models/v1/models").write_text(json.dumps(dict(data=[dict(id="m")])))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        os.environ.update(HTTPS_PROXY="http://proxy.example:3128", HTTP_PROXY="http://proxy.example:3128")
        check("the internet is looked for behind the proxy", parts.door("api.anthropic.com", 443) == ("proxy.example", 3128), parts.door("api.anthropic.com", 443))
        check("  a model on this PC is not", parts.door("127.0.0.1", 11434) == ("127.0.0.1", 11434))
        r = subprocess.run([sys.executable, "-c", "import configure, sys; print(configure.models(sys.argv[1]))", f"http://127.0.0.1:{server.server_port}/v1"], cwd=first / "src", **HIDDEN)
        check("  and it is found", "['m']" in r.stdout, r.stdout + r.stderr)
        if FLAT:                    # the way app.py looks, cut out of it, because the whole app would start more
            sys.path.insert(0, str(FLAT)); import line; line.parts = parts
            source, space = (FLAT / "app.py").read_text("utf-8"), dict(parts=parts, line=line, threading=threading)
            exec(source[source.index("def missing("):source.index("def edge(")], space)
            os.environ["HTTPS_PROXY"] = os.environ["HTTP_PROXY"] = "http://127.0.0.1:9"
            real, parts.at_home = parts.at_home, lambda m: False
            check("a proxy that is gone: the direct way counts too", space["missing"]([("here", "127.0.0.1", server.server_port)]) == [])
            parts.at_home = real
        os.environ["HTTPS_PROXY"] = os.environ["HTTP_PROXY"] = ""
        check("no proxy: straight there", parts.door("api.anthropic.com", 443) == ("api.anthropic.com", 443))
    finally:
        server.shutdown()
        for k in names:
            os.environ.pop(k, None)
        os.environ.update({k: v for k, v in had.items() if v is not None})


if __name__ == "__main__":
    want = sys.argv[1:]
    for part in (clean_install, by_hand, cut_off, no_python, no_way_through, wrong_places, running, the_card, the_window, starting, getting, removing, choosing, the_health_check, the_proxy):
        if part is clean_install or not want or any(w in part.__name__ for w in want):
            print(f"\n{part.__name__.replace('_', ' ')}", flush=True)
            try:
                part()
            except Exception as e:
                check(part.__name__, False, repr(e))
    shutil.rmtree(HOME, onerror=lambda do, path, _: (os.chmod(path, 0o666), do(path)))          # git's files are read-only
    print(f"\n{good} of {good + bad}")
    sys.exit(bool(bad))
