"""课程考核管理系统（khxt，讯飞 AI 考）适配器。

khxt 不用学校 CAS 直接鉴权，而是四段式登录：

0. **学校 CAS**：先建立 ``cas.sysu.edu.cn`` 会话（service 用 CAS 登录页，不触碰 khxt）。
1. **校园账号桥接**：以 ``/iplat-pass-sysu/cas/sysu/login`` 为 service 换取 ticket，
   消费后得到中转页；该页在隐藏域里下发讯飞平台（iplat）的账号与一次性口令。
2. **讯飞 iplat CAS**（``/cas-server``）：先用 ``get-lt=true`` 取 ``lt``/``execution``，
   再以 ``type=pwd`` 提交账号与 base64 口令，成功时返回 khxt 自有 CAS 的 ticket。
3. **建立业务会话**：用该 ticket 请求 ``/iplat/ssoservice``。
4. **预热业务接口**：调一次 ``getBaseEnvInfo``，促使服务端补发会话 Cookie
   ``tlsysSessionId``（path=/）。实测该 Cookie 不是在阶段 3 下发的，而是首次
   成功调用业务接口时才补发；而它正是 ``/archive/*`` 的充分凭据——单独携带即可
   通过验证，无需 CASTGC / SESSION / JSESSIONID。

因此本目标 ``requires_cas=False``：学校 CAS 只是阶段 1 的凭据来源，整条链路必须由
本适配器自己按顺序驱动。若交给通用 CAS 流程，它会先访问一次桥接地址、提前消费掉
学校 ticket，后续阶段随即错乱。

安全：阶段 1 下发的账号与口令只存在于函数局部变量，不写入 ``extras``、日志、
异常或任何文件；每次登录重新获取，不做缓存。

实测（2026-11-29，学生账号）：四阶段全部成功，``getBaseEnvInfo``、``getFilterList``、
``getScoreForSelf``、``roleList`` 四个接口均返回真实 JSON；缓存复用与远端探活通过。
"""

from __future__ import annotations

import base64
import json
import re
import time

from requests import Session

from ..auth.cas import LOGIN_PAGE, AuthContext, CasAuthenticator
from ..auth.tokens import get_ticket
from ..http import request
from ..models import AUTH_FAILED, AppError, Credentials
from .base import TargetAdapter, TargetSpec

KHXT_BASE = "https://khxt.sysu.edu.cn"
# 学校 CAS 的 service：校园账号登录桥接
BRIDGE_PATH = "/iplat-pass-sysu/cas/sysu/login"
# 讯飞平台自有 CAS
IPLAT_CAS = f"{KHXT_BASE}/cas-server"
# EduSSO 的 serviceUrl，消费 khxt ticket 后建立业务会话
SSO_SERVICE = f"{KHXT_BASE}/iplat/ssoservice"
# 会话探活：返回 currentUser 等环境信息
ENV_INFO_PATH = "/archive/archiving/getBaseEnvInfo"

SESSION_COOKIE = "tlsysSessionId"

SPEC = TargetSpec(
    name="khxt",
    direct=f"{KHXT_BASE}{BRIDGE_PATH}",
    webvpn=None,
    cookie_names=(SESSION_COOKIE,),
    requires_cas=False,
    kind="khxt",
    description="课程考核管理系统（讯飞 AI 考）",
)

_USERNAME_RE = re.compile(r'id="username"\s+value="([^"]*)"')
_PASSWORD_RE = re.compile(r'id="password"\s+value="([^"]*)"')
_LT_RE = re.compile(r'"lt"\s*:\s*"([^"]*)"')
_EXECUTION_RE = re.compile(r'"execution"\s*:\s*"([^"]*)"')
_TICKET_RE = re.compile(r'"ticket"\s*:\s*"([^"]*)"')
_JSONP_RE = re.compile(r"^[^(]*\((.*)\);?\s*$", re.DOTALL)


def _parse_jsonp(text: str) -> dict:
    """解析 ``callback({...});`` 形式的 JSONP 响应。"""
    match = _JSONP_RE.match(text.strip())
    raw = match.group(1) if match else text
    try:
        payload = json.loads(raw)
    except ValueError as exc:
        raise AppError(AUTH_FAILED, "khxt 登录响应格式异常") from exc
    return payload if isinstance(payload, dict) else {}


