"""学工系统（xgxt）适配器。

登录链路分两步，全部在本模块内：

1. **CAS 换一次性 ticket**。用已建立的 CAS 会话请求
   ``/esc-sso/login?service=<service>``，从 302 的 Location 取 ``ticket``。
2. **ticket 换 accessToken**。带 ticket GET ``/sso/login?realm=sysuRealm``，
   响应 JSON 的 ``data`` 里含 ``accessToken``/``refreshToken``/``userId``/
   ``orgId``。把两枚 token 写进目标域 Cookie（``access_token`` 与
   ``access_token_Refresh``），后续所有 ``/api/`` 接口都靠它们鉴权。

两个实测结论决定了实现细节（见 skill/references/xgxt.md 调用硬规则）：

* **缺 token Cookie 时全部 API 返回 302**。首页对未登录也返回 200 的
  静态 HTML，所以会话校验必须打真实 API
  （``/api/sm-sso/authority/users/current``），不能看首页。
* **service 里的 ``%`` 必须编码**。学工的 service 带 ``hash_route=%23%2F``，
  若把 ``%`` 当安全字符保留，CAS 会把已编码的 ``#/`` 当字面量，回跳地址变成
  ``hash_route=&ticket=...``，ticket 与 service 不匹配，换票接口返回
  500「登录票据无效」。该规则在 ``auth.tokens.SERVICE_SAFE`` 里统一维护。
"""

from __future__ import annotations

from urllib.parse import quote

from requests import Session

from ..auth.cas import AuthContext
from ..auth.tokens import TokenInfo
from ..http import request
from .base import TargetSpec
from .campus_base import TicketCampusAdapter

XGXT_DIRECT = "https://xgxt.sysu.edu.cn/?hash_route=%23%2F"
XGXT_WEBVPN = "https://xgxt-443.webvpn.sysu.edu.cn/?hash_route=%23%2F"

# CAS ticket 换 accessToken 的接口；realm 固定，ticket 一次性。
SSO_LOGIN_PATH = "sso/login"
SSO_REALM = "sysuRealm"

# 会话校验用的真实 API：前端启动后第一个调用，未登录 302，已登录返回权限码数组。
AUTHORITY_PATH = "api/sm-sso/authority/users/current"

# 目标域 Cookie 名；前端存 localStorage，服务端同时接受同名 Cookie。
ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "access_token_Refresh"

SPEC = TargetSpec(
    name="xgxt",
    direct=XGXT_DIRECT,
    webvpn=XGXT_WEBVPN,
    kind="campus",
    description="学工系统",
)


class XgxtAdapter(TicketCampusAdapter):
    """学工系统：ticket 换 accessToken，令牌以 Cookie 形式落盘。"""

    def post_login(self, context: AuthContext) -> None:
        ticket = self._issue_ticket(context)
        url = (
            f"{self._base()}{SSO_LOGIN_PATH}?realm={SSO_REALM}"
            f"&ticket={quote(ticket, safe='')}"
            f"&service={quote(self.service_url, safe='')}"
        )
        response = request(
            context.session,
            "GET",
            url,
            headers={"X-Requested-With": "XMLHttpRequest"},
            allow_redirects=True,
        )
        context.extras["ticket_sso"] = "xgxt"
        data = self._parse_sso_response(response)
        if not data:
            return
        access = data.get("accessToken")
        refresh = data.get("refreshToken")
        host = self.host
        if access:
            context.session.cookies.set(ACCESS_COOKIE, access, domain=host, path="/")
            context.extras["access_token"] = access
        if refresh:
            context.session.cookies.set(REFRESH_COOKIE, refresh, domain=host, path="/")
        if data.get("userId"):
            context.extras["loginUserId"] = str(data["userId"])
        if data.get("orgId"):
            context.extras["loginUserOrgId"] = str(data["orgId"])

    @staticmethod
    def _parse_sso_response(response) -> dict:
        """取出 ``/sso/login`` 响应里的 ``data``；格式异常或失败时返回空字典。"""
        try:
            payload = response.json()
        except (ValueError, AttributeError):
            return {}
        if not isinstance(payload, dict):
            return {}
        meta = payload.get("meta")
        if isinstance(meta, dict) and meta.get("success") is False:
            return {}
        data = payload.get("data")
        return data if isinstance(data, dict) else {}

    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        """用真实 API 校验"""
        if not cookies.get(ACCESS_COOKIE):
            return False, "missing_access_token"
        self.apply_cookies(session, cookies)
        response = request(
            session,
            "GET",
            f"{self._base()}{AUTHORITY_PATH}",
            headers=self._headers(),
        )
        if response.status_code >= 400:
            return False, f"http_{response.status_code}"
        try:
            payload = response.json()
        except ValueError:
            return False, "unexpected_response"
        if isinstance(payload, dict):
            meta = payload.get("meta") or {}
            if meta.get("success") is False:
                return False, f"api_{meta.get('statusCode')}"
            if isinstance(payload.get("data"), list):
                return True, "api_authority"
        return False, "unexpected_payload"

    def collect_token(self, session: Session) -> TokenInfo | None:
        """学工系统的会话主体是 Cookie，无独立 Bearer 令牌。"""
        return TokenInfo(self.host, kind="cookie")


__all__ = [
    "ACCESS_COOKIE",
    "AUTHORITY_PATH",
    "REFRESH_COOKIE",
    "SPEC",
    "SSO_LOGIN_PATH",
    "SSO_REALM",
    "XGXT_DIRECT",
    "XGXT_WEBVPN",
    "XgxtAdapter",
]
