"""资讯门户的 CAS access_token 适配器。"""

from __future__ import annotations

import re
from urllib.parse import quote

from requests import Session

from ..auth.cas import CAS_BASE_URL, AuthContext
from ..auth.tokens import TokenInfo
from ..http import request
from ..models import AUTH_FAILED, AppError
from .campus_base import TicketCampusAdapter

_ACCESS_TOKEN_RE = re.compile(r"access_token=([^&]+)")


class NewsAdapter(TicketCampusAdapter):
    def post_login(self, context: AuthContext) -> None:
        token = self._fetch_access_token(context.session)
        if token:
            context.extras["authorization"] = token

    def _fetch_access_token(self, session: Session) -> str:
        response = request(
            session,
            "GET",
            f"{CAS_BASE_URL}/esc-sso/login?service={quote(self.service_url, safe='')}",
            allow_redirects=True,
        )
        location = (
            response.history[-1].headers.get("Location", "") if response.history else ""
        )
        match = _ACCESS_TOKEN_RE.search(location)
        return match.group(1) if match else ""

    def collect_token(self, session: Session) -> TokenInfo | None:
        token = self._fetch_access_token(session)
        if not token:
            raise AppError(AUTH_FAILED, "资讯门户未返回 access_token")
        return TokenInfo("iportal.sysu.edu.cn", kind="raw", value=token)
