"""FastAPI adapter package."""

from .app import API_V1_PREFIX, APP_VERSION, create_app, create_default_app
from .errors import ApiException

__all__ = [
    "API_V1_PREFIX",
    "APP_VERSION",
    "ApiException",
    "create_app",
    "create_default_app",
]
