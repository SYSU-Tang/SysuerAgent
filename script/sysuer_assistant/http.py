"""统一 HTTP 会话：浏览器指纹、TLS 校验、代理隔离与安全错误。"""

from __future__ import annotations

import urllib.parse
from typing import Any

import requests
import urllib3

from .models import NEEDS_WEBVPN, NETWORK_ERROR, TLS_ERROR, AppError

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36"
)
DEFAULT_TIMEOUT = 15

#: 校外访问网关主机。直连校内站点时若被 302 到该主机，
#: 说明当前网络不在校园网，必须改用 WebVPN 入口。
OFFCAMPUS_GATEWAY_HOST = "appgw.sysu.edu.cn"

_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})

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


def _host_of(url: str | None) -> str:
    return (urllib.parse.urlsplit(url or "").hostname or "").lower()


def is_offcampus_gateway(url: str | None) -> bool:
    """地址是否指向校外访问网关。"""
    return _host_of(url) == OFFCAMPUS_GATEWAY_HOST


def needs_webvpn(response: Response) -> bool:
    """判断响应是否表明当前网络需要 WebVPN。

    两种情况都算：响应为 302 且 ``Location`` 指向校外网关，或者
    重定向链路（含最终地址）落在了该网关上。
    """
    for hop in (*response.history, response):
        if is_offcampus_gateway(getattr(hop, "url", "")):
            return True
        if hop.status_code in _REDIRECT_STATUSES and is_offcampus_gateway(
            hop.headers.get("Location", "")
        ):
            return True
    return False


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
    host = _host_of(url)
    try:
        response = session.request(
            method,
            url,
            timeout=timeout,
            allow_redirects=allow_redirects,
            **kwargs,
        )
    except requests.exceptions.SSLError as exc:
        # 报错主机取实际失败的连接地址，而不是外层请求地址；
        # 两者不一致时（如经 appgw 跳转后握手失败）原写法会误导排障。
        failed = _host_of(getattr(getattr(exc, "request", None), "url", "")) or host
        raise AppError(TLS_ERROR, f"TLS 握手失败：{failed}") from exc
    except requests.exceptions.RequestException as exc:
        failed = _host_of(getattr(getattr(exc, "request", None), "url", "")) or host
        raise AppError(
            NETWORK_ERROR, f"网络请求失败：{failed}（{type(exc).__name__}）"
        ) from exc

    if needs_webvpn(response):
        raise AppError(
            NEEDS_WEBVPN,
            f"直连被校外网关拦截（{OFFCAMPUS_GATEWAY_HOST}），"
            "当前不在校园网：请加 --webvpn 重试",
            {"gateway": OFFCAMPUS_GATEWAY_HOST, "final_url": response.url},
        )
    return response
