"""第三方平台适配器：课堂派独立登录。

AES 密钥不写入源码，改由 ``SYSU_KTP_AES_KEY`` / ``SYSU_KTP_AES_IV``
环境变量提供，避免把服务端约定值固化进仓库。
"""

from __future__ import annotations

import base64
import os
from collections.abc import Mapping

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7
from requests import Session

from ..auth.cas import AuthContext
from ..http import DEFAULT_TIMEOUT, request
from ..models import AUTH_FAILED, CREDENTIALS_MISSING, AppError, Credentials
from .base import TargetAdapter, TargetSpec

LOGIN_URL = "https://openapiv5.ketangpai.com//UserApi/login"
TOKEN_COOKIE = "ketangpie_token"
TOKEN_HOST = "www.ketangpai.com"
AES_KEY_ENV = "ktp4567890123456"
AES_IV_ENV = "ktp4567890123456"

SPEC = TargetSpec(
    name="ketangpie",
    direct=LOGIN_URL,
    requires_cas=False,
    kind="external",
    description="课堂派",
)


def aes_cbc_encrypt(plain_text: str, key: str, iv: str) -> str:
    if len(key.encode()) != 16 or len(iv.encode()) != 16:
        raise AppError(CREDENTIALS_MISSING, "课堂派 AES 密钥或向量长度不是 16 字节")
    padder = PKCS7(128).padder()
    padded = padder.update(plain_text.encode("utf-8")) + padder.finalize()
    cipher = Cipher(algorithms.AES(key.encode()), modes.CBC(iv.encode()))
    encryptor = cipher.encryptor()
    encrypted = encryptor.update(padded) + encryptor.finalize()
    return base64.b64encode(encrypted).decode("ascii")


class KetangPaiAdapter(TargetAdapter):
    def __init__(
        self,
        spec: TargetSpec = SPEC,
        webvpn: bool = False,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(spec, webvpn)
        self.environ = dict(os.environ if environ is None else environ)

    def authenticate(
        self, session: Session, credentials: Credentials, captcha: str | None = None
    ) -> AuthContext:
        key = self.environ.get(AES_KEY_ENV, "")
        iv = self.environ.get(AES_IV_ENV, "")
        if not key or not iv:
            raise AppError(
                CREDENTIALS_MISSING,
                f"缺少课堂派加密参数，请设置 {AES_KEY_ENV} 与 {AES_IV_ENV}",
            )
        payload = {
            "email": credentials.netid,
            "password": aes_cbc_encrypt(credentials.password, key, iv),
            "remember": "1",
            "code": "",
            "mobile": "",
            "type": "login",
            "encryption": 1,
        }
        response = request(
            session,
            "POST",
            LOGIN_URL,
            json=payload,
            timeout=DEFAULT_TIMEOUT,
            allow_redirects=False,
        )
        if "application/json" not in response.headers.get("Content-Type", ""):
            raise AppError(AUTH_FAILED, "课堂派返回格式异常")
        try:
            result = response.json()
        except ValueError as exc:
            raise AppError(AUTH_FAILED, "课堂派返回格式异常") from exc
        if str(result.get("code", "")) == "1000" or result.get("status") == 1:
            token = (result.get("data") or {}).get("token")
            if not token:
                raise AppError(AUTH_FAILED, "课堂派未返回登录令牌")
            session.cookies.set(TOKEN_COOKIE, str(token), domain=TOKEN_HOST, path="/")
            return AuthContext(
                session=session,
                service_url=LOGIN_URL,
                host=TOKEN_HOST,
                mode="direct",
                extras={"token": "ketangpie"},
            )
        raise AppError(
            AUTH_FAILED,
            "课堂派登录失败",
            {"remote_code": str(result.get("code", ""))},
        )

    def complete_login(self, context: AuthContext) -> None:
        return None

    def extract_cookies(self, jar) -> dict[str, str]:
        return {
            cookie.name: cookie.value for cookie in jar if cookie.name == TOKEN_COOKIE
        }

    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        if not cookies.get(TOKEN_COOKIE):
            return False, "missing_token"
        return True, "token_present"


def build_ketangpie(environ: Mapping[str, str] | None = None) -> KetangPaiAdapter:
    return KetangPaiAdapter(SPEC, False, environ)
