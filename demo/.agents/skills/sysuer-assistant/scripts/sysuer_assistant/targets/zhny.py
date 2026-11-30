"""智慧能源的 CAS ticket 与 Authorization 适配器。"""

from __future__ import annotations

from requests import Session

from ..auth.cas import AuthContext
from ..auth.tokens import TokenInfo, get_ticket
from ..http import request
from ..models import AUTH_FAILED, AppError
from .campus_base import TicketCampusAdapter


class ZhnyAdapter(TicketCampusAdapter):
    def post_login(self, context: AuthContext) -> None:
        ticket = self._issue_ticket(context)
        response = request(
            context.session,
            "GET",
            f"https://zhny.sysu.edu.cn/kbp/auth/third/h5/casLogin/{ticket}",
            allow_redirects=True,
        )
        try:
            data = response.json().get("data")
        except (ValueError, AttributeError):
            return
        if data:
            context.extras["authorization"] = str(data)

    def collect_token(self, session: Session) -> TokenInfo | None:
        ticket = get_ticket(session, "https://zhny.sysu.edu.cn/h5")
        response = request(
            session,
            "GET",
            f"https://zhny.sysu.edu.cn/kbp/auth/third/h5/casLogin/{ticket}",
        )
        try:
            data = response.json().get("data")
        except (ValueError, AttributeError) as exc:
            raise AppError(AUTH_FAILED, "智慧能源返回格式异常") from exc
        if not data:
            raise AppError(AUTH_FAILED, "智慧能源未返回令牌")
        return TokenInfo("zhny.sysu.edu.cn", kind="bearer", value=str(data))
