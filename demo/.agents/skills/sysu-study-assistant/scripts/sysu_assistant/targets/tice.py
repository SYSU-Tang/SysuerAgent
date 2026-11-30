"""中山大学体测系统目标适配器。

体测系统使用统一身份认证回跳；登录补齐沿用通用 CAS 流程，不交换独立访问令牌。
"""

from __future__ import annotations

from .base import TargetSpec
from .campus_base import CampusAdapter

SPEC = TargetSpec(
    name="tice",
    direct="https://tice.sysu.edu.cn/caslogin",
    webvpn="https://tice-443.webvpn.sysu.edu.cn/caslogin",
    kind="campus",
    description="体测系统",
)


class TiceAdapter(CampusAdapter):
    """体测系统：使用中大 CAS 会话，不需要额外令牌交换。"""
