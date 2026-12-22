"""Where the tests are, and where they may write."""
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.as_posix()
ROOT = (Path(LAB).parent / "src").as_posix()          # the program
SCRATCH = (Path(tempfile.gettempdir()) / "terppilot-lab").as_posix()
Path(SCRATCH).mkdir(exist_ok=True)
