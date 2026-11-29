"""在线教学平台的 sesskey 获取适配器。"""

from __future__ import annotations

import re

from requests import Session

from ..auth.cas import AuthContext
from ..auth.tokens import TokenInfo
from ..http import request
from ..models import AUTH_FAILED, AppError
from .campus_base import TicketCampusAdapter


class LmsAdapter(TicketCampusAdapter):
    def post_login(self, context: AuthContext) -> None:
        sesskey = self._fetch_sesskey(context.session)
        if sesskey:
            context.extras["token"] = sesskey

    def _fetch_sesskey(self, session: Session) -> str:
        response = request(
            session, "GET", "https://lms.sysu.edu.cn/my/", allow_redirects=True
        )
        match = re.search(r'"sesskey":"(.+?)"', response.text)
        return match.group(1) if match else ""

    def collect_token(self, session: Session) -> TokenInfo | None:
        sesskey = self._fetch_sesskey(session)
        if not sesskey:
            raise AppError(AUTH_FAILED, "获取 LMS 会话密钥失败")
        return TokenInfo("lms.sysu.edu.cn", kind="raw", value=sesskey)
