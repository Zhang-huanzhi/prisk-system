"""Built-in Rule Pack manifest registry entry point."""

from .django import DJANGO_PACK_MANIFEST
from .drf import DRF_PACK_MANIFEST
from .python import PYTHON_PACK_MANIFEST
from .workflow import WORKFLOW_PACK_MANIFEST

PACK_MANIFESTS = (
    PYTHON_PACK_MANIFEST,
    WORKFLOW_PACK_MANIFEST,
    DJANGO_PACK_MANIFEST,
    DRF_PACK_MANIFEST,
)

__all__ = [
    "DJANGO_PACK_MANIFEST",
    "DRF_PACK_MANIFEST",
    "PACK_MANIFESTS",
    "PYTHON_PACK_MANIFEST",
    "WORKFLOW_PACK_MANIFEST",
]
