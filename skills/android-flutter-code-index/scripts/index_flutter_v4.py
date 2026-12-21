"""Compatibility entry point for projects using the original flutter wrapper path."""
from pathlib import Path
from runpy import run_path

_adapter = Path(__file__).resolve().parents[2] / "symbol-indexing" / "platforms" / "flutter.py"
_exports = run_path(str(_adapter))
CONFIG = _exports["CONFIG"]
PlatformConfig = _exports["PlatformConfig"]
run = _exports["run"]

if __name__ == "__main__":
    run(CONFIG)