class KhxtAdapter(TargetAdapter):
    """课程考核管理系统：四段式登录，会话主体是 ``tlsysSessionId``。"""

    def authenticate(
        self, session: Session, credentials: Credentials, captcha: str | None = None
    ) -> AuthContext:
        headers = self._headers()

        # --- 阶段 0：建立学校 CAS 会话（service 用 CAS 登录页，不触碰 khxt）---
        CasAuthenticator(session).authenticate(
            credentials.netid, credentials.password, LOGIN_PAGE, captcha
        )

        # --- 阶段 1：学校 CAS ticket -> 桥接中转页 ---
        ticket = get_ticket(session, self.service_url)
        bridge = request(
            session,
            "GET",
            f"{self.service_url}?ticket={ticket}",
            headers=headers,
            allow_redirects=True,
        )
        username, password = self._extract_bridge_credentials(bridge.text)

        # --- 阶段 2：讯飞 iplat CAS 登录 ---
        khxt_ticket = self._iplat_login(session, username, password, headers)

        # --- 阶段 3：消费 khxt ticket，建立业务会话 ---
        request(
            session,
            "GET",
            f"{SSO_SERVICE}?ticket={khxt_ticket}",
            headers=headers,
            allow_redirects=True,
        )

        # --- 阶段 4：预热一次业务接口 ---
        # 实测：会话 Cookie tlsysSessionId（path=/）不是在阶段 3 下发的，而是
        # 首次成功调用业务接口时由服务端补发；而它正是后续 /archive/* 的充分凭据
        # （单独携带即可通过验证）。因此这里必须预热一次，否则缓存里存不到可用 Cookie。
        request(session, "GET", f"{KHXT_BASE}{ENV_INFO_PATH}", headers=headers)

        return AuthContext(
            session=session,
            service_url=self.service_url,
            host=self.host,
            mode=self.mode,
        )

    @staticmethod
    def _extract_bridge_credentials(html: str) -> tuple[str, str]:
        """从桥接中转页取出讯飞平台账号与一次性口令（仅内存使用）。"""
        user_match = _USERNAME_RE.search(html)
        pass_match = _PASSWORD_RE.search(html)
        if not user_match or not pass_match:
            raise AppError(
                AUTH_FAILED,
                "khxt 桥接页未下发平台凭据；学校 CAS 会话可能已失效",
            )
        username = user_match.group(1).strip()
        password = pass_match.group(1).strip()
        if not username or not password:
            raise AppError(AUTH_FAILED, "khxt 桥接页下发的凭据为空")
        return username, password

    def _iplat_login(
        self, session: Session, username: str, password: str, headers: dict[str, str]
    ) -> str:
        """在讯飞 iplat CAS 上登录，返回 khxt 自有 CAS 的 ticket。"""
        # 2a: 取 lt / execution
        lt_response = request(
            session,
            "GET",
            f"{IPLAT_CAS}/login",
            params={
                "service": SSO_SERVICE,
                "get-lt": "true",
                "n": str(int(time.time() * 1000)),
                "callback": "jsonpcallback",
            },
            headers=headers,
        )
        lt_match = _LT_RE.search(lt_response.text)
        execution_match = _EXECUTION_RE.search(lt_response.text)
        if not lt_match or not execution_match:
            raise AppError(AUTH_FAILED, "khxt 未返回登录票据（lt/execution）")

        # 2b: 提交账号口令。username 必须原样使用；加域名前缀会被判为密码错误（实测）。
        login_response = request(
            session,
            "GET",
            f"{IPLAT_CAS}/login",
            params={
                "service": SSO_SERVICE,
                "isajax": "true",
                "isframe": "true",
                "_eventId": "submit",
                "serviceURL": "",
                "lt": lt_match.group(1),
                "execution": execution_match.group(1),
                "type": "pwd",
                "username": username,
                "password": base64.b64encode(password.encode()).decode("ascii"),
                "callback": "logincallback",
            },
            headers=headers,
        )
        payload = _parse_jsonp(login_response.text)
        if payload.get("login") != "success":
            # 只透出服务端给出的失败类别，不回显任何凭据
            raise AppError(
                AUTH_FAILED,
                "khxt 平台登录失败",
                {
                    "reason": str(
                        payload.get("msgCode") or payload.get("msg") or "unknown"
                    )
                },
            )
        ticket_match = _TICKET_RE.search(login_response.text)
        if not ticket_match:
            raise AppError(AUTH_FAILED, "khxt 登录成功但未返回会话票据")
        return ticket_match.group(1)

    # -- 验证 ---------------------------------------------------------
    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        session_cookie = cookies.get(SESSION_COOKIE)
        if not session_cookie:
            return False, f"missing_{SESSION_COOKIE}"
        session.cookies.set(SESSION_COOKIE, session_cookie, domain=self.host, path="/")
        try:
            response = request(
                session,
                "GET",
                f"{KHXT_BASE}{ENV_INFO_PATH}",
                headers=self._headers(),
            )
            payload = response.json()
        except (AppError, ValueError, TypeError, AttributeError):
            # 未登录时服务端返回 HTML 的 CAS Loading 页，而非 JSON
            return False, "not_json_response"
        if not isinstance(payload, dict):
            return False, "unexpected_response"
        current_user = payload.get("currentUser")
        if isinstance(current_user, dict) and current_user.get("id"):
            return True, "getBaseEnvInfo"
        return False, "no_current_user"
