"""Export or verify the canonical FastAPI /api/v1 OpenAPI 3.1.0 schema.

Usage:
    backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py
    backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from prisk.adapters.api import create_app  # noqa: E402

DEFAULT_OUTPUT_PATH = REPO_ROOT / "docs" / "schemas" / "openapi-v1.json"


def build_canonical_openapi() -> dict[str, Any]:
    """Generate the FastAPI OpenAPI schema without loading runtime sample data."""
    app = create_app(sample_bundle=None)
    return app.openapi()


def serialize_openapi(schema: dict[str, Any]) -> str:
    """Serialize an OpenAPI dictionary deterministically with trailing newline."""
    return json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export or drift-check the Prisk /api/v1 OpenAPI 3.1.0 schema.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help=f"Target OpenAPI JSON path (default: {DEFAULT_OUTPUT_PATH})",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail with exit code 1 if the checked-in OpenAPI JSON has drifted.",
    )
    args = parser.parse_args(argv)

    rendered = serialize_openapi(build_canonical_openapi())
    target: Path = args.output

    if args.check:
        if not target.is_file():
            print(
                f"OpenAPI contract file is missing: {target}\n"
                "Run: backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py",
                file=sys.stderr,
            )
            return 1
        existing = target.read_text(encoding="utf-8").replace("\r\n", "\n")
        if existing != rendered:
            print(
                f"OpenAPI contract drift detected in {target}.\n"
                "Run:\n"
                "  backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py\n"
                "  npm --prefix frontend run gen:types",
                file=sys.stderr,
            )
            return 1
        print(f"OpenAPI contract OK: {target}")
        return 0

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"Exported OpenAPI contract to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
