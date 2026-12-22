"""Repository entry point for the URIA command-line application."""

from __future__ import annotations

import sys
from pathlib import Path

# Keep python main.py usable directly from a source checkout.
SOURCE_DIR = Path(__file__).resolve().parent / "src"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from uria.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
