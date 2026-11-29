"""教务系统（jwxt）适配器。

服务端鉴权只看 ``LYSESSIONID``：实测仅带它即可通过全部 API 查询；
``user`` 是教务前端页面的本地 Cookie，对接口无意义，这里不再生成与校验。
"""

from __future__ import annotations

from urllib.parse import urlsplit

from requests import Session

from ..auth.cas import AuthContext
from ..http import request
from ..models import AppError
from .base import TargetAdapter, TargetSpec, host_matches

JWXT_DIRECT = "https://jwxt.sysu.edu.cn/jwxt/api/sso/cas/login?pattern=student-login"
JWXT_WEBVPN = (
    "https://jwxt-443.webvpn.sysu.edu.cn/jwxt/api/sso/cas/login?pattern=student-login"
)
# 学生账号对 base-info/currentUser 返回 53000012（无接口权限），改用学籍总览探活。
ROLL_VIEW_PATH = "/jwxt/student-status/countrystu/studentRollView"

SPEC = TargetSpec(
    name="jwxt",
    direct=JWXT_DIRECT,
    webvpn=JWXT_WEBVPN,
    cookie_names=("LYSESSIONID",),
    kind="jwxt",
    description="教务系统",
)


class JwxtAdapter(TargetAdapter):
    """教务只需要 ``LYSESSIONID``；服务端不校验前端 ``user``。"""

    def complete_login(self, context: AuthContext) -> None:
        super().complete_login(context)

    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        session_id = cookies.get("LYSESSIONID")
        if not session_id:
            return False, "missing_LYSESSIONID"
        session.cookies.set("LYSESSIONID", session_id, domain=self.host, path="/")
        try:
            response = request(
                session,
                "GET",
                f"{self._base()}{ROLL_VIEW_PATH}",
                allow_redirects=True,
                headers=self._headers(),
            )
            payload = response.json()
        except (AppError, ValueError, TypeError, AttributeError):
            return False, "unexpected_response"
        if not isinstance(payload, dict):
            return False, "unexpected_response"
        code = payload.get("code")
        if code == 200 and payload.get("data"):
            return True, "studentRollView"
        if code == 53000007:
            return False, "session_expired"
        if code == 52011421:
            return False, "restricted_by_arrears"
        return False, f"code_{code}"

    def _base(self) -> str:
        parts = urlsplit(self.service_url)
        return f"{parts.scheme}://{parts.netloc}"

    def extract_cookies(self, jar) -> dict[str, str]:
        host = self.host
        names = set(self.spec.cookie_names)
        result: dict[str, str] = {}
        for cookie in jar:
            if host_matches(cookie, host) and cookie.name in names:
                result[cookie.name] = cookie.value
        return result
