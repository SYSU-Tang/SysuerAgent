"""目标适配器协议与公共 Cookie 处理。"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

from requests import Session
from requests.cookies import RequestsCookieJar

from ..auth.cas import CAS_BASE_URL, AuthContext
from ..auth.tokens import TokenInfo
from ..http import request
from ..models import AUTH_FAILED, NOT_SUPPORTED, AppError


@dataclass(frozen=True)
class TargetSpec:
    """一个登录目标的静态描述。"""

    name: str
    direct: str
    webvpn: str | None = None
    cookie_names: tuple[str, ...] = ()
    requires_cas: bool = True
    #: 是否需要系统凭据库里的账号密码；匿名目标（如图书馆检索）设为 False。
    requires_credentials: bool = True
    kind: str = "campus"
    description: str = ""


def cookie_host(cookie) -> str:
    return (cookie.domain or "").lstrip(".").lower()


# CAS 签发的会话 Cookie 名称，回放时需要还回 CAS 域。
_CAS_COOKIES = frozenset({"TGC", "SESSION", "ssoBrowserId", "device_trust_Cookie"})


def host_matches(cookie, host: str) -> bool:
    domain = cookie_host(cookie)
    host = host.lower()
    return bool(domain) and (domain == host or host.endswith("." + domain))


class TargetAdapter:
    """目标服务的登录补齐、Cookie 提取与远端验证。"""

    spec: TargetSpec

    def __init__(self, spec: TargetSpec, webvpn: bool = False) -> None:
        self.spec = spec
        self.webvpn = bool(webvpn and spec.webvpn)

    # -- 基本信息 -----------------------------------------------------
    @property
    def name(self) -> str:
        return self.spec.name

    @property
    def mode(self) -> str:
        return "webvpn" if self.webvpn else "direct"

    @property
    def service_url(self) -> str:
        if self.webvpn and self.spec.webvpn:
            return self.spec.webvpn
        return self.spec.direct

    @property
    def host(self) -> str:
        return urlsplit(self.service_url).hostname or ""

    # -- 令牌 ---------------------------------------------------------
    def collect_token(self, session: Session) -> TokenInfo | None:
        """观测本目标签发的令牌；无独立令牌的目标返回 ``None``。

        这是适配器协议的成员：只有 ``TOKEN_TARGET_NAMES`` 里的目标会覆盖它。
        """
        return None


    def require_cookies(self, cookies: dict[str, str]) -> None:
        missing = [name for name in self.spec.cookie_names if not cookies.get(name)]
        if missing:
            raise AppError(
                "TARGET_VALIDATION_FAILED",
                "目标服务未返回所需会话 Cookie",
                {"target": self.name, "missing": missing},
            )

    # -- 登录补齐 -----------------------------------------------------
    def authenticate(
        self, session: Session, credentials, captcha: str | None = None
    ) -> AuthContext:
        """第三方平台自行认证；CAS 目标不应调用此方法。"""
        raise AppError(NOT_SUPPORTED, f"{self.name} 需要由 CAS 认证器处理")

    def complete_login(self, context: AuthContext) -> None:
        """用 CAS 会话请求目标入口，完成票据消费。

        目标入口经 ``cas/esc-sso/login?service=...`` 转发；CAS 可能以 JSON
        下发下一跳，需要递归跟随，不能只依赖 HTTP 302。
        """
        if not self.spec.requires_cas:
            return
        self._follow_service(
            context.session,
            f"{CAS_BASE_URL}/esc-sso/login?service={self.service_url}",
        )

    def _follow_service(self, session: Session, url: str, depth: int = 0) -> None:
        if depth >= 10:
            raise AppError(AUTH_FAILED, "目标服务跳转次数超出上限")
        response = request(
            session, "GET", url, allow_redirects=True, headers=self._headers()
        )
        if "application/json" not in response.headers.get("Content-Type", ""):
            return
        try:
            payload = response.json()
        except ValueError:
            return
        if not isinstance(payload, dict) or str(payload.get("code", "")) != "0":
            return
        data = payload.get("data")
        redirect = data.get("redirect") if isinstance(data, dict) else None
        redirect = redirect or payload.get("redirect")
        if redirect:
            self._follow_service(session, str(redirect), depth + 1)

    # -- Cookie -------------------------------------------------------
    def extract_cookies(self, jar: RequestsCookieJar) -> dict[str, str]:
        """提取缓存所需的 Cookie。

        规则：
        * 声明了 ``cookie_names`` 的目标（如教务的 LYSESSIONID）只保留
          这些名称，避免缓存里堆无关 Cookie；
        * 未声明的目标保留目标域名及 CAS 域名的全部 Cookie——这些系统
          （如资讯、评教）的会话同时依赖 CAS 同域 Cookie 与目标站 Cookie，
          只留目标站的会丢掉跨域凭证，二次登录时验证必然失败。
        """
        host = self.host
        names = set(self.spec.cookie_names)
        result: dict[str, str] = {}
        for cookie in jar:
            in_scope = host_matches(cookie, host) or host_matches(
                cookie, "cas.sysu.edu.cn"
            )
            if names:
                if cookie.name not in names:
                    continue
            elif not in_scope:
                continue
            result[cookie.name] = cookie.value or ""
        return result

    def apply_cookies(
        self, session: Session, cookies: dict[str, str], path: str = "/"
    ) -> None:
        for name, value in cookies.items():
            # CAS 域的 Cookie 还给 CAS，目标域的还 给目标，避免串域。
            domain = "cas.sysu.edu.cn" if name in _CAS_COOKIES else self.host
            session.cookies.set(name, value, domain=domain, path=path)

    # -- 验证 ---------------------------------------------------------
    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        """默认验证：目标页面可达且未跳回 CAS。"""
        self.require_cookies(cookies)
        self.apply_cookies(session, cookies)
        response = request(
            session,
            "GET",
            self.service_url,
            allow_redirects=True,
            headers=self._headers(),
        )
        final_host = urlsplit(response.url or "").hostname or ""
        if final_host == "cas.sysu.edu.cn" or "isLogin=fail" in (response.url or ""):
            return False, "redirected_to_cas"
        if response.status_code >= 400:
            return False, f"http_{response.status_code}"
        return True, "reachable"

    def _headers(self) -> dict[str, str]:
        return {
            "Referer": f"https://{self.host}/",
            "Accept": "application/json, text/plain, */*",
        }

    # -- 输出 ---------------------------------------------------------
    def public_state(
        self, cookies: dict[str, str], include_secrets: bool = False
    ) -> dict[str, object]:
        state: dict[str, object] = {
            "target": self.name,
            "service": self.service_url,
            "webvpn": self.webvpn,
            "cookie_names": sorted(cookies),
        }
        if include_secrets:
            state["cookies"] = dict(cookies)
        return state
