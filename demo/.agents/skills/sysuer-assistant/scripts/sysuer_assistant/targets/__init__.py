"""目标适配器注册表。

令牌（Authorization/Token）的获取与存储在各目标适配器上：
``adapter.collect_token(session)`` 观测本目标域名签发的令牌；
``adapter.complete_login(context)`` 在登录过程中把令牌存入 ``extras``。
"""

from __future__ import annotations

from collections.abc import Mapping

from ..models import UNKNOWN_TARGET, AppError
from .base import TargetAdapter, TargetSpec
from .campus_base import CAMPUS_ADAPTERS, CAMPUS_SPECS, build_campus_adapter
from .cas_session import build_cas_session_adapter
from .ecert import SPEC as ECERT_SPEC
from .ecert import EcertAdapter
from .external import build_ketangpie
from .gym import SPEC as GYM_SPEC
from .gym import GymAdapter
from .jwxt import SPEC as JWXT_SPEC
from .jwxt import JwxtAdapter
from .khxt import SPEC as KHXT_SPEC
from .khxt import KhxtAdapter
from .library import SPEC as LIBRARY_SPEC
from .library import LibraryAdapter
from .portal import SPEC as PORTAL_SPEC
from .portal import PortalAdapter
from .tice import SPEC as TICE_SPEC
from .tice import TiceAdapter
from .xgxt import SPEC as XGXT_SPEC
from .xgxt import XgxtAdapter

TARGET_NAMES: tuple[str, ...] = (
    "jwxt",
    "portal",
    "ketangpie",
    *CAMPUS_SPECS.keys(),
    TICE_SPEC.name,
    XGXT_SPEC.name,
    GYM_SPEC.name,
    KHXT_SPEC.name,
    ECERT_SPEC.name,
    LIBRARY_SPEC.name,
)

# 仅列出支持独立令牌观测的目标；tice 使用普通 CAS 会话，不是令牌目标。
# library 的令牌匿名签发，不经 CAS，同样归入令牌目标。
TOKEN_TARGET_NAMES: tuple[str, ...] = (
    *CAMPUS_ADAPTERS,
    XGXT_SPEC.name,
    GYM_SPEC.name,
    ECERT_SPEC.name,
    LIBRARY_SPEC.name,
)


def get_target(
    name: str,
    webvpn: bool = False,
    environ: Mapping[str, str] | None = None,
) -> TargetAdapter:
    """按名称构造适配器；未知名称抛出稳定错误。"""
    key = (name or "").strip().lower()
    if key == "jwxt":
        return JwxtAdapter(JWXT_SPEC, webvpn)
    if key == "portal":
        return PortalAdapter(PORTAL_SPEC, webvpn)
    if key == "login":
        return build_cas_session_adapter(webvpn)
    if key == "ketangpie":
        return build_ketangpie(environ)
    if key == GYM_SPEC.name:
        return GymAdapter(GYM_SPEC, webvpn)
    if key == TICE_SPEC.name:
        return TiceAdapter(TICE_SPEC, webvpn)
    if key == XGXT_SPEC.name:
        return XgxtAdapter(XGXT_SPEC, webvpn)
    if key == KHXT_SPEC.name:
        return KhxtAdapter(KHXT_SPEC, webvpn)
    if key == ECERT_SPEC.name:
        return EcertAdapter(ECERT_SPEC, webvpn)
    if key == LIBRARY_SPEC.name:
        return LibraryAdapter(LIBRARY_SPEC, webvpn)
    if key in CAMPUS_SPECS:
        return build_campus_adapter(key, webvpn)
    raise AppError(
        UNKNOWN_TARGET,
        f"未知目标：{name}",
        {"targets": list(TARGET_NAMES)},
    )


def get_token_target(name: str, webvpn: bool = False) -> TargetAdapter:
    """按名称构造支持令牌观测的适配器；未知名称抛出稳定错误。"""
    key = (name or "").strip().lower()
    if key not in TOKEN_TARGET_NAMES:
        raise AppError(
            UNKNOWN_TARGET,
            f"未知令牌目标：{name}",
            {"targets": list(TOKEN_TARGET_NAMES)},
        )
    return get_target(key, webvpn)


__all__ = [
    "TARGET_NAMES",
    "TOKEN_TARGET_NAMES",
    "TargetAdapter",
    "TargetSpec",
    "get_target",
    "get_token_target",
]
