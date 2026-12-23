"""Two libraries without the parts that nobody here uses. Those cost seconds at the start, and memory for as long as the program runs."""
import importlib
import os
import sys
import threading

LOCK = threading.Lock()         # held while torch is hidden: whoever wants the real one takes it as well

# numpy sets aside room for as many threads as the PC has cores, 30 MB each, when it is first loaded. Only small sums are done here, so one will do.
ROOM = "OPENBLAS_NUM_THREADS"
his = os.environ.get(ROOM)
os.environ.setdefault(ROOM, "1")
import numpy                                                            # noqa: E402, F401
if his is None:
    del os.environ[ROOM]        # what is started from here has its own numpy, and may want all of them


def whisper(part=""):
    """faster_whisper, or a part of it. It brings tools that make models for it out of others, and where torch is on the PC those load all of torch."""
    with LOCK:
        if "faster_whisper" not in sys.modules:
            hidden = [n for n in ("torch", "transformers") if n not in sys.modules]
            sys.modules.update(dict.fromkeys(hidden))
            try:
                import faster_whisper                                   # noqa: F401
            finally:
                for n in hidden:
                    del sys.modules[n]
        return importlib.import_module("faster_whisper" + part)
