"""The add-on's own test. Runs without TerpPilot: python kit/kit.py check NAME runs it too, on an invisible desktop."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from addon import Addon

a = Addon(host=None)
assert a.quick("flip a coin", None) == dict(do="dice", sides=2)
assert a.quick("roll two dice", None) == dict(do="dice", sides=6, n=2)
assert a.quick("flip the image", None) is None, "it took a sentence that is not its own"
assert re.fullmatch(r"\d and \d, \d+ together\.", a.serve(dict(do="dice", sides=6, n=2), None))
assert {a.serve(dict(do="dice", sides=2), None) for _ in range(60)} == {"Heads.", "Tails."}
try:
    a.serve(dict(do="dice", sides=0.5), None)
    raise SystemExit("a die with no sides was rolled")
except ValueError:
    pass
print("ok")
