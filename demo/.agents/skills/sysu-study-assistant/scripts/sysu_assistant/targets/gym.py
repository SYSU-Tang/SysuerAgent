"""体育场馆预订系统（gym）适配器。

登录链路比一般 CAS 目标多两步，都在本模块内：

1. **Safeline WAF 挑战应答**。站点前置了长亭 WAF，首次访问会返回一张
   ``<title>WEB 应用防火墙</title>`` 的挑战页（HTTP 200，不是跳转）。页面里
   带 ``prefix = '...'``，配合 Cookie ``safeline_bot_challenge`` 做一次
   Hashcash 式求解，把结果写回 ``safeline_bot_challenge_ans`` 才算过闸。
2. **OAuth 隐式流取 access_token**。过闸后请求 ``/authsport/Account/Auth``，
   服务端 302 到 ``https://gym.sysu.edu.cn/#access_token=...``，token 在
   fragment 里，只能从跳转 URL 上截取（fragment 不会被发到服务端）。

两个实测结论决定了实现细节：

* **目标域会话 Cookie ``.AspNetCore.CasSample`` 与挑战应答 Cookie 缺一不可。**
  只带 CAS 域 Cookie（``TGC`` 等）会被踢回 CAS 登录页，拿不到 token。
* **挑战应答是一次性的。** 复用缓存里的旧 ``safeline_*`` Cookie 会让服务端
  重新返回挑战页；所以每次求解前先清掉它们。

token 由前端存进 ``localStorage['scientia-session-authorization']``，
接口侧要求 ``Authorization: Bearer <token>``，故 ``TokenInfo.kind`` 为 ``bearer``。
"""

from __future__ import annotations

import hashlib
import re

from requests import Session

from ..auth.cas import AuthContext
from ..auth.tokens import TokenInfo
from ..http import request
from ..models import AUTH_FAILED, AppError
from .base import TargetSpec
from .campus_base import TicketCampusAdapter

SPEC = TargetSpec(
    name="gym",
    direct=(
        "https://gym.sysu.edu.cn/authsport/Account/Auth?response_type=token"
        "&client_id=sysu_2021&redirect_uri=https%3A%2F%2gym.sysu.edu.cn%2F%23"
        "&client_id=unnc&scope=PE"
    ),
    webvpn=(
        "https://gym-443.webvpn.sysu.edu.cn/authsport/Account/Auth?response_type=token"
        "&client_id=sysu_2021&redirect_uri=https%3A%2F%2gym.sysu.edu.cn%2F%23"
        "&client_id=unnc&scope=PE"
    ),
    kind="campus",
    description="体育系统",
)

CHALLENGE_COOKIE = "safeline_bot_challenge"
ANSWER_COOKIE = "safeline_bot_challenge_ans"
SAFELINE_PREFIX = "safeline_"

# 挑战页里的 ``prefix = 'xxxx'``；用于算应答。
_CHALLENGE_PREFIX_RE = re.compile(r"prefix = '(.+?)'")
# token 在跳转 URL 的 fragment 里：``#access_token=...``
_ACCESS_TOKEN_RE = re.compile(r"access_token=([^&]+)")


class SafelineAnswer:
    """Safeline 使用的 Hashcash 风格挑战应答。

    规则：对 ``prefix + 后缀`` 求 sha1，找到使结果前 ``leading_zero_bit`` 位
    全为 0 的最小后缀（十六进制小写，无前导零）。服务端只校验结果，不校验
    后缀的生成方式，因此任何满足条件的后缀都有效。
    """

    @staticmethod
    def hex_sha1(text: str) -> str:
        return hashlib.sha1(text.encode()).hexdigest()

    @staticmethod
    def bin_sha1(text: str) -> str:
        return "".join(f"{int(char, 16):04b}" for char in SafelineAnswer.hex_sha1(text))

    @staticmethod
    def find_suffix(prefix: str, leading_zero_bit: int) -> str:
        count = 0
        while True:
            suffix = format(count, "x")
            if (
                SafelineAnswer.bin_sha1(prefix + suffix)[:leading_zero_bit]
                == "0" * leading_zero_bit
            ):
                return suffix
            count += 1

    @staticmethod
    def encode(prefix: str, challenge: str) -> str:
        """生成 ``safeline_bot_challenge_ans`` 的值。"""
        return challenge + SafelineAnswer.find_suffix(prefix, 9)


class GymAdapter(TicketCampusAdapter):
    """体育系统：先过 WAF 挑战，再走 OAuth 隐式流拿 access_token。"""

    # -- 登录钩子 -----------------------------------------------------
    def post_login(self, context: AuthContext) -> None:
        self._solve_challenge(context.session)
        token = self._fetch_access_token(context.session)
        if token:
            context.extras["authorization"] = token
            context.extras["token"] = "gym"

    def collect_token(self, session: Session) -> TokenInfo | None:
        """重新解挑战并取 token；供 ``token get gym`` 使用。"""
        self._solve_challenge(session)
        token = self._fetch_access_token(session)
        if not token:
            raise AppError(AUTH_FAILED, "体育系统未返回 access_token")
        return TokenInfo("gym.sysu.edu.cn", kind="bearer", value=token)

    # -- 内部步骤 -----------------------------------------------------
    def _solve_challenge(self, session: Session) -> None:
        """解 Safeline 挑战，把应答写入 ``safeline_bot_challenge_ans``。

        两处容易踩错，都是实测确认的：

        * **先清掉旧的 ``safeline_*`` Cookie**。应答是一次性的，旧值会让服务端
          直接返回挑战页（HTTP 200 + HTML），表现成「接口正常但响应不是 JSON」。
        * **挑战页要从站点根路径 ``GET /`` 取**。挑战页是 200 直返、不发生跳转，
          所以用 ``allow_redirects=False`` 读首个响应体；若请求
          ``/authsport/Account/Auth``，会直接 302 到 ``/#access_token=...``，
          那个响应里没有 ``prefix``。
        """
        for cookie in list(session.cookies):
            if cookie.name.startswith(SAFELINE_PREFIX):
                session.cookies.clear(cookie.domain, cookie.path, cookie.name)

        response = request(session, "GET", self._base(), allow_redirects=False)
        match = _CHALLENGE_PREFIX_RE.search(response.text)
        prefix = match.group(1) if match else ""
        challenge = next(
            (cookie for cookie in session.cookies if cookie.name == CHALLENGE_COOKIE),
            None,
        )
        if not (challenge and prefix):
            return
        session.cookies.set(
            ANSWER_COOKIE,
            SafelineAnswer.encode(prefix, challenge.value),
            domain=self.host,
            path="/",
        )

    def _fetch_access_token(self, session: Session) -> str:
        """跟随 OAuth 跳转，从 fragment 里取 access_token。

        ``service_url`` 本身已经带全 query（``client_id`` / ``redirect_uri`` /
        ``scope``），直接用它——不要再手工拼一遍，那是同一串常量的两份拷贝。
        """
        response = request(session, "GET", self.service_url, allow_redirects=True)
        # token 在最后一跳的 Location 里；history[-1] 是「最后一跳之前」那次响应，
        # 所以既看它，也看最终落地的 URL。
        candidates = [response.url or ""]
        if response.history:
            candidates.append(response.history[-1].headers.get("Location", ""))
        for candidate in candidates:
            match = _ACCESS_TOKEN_RE.search(candidate)
            if match:
                return match.group(1)
        return ""


__all__ = [
    "ANSWER_COOKIE",
    "CHALLENGE_COOKIE",
    "SAFELINE_PREFIX",
    "SPEC",
    "GymAdapter",
    "SafelineAnswer",
]
