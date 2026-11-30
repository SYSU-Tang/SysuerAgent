"""按 profile / 目标服务 / 网络模式隔离的 Cookie 元数据缓存。"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from http.cookiejar import Cookie
from pathlib import Path
from urllib.parse import urlsplit

from requests.cookies import RequestsCookieJar

from .storage import atomic_write_json, read_json, resolve_home

SESSION_DIR = "sessions"
COOKIE_SCHEMA = 1


def normalize_service(service_url: str) -> str:
    """去掉查询串与片段，保留 scheme/host/path 作为缓存身份。"""
    parts = urlsplit(service_url.strip())
    scheme = (parts.scheme or "https").lower()
    host = (parts.hostname or "").lower()
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return f"{scheme}://{host}{path}"


def profile_digest(profile: str) -> str:
    return hashlib.sha256(profile.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SessionKey:
    """一个独立会话缓存的逻辑键。"""

    profile: str
    service_url: str
    mode: str = "direct"

    @property
    def service(self) -> str:
        return normalize_service(self.service_url)

    @property
    def slug(self) -> str:
        material = "\0".join((profile_digest(self.profile), self.service, self.mode))
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    def identity(self) -> dict[str, str]:
        return {
            "profile_hash": profile_digest(self.profile),
            "service": self.service,
            "mode": self.mode,
        }


def _serialize(cookie) -> dict:
    return {
        "name": cookie.name,
        "value": cookie.value,
        "domain": cookie.domain or "",
        "path": cookie.path or "/",
        "secure": bool(cookie.secure),
        "expires": int(cookie.expires) if cookie.expires is not None else None,
        "discard": bool(cookie.discard),
        "port": cookie.port,
        "port_specified": bool(cookie.port_specified),
        "domain_specified": bool(cookie.domain_specified),
        "path_specified": bool(cookie.path_specified),
        "rest": {
            str(key): str(value)
            for key, value in dict(getattr(cookie, "_rest", {}) or {}).items()
        },
    }


def _expired(entry: dict, now: int) -> bool:
    expires = entry.get("expires")
    return isinstance(expires, int) and expires <= now


def _restore(entry: dict) -> Cookie:
    domain = str(entry.get("domain", ""))
    path = str(entry.get("path", "/"))
    return Cookie(
        version=0,
        name=str(entry.get("name", "")),
        value=str(entry.get("value", "")),
        port=None,
        port_specified=bool(entry.get("port_specified", False)),
        domain=domain,
        domain_specified=bool(entry.get("domain_specified", bool(domain))),
        domain_initial_dot=domain.startswith("."),
        path=path,
        path_specified=bool(entry.get("path_specified", bool(path))),
        secure=bool(entry.get("secure", False)),
        expires=entry.get("expires"),
        discard=bool(entry.get("discard", True)),
        comment=None,
        comment_url=None,
        rest=dict(entry.get("rest") or {}),
        rfc2109=False,
    )


class CookieStore:
    """Cookie 缓存；损坏或不可识别的文件一律视为不存在。"""

    def __init__(self, home: str | Path | None = None) -> None:
        self.home = Path(resolve_home(home))
        self.directory = self.home / SESSION_DIR

    def path_for(self, key: SessionKey) -> Path:
        return self.directory / f"{key.slug}.json"

    def load(self, key: SessionKey, now: int | None = None) -> RequestsCookieJar | None:
        data = read_json(self.path_for(key))
        if not isinstance(data, dict):
            return None
        if data.get("schema") != COOKIE_SCHEMA:
            return None
        stored_key = data.get("key")
        if not isinstance(stored_key, dict):
            return None
        expected = key.identity()
        for field in ("profile_hash", "service", "mode"):
            if stored_key.get(field) != expected[field]:
                return None
        entries = data.get("cookies")
        if not isinstance(entries, list):
            return None

        current = int(time.time() if now is None else now)
        jar = RequestsCookieJar()
        for entry in entries:
            if not isinstance(entry, dict) or not entry.get("name"):
                continue
            if _expired(entry, current):
                continue
            try:
                jar.set_cookie(_restore(entry))
            except (ValueError, TypeError, AttributeError):
                continue
        return jar if len(jar) else None

    def save(self, key: SessionKey, jar: RequestsCookieJar) -> int:
        entries = [_serialize(cookie) for cookie in jar]
        payload = {
            "schema": COOKIE_SCHEMA,
            "saved_at": int(time.time()),
            "key": key.identity(),
            "cookies": entries,
        }
        atomic_write_json(self.path_for(key), payload)
        return len(entries)

    def delete(self, key: SessionKey) -> bool:
        try:
            self.path_for(key).unlink()
        except FileNotFoundError:
            return False
        except OSError:
            return False
        return True

    def delete_profile(self, profile: str) -> int:
        digest = profile_digest(profile)
        removed = 0
        if not self.directory.is_dir():
            return 0
        for path in self.directory.glob("*.json"):
            data = read_json(path)
            if not isinstance(data, dict):
                continue
            stored_key = data.get("key")
            if (
                isinstance(stored_key, dict)
                and stored_key.get("profile_hash") == digest
            ):
                try:
                    path.unlink()
                except OSError:
                    continue
                removed += 1
        return removed

    def expires_at(self, jar: RequestsCookieJar) -> int | None:
        values = [
            int(cookie.expires)
            for cookie in jar
            if getattr(cookie, "expires", None) is not None
        ]
        return min(values) if values else None


def decode_cache_file(path: Path) -> dict | None:
    """测试与诊断用：读取缓存文件的原始 JSON。"""
    data = read_json(path)
    if isinstance(data, dict):
        return data
    return None


__all__ = [
    "COOKIE_SCHEMA",
    "CookieStore",
    "SessionKey",
    "normalize_service",
    "profile_digest",
]
