"""电子证明平台（ecert）适配器。

CAS 回跳本身不是登录终点，整条链路分三段：

1. **CAS 会话**。service 指向 ``/api/engine-system/cas/mangeLogin``
   （注意平台拼写为 ``mangeLogin``，不是 ``manageLogin``）。
2. **取回调签名**。CAS 消费 ticket 后，平台把浏览器送到
   ``/Integrated_platform/login?err=0&signature=<128 位十六进制>``；
   signature 只出现在这一跳的查询串里，前端登录页从路由参数读它。
3. **signature 换令牌**。``POST /api/User/login``，请求体
   ``{"roleId": 3, "signature": <signature>, "loginType": 4}``，响应
   ``result.data[0].token`` 是 JWT。前端把它写进
   ``sessionStorage['X-Authorization']``。

会话主体是请求头 ``X-Authorization: <token>``，不是 Cookie：实测只带该头、
不带任何 Cookie 就能通过全部 ``/api/`` 接口；反过来只带 Cookie 会得到
``errcode 1001「用户未登录」``，伪造令牌得到 ``errcode -4000「Invalid token」``。
因此本适配器把令牌以同名 Cookie 形式随会话缓存落盘（与学工 ``access_token``
同一思路），回放时再还原成请求头。
"""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

from requests import Session

from ..auth.cas import AuthContext
from ..auth.tokens import TokenInfo
from ..http import request
from ..models import AUTH_FAILED, AppError
from .base import TargetAdapter, TargetSpec, host_matches

ECERT_BASE = "https://ecert.sysu.edu.cn"
# CAS 的 service：平台自建的 CAS 回调入口
CAS_CALLBACK = f"{ECERT_BASE}/api/engine-system/cas/mangeLogin"
# 回调落地页，signature 在这一跳的查询串里
LOGIN_PAGE = f"{ECERT_BASE}/Integrated_platform/login"
# signature 换令牌
TOKEN_PATH = "/api/User/login"
# 会话探活：校验当前令牌是否有业务授权；POST-only，未登录时 errcode 为 1001
AUTH_PROBE_PATH = "/api/engine-middleware/certificatePrintApply/isAuth"

# 前端 uniteLogin() 里写死的两个常量：学生角色、统一身份认证登录方式
STUDENT_ROLE_ID = 3
CAS_LOGIN_TYPE = 4

# 令牌在本地缓存里借用的 Cookie 名；服务端不读它，只在回放时还原成请求头
TOKEN_COOKIE = "ecert_token"

SPEC = TargetSpec(
    name="ecert",
    direct=CAS_CALLBACK,
    webvpn=None,
    cookie_names=(TOKEN_COOKIE,),
    kind="campus",
    description="电子证明平台",
)


class EcertAdapter(TargetAdapter):
    """电子证明平台：CAS 回跳拿 signature，再换 X-Authorization 令牌。"""

    # -- 登录补齐 -----------------------------------------------------
    def complete_login(self, context: AuthContext) -> None:
        """请求一次 service，从落地页 URL 取 signature 并换令牌。"""
        response = request(
            context.session,
            "GET",
            self.service_url,
            allow_redirects=True,
            headers=self._headers(),
        )
        signature, error = self._signature_from(response.url or "")
        if error is not None:
            raise AppError(
                AUTH_FAILED,
                "ecert 回调未返回可用的 signature；CAS 会话可能已失效",
                {"reason": error},
            )
        token = self._exchange_token(context.session, signature)
        context.session.cookies.set(TOKEN_COOKIE, token, domain=self.host, path="/")
        context.extras["auth"] = "X-Authorization"

    def _exchange_token(self, session: Session, signature: str) -> str:
        """用 signature 换 JWT；失败只透出服务端业务码，不回显令牌。"""
        response = request(
            session,
            "POST",
            f"{self._base()}{TOKEN_PATH}",
            json={
                "roleId": STUDENT_ROLE_ID,
                "signature": signature,
                "loginType": CAS_LOGIN_TYPE,
            },
            headers={
                "Content-Type": "application/json",
                "Referer": LOGIN_PAGE,
            },
        )
        try:
            payload = response.json()
        except ValueError as exc:
            raise AppError(AUTH_FAILED, "ecert 换令牌响应格式异常") from exc
        if not isinstance(payload, dict):
            raise AppError(AUTH_FAILED, "ecert 换令牌响应格式异常")
        errcode = str(payload.get("errcode", ""))
        if errcode != "0":
            raise AppError(
                AUTH_FAILED,
                "ecert signature 换令牌失败",
                {"errcode": errcode, "errmsg": str(payload.get("errmsg", ""))},
            )
        result = payload.get("result")
        rows = result.get("data") if isinstance(result, dict) else None
        row = rows[0] if isinstance(rows, list) and rows else None
        token = row.get("token") if isinstance(row, dict) else None
        if not token:
            raise AppError(AUTH_FAILED, "ecert 未返回会话令牌")
        return str(token)

    @staticmethod
    def _signature_from(url: str) -> tuple[str, str | None]:
        """从回调落地页 URL 取 signature；返回 (signature, 失败原因)。"""
        parts = urlsplit(url)
        if (parts.hostname or "").lower() != "ecert.sysu.edu.cn":
            return "", "redirected_to_cas"
        query = parse_qs(parts.query)
        error = (query.get("err") or [""])[0]
        signature = (query.get("signature") or [""])[0]
        if error and error != "0":
            return "", f"err_{error}"
        if not signature:
            return "", "missing_signature"
        return signature, None

    # -- 验证 ---------------------------------------------------------
    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        token = cookies.get(TOKEN_COOKIE)
        if not token:
            return False, "missing_token"
        session.cookies.set(TOKEN_COOKIE, token, domain=self.host, path="/")
        try:
            response = request(
                session,
                "POST",
                f"{self._base()}{AUTH_PROBE_PATH}",
                json={},
                headers={
                    **self._headers(),
                    "Content-Type": "application/json",
                    "X-Authorization": token,
                },
            )
            payload = response.json()
        except (AppError, ValueError, TypeError, AttributeError):
            return False, "unexpected_response"
        if not isinstance(payload, dict):
            return False, "unexpected_response"
        errcode = str(payload.get("errcode", ""))
        if errcode == "0":
            return True, "isAuth"
        if errcode in ("1001", "-4000"):
            return False, "token_invalid"
        return False, f"errcode_{errcode}"

    def collect_token(self, session: Session) -> TokenInfo | None:
        """观测本目标的 JWT；供 ``token get ecert`` 使用。"""
        token = next(
            (
                cookie.value or ""
                for cookie in session.cookies
                if cookie.name == TOKEN_COOKIE and host_matches(cookie, self.host)
            ),
            "",
        )
        if not token:
            raise AppError(
                AUTH_FAILED,
                "会话缓存中没有 ecert 令牌，请先运行 login ecert",
            )
        return TokenInfo(self.host, kind="raw", value=token)

    def _base(self) -> str:
        parts = urlsplit(self.service_url)
        return f"{parts.scheme}://{parts.netloc}"


__all__ = [
    "CAS_CALLBACK",
    "CAS_LOGIN_TYPE",
    "ECERT_BASE",
    "LOGIN_PAGE",
    "AUTH_PROBE_PATH",
    "SPEC",
    "STUDENT_ROLE_ID",
    "TOKEN_COOKIE",
    "TOKEN_PATH",
    "EcertAdapter",
]
