"""令牌观测结果与 CAS 一次性票据的公共协议。

令牌的获取与存储在各目标适配器（``sysuer_assistant.targets``）里：每个
目标最清楚自己的 Authorization/Token 从哪来、放在哪个请求头/Cookie。
本模块只保留跨目标共享的三个小件：

* ``TokenInfo``       —— 令牌观测结果；值只在显式请求时填充，不落盘。
* ``get_ticket``      —— 用 CAS 会话换一个一次性 ticket（只提取，不消费）。
* ``issue_ticket``    —— 由适配器调用：换 ticket 并存入 ``context.extras``。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import quote, urlsplit

from requests import Session

from ..http import DEFAULT_TIMEOUT, request
from ..models import AUTH_FAILED, AppError
from .cas import CAS_BASE_URL

TOKEN_TIMEOUT = DEFAULT_TIMEOUT

# service 参数里保留的字符。这些字符本身在 URL query 中有结构含义，
# 编码后 CAS 会把 service 解析错（实测：整体编码会让 CAS 返回 HTTP 500）。
# 但 % 必须编码：service 里带 hash_route=%23%2F 时，保留 % 会让 CAS 把
# 已编码的 #/ 当字面量，回跳地址变成 hash_route=&ticket=...，ticket 与
# service 不匹配，换票接口返回 500「登录票据无效」。
SERVICE_SAFE = "/?:&="


@dataclass
class TokenInfo:
    """一个凭证的观测结果；``value`` 只在显式请求时填充。

    ``kind`` 描述这个值的类型：``"bearer"``（放 Authorization: Bearer 头）、
    ``"raw"``（裸 token）、``"cookie"``（会话主体就是 Cookie，无独立令牌）。
    """

    host: str
    kind: str  # 令牌类型："bearer" / "raw" / "cookie"
    value: str = field(repr=False, default="")
    masked: bool = True

    @property
    def display(self) -> str:
        if not self.value:
            return ""
        if self.masked:
            return f"{self.value[:6]}…({len(self.value)} chars)"
        return self.value


def validate_service(service: str) -> str:
    """允许的 ticket 服务地址：校内 HTTPS 域名。"""
    parts = urlsplit((service or "").strip())
    host = parts.hostname or ""
    if parts.scheme != "https" or not (
        host == "sysu.edu.cn" or host.endswith(".sysu.edu.cn")
    ):
        raise AppError(AUTH_FAILED, f"ticket 服务地址不在校内域名内：{host}")
    return service


def get_ticket(session: Session, service: str, timeout: int = TOKEN_TIMEOUT) -> str:
    """用当前 CAS 会话换取一个一次性 ticket，不消费它。

    对应 LoginManager.kt 的 ``getTicket``：请求
    ``/esc-sso/login?service=...``（禁止重定向），从 302 的 Location 里取
    ``ticket`` 参数。ticket 是一次性的——一旦带它访问 service 就作废，
    所以这里只提取、不跟随。

    注意：部分 service（如 pay/xgxt/zhny）在 CAS 配置了 MFA，会 302 到
    ``mfaLogin.html`` 而拿不到 ticket；此时抛出 ``AUTH_FAILED`` 并注明原因。
    """
    target = validate_service(service)
    response = request(
        session,
        "GET",
        f"{CAS_BASE_URL}/esc-sso/login?service={quote(target, safe=SERVICE_SAFE)}",
        allow_redirects=False,
        timeout=timeout,
    )
    location = response.headers.get("Location", "")
    if "ticket=" not in location:
        if "mfaLogin" in location:
            raise AppError(
                AUTH_FAILED,
                "该服务在 CAS 配置了 MFA，需先在浏览器完成一次二次认证",
                {"mfa": True},
            )
        raise AppError(AUTH_FAILED, "CAS 未签发 ticket；会话可能已失效，请先 login")
    tail = location.split("ticket=", 1)[1]
    ticket = tail.split("&", 1)[0]
    if not ticket:
        raise AppError(AUTH_FAILED, "CAS 签发的 ticket 为空")
    return ticket


def consume_ticket(
    session: Session,
    service: str,
    ticket: str,
    timeout: int = TOKEN_TIMEOUT,
) -> None:
    """把 ticket 交给目标服务消费（跟随完整重定向）。"""
    validate_service(service)
    request(
        session,
        "GET",
        f"{service}&ticket={ticket}"
        if "?" in service
        else f"{service}?ticket={ticket}",
        allow_redirects=True,
        timeout=timeout,
    )


__all__ = [
    "TOKEN_TIMEOUT",
    "TokenInfo",
    "consume_ticket",
    "get_ticket",
    "validate_service",
]
