"""门户（portal）适配器。"""

from __future__ import annotations

from requests import Session

from ..auth.cas import AuthContext
from ..http import request
from ..models import AppError
from .base import TargetAdapter, TargetSpec, host_matches

PORTAL_URL = "https://portal.sysu.edu.cn/newClient/shiro-cas"
PORTAL_AUTH_URL = (
    "https://portal.sysu.edu.cn/newClient/auth?service=https%3A%2F%2F"
    "portal.sysu.edu.cn%2FnewClient%2F%23%2FnewPortal%2Findex"
)
# 学生账号可用的只读探活端点；type 必须为真实模板名，数字值会触发 WAF。
TEMPLATE_CURRENT_USER_URL = (
    "https://portal.sysu.edu.cn/newClient/api/global/template/currentUser?type=newIndex"
)
MPORTAL_HOST = "mportal.sysu.edu.cn"

SPEC = TargetSpec(
    name="portal",
    direct=PORTAL_URL,
    cookie_names=("sid",),
    kind="portal",
    description="校园门户",
)


class PortalAdapter(TargetAdapter):
    """门户会话只需要 ``sid``。"""

    def complete_login(self, context: AuthContext) -> None:
        super().complete_login(context)
        request(
            context.session,
            "GET",
            PORTAL_AUTH_URL,
            allow_redirects=True,
            headers=self._headers(),
        )
        sid = self.extract_cookies(context.session.cookies).get("sid")
        if sid:
            context.session.cookies.set("sid", sid, domain=MPORTAL_HOST, path="/")

    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        sid = cookies.get("sid")
        if not sid:
            return False, "missing_sid"
        session.cookies.set("sid", sid, domain="portal.sysu.edu.cn", path="/")
        try:
            response = request(
                session,
                "GET",
                TEMPLATE_CURRENT_USER_URL,
                allow_redirects=True,
                headers={"Referer": "https://portal.sysu.edu.cn/newClient/"},
            )
            payload = response.json()
        except (AppError, ValueError, TypeError, AttributeError):
            return False, "unexpected_response"
        if not isinstance(payload, dict):
            return False, "unexpected_response"
        meta = payload.get("meta")
        if isinstance(meta, dict):
            status = meta.get("statusCode")
            if status == 200:
                return True, "templateCurrentUser"
            if status in (302, 401):
                return False, "session_expired"
            return False, f"status_{status}"
        if payload.get("code") == 200:
            return True, "templateCurrentUser"
        return False, "unexpected_response"

    def extract_cookies(self, jar) -> dict[str, str]:
        result: dict[str, str] = {}
        for cookie in jar:
            if cookie.name == "sid" and host_matches(cookie, "portal.sysu.edu.cn"):
                result["sid"] = cookie.value
        return result
