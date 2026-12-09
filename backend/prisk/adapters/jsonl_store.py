"""JSONL and gzip-compressed JSONL persistence helpers."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any, Iterable


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Load valid JSON objects from a plain or .gz JSONL file."""
    opener = gzip.open if path.suffix == ".gz" else Path.open
    with opener(path, "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_records(path: Path) -> list[dict[str, Any]]:
    """Load JSONL records while preserving per-line parse error annotations."""
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            records.append({
                "_input_line": line_number,
                "_input_error": {"code": "invalid_json", "message": str(exc)},
            })
            continue
        if not isinstance(value, dict):
            records.append({
                "_input_line": line_number,
                "_input_error": {"code": "record_not_object", "message": "JSONL 记录必须是对象"},
            })
            continue
        record = dict(value)
        record["_input_line"] = line_number
        records.append(record)
    return records


def write_jsonl(objects: Iterable[dict[str, Any]], path: Path, *, compress: bool = False) -> None:
    """Write JSONL records deterministically (plain UTF-8 or gzip)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    use_gz = compress or path.suffix == ".gz"
    if use_gz:
        with gzip.open(path, "wt", encoding="utf-8", newline="\n") as handle:
            for item in objects:
                handle.write(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n")
    else:
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            for item in objects:
                handle.write(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n")
