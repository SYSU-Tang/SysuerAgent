"""统一会话编排：缓存 → 远端验证 → 按需认证 → 再验证 → 持久化。"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping

from requests import Session

from .auth.cas import CasAuthenticator
from .cookie_store import CookieStore, SessionKey
from .credentials import CredentialStore, resolve_credentials
from .http import build_session
from .models import (
    CAPTCHA_REQUIRED,
    NETWORK_ERROR,
    SESSION_EXPIRED,
    SESSION_MISSING,
    TARGET_VALIDATION_FAILED,
    TLS_ERROR,
    AppError,
    Credentials,
    SessionState,
    mask_identifier,
)
from .storage import resolve_home
from .targets import TargetAdapter, get_target


class SessionManager:
    """所有入口共享的唯一会话编排实现。"""

    def __init__(
        self,
        home: str | os.PathLike[str] | None = None,
        credentials: CredentialStore | None = None,
        cookies: CookieStore | None = None,
        targets: Callable[..., TargetAdapter] | None = None,
        http_factory: Callable[[bool], Session] | None = None,
        authenticator_factory: Callable[[Session], CasAuthenticator] | None = None,
        environ: Mapping[str, str] | None = None,
        verify_tls: bool = True,
        default_target: str = "jwxt",
    ) -> None:
        self.home = resolve_home(home)
        self.environ = dict(os.environ if environ is None else environ)
        self._credentials = credentials
        self._cookies = cookies
        self._targets = targets or get_target
        self.http_factory = http_factory or build_session
        self.authenticator_factory = authenticator_factory or CasAuthenticator
        self.verify_tls = verify_tls
        self.default_target = default_target

    # -- 惰性依赖 -----------------------------------------------------
    @property
    def credentials(self) -> CredentialStore:
        if self._credentials is None:
            self._credentials = CredentialStore(home=self.home, environ=self.environ)
        return self._credentials

    @property
    def cookies(self) -> CookieStore:
        if self._cookies is None:
            self._cookies = CookieStore(home=self.home)
        return self._cookies

    # -- 编排 ---------------------------------------------------------
    def get_status(
        self,
        profile: str | None = None,
        target: str | None = None,
        *,
        webvpn: bool = False,
        verify_remote: bool = True,
        show_cookies: bool = False,
    ) -> dict:
        """只读检查已有会话，绝不触发登录。"""
        adapter = self._adapter(target, webvpn)
        profile_name = self.credentials.resolve_profile(profile)
        key = SessionKey(profile_name, adapter.service_url, adapter.mode)
        state = self._base_state(profile_name, adapter, action="status")

        jar = self.cookies.load(key)
        if jar is None:
            state.error = {
                "code": SESSION_MISSING,
                "message": "没有缓存会话，请运行 login",
            }
            return state.to_dict(show_cookies=show_cookies)

        state.expires_at = self.cookies.expires_at(jar)
        state.cookies = adapter.extract_cookies(jar)

        if not verify_remote:
            state.ok = True
            state.action = "cached"
            state.validation = "skipped"
            state.notes.append("未验证远端会话")
            return state.to_dict(show_cookies=show_cookies)

        try:
            valid, detail = self._validate(adapter, jar)
        except AppError as exc:
            state.error = exc.to_dict()
            return state.to_dict(show_cookies=show_cookies)

        if not valid:
            self.cookies.delete(key)
            state.cookies = {}
            state.error = {
                "code": SESSION_EXPIRED,
                "message": "缓存会话已失效，请运行 login",
                "reason": detail,
            }
            return state.to_dict(show_cookies=show_cookies)

        state.ok = True
        state.action = "cached"
        state.validated = True
        state.validation = "remote"
        return state.to_dict(show_cookies=show_cookies)

    def ensure_session(
        self,
        profile: str | None = None,
        target: str | None = None,
        *,
        webvpn: bool = False,
        force_login: bool = False,
        captcha: str | None = None,
        show_cookies: bool = False,
        allow_prompt: bool = False,
        password_reader: Callable[[str], str] | None = None,
    ) -> dict:
        """优先复用有效会话；失效时才登录，并在远端验证通过后落盘。"""
        adapter = self._adapter(target, webvpn)
        profile_name = self.credentials.resolve_profile(profile)
        key = SessionKey(profile_name, adapter.service_url, adapter.mode)
        state = self._base_state(profile_name, adapter, action="login")

        if not force_login:
            jar = self.cookies.load(key)
            if jar is not None:
                try:
                    valid, _detail = self._validate(adapter, jar)
                except AppError as exc:
                    # 传输层故障不能当作“会话失效”，否则会误触发一次必然失败的登录。
                    if exc.code in (NETWORK_ERROR, TLS_ERROR):
                        raise
                    valid = False
                if valid:
                    state.ok = True
                    state.action = "cached"
                    state.validated = True
                    state.validation = "remote"
                    state.expires_at = self.cookies.expires_at(jar)
                    state.cookies = adapter.extract_cookies(jar)
                    return state.to_dict(show_cookies=show_cookies)
                self.cookies.delete(key)

        if adapter.spec.requires_credentials:
            credentials = resolve_credentials(
                self.credentials,
                profile_name,
                self.environ,
                password_reader=password_reader,
                allow_prompt=allow_prompt,
            )
        else:
            # 匿名目标：不读凭据库，也不提示输入密码。
            credentials = Credentials(netid="", password="")
        session = self.http_factory(self.verify_tls)
        if adapter.spec.requires_cas:
            context = self.authenticator_factory(session).authenticate(
                credentials.netid,
                credentials.password,
                adapter.service_url,
                captcha,
            )
        else:
            context = adapter.authenticate(session, credentials, captcha)

        state.netid = mask_identifier(credentials.netid)
        adapter.complete_login(context)
        state.cookies = adapter.extract_cookies(context.session.cookies)
        for label in sorted(context.extras.values()):
            state.credentials.append(f"{adapter.host}: {label}")

        try:
            valid, detail = adapter.validate(context.session, state.cookies)
        except AppError:
            del credentials
            raise
        if not valid:
            del credentials
            raise AppError(
                TARGET_VALIDATION_FAILED,
                "目标服务未通过会话验证",
                {"target": adapter.name, "reason": detail},
            )

        self.cookies.save(key, context.session.cookies)
        state.expires_at = self.cookies.expires_at(context.session.cookies)
        state.ok = True
        state.action = "login"
        state.validated = True
        state.validation = "remote"
        del credentials
        return state.to_dict(show_cookies=show_cookies)

    def logout(
        self,
        profile: str | None = None,
        target: str | None = None,
        *,
        webvpn: bool = False,
        all_targets: bool = False,
    ) -> dict:
        profile_name = self.credentials.resolve_profile(profile)
        if all_targets or target in (None, "all"):
            removed = self.cookies.delete_profile(profile_name)
            return {
                "ok": True,
                "action": "logout",
                "scope": "all",
                "profile": profile_name,
                "removed": removed,
            }
        adapter = self._adapter(target, webvpn)
        key = SessionKey(profile_name, adapter.service_url, adapter.mode)
        removed = 1 if self.cookies.delete(key) else 0
        return {
            "ok": True,
            "action": "logout",
            "scope": adapter.name,
            "profile": profile_name,
            "removed": removed,
        }

    # -- 内部 ---------------------------------------------------------
    def _adapter(self, target: str | None, webvpn: bool) -> TargetAdapter:
        return self._targets(
            target or self.default_target, webvpn=webvpn, environ=self.environ
        )

    def _base_state(
        self, profile: str, adapter: TargetAdapter, action: str
    ) -> SessionState:
        # 匿名目标与账号无关，不把 profile 的 NetID 带进状态。
        netid = (
            self.credentials.configured_netid(profile)
            if adapter.spec.requires_credentials
            else None
        )
        return SessionState(
            ok=False,
            action=action,
            target=adapter.name,
            service=adapter.service_url,
            webvpn=adapter.webvpn,
            profile=profile,
            netid=mask_identifier(netid) if netid else None,
        )

    def _validate(self, adapter: TargetAdapter, jar) -> tuple[bool, str]:
        session = self.http_factory(self.verify_tls)
        return adapter.validate(session, adapter.extract_cookies(jar))


def ensure_session(
    profile: str | None = None, target: str | None = None, **kwargs
) -> dict:
    return SessionManager().ensure_session(profile, target, **kwargs)


def get_status(profile: str | None = None, target: str | None = None, **kwargs) -> dict:
    return SessionManager().get_status(profile, target, **kwargs)


def logout(profile: str | None = None, target: str | None = None, **kwargs) -> dict:
    return SessionManager().logout(profile, target, **kwargs)


__all__ = [
    "CAPTCHA_REQUIRED",
    "SessionManager",
    "ensure_session",
    "get_status",
    "logout",
]
