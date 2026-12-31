#!/usr/bin/env python3
"""Executable entrypoint for the offline APEX-Bench v1 evaluation runner."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.apex_bench.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
