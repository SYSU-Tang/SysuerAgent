"""统一 HTTP 会话：浏览器指纹、TLS 校验、代理隔离与安全错误。"""

from __future__ import annotations

import urllib.parse
from typing import Any

import requests
import urllib3

from .models import NETWORK_ERROR, TLS_ERROR, AppError

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36"
)
DEFAULT_TIMEOUT = 15

_trust_store_installed = False


def inject_system_trust() -> bool:
    """把系统证书库注入 SSL 校验；失败时返回 ``False``。"""
    global _trust_store_installed
    if _trust_store_installed:
        return True
    try:
        import truststore

        truststore.inject_into_ssl()
    except Exception:  # noqa: BLE001 - 依赖缺失或平台不支持时退回默认校验链
        return False
    _trust_store_installed = True
    return True


def build_session(verify_tls: bool = True) -> requests.Session:
    """创建不读取系统代理、默认校验证书的会话。"""
    if verify_tls:
        # 部分校园站点（如 CAS 前置网关）只下发叶子证书，
        # certifi 无法补全中间证书，需用系统证书库才能完成校验。
        inject_system_trust()
    session = requests.Session()
    session.trust_env = False
    session.verify = verify_tls
    if not verify_tls:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
    )
    return session


def request(
    session: requests.Session,
    method: str,
    url: str,
    *,
    timeout: float = DEFAULT_TIMEOUT,
    allow_redirects: bool = True,
    **kwargs: Any,
) -> requests.Response:
    """发起请求并把传输层异常转成不含凭据的安全错误。"""
    host = urllib.parse.urlsplit(url).hostname or ""
    try:
        return session.request(
            method,
            url,
            timeout=timeout,
            allow_redirects=allow_redirects,
            **kwargs,
        )
    except requests.exceptions.SSLError as exc:
        raise AppError(TLS_ERROR, f"TLS 握手失败：{host}") from exc
    except requests.exceptions.RequestException as exc:
        raise AppError(
            NETWORK_ERROR, f"网络请求失败：{host}（{type(exc).__name__}）"
        ) from exc
