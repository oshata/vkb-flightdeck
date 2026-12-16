"""`python3 -m port` entry point — see port/cli.py (§6 UI policy)."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())