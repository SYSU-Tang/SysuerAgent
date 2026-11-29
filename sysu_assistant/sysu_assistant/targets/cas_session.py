"""专门支持 ticket/token 管理的 CAS 会话目标。

``login`` 目标的 service 是 CAS 登录页本身，通用验证逻辑会把它判成
「跳回 CAS」；这里改成校验 CAS 会话 Cookie（TGC/CASTGC）是否真实有效。
"""

from __future__ import annotations

from requests import Session

from ..auth.cas import CAS_BASE_URL
from ..http import request
from .base import host_matches
from .campus_base import CAMPUS_SPECS, CampusAdapter

CAS_SESSION_COOKIE = "TGC"

# 探测 CAS 会话是否仍有效用的 service 地址：任意校内已注册服务的根地址即可。
# CAS 会话有效时签发 ticket 并 302 到该服务；失效时 302 回登录页。
PROBE_SERVICE = "https://jwxt.sysu.edu.cn/"


class CasSessionAdapter(CampusAdapter):
    """CAS 会话目标：验证 TGC 存在且 CAS 仍认这个会话。"""

    def extract_cookies(self, jar) -> dict[str, str]:
        return {
            cookie.name: cookie.value or ""
            for cookie in jar
            if host_matches(cookie, "cas.sysu.edu.cn")
            and cookie.name == CAS_SESSION_COOKIE
        }

    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        if not cookies.get(CAS_SESSION_COOKIE):
            return False, "missing_TGC"
        session.cookies.set(
            CAS_SESSION_COOKIE,
            cookies[CAS_SESSION_COOKIE],
            domain="cas.sysu.edu.cn",
            path="/",
        )
        # 不能用 policy 接口判会话：它对匿名请求也返回 200 JSON（实测），
        # 会把失效会话误判为有效。改为真的走一次 service 转发——
        # 会话失效时 CAS 会 302 回登录页，有效时签发 ticket 并 302 到目标。
        response = request(
            session,
            "GET",
            f"{CAS_BASE_URL}/esc-sso/login?service={PROBE_SERVICE}",
            allow_redirects=False,
        )
        location = response.headers.get("Location", "")
        if "login/page" in location:
            return False, "cas_session_expired"
        if "ticket=" in location:
            return True, "cas_session"
        return False, "unexpected_response"


def build_cas_session_adapter(webvpn: bool = False) -> CasSessionAdapter:
    return CasSessionAdapter(CAMPUS_SPECS["login"], webvpn)
