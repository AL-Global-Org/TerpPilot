"""Add-ons that somebody else wrote. kit/GUIDE.md says how to make one; kit/kit.py makes and checks them.

One runs only when its name stands in data/setup.toml, and it says in its addon.toml what it needs. That is checked in two places: its code is
read before it is loaded, and what it gets to work with has only the things it asked for. This keeps an honest add-on honest and makes a careless
one fail early. It is no cage: Python code that wants to get out can get out. So read an add-on, or let somebody you trust read it, before you use it.
"""
import ast
import importlib.util
import inspect
import re
import sys
import time
import tomllib
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACES = (HERE.parent / "addons", HERE.parent / "data" / "addons")       # shipped ones, and his own
# What an add-on can ask for, in the words he reads, and what it gets for it.
MAY = dict(
    windows=("read the window in front and work in it", {"desktop", "screens", "step"}),
    words=("know what you said", {"said", "talk"}),
    speak=("say things out loud", {"say", "know", "live"}),
    show=("show things in the bar and on the screen", {"push", "shell", "draw"}),
    brain=("ask your AI models, which counts towards your plan", {"brain"}),
    files=("read and write files", set()),
    programs=("start programs and use Windows directly", set()),
    network=("use the internet", set()),
    private=("keep what it finds out of TerpPilot's own logs", set()))
ALWAYS = {"approve", "log", "data", "here", "name"}
PLAIN = set("""__future__ abc array base64 bisect calendar collections colorsys contextlib copy dataclasses datetime decimal difflib enum fractions functools hashlib heapq html
    itertools json locale logging math numbers operator queue random re secrets statistics string struct textwrap threading time tomllib traceback typing unicodedata uuid zoneinfo numpy""".split())
WANTS = {**dict.fromkeys("csv fnmatch glob gzip io os pathlib shutil sqlite3 tarfile tempfile zipfile PIL".split(), "files"),
         **dict.fromkeys("comtypes ctypes multiprocessing psutil subprocess win32api win32com win32con win32gui winreg winsound".split(), "programs"),
         **dict.fromkeys("aiohttp asyncio email ftplib http httpx imaplib mcp requests smtplib socket ssl urllib webbrowser websockets".split(), "network")}
ACTS = {"add", "put", "pour", "chars", "choose", "seek", "loud", "travel", "leave_full", "close_tab", "hands", "opener", "doc", "eyes"}      # and these, or they lead to what does
HANDS = {"click", "tap", "set", "write", "chord", "key", "type", "press", "drag", "visit"}      # on a window these act without asking anybody
SECRET = {"eval", "exec", "compile", "__import__", "globals", "vars", "breakpoint", "input"}
PARTS = dict(serve=2, quick=2, told=1, around=0, stop=0, close=0)         # what the app calls on an Addon, and with how many things
SLIPS = (AttributeError, LookupError, NameError, TypeError, ArithmeticError, AssertionError, UnicodeError)        # a mistake in the code, never a sentence for the user


class Bad(RuntimeError):
    """Why an add-on is not loaded, in plain words."""


def place(e, folder):
    """Where in the add-on it went wrong, and how: "addon.py line 33: KeyError: 'n'"."""
    at = next((f for f in reversed(traceback.extract_tb(e.__traceback__)) if Path(f.filename).is_relative_to(folder)), None)
    return (f"{Path(at.filename).name} line {at.lineno}: " if at else "") + f"{type(e).__name__}: {str(e)[:120]}"


def manifest(folder):
    """What the add-on says about itself."""
    try:
        m = tomllib.loads((folder / "addon.toml").read_text("utf-8-sig"))
    except OSError:
        raise Bad(f"{folder.name} has no addon.toml")
    except ValueError as e:
        raise Bad(f"{folder.name}: addon.toml cannot be read: {str(e)[:100]}")
    for field in ("name", "about", "author", "version"):
        if not isinstance(m.get(field), str) or not m[field].strip():
            raise Bad(f"{folder.name}: addon.toml does not say its {field}")
    if m["name"] != folder.name or not re.fullmatch(r"[a-z][a-z0-9_]{1,23}", m["name"]):
        raise Bad(f"{folder.name}: addon.toml says name = \"{m['name']}\". It has to be the folder's name, in small letters")
    unknown = [x for x in m.get("may", []) if x not in MAY] if isinstance(m.get("may"), list) else None
    if unknown is None:
        raise Bad(f"{folder.name}: addon.toml has no list called may. Without needs it is may = []")
    if unknown:
        raise Bad(f"{folder.name}: it asks for {', '.join(map(str, unknown))}. There are {', '.join(MAY)}")
    return m


