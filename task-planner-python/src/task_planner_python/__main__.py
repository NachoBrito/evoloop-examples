"""Allow running the agent via `python -m task_planner_python`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
