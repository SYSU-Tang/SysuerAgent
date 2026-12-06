"""纯数据模型与稳定错误码。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# 稳定错误码：调用方据此分支，不依赖自然语言消息。
CREDENTIALS_MISSING = "CREDENTIALS_MISSING"
CREDENTIAL_BACKEND_UNAVAILABLE = "CREDENTIAL_BACKEND_UNAVAILABLE"
CONFIG_INVALID = "CONFIG_INVALID"
SESSION_MISSING = "SESSION_MISSING"
SESSION_EXPIRED = "SESSION_EXPIRED"
CAPTCHA_REQUIRED = "CAPTCHA_REQUIRED"
AUTH_FAILED = "AUTH_FAILED"
PUBLIC_KEY_UNAVAILABLE = "PUBLIC_KEY_UNAVAILABLE"
INVALID_SERVICE_URL = "INVALID_SERVICE_URL"
TARGET_VALIDATION_FAILED = "TARGET_VALIDATION_FAILED"
UNKNOWN_TARGET = "UNKNOWN_TARGET"
NETWORK_ERROR = "NETWORK_ERROR"
TLS_ERROR = "TLS_ERROR"
RATE_LIMITED = "RATE_LIMITED"
NOT_SUPPORTED = "NOT_SUPPORTED"
WRITE_NOT_CONFIRMED = "WRITE_NOT_CONFIRMED"
NEEDS_WEBVPN = "NEEDS_WEBVPN"


class AppError(Exception):
    """携带稳定错误码的可安全展示异常。

    构造参数只允许非敏感信息；任何凭据、Cookie 与响应正文都不得进入
    ``message`` 或 ``details``。
    """

    def __init__(
        self,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = dict(details or {})

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"code": self.code, "message": self.message}
        data.update(self.details)
        return data


def mask_identifier(value: str) -> str:
    """脱敏个人标识，仅保留首尾各两位。"""
    if not value:
        return ""
    if len(value) <= 4:
        return "*" * len(value)
    return f"{value[:2]}{'*' * (len(value) - 4)}{value[-2:]}"


@dataclass(frozen=True)
class Credentials:
    """一次登录所需的账号与密码；``repr`` 不暴露密码。"""

    netid: str
    password: str = field(repr=False)

    @property
    def masked_netid(self) -> str:
        return mask_identifier(self.netid)


@dataclass
class SessionState:
    """统一会话结果；秘密只在显式请求时序列化。"""

    ok: bool
    action: str
    target: str
    service: str
    webvpn: bool = False
    profile: str = "default"
    netid: str | None = None
    validation: str = "skipped"
    validated: bool = False
    expires_at: int | None = None
    cookies: dict[str, str] = field(default_factory=dict)
    credentials: list[str] = field(default_factory=list)
    error: dict[str, Any] | None = None
    notes: list[str] = field(default_factory=list)

    def to_dict(self, show_cookies: bool = False) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ok": self.ok,
            "action": self.action,
            "target": self.target,
            "service": self.service,
            "webvpn": self.webvpn,
            "profile": self.profile,
            "validation": self.validation,
            "validated": self.validated,
        }
        if self.netid:
            payload["netid"] = self.netid
        if self.expires_at is not None:
            payload["expires_at"] = self.expires_at
        if self.credentials:
            payload["credentials"] = list(self.credentials)
        if self.error:
            payload["error"] = dict(self.error)
        if self.notes:
            payload["notes"] = list(self.notes)
        if show_cookies and self.cookies:
            payload["cookies"] = dict(self.cookies)
        return payload
