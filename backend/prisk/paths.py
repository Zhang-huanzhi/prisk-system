"""Project-local paths for Prisk-System v2.0."""

from __future__ import annotations

from pathlib import Path


def project_root() -> Path:
    """Return the repository root without depending on the parent note workspace."""
    return Path(__file__).resolve().parents[2]


def rule_registry_path() -> Path:
    """Return the canonical JSON rule registry path."""
    return project_root() / "backend" / "data" / "rules" / "rule-registry.json"


def netbox_samples_path() -> Path:
    """Return the tracked 48-PR NetBox interactive sample bundle path."""
    return project_root() / "backend" / "data" / "netbox-samples" / "netbox-prs.jsonl.gz"
