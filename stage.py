"""What he sees around his work: the Electron windows (capsule, panel, drawing)."""
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ELECTRON = Path(os.environ.get("TERPPILOT_ELECTRON") or HERE / "shell/node_modules/electron/dist/electron.exe")


def shell(port, key, data, *extra):
    """The windows. The key goes over stdin, so no other program can read it from the command line."""
    if not ELECTRON.is_file() or not (HERE / "shell/main.js").is_file():
        return None
    env = {k: v for k, v in os.environ.items() if k != "ELECTRON_RUN_AS_NODE"}
    p = subprocess.Popen([str(ELECTRON), str(HERE / "shell"), f"--port={port}", "--key-stdin", f"--data={data}", *extra],
                         stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, creationflags=0x08000000)
    p.stdin.write(key.encode() + b"\n")
    p.stdin.flush()
    return p
