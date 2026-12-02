"""Safe, ordinary-HTTP URL inspection utilities."""

from .engine import resolve_url
from .models import Hop, Resolution

__all__ = ["resolve_url", "Hop", "Resolution"]
