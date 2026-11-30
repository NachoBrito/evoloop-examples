"""Allow running the agent via `python -m __PACKAGE__`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
