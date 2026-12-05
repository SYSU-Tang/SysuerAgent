"""首次使用前的本机环境与账号自检。

只依赖标准库启动；依赖、凭据后端与账号配置在检查过程中按需加载。
不登录、不发起校园请求，也不输出凭据值。
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any

from .models import mask_identifier

MIN_PYTHON = (3, 11)
REQUIRED_MODULES = ("requests", "cryptography", "truststore", "keyring")
NETID_ENV = "SYSU_NETID"
PASSWORD_ENV = "SYSU_PASSWORD"
HOME_ENV = "SYSUER_ASSISTANT_HOME"


def _has_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _credential_store(home: str | None) -> tuple[Any | None, str | None]:
    try:
        from .credentials import CredentialStore

        return CredentialStore(home=home), None
    except Exception as exc:  # noqa: BLE001 - 自检本身不能因目录或依赖异常中断
        return None, type(exc).__name__


def _backend_status(store: Any | None, store_error: str | None) -> dict:
    if store is None:
        return {
            "ok": False,
            "name": "unavailable",
            "error": store_error or "DATA_DIR_UNAVAILABLE",
        }
    try:
        _ = store.backend
    except Exception as exc:  # noqa: BLE001 - 后端探测失败要转成检查结果
        return {
            "ok": False,
            "name": store.backend_label(),
            "error": getattr(exc, "code", type(exc).__name__),
        }
    return {"ok": True, "name": store.backend_label(), "error": None}


def _localappdata_redirected(home: str | None) -> bool:
    """判断当前进程的 LOCALAPPDATA 是否指向普通用户目录之外。"""
    if home or os.environ.get(HOME_ENV) or os.name != "nt":
        return False
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return False
    try:
        actual = Path(local_app_data).expanduser().resolve(strict=False)
        expected = (Path.home() / "AppData" / "Local").resolve(strict=False)
    except (OSError, RuntimeError):
        return False
    return os.path.normcase(str(actual)) != os.path.normcase(str(expected))


def _account_status(
    store: Any | None,
    profile: str | None,
    store_error: str | None,
    environ: dict[str, str] | None = None,
) -> dict:
    env = dict(os.environ if environ is None else environ)
    env_netid = (env.get(NETID_ENV) or "").strip()
    env_password = env.get(PASSWORD_ENV) or ""

    profiles: list[dict[str, object]] = []
    config_error: dict[str, object] | None = None
    if store is None:
        config_error = {
            "code": "DATA_DIR_UNAVAILABLE",
            "message": store_error or "数据目录不可用",
        }
    else:
        try:
            profiles = store.list_profiles()
        except Exception as exc:  # noqa: BLE001 - 配置损坏也要给出可读结果
            config_error = {
                "code": getattr(exc, "code", "CONFIG_INVALID"),
                "message": str(getattr(exc, "message", type(exc).__name__)),
            }

    selected = profile
    if not selected and store is not None:
        try:
            selected = store.resolve_profile(None)
        except Exception:  # noqa: BLE001 - 无法解析默认 profile 时按未配置处理
            selected = None
    selected_entry = next(
        (item for item in profiles if item.get("profile") == selected), None
    )
    configured = selected_entry is not None
    stored_password = bool(
        selected_entry and selected_entry.get("has_password")
    )
    credential_error = None
    if selected_entry is not None:
        credential_error = selected_entry.get("credential_error")

    profile_netid = ""
    if store is not None and selected:
        try:
            profile_netid = store.configured_netid(selected) or ""
        except Exception:  # noqa: BLE001 - 已成功列出 profile，无需再次中断
            profile_netid = ""

    config_usable = config_error is None
    env_complete = bool(
        store is not None and config_usable and env_netid and env_password
    )
    stored_usable = bool(
        stored_password
        and (not env_netid or (profile_netid and profile_netid == env_netid))
        and not credential_error
    )
    env_netid_only = bool(env_netid and not env_password and not stored_usable)

    if env_complete:
        effective_netid = env_netid
        netid_source = "env"
        source = "env"
    elif stored_usable:
        effective_netid = env_netid or profile_netid
        netid_source = "env" if env_netid else "store"
        source = "store"
    else:
        effective_netid = env_netid or profile_netid
        netid_source = "env" if env_netid else ("store" if configured else None)
        source = None

    ok = env_complete or stored_usable
    effective_credential_error = None if ok else credential_error
    return {
        "ok": ok,
        "profile": selected,
        "configured": configured,
        "password_stored": stored_password,
        "netid": mask_identifier(effective_netid) if effective_netid else None,
        "netid_source": netid_source,
        "source": source,
        "credential_error": effective_credential_error,
        "credential_unreadable": bool(
            effective_credential_error
            and effective_credential_error
            not in ("DATA_DIR_UNAVAILABLE", "CONFIG_INVALID")
        ),
        "env_override_incomplete": env_netid_only,
        "profile_count": len(profiles),
        "profiles": profiles,
        "error": config_error,
    }


def diagnose(home: str | None = None, profile: str | None = None) -> dict:
    """返回可执行的环境与账号检查结果。"""
    checks: dict[str, object] = {}
    next_steps: list[str] = []

    python_ok = sys.version_info >= MIN_PYTHON
    checks["python"] = {
        "ok": python_ok,
        "version": f"{sys.version_info.major}.{sys.version_info.minor}."
        f"{sys.version_info.micro}",
        "minimum": "3.11",
    }
    if not python_ok:
        next_steps.append("升级到 Python 3.11 或更高版本后重试")

    missing = [name for name in REQUIRED_MODULES if not _has_module(name)]
    checks["dependencies"] = {
        "ok": not missing,
        "required": list(REQUIRED_MODULES),
        "missing": missing,
    }
    if missing:
        next_steps.append(
            "在 Skill 的 scripts 目录下运行 "
            "python -m pip install -r requirements.txt"
        )
        next_steps.append("安装后重新运行 doctor 确认环境")

    store, store_error = _credential_store(home)
    data_ok = bool(store is not None and store.acl_ok)
    checks["data_dir"] = {
        "ok": data_ok,
        "acl_ok": data_ok,
        "redirected": _localappdata_redirected(home),
    }
    if not data_ok:
        next_steps.append(
            "检查数据目录权限，或用 SYSUER_ASSISTANT_HOME 指向仅当前用户可写的目录"
        )

    backend = _backend_status(store, store_error)
    checks["credential_backend"] = backend

    account = _account_status(store, profile, store_error)
    checks["account"] = account
    env_credentials = bool(account["ok"] and account["source"] == "env")
    if not backend["ok"] and not missing and store is not None and not env_credentials:
        next_steps.append(
            "启用系统加密凭据库（Windows 凭据管理器 / macOS 钥匙串 / "
            "Linux Secret Service 或 KWallet）后重试"
        )
    if (
        not account["ok"]
        and not missing
        and store is not None
        and bool(backend["ok"])
    ):
        if account["credential_unreadable"]:
            next_steps.append(
                f"无法读取系统凭据库（{account['credential_error']}）；"
                "请确认当前用户有权访问系统凭据库，再重新运行 doctor"
            )
        elif account["error"]:
            next_steps.append("检查或重新生成账号配置后再试")
        elif account["env_override_incomplete"]:
            next_steps.append(
                "已设置 SYSU_NETID 但缺少可用的 SYSU_PASSWORD；"
                "请补充密码环境变量，或取消 SYSU_NETID 后运行 account set"
            )
        elif checks["data_dir"]["redirected"]:
            next_steps.append(
                "当前运行环境重定向了 LOCALAPPDATA，doctor 只检查了隔离的数据目录；"
                "请在普通终端运行，或用 --home 指向原数据目录后重试"
            )
        elif not account["configured"]:
            next_steps.append(
                "运行 python -m sysuer_assistant account set --netid <NetID>"
            )
        else:
            next_steps.append("重新运行 account set 写入系统凭据库中的密码")

    ready = (
        python_ok
        and not missing
        and (bool(backend["ok"]) or env_credentials)
        and bool(account["ok"])
    )
    if ready and data_ok:
        next_steps.append(
            "环境与账号检查通过；可运行 login <目标> 或直接发起只读查询"
        )

    return {
        "ok": True,
        "action": "doctor",
        "ready": ready,
        "checks": checks,
        "next_steps": next_steps,
        "note": "只检查本机状态，不登录、不发起校园请求，也不输出凭据值",
    }


def main(argv: list[str] | None = None) -> int:
    """无需第三方依赖即可运行的自检入口。"""
    out = sys.stdout
    if hasattr(out, "reconfigure"):
        with contextlib.suppress(AttributeError, ValueError):
            out.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

    parser = argparse.ArgumentParser(
        prog="sysuer-assistant doctor",
        description="检查 Python、依赖、凭据后端与账号配置",
    )
    parser.add_argument("--home", default=None, help="用户数据目录")
    parser.add_argument("--profile", default=None, help="账号 profile 名")
    args = parser.parse_args(argv)

    out.write(
        json.dumps(diagnose(home=args.home, profile=args.profile), ensure_ascii=False)
        + "\n"
    )
    out.flush()
    return 0


__all__ = ["MIN_PYTHON", "REQUIRED_MODULES", "diagnose", "main"]
