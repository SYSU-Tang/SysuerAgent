"""中山大学统一会话与凭据管理。"""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

__all__ = [
    "AppError",
    "Credentials",
    "SessionManager",
    "SessionState",
    "ensure_session",
    "get_status",
    "logout",
]

__version__ = "0.1.0"

_EXPORTS = {
    "AppError": ".models",
    "Credentials": ".models",
    "SessionState": ".models",
    "SessionManager": ".session",
    "ensure_session": ".session",
    "get_status": ".session",
    "logout": ".session",
}

if TYPE_CHECKING:
    from .models import AppError, Credentials, SessionState
    from .session import SessionManager, ensure_session, get_status, logout


def __getattr__(name: str) -> Any:
    """按需导入公开对象，让 ``doctor`` 在依赖缺失时仍可启动。"""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module_name, __name__), name)
    globals()[name] = value
    return value
