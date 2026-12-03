"""图书馆统一检索（library）适配器。

与其它校园系统不同，图书馆检索不需要 CAS 身份：令牌由匿名接口下发。

1. **匿名取令牌**：``POST /jwt/api/Auth/AccessToken``，请求体
   ``{"orgCode": "sysu", "OrgTokenLink": <本接口地址>}``；无需 Cookie 与账号。
2. **令牌即身份**：所有业务接口只认 ``Authorization: Bearer <token>``；
   令牌是 RS256 签名的 JWT，有效期约 2 小时，服务端校验签名，无法自行签发。
3. **过期即重取**：``refreshToken`` 没有独立刷新端点，过期后重新调用取令牌接口。

因此本目标 ``requires_cas=False`` 且 ``requires_credentials=False``：它既不读
CAS 会话，也不读系统凭据库。令牌以同名 Cookie 形式随会话缓存落盘（与 ecert
同一思路），回放时还原成 ``Authorization`` 头；Cookie 的 ``expires`` 取自
``tokenExpiredAt``，过期后缓存自然失效并触发重取。
"""

from __future__ import annotations

from datetime import datetime

from requests import Session

from ..auth.cas import AuthContext
from ..auth.tokens import TokenInfo
from ..http import request
from ..models import AUTH_FAILED, AppError
from .base import TargetAdapter, TargetSpec, host_matches

LIB_BASE = "https://libis.sysu.edu.cn"
TOKEN_PATH = "/jwt/api/Auth/AccessToken"
TOKEN_URL = f"{LIB_BASE}{TOKEN_PATH}"
# 业务接口网关基址；参考文档里的路径均相对于它。
GATEWAY_BASE = "/gateway/articlesearch/api"
# 探活：无参数、只读、返回字典列表。
PROBE_PATH = f"{GATEWAY_BASE}/search-const/available-database-collect-kind"

# 令牌在本地缓存里借用的 Cookie 名；服务端不读它，只在回放时还原成请求头。
TOKEN_COOKIE = "library_token"
ORG_CODE = "sysu"

SPEC = TargetSpec(
    name="library",
    direct=TOKEN_URL,
    webvpn=None,
    cookie_names=(TOKEN_COOKIE,),
    requires_cas=False,
    requires_credentials=False,
    kind="library",
    description="图书馆检索",
)


def parse_expiry(value: object) -> int | None:
    """把 ``tokenExpiredAt`` 转成 Unix 时间戳；无法解析时返回 ``None``。"""
    if not isinstance(value, str) or not value:
        return None
    try:
        return int(datetime.fromisoformat(value).timestamp())
    except ValueError:
        return None


class LibraryAdapter(TargetAdapter):
    """图书馆检索：匿名取 JWT，之后只带 Authorization 头。"""

    # -- 登录补齐 -----------------------------------------------------
    def authenticate(
        self, session: Session, credentials, captcha: str | None = None
    ) -> AuthContext:
        token, expires = self._fetch_token(session)
        self._store_token(session, token, expires)
        return AuthContext(
            session=session,
            service_url=self.service_url,
            host=self.host,
            mode=self.mode,
        )

    def collect_token(self, session: Session) -> TokenInfo | None:
        """优先复用会话里的令牌，缺失或过期时重新匿名获取。"""
        token = self._cached_token(session)
        if not token:
            token, expires = self._fetch_token(session)
            self._store_token(session, token, expires)
        return TokenInfo(self.host, kind="bearer", value=token)

    # -- 验证 ---------------------------------------------------------
    def validate(self, session: Session, cookies: dict[str, str]) -> tuple[bool, str]:
        token = cookies.get(TOKEN_COOKIE)
        if not token:
            return False, "missing_token"
        # 会话里已有同名 Cookie 时不要重写：重写会丢掉 expires，
        # 令牌过期后缓存就不再失效。
        if self._cached_token(session) != token:
            session.cookies.set(TOKEN_COOKIE, token, domain=self.host, path="/")
        try:
            response = request(
                session,
                "GET",
                f"{LIB_BASE}{PROBE_PATH}",
                headers={**self._headers(), "Authorization": f"Bearer {token}"},
            )
        except AppError:
            return False, "network_error"
        if response.status_code == 401:
            return False, "unauthorized"
        if response.status_code >= 400:
            return False, f"http_{response.status_code}"
        return True, "gateway_reachable"

    # -- 内部步骤 -----------------------------------------------------
    def _fetch_token(self, session: Session) -> tuple[str, int | None]:
        """调用匿名接口取令牌；失败只透出状态码，不回显响应正文。"""
        response = request(
            session,
            "POST",
            TOKEN_URL,
            json={"orgCode": ORG_CODE, "OrgTokenLink": TOKEN_URL},
            headers={"Content-Type": "application/json"},
        )
        try:
            payload = response.json()
        except ValueError as exc:
            raise AppError(AUTH_FAILED, "图书馆取令牌响应格式异常") from exc
        if not isinstance(payload, dict):
            raise AppError(AUTH_FAILED, "图书馆取令牌响应格式异常")
        status = str(payload.get("statusCode", ""))
        data = payload.get("data")
        token = data.get("token") if isinstance(data, dict) else None
        if status != "200" or not token:
            raise AppError(
                AUTH_FAILED,
                "图书馆未返回可用令牌",
                {"status": status or response.status_code},
            )
        return str(token), parse_expiry(data.get("tokenExpiredAt"))

    def _store_token(self, session: Session, token: str, expires: int | None) -> None:
        session.cookies.set(
            TOKEN_COOKIE, token, domain=self.host, path="/", expires=expires
        )

    def _cached_token(self, session: Session) -> str:
        return next(
            (
                cookie.value or ""
                for cookie in session.cookies
                if cookie.name == TOKEN_COOKIE and host_matches(cookie, self.host)
            ),
            "",
        )


__all__ = ["GATEWAY_BASE", "SPEC", "TOKEN_COOKIE", "LibraryAdapter"]
