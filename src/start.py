"""Starts TerpPilot. It has no console, so what goes wrong before the app itself is up has to be said in a box."""
import ctypes
import os
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    for name in "PYTHONHOME", "PYTHONPATH":      # another Python's. The icon starts this one with -E, which makes it blind to them; the helpers it starts are not
        os.environ.pop(name, None)
    try:
        runpy.run_path(str(HERE / "app.py"), run_name="__main__")
    except Exception as e:                      # a part is missing or broken. Later trouble the app shows by itself
        ctypes.windll.user32.MessageBoxW(None, f"TerpPilot could not start: {str(e)[:300]}\n\nRun install.cmd in {HERE.parent} again and leave the settings as they are. "
                                               "It puts back what is missing and says what is wrong.", "TerpPilot", 0x10)
