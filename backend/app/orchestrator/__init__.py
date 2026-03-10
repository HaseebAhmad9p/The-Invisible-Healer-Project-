from __future__ import annotations

from importlib import import_module
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from .orchestrator import Orchestrator, get_orchestrator

__all__ = ["Orchestrator", "get_orchestrator"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        module = import_module(".orchestrator", __name__)
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
