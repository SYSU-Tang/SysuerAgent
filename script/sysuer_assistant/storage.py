"""本地目录解析、原子 JSON 写入与最小权限设置。"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

APP_DIR_NAME = "SysuerAssistant"
SCHEMA_VERSION = 1
_HOME_ENV = "SYSUER_ASSISTANT_HOME"

_restricted_dirs: set[str] = set()


def resolve_home(home: str | Path | None = None) -> Path:
    """解析用户数据目录：显式参数 > 环境变量 > 平台默认目录。"""
    if home:
        return Path(home).expanduser()
    override = os.environ.get(_HOME_ENV)
    if override:
        return Path(override).expanduser()
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / APP_DIR_NAME
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg) / APP_DIR_NAME
    return Path.home() / ".local" / "share" / APP_DIR_NAME


def _restrict_windows(path: Path) -> bool:
    user = os.environ.get("USERNAME") or os.environ.get("USER") or ""
    if not user:
        return False
    try:
        completed = subprocess.run(
            [
                "icacls",
                str(path),
                "/inheritance:r",
                "/grant:r",
                f"{user}:(OI)(CI)F",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return completed.returncode == 0


def ensure_private_dir(path: Path) -> bool:
    """创建目录并尽力限制为当前用户可访问。

    返回 ``False`` 表示目录已创建但权限收紧失败，调用方应把该风险
    告知用户，而不能声称与凭据库同等保护。
    """
    path.mkdir(parents=True, exist_ok=True)
    key = str(path.resolve())
    if key in _restricted_dirs:
        return True
    ok: bool
    if os.name == "nt":
        ok = _restrict_windows(path)
    else:
        try:
            os.chmod(path, 0o700)
        except OSError:
            ok = False
        else:
            ok = True
    if ok:
        _restricted_dirs.add(key)
    return ok


def restrict_file(path: Path) -> bool:
    """尽力把文件权限收紧为仅当前用户。"""
    if os.name == "nt":
        return True
    try:
        os.chmod(path, 0o600)
    except OSError:
        return False
    return True


def read_json(path: Path) -> Any | None:
    """读取 JSON；文件缺失或损坏时返回 ``None``，不抛出。"""
    try:
        raw = path.read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError, PermissionError, OSError):
        return None
    try:
        return json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return None


def atomic_write_json(path: Path, value: Mapping[str, Any] | list[Any]) -> None:
    """同目录写入临时文件后原子替换，失败保留旧文件。"""
    ensure_private_dir(path.parent)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=".tmp-", suffix=".json"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        restrict_file(Path(tmp_name))
        try:
            os.replace(tmp_name, path)
        except OSError as exc:
            # 部分 Windows 环境会拦截重命名操作，即使源与目标在同一目录也
            # 返回 WinError 17（跨卷）。此时退化为直接写入目标文件，避免
            # 配置完全无法保存；该路径不保证原子性，但只用于这一特定错误。
            if os.name == "nt" and getattr(exc, "winerror", None) == 17:
                with path.open("w", encoding="utf-8") as handle:
                    json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=True)
                    handle.write("\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                with contextlib.suppress(OSError):
                    os.unlink(tmp_name)
            else:
                raise
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise
