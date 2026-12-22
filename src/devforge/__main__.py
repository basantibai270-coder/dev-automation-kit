"""Module entrypoint for `python -m devforge`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
