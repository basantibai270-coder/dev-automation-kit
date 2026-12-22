"""Module entrypoint for `python -m devforge`."""

import sys

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