def needs(folder):
    """What its code really uses: {permission: where}, and what no add-on may do at all."""
    used, never, own = {}, [], {p.stem for p in folder.glob("*.py")} | {p.name for p in folder.iterdir() if p.is_dir()}
    for path in sorted(folder.glob("**/*")):
        if path.suffix.casefold() in (".pyc", ".pyd", ".pyw") and not (path.parent.name == "__pycache__" and ".cpython-" in path.name):
            never.append(f"{path.name} is Python that is not read here. Only .py files can be used")
        if path.suffix.casefold() != ".py" or not path.is_file():
            continue
        if path.parent == folder and path.name == "test.py":        # by its letters: to Windows Test.py is the same file, to import it is not
            continue                            # runs only when somebody checks the add-on. So no other file may import it
        try:
            tree = ast.parse(path.read_text("utf-8-sig"))
        except (SyntaxError, ValueError) as e:
            raise Bad(f"{folder.name}: {path.name} is not valid Python: {str(e)[:100]}")
        for n in ast.walk(tree):
            at = f"{path.name}:{getattr(n, 'lineno', 0)}"
            if isinstance(n, ast.ImportFrom) and n.level:                   # a file of its own
                if n.level > 1 or "test" in [(n.module or "").split(".")[0], *(a.name for a in n.names if not n.module)]:
                    never.append(f"{at} imports {'test.py, which nobody checks' if n.level == 1 else 'from outside its own folder'}")
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                for full in [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""]:
                    top = full.split(".")[0]
                    if top in WANTS:
                        used.setdefault(WANTS[top], f"{at} imports {top}")
                    elif top not in PLAIN:
                        never.append(f"{at} imports {top}" + (f". For a file of its own, write: from .{top} import ..." if top in own else ", which add-ons cannot use"))
            elif isinstance(n, ast.Name) and n.id in SECRET:
                never.append(f"{at} uses {n.id}")
            elif isinstance(n, ast.Name) and n.id == "open":
                used.setdefault("files", f"{at} opens a file")
            elif isinstance(n, ast.Attribute) and n.attr in ("parent", "parents"):
                used.setdefault("files", f"{at} uses .{n.attr}, which leads out of its own folder")
            elif isinstance(n, ast.Attribute) and n.attr.startswith("__") and n.attr not in ("__name__", "__init__", "__doc__"):
                never.append(f"{at} uses {n.attr}")
            elif isinstance(n, ast.Attribute) and n.attr in ("hands", "terppilot", "_host", "approved"):
                never.append(f"{at} uses .{n.attr}, which goes around the user's yes")
            elif isinstance(n, ast.Attribute) and (isinstance(n.value, ast.Name) and n.value.id == "host" or isinstance(n.value, ast.Attribute) and n.value.attr == "host"):
                want = next((k for k, (_, gets) in MAY.items() if n.attr in gets), None)
                if want:
                    used.setdefault(want, f"{at} uses host.{n.attr}")
                elif n.attr not in ALWAYS:
                    never.append(f"{at} uses host.{n.attr}, which add-ons do not get")
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == "window":
                if n.func.attr in HANDS:
                    never.append(f"{at} calls window.{n.func.attr}. Use host.step, so the user is asked where he has to be")
                used.setdefault("windows", f"{at} uses the window")
            elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "window":
                used.setdefault("windows", f"{at} uses the window")
    return used, never


class Glass:
    """A window, or the desktop with its windows, to look at. What presses or types in it is not there, whatever name the add-on gives it."""

    def __init__(self, real):
        object.__setattr__(self, "_host", real)

    def __getattr__(self, what):
        if what in HANDS or what in ACTS or what.startswith("_"):
            raise AttributeError(f"{what} would go around the user's yes. Use host.step")
        got = getattr(self._host, what)
        return (lambda *a, **k: glass(got(*a, **k))) if callable(got) else glass(got)

    def __setattr__(self, what, value):
        raise Bad(f"an add-on tried to change {what} of a window")


def glass(x):
    if isinstance(x, dict):                 # a row, or all of them: a copy, and without the handle that could press it
        return {k: glass(v) for k, v in x.items() if k != "el"}
    if isinstance(x, list):
        return [glass(v) for v in x]
    return Glass(x) if hasattr(x, "rows") and hasattr(x, "at") and not isinstance(x, Glass) else x


class Lent:
    """The host as an add-on sees it: only what it asked for."""

    def __init__(self, host, m, folder):
        own = lambda k, v: object.__setattr__(self, k, v)
        own("_host", host)
        own("_may", ALWAYS.union(*(MAY[p][1] for p in m["may"])))
        own("name", m["name"])
        own("here", str(folder))                # where its own files are. A text and no Path: reading them still needs "files"

    def __getattr__(self, what):
        if what not in self._may:
            raise Bad(f"{self.name} did not ask for {what}")
        got = getattr(self._host, what)
        return Glass(got) if what == "desktop" else got

    def __setattr__(self, what, value):
        raise Bad(f"{self.name} tried to change {what}")

    @property
    def data(self):
        """A folder of its own. It never gets the one with the user's notes and logs."""
        folder = self._host.data / "addons-data" / self.name
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def approve(self, what, item=""):
        return self._host.approve(what, item, f"The add-on {self.name}")

    def log(self, kind, **data):
        self._host.log("addon", name=self.name, what=str(kind)[:40], **{k: str(v)[:200] for k, v in data.items() if k not in ("name", "what", "kind")})

    def step(self, step, window):
        """Do one of the planner's own steps ("click", "set", "type", "key"...) in the window. The user is asked wherever he would be asked otherwise."""
        if "step" not in self._may:
            raise Bad(f"{self.name} did not ask for windows")
        self._host.terppilot.act(step, object.__getattribute__(window, "_host") if isinstance(window, Glass) else window)


