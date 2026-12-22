"""Add-ons that somebody else wrote. kit/GUIDE.md says how to make one; kit/kit.py makes and checks them.

One runs only when its name stands in data/setup.toml, and it says in its addon.toml what it needs. That is checked in two places: its code is
read before it is loaded, and what it gets to work with has only the things it asked for. This keeps an honest add-on honest and makes a careless
one fail early. It is no cage: Python code that wants to get out can get out. So read an add-on, or let somebody you trust read it, before you use it.
"""
import ast
import importlib.util
import inspect
import re
import time
import tomllib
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
    network=("use the internet", set()))
ALWAYS = {"approve", "log", "data", "name"}
PLAIN = set("""__future__ abc array base64 bisect calendar collections colorsys contextlib copy dataclasses datetime decimal difflib enum fractions functools hashlib heapq html
    itertools json locale logging math numbers operator queue random re secrets statistics string struct textwrap threading time tomllib traceback typing unicodedata uuid zoneinfo numpy""".split())
WANTS = {**dict.fromkeys("csv fnmatch glob gzip io os pathlib shutil sqlite3 tarfile tempfile zipfile PIL".split(), "files"),
         **dict.fromkeys("comtypes ctypes multiprocessing psutil subprocess win32api win32com win32con win32gui winreg winsound".split(), "programs"),
         **dict.fromkeys("aiohttp asyncio email ftplib http httpx imaplib mcp requests smtplib socket ssl urllib webbrowser websockets".split(), "network")}
HANDS = {"click", "tap", "set", "write", "chord", "key", "type", "press", "drag", "visit"}      # on a window these act without asking anybody
SECRET = {"eval", "exec", "compile", "__import__", "globals", "vars", "breakpoint", "input"}


class Bad(RuntimeError):
    """Why an add-on is not loaded, in plain words."""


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
        raise Bad(f"{folder.name}: the name has to be the folder's name, in small letters")
    unknown = [x for x in m.get("may", []) if x not in MAY] if isinstance(m.get("may"), list) else ["(may is missing)"]
    if unknown:
        raise Bad(f"{folder.name}: it asks for {', '.join(map(str, unknown))}. There are {', '.join(MAY)}")
    return m


def needs(folder):
    """What its code really uses: {permission: where}, and what no add-on may do at all."""
    used, never, own = {}, [], {p.stem for p in folder.glob("*.py")}
    for path in sorted(folder.glob("**/*.py")):
        if path.name == "test.py":
            continue                            # runs only when somebody checks the add-on
        try:
            tree = ast.parse(path.read_text("utf-8-sig"))
        except (SyntaxError, ValueError) as e:
            raise Bad(f"{folder.name}: {path.name} is not valid Python: {str(e)[:100]}")
        for n in ast.walk(tree):
            at = f"{path.name}:{getattr(n, 'lineno', 0)}"
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                for full in [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""]:
                    top = full.split(".")[0]
                    if top in WANTS:
                        used.setdefault(WANTS[top], f"{at} imports {top}")
                    elif top not in PLAIN and top not in own and not getattr(n, "level", 0):
                        never.append(f"{at} imports {top}, which add-ons cannot use")
            elif isinstance(n, ast.Name) and n.id in SECRET:
                never.append(f"{at} uses {n.id}")
            elif isinstance(n, ast.Name) and n.id == "open":
                used.setdefault("files", f"{at} opens a file")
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


class Lent:
    """The host as an add-on sees it: only what it asked for."""

    def __init__(self, host, m):
        own = lambda k, v: object.__setattr__(self, k, v)
        own("_host", host)
        own("_may", ALWAYS.union(*(MAY[p][1] for p in m["may"])))
        own("name", m["name"])

    def __getattr__(self, what):
        if what not in self._may:
            raise Bad(f"{self.name} did not ask for {what}")
        return getattr(self._host, what)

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
        self._host.terppilot.act(step, window)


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
        spec.loader.exec_module(module)
        if not hasattr(module, "Addon"):
            raise Bad(f"{self.name}: addon.py has no class Addon")
        self.real = module.Addon(Lent(host, self.about))
        self.DO, self.PROMPT = set(self.real.DO), inspect.cleandoc(self.real.PROMPT)
        if not self.DO or not all(isinstance(d, str) and re.fullmatch(r"[a-z_]{2,20}", d) for d in self.DO):
            raise Bad(f"{self.name}: DO has to name its steps, in small letters")
        if len(self.PROMPT.split()) > 250:
            raise Bad(f"{self.name}: PROMPT has {len(self.PROMPT.split())} words, 250 is the most")

    def serve(self, step, window):
        return self.real.serve(dict(step), window if "windows" in self.about["may"] else None)

    def quick(self, text, window):
        """It is asked while he is still talking, so one that takes too long is not asked again."""
        if self.late > 3 or not hasattr(self.real, "quick"):
            return None
        start = time.perf_counter()
        step = self.real.quick(text, window if "windows" in self.about["may"] else None)
        self.late += time.perf_counter() - start > .005
        return step if isinstance(step, dict) and step.get("do") in self.DO else None

    def around(self):
        return str(self.real.around() or "")[:300] if hasattr(self.real, "around") else ""

    def told(self, step):
        return str(self.real.told(step))[:120] if hasattr(self.real, "told") else self.name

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
