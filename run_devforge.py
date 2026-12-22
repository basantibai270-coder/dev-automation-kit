"""Zero-install root runner for DevForge (`python run_devforge.py ...`)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from devforge.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
