"""Compatibility entry delegating ``python -m prisk.cli.web_cli`` to ``prisk serve``."""

from __future__ import annotations

import sys

from .serve_cli import build_parser, main, run_serve

__all__ = ["build_parser", "main", "run_serve"]


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
