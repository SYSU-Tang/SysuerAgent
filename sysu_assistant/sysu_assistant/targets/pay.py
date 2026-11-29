"""缴费大厅的 CAS ticket 换 Token 适配器。"""

from __future__ import annotations

from requests import Session

from ..auth.cas import AuthContext
from ..auth.tokens import TokenInfo, get_ticket
from ..http import request
from ..models import AUTH_FAILED, AppError
from .campus_base import TicketCampusAdapter


class PayAdapter(TicketCampusAdapter):
    """把 CAS ticket 兑换为缴费平台的原始 Token。"""

    def post_login(self, context: AuthContext) -> None:
        ticket = self._issue_ticket(context)
        validate_url = (
            "https://cas.sysu.edu.cn/cas/serviceValidate"
            f"?service=https://pay.sysu.edu.cn/sso&ticket={ticket}"
        )
        response = request(
            context.session,
            "POST",
            "https://pay.sysu.edu.cn/client/api/client/auth/netId/login",
            json={"key": validate_url},
            headers={"Referer": "https://pay.sysu.edu.cn/"},
        )
        try:
            token = response.json().get("data")
        except (ValueError, AttributeError):
            return
        if token:
            # 缴费平台令牌只服务本次进程，不写入 Cookie 缓存。
            context.extras["token"] = str(token)

    def collect_token(self, session: Session) -> TokenInfo | None:
        ticket = get_ticket(session, "https://pay.sysu.edu.cn/sso")
        validate_url = (
            "https://cas.sysu.edu.cn/cas/serviceValidate"
            f"?service=https://pay.sysu.edu.cn/sso&ticket={ticket}"
        )
        response = request(
            session,
            "POST",
            "https://pay.sysu.edu.cn/client/api/client/auth/netId/login",
            json={"key": validate_url},
            headers={"Referer": "https://pay.sysu.edu.cn/"},
        )
        try:
            token = response.json().get("data")
        except (ValueError, AttributeError) as exc:
            raise AppError(AUTH_FAILED, "缴费平台返回格式异常") from exc
        if not token:
            raise AppError(AUTH_FAILED, "缴费平台未返回令牌")
        return TokenInfo("pay.sysu.edu.cn", kind="raw", value=str(token))
