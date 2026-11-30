"""CAS 统一身份认证：公钥加密、登录、JSON 重定向与 WebVPN 引导。"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from urllib.parse import quote, urljoin, urlsplit

from cryptography.hazmat.primitives.asymmetric import padding as asymmetric_padding
from cryptography.hazmat.primitives.serialization import load_der_public_key
from requests import Session

from ..http import DEFAULT_TIMEOUT, request
from ..models import (
    AUTH_FAILED,
    CAPTCHA_REQUIRED,
    INVALID_SERVICE_URL,
    PUBLIC_KEY_UNAVAILABLE,
    AppError,
)

CAS_BASE_URL = "https://cas.sysu.edu.cn"
WEBVPN_BASE_URL = "https://webvpn.sysu.edu.cn"
LOGIN_PAGE = f"{CAS_BASE_URL}/esc-sso/login/page?isLogin=fail"
POLICY_URL = f"{CAS_BASE_URL}/esc-sso/api/v3/auth/policy"
DO_LOGIN_URL = f"{CAS_BASE_URL}/esc-sso/api/v3/auth/doLogin"
MAX_HOPS = 10

EXTERNAL_HOSTS = frozenset(
    {"openapiv5.ketangpai.com", "www.ketangpai.com", "www.yuketang.com"}
)


def validate_service_url(service_url: str) -> str:
    """只允许 HTTPS 与中山大学/既有第三方域名。"""
    url = (service_url or "").strip()
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise AppError(INVALID_SERVICE_URL, "服务地址必须是 HTTPS 地址")
    host = parts.hostname.lower()
    allowed = (
        host == "sysu.edu.cn" or host.endswith(".sysu.edu.cn") or host in EXTERNAL_HOSTS
    )
    if not allowed:
        raise AppError(
            INVALID_SERVICE_URL,
            f"不在允许的服务域名内：{host}",
            {"host": host},
        )
    return url


def encrypt_password(public_key_base64: str, plain_text: str) -> str:
    """使用 CAS 下发的 X.509 公钥做 RSA-PKCS1v15 加密。"""
    try:
        der_key = base64.b64decode(public_key_base64 or "", validate=True)
        public_key = load_der_public_key(der_key)
        encrypted = public_key.encrypt(  # type: ignore[call-arg]
            plain_text.encode("utf-8"),
            asymmetric_padding.PKCS1v15(),
        )
    except AppError:
        raise
    except Exception as exc:
        raise AppError(PUBLIC_KEY_UNAVAILABLE, "无法使用 CAS 公钥加密密码") from exc
    return base64.b64encode(encrypted).decode("ascii")


@dataclass
class AuthContext:
    """认证完成后的上下文；``extras`` 只保存非秘密标记。"""

    session: Session
    service_url: str
    host: str
    mode: str = "direct"
    extras: dict[str, str] = field(default_factory=dict)


def copy_cookie(session: Session, name: str, value: str | None, host: str) -> None:
    session.cookies.set(name, value or "", domain=host, path="/")


class CasAuthenticator:
    """执行一次 CAS 登录并返回已带目标 Cookie 的会话。"""

    def __init__(self, session: Session, timeout: int = DEFAULT_TIMEOUT) -> None:
        self.session = session
        self.timeout = timeout

    def authenticate(
        self,
        netid: str,
        password: str,
        service_url: str,
        captcha: str | None = None,
    ) -> AuthContext:
        service = validate_service_url(service_url)
        host = urlsplit(service).hostname or ""
        mode = "webvpn" if "webvpn.sysu.edu.cn" in host else "direct"

        copy_cookie(self.session, "device_trust_Cookie", "true", "cas.sysu.edu.cn")
        public_key, public_key_id = self._fetch_public_key()
        encrypted = encrypt_password(public_key, password)
        data_field: dict[str, str] = {
            "username": netid,
            "password": encrypted,
            "publicKeyId": public_key_id,
        }
        if captcha:
            data_field["vcode"] = captcha

        response = request(
            self.session,
            "POST",
            DO_LOGIN_URL,
            json={"authType": "webLocalAuth", "dataField": data_field},
            headers={
                "Content-Type": "application/json",
                "Referer": LOGIN_PAGE,
                "Origin": CAS_BASE_URL,
            },
            allow_redirects=False,
            timeout=self.timeout,
        )
        redirect = self._parse_login_response(response.text)
        self._follow(redirect)

        if mode == "webvpn":
            self._bootstrap_webvpn(service, host)

        return AuthContext(
            session=self.session,
            service_url=service,
            host=host,
            mode=mode,
        )

    # -- 内部步骤 -----------------------------------------------------
    def _fetch_public_key(self) -> tuple[str, str]:
        response = request(self.session, "GET", POLICY_URL, timeout=self.timeout)
        try:
            payload = response.json()
            param = payload["data"]["param"]
            public_key = param["publicKey"]
            public_key_id = param["publicKeyId"]
        except (ValueError, KeyError, TypeError) as exc:
            raise AppError(PUBLIC_KEY_UNAVAILABLE, "CAS 未返回可用的登录公钥") from exc
        return str(public_key), str(public_key_id)

    def _parse_login_response(self, text: str) -> str:
        payload = None
        try:
            payload = json.loads(text)
        except ValueError:
            payload = None
        if (
            isinstance(payload, dict) and payload.get("needCaptcha")
        ) or "needCaptcha" in text:
            raise AppError(CAPTCHA_REQUIRED, "CAS 要求验证码，请附带 --captcha 重试")
        if payload is None:
            raise AppError(AUTH_FAILED, "CAS 登录响应格式异常")
        code = str(payload.get("code", ""))
        if code != "0":
            raise AppError(
                AUTH_FAILED,
                "CAS 登录失败",
                {"cas_code": code},
            )
        data = payload.get("data")
        redirect = data.get("redirect") if isinstance(data, dict) else None
        redirect = redirect or payload.get("redirect")
        if not redirect:
            raise AppError(AUTH_FAILED, "CAS 未返回跳转地址")
        return str(redirect)

    def _follow(self, url: str) -> None:
        """跟随跳转，兼容 CAS 以 JSON 形式下发下一跳。

        CAS 可能返回相对路径（如 ``/esc-sso/login?service=...``），
        需要先补全为 CAS 绝对地址再校验与请求。
        """
        current = self._absolute(url)
        for _ in range(MAX_HOPS):
            validate_service_url(current)
            response = request(
                self.session, "GET", current, allow_redirects=True, timeout=self.timeout
            )
            content_type = response.headers.get("Content-Type", "")
            if "application/json" not in content_type:
                return
            try:
                payload = response.json()
            except ValueError:
                return
            code = str(payload.get("code", ""))
            data = payload.get("data")
            nxt = data.get("redirect") if isinstance(data, dict) else None
            nxt = nxt or payload.get("redirect")
            if code == "0" and nxt:
                current = self._absolute(str(nxt), base=current)
                continue
            return
        raise AppError(AUTH_FAILED, "CAS 跳转次数超出上限")

    @staticmethod
    def _absolute(url: str, base: str = CAS_BASE_URL) -> str:
        if url.startswith(("http://", "https://")):
            return url
        if url.startswith("//"):
            return "https:" + url
        return urljoin(base + "/", url)

    def _bootstrap_webvpn(self, service: str, host: str) -> None:
        request(
            self.session,
            "GET",
            f"{WEBVPN_BASE_URL}/users/auth/cas/callback?url",
            allow_redirects=True,
            timeout=self.timeout,
        )
        request(
            self.session,
            "GET",
            f"{WEBVPN_BASE_URL}/vpn_key/update",
            allow_redirects=True,
            timeout=self.timeout,
        )
        keys = [
            cookie for cookie in self.session.cookies if cookie.name == "_webvpn_key"
        ]
        for cookie in keys:
            copy_cookie(self.session, cookie.name, cookie.value, service)
            copy_cookie(self.session, cookie.name, cookie.value, host)
            copy_cookie(self.session, cookie.name, cookie.value, "cas.sysu.edu.cn")


def ticket_for(session: Session, service: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    """从 CAS 的 302 Location 中提取一次性 ticket。"""
    response = request(
        session,
        "GET",
        f"{CAS_BASE_URL}/esc-sso/login?service={quote(service, safe=':/?&=%')}",
        allow_redirects=False,
        timeout=timeout,
    )
    location = response.headers.get("Location", "")
    marker = "ticket="
    if marker not in location:
        return ""
    tail = location.split(marker, 1)[1]
    return tail.split("&", 1)[0]


__all__ = [
    "CAS_BASE_URL",
    "LOGIN_PAGE",
    "WEBVPN_BASE_URL",
    "AuthContext",
    "CasAuthenticator",
    "copy_cookie",
    "encrypt_password",
    "ticket_for",
    "validate_service_url",
]
