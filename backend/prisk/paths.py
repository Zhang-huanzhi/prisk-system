"""Project-local paths for Prisk-System v2.1."""

from __future__ import annotations

from pathlib import Path


def project_root() -> Path:
    """Return the repository root without depending on the parent note workspace."""
    return Path(__file__).resolve().parents[2]


def rule_registry_path() -> Path:
    """Return the canonical JSON rule registry path."""
    return project_root() / "backend" / "data" / "rules" / "rule-registry.json"


def default_samples_path() -> Path:
    """Return the tracked multi-repo curated DRF interactive sample bundle path."""
    return project_root() / "backend" / "data" / "samples" / "drf-samples.jsonl.gz"


def netbox_samples_path() -> Path:
    """Backward-compatible alias pointing to the default curated DRF sample bundle."""
    return default_samples_path()
