"""中山大学统一会话与凭据管理。"""

from __future__ import annotations

from .models import AppError, Credentials, SessionState
from .session import SessionManager, ensure_session, get_status, logout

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
