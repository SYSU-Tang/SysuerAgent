"""共享校园 CAS 回跳及一次性 ticket 登录流程。"""

from __future__ import annotations

from urllib.parse import urlsplit

from requests import Session

from ..auth.cas import AuthContext
from ..auth.tokens import TokenInfo, get_ticket
from .base import TargetAdapter, TargetSpec


class CampusAdapter(TargetAdapter):
    """直接跟随 CAS 回跳即可完成的系统。"""

    def collect_token(self, session: Session) -> TokenInfo | None:
        """观测本目标的令牌；无独立令牌的目标返回 ``None``。"""
        return None


class TicketCampusAdapter(CampusAdapter):
    """回跳后再用一次性 ticket 完成二次 SSO 的系统。"""

    def complete_login(self, context: AuthContext) -> None:
        super().complete_login(context)
        self.post_login(context)

    def post_login(self, context: AuthContext) -> None:
        return None

    def _base(self) -> str:
        parts = urlsplit(self.service_url)
        return f"{parts.scheme}://{parts.netloc}/"

    def _issue_ticket(self, context: AuthContext) -> str:
        """换一次性 ticket 并记入 ``extras``，供令牌接口使用。"""
        ticket = get_ticket(context.session, self.service_url)
        context.extras["ticket"] = ticket
        return ticket


def _spec(name: str, direct: str, webvpn: str | None, description: str) -> TargetSpec:
    return TargetSpec(name=name, direct=direct, webvpn=webvpn, description=description)


CAMPUS_SPECS: dict[str, TargetSpec] = {
    "login": _spec(
        "login",
        "https://cas.sysu.edu.cn/esc-sso/login/page?isLogin=fail",
        None,
        "仅建立 CAS 会话",
    ),
    "pay": _spec("pay", "https://pay.sysu.edu.cn/sso", None, "缴费平台"),
    "news": _spec(
        "news",
        "https://iportal.sysu.edu.cn/ai_service/auth-center/account/zscasLogin"
        "?clientid=zssearch_100050;zsshow",
        "https://iportal-443.webvpn.sysu.edu.cn/ai_service/auth-center/account"
        "/zscasLogin?clientid=zssearch_100050;zsshow",
        "资讯门户",
    ),
    "netpay": _spec(
        "netpay", "https://netpay.sysu.edu.cn/netpay/casLogin", None, "网费缴纳"
    ),
    "pjxt": _spec(
        "pjxt",
        "https://pjxt.sysu.edu.cn/casLogin",
        "https://pjxt-443.webvpn.sysu.edu.cn/casLogin",
        "评教系统",
    ),
    "zhny": _spec("zhny", "https://zhny.sysu.edu.cn/h5", None, "智慧能源"),
    "lms": _spec(
        "lms",
        "https://lms.sysu.edu.cn/login/index.php?authCAS=CAS",
        None,
        "在线教学平台",
    ),
    "xinfang": _spec(
        "xinfang",
        "https://xinfang.sysu.edu.cn",
        "https://xinfang-443.webvpn.sysu.edu.cn",
        "信访平台",
    ),
}


def _campus_adapters() -> dict[str, type[CampusAdapter]]:
    from .lms import LmsAdapter
    from .news import NewsAdapter
    from .pay import PayAdapter
    from .zhny import ZhnyAdapter

    return {
        "pay": PayAdapter,
        "zhny": ZhnyAdapter,
        "news": NewsAdapter,
        "lms": LmsAdapter,
    }


CAMPUS_ADAPTERS = _campus_adapters()


def build_campus_adapter(name: str, webvpn: bool = False) -> CampusAdapter:
    spec = CAMPUS_SPECS[name]
    adapter_cls = CAMPUS_ADAPTERS.get(name, CampusAdapter)
    return adapter_cls(spec, webvpn)


__all__ = [
    "CAMPUS_ADAPTERS",
    "CAMPUS_SPECS",
    "CampusAdapter",
    "TicketCampusAdapter",
    "build_campus_adapter",
]