class Extra:
    """One of them, as the host uses it. It cannot be slow, loud or in the way."""
    OPEN = ()

    def __init__(self, host, folder):
        self.about = manifest(folder)
        self.name, self.host, self.late = self.about["name"], host, 0
        used, never = needs(folder)
        missing = [f"{p} ({where})" for p, where in used.items() if p not in self.about["may"]]
        if never:
            raise Bad(f"{self.name}: {never[0]}")
        if missing:
            raise Bad(f"{self.name} uses more than its addon.toml says: {missing[0]}")
        spec = importlib.util.spec_from_file_location(f"addon_{self.name}", folder / "addon.py", submodule_search_locations=[str(folder)])
        if spec is None or not (folder / "addon.py").is_file():
            raise Bad(f"{self.name} has no addon.py")
        module = importlib.util.module_from_spec(spec)
        for old in [n for n in sys.modules if n.split(".")[0] == spec.name]:
            del sys.modules[old]
        sys.modules[spec.name] = module         # so that "from .helper import ..." finds the files beside it
        self.folder = folder
        try:
            spec.loader.exec_module(module)
            if not hasattr(module, "Addon"):
                raise Bad(f"{self.name}: addon.py has no class Addon")
            self.real = module.Addon(Lent(host, self.about, folder))
        except Bad:
            raise
        except (Exception, SystemExit) as e:
            raise Bad(f"{self.name} does not start. {place(e, folder)}")
        try:
            self.fits()
        except Bad:
            hasattr(self.real, "close") and self.real.close()       # what it started already ends with it
            raise

    def fits(self):
        """Is there everything the app calls, in the shape it is called?"""
        lacks = [x for x in ("DO", "PROMPT", "serve") if not hasattr(self.real, x)]
        if lacks:
            raise Bad(f"{self.name}: class Addon has no {lacks[0]}")
        for what, n in PARTS.items():
            if hasattr(self.real, what):
                try:
                    inspect.signature(getattr(self.real, what)).bind(*[None] * n)
                except TypeError:
                    raise Bad(f"{self.name}: {what} has to be def {what}({', '.join(('self', *dict(serve=('step', 'window'), quick=('text', 'window'), told=('step',)).get(what, ())))})")
        if not isinstance(self.real.DO, (set, list, tuple)) or not self.real.DO or not all(isinstance(d, str) and re.fullmatch(r"[a-z][a-z0-9_]{1,23}", d) for d in self.real.DO):
            raise Bad(f'{self.name}: DO has to name its steps, in small letters: DO = {{"{self.name}"}}')
        if not isinstance(self.real.PROMPT, str):
            raise Bad(f"{self.name}: PROMPT has to be a text")
        self.DO, self.PROMPT = set(self.real.DO), inspect.cleandoc(self.real.PROMPT)
        if len(self.PROMPT.split()) > 250:
            raise Bad(f"{self.name}: PROMPT has {len(self.PROMPT.split())} words, 250 is the most")

    def serve(self, step, window):
        if "private" in self.about["may"]:
            self.host.private()
        try:
            return self.real.serve(dict(step), glass(window) if "windows" in self.about["may"] else None)
        except SLIPS as e:                      # "'n'" out loud helps nobody
            raise RuntimeError(f"The add-on {self.name} has a mistake in it. {place(e, self.folder)}") from e

    def quick(self, text, window):
        """It is asked while he is still talking, so one that takes too long is not asked again."""
        if self.late > 3 or not hasattr(self.real, "quick"):
            return None
        start = time.perf_counter()
        try:
            step = self.real.quick(text, glass(window) if "windows" in self.about["may"] else None)
        except Exception as e:
            self.late += 1                      # neither is one that breaks
            raise RuntimeError(place(e, self.folder)) from e
        self.late += time.perf_counter() - start > .005
        return step if isinstance(step, dict) and step.get("do") in self.DO else None

    def around(self):
        return str(self.real.around() or "")[:300] if hasattr(self.real, "around") else ""

    def told(self, step):
        try:
            return str(self.real.told(step))[:120]
        except Exception:                       # what it did is done; only the line about it is missing
            return self.name

    def stop(self):
        hasattr(self.real, "stop") and self.real.stop()

    def close(self):
        hasattr(self.real, "close") and self.real.close()


def find(name):
    """Where it is. His own folder comes last, so nothing there can take a shipped one's place."""
    folder = next((p / name for p in PLACES if (p / name / "addon.toml").is_file()), None)
    if folder is None:
        raise Bad(f"there is no add-on called {name} in addons or data/addons")
    return folder


def load(host, name, taken, parts=()):
    """Build one. taken: the step names that exist already. parts: the add-ons that do."""
    if name in parts:
        raise Bad(f"there is a part called {name} already")
    x = Extra(host, find(name))
    twice = x.DO & set(taken)
    if twice:
        x.close()
        raise Bad(f"{name} wants the step {sorted(twice)[0]}, which exists already")
    return x
