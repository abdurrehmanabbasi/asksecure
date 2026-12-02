"""Allow `python -m asksecure ...` execution."""

from asksecure.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
