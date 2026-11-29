"""其他校园系统的适配器：票据补登与令牌（Authorization/Token）获取存储。

每个目标域名的令牌逻辑都住在自己的适配器里：

* ``PayAdapter``    —— ticket 换缴费平台 Token，存入 ``context.extras["token"]``。
* ``ZhnyAdapter``   —— ticket 换综合能源 Authorization。
* ``NewsAdapter``   —— CAS 登录页最后一跳解析 access_token。
* ``LmsAdapter``    —— /my/ 页面提取 sesskey。
* ``XgxtAdapter``   —— ticket POST 到 sso/login，会话主体仍是 Cookie。

体育系统（gym）有自己的 ``targets/gym.py``：它的登录多一步 WAF 挑战应答，
不适合挤在这里。

令牌只进 ``AuthContext.extras``（进程内存），不落盘。
"""

from __future__ import annotations

import re
from urllib.parse import quote, urlsplit

from requests import Session

from ..auth.cas import CAS_BASE_URL, AuthContext
from ..auth.tokens import TokenInfo, get_ticket
from ..http import request
from ..models import AUTH_FAILED, AppError
from .base import TargetAdapter, TargetSpec

_ACCESS_TOKEN_RE = re.compile(r"access_token=([^&]+)")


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

    def post_login(self, context: AuthContext) -> None:  # pragma: no cover - 钩子
        return None

    def _base(self) -> str:
        parts = urlsplit(self.service_url)
        return f"{parts.scheme}://{parts.netloc}/"

    def _issue_ticket(self, context: AuthContext) -> str:
        """换一次性 ticket 并记入 ``extras``，供令牌接口使用。"""
        ticket = get_ticket(context.session, self.service_url)
        context.extras["ticket"] = ticket
        return ticket


class XgxtAdapter(TicketCampusAdapter):
    """学工系统：ticket 换 accessToken，令牌以 Cookie 形式落盘。

    ``/sso/login`` 返回的 JSON 里带 ``accessToken``/``refreshToken``，前端把它们
    存进 localStorage 并在每次请求里带上；服务端同时接受同名 Cookie。缺了这两枚
    Cookie，所有 ``/api/`` 接口都会返回 302「未登录或会话已过期」。
    """

    def post_login(self, context: AuthContext) -> None:
        ticket = self._issue_ticket(context)
        url = (
            f"{self._base()}sso/login?realm=sysuRealm"
            f"&ticket={ticket}&service={quote(self.service_url, safe='')}"
        )
        response = request(
            context.session,
            "GET",
            url,
            headers={"X-Requested-With": "XMLHttpRequest"},
            allow_redirects=True,
        )
        context.extras["ticket_sso"] = "xgxt"
        try:
            data = response.json().get("data") or {}
        except (ValueError, AttributeError):
            return
        access = data.get("accessToken")
        refresh = data.get("refreshToken")
        host = urlsplit(self.service_url).hostname or "xgxt.sysu.edu.cn"
        if access:
            context.session.cookies.set("access_token", access, domain=host, path="/")
            context.extras["access_token"] = access
        if refresh:
            context.session.cookies.set("access_token_Refresh", refresh, domain=host, path="/")
        if data.get("userId"):
            context.extras["loginUserId"] = str(data["userId"])
        if data.get("orgId"):
            context.extras["loginUserOrgId"] = str(data["orgId"])

    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        """用真实 API 校验：首页对未登录也返回 200 静态 HTML，不能当凭据。

        ``/api/sm-sso/authority/users/current`` 是前端启动后第一个调用，
        未登录返回 302，已登录返回权限码数组。
        """
        if not cookies.get("access_token"):
            return False, "missing_access_token"
        self.apply_cookies(session, cookies)
        response = request(
            session,
            "GET",
            f"{self._base()}api/sm-sso/authority/users/current",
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
        # 学工系统会话主体是 Cookie，无独立令牌；ticket 消费后即为已登录态。
        return TokenInfo("xgxt.sysu.edu.cn", kind="cookie")


class PayAdapter(TicketCampusAdapter):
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
    "xgxt": _spec(
        "xgxt",
        "https://xgxt.sysu.edu.cn/?hash_route=%23%2F",
        "https://xgxt-443.webvpn.sysu.edu.cn/?hash_route=%23%2F",
        "学工系统",
    ),
    "tice": _spec(
        "tice",
        "https://tice.sysu.edu.cn/caslogin",
        "https://tice-443.webvpn.sysu.edu.cn/caslogin",
        "体测系统",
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

CAMPUS_ADAPTERS = {
    "xgxt": XgxtAdapter,
    "pay": PayAdapter,
    "zhny": ZhnyAdapter,
    "news": NewsAdapter,
    "lms": LmsAdapter,
}


def build_campus_adapter(name: str, webvpn: bool = False) -> CampusAdapter:
    spec = CAMPUS_SPECS[name]
    adapter_cls = CAMPUS_ADAPTERS.get(name, CampusAdapter)
    return adapter_cls(spec, webvpn)


__all__ = [
    "CAMPUS_ADAPTERS",
    "CAMPUS_SPECS",
    "CampusAdapter",
    "LmsAdapter",
    "NewsAdapter",
    "PayAdapter",
    "TicketCampusAdapter",
    "XgxtAdapter",
    "ZhnyAdapter",
    "build_campus_adapter",
]
