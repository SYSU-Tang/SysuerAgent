"""账号配置与 Windows 凭据管理器存取。

配置只保存 NetID 等非敏感信息；密码只进入系统凭据库，绝不落盘到
配置、Cookie、日志或异常。
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Protocol

from .models import (
    CONFIG_INVALID,
    CREDENTIAL_BACKEND_UNAVAILABLE,
    CREDENTIALS_MISSING,
    AppError,
    Credentials,
    mask_identifier,
)
from .storage import (
    SCHEMA_VERSION,
    atomic_write_json,
    ensure_private_dir,
    read_json,
    resolve_home,
)

SERVICE_PREFIX = "SysuAssistant"
DEFAULT_PROFILE = "default"
CONFIG_FILENAME = "config.json"

NETID_ENV = "SYSU_NETID"
PASSWORD_ENV = "SYSU_PASSWORD"

_WINDOWS_BACKEND_MODULE = "keyring.backends.Windows"


class KeyringBackend(Protocol):
    """``keyring`` 后端的最小接口。"""

    def get_password(self, service: str, username: str) -> str | None: ...

    def set_password(self, service: str, username: str, password: str) -> None: ...

    def delete_password(self, service: str, username: str) -> None: ...

    def get_credential(self, service: str, username: str): ...


def backend_name(backend: object) -> str:
    cls = type(backend)
    return f"{cls.__module__}.{cls.__name__}"


def resolve_default_backend() -> KeyringBackend:
    """返回 Windows 凭据管理器后端；其他后端一律拒绝。"""
    try:
        import keyring
    except ImportError as exc:  # pragma: no cover - 依赖缺失时的明确失败
        raise AppError(
            CREDENTIAL_BACKEND_UNAVAILABLE,
            "未安装 keyring，无法访问 Windows 凭据管理器",
        ) from exc

    backend = keyring.get_keyring()
    module = type(backend).__module__
    name = backend_name(backend)
    if not (module.startswith(_WINDOWS_BACKEND_MODULE) or "WinVault" in name):
        raise AppError(
            CREDENTIAL_BACKEND_UNAVAILABLE,
            f"需要 Windows 凭据管理器，当前后端为 {name}；拒绝降级到明文存储",
            {"backend": name},
        )
    return backend  # type: ignore[return-value]


class CredentialStore:
    """非敏感配置 + 系统凭据库的组合存储。"""

    def __init__(
        self,
        home: str | Path | None = None,
        backend: KeyringBackend | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        self.home = Path(resolve_home(home))
        self.config_path = self.home / CONFIG_FILENAME
        self.environ = dict(os.environ if environ is None else environ)
        self._backend = backend
        self.acl_ok = ensure_private_dir(self.home)

    # -- 后端 ---------------------------------------------------------
    @property
    def backend(self) -> KeyringBackend:
        if self._backend is None:
            self._backend = resolve_default_backend()
        return self._backend

    def backend_label(self) -> str:
        try:
            return backend_name(self.backend)
        except AppError as exc:
            return str(exc.details.get("backend", "unavailable"))

    # -- 配置 ---------------------------------------------------------
    def _load_config(self) -> dict:
        data = read_json(self.config_path)
        if data is None:
            if self.config_path.exists():
                raise AppError(
                    CONFIG_INVALID, "配置文件已损坏，已停止以免覆盖，请手动检查或删除"
                )
            return {
                "schema": SCHEMA_VERSION,
                "default_profile": DEFAULT_PROFILE,
                "profiles": {},
            }
        if not isinstance(data, dict) or data.get("schema") != SCHEMA_VERSION:
            raise AppError(CONFIG_INVALID, "配置文件格式或版本不受支持，已停止以免覆盖")
        profiles = data.get("profiles")
        if not isinstance(profiles, dict):
            profiles = {}
        default = data.get("default_profile")
        if not isinstance(default, str) or not default:
            default = DEFAULT_PROFILE
        return {
            "schema": SCHEMA_VERSION,
            "default_profile": default,
            "profiles": {
                str(name): {"netid": str(value.get("netid", ""))}
                for name, value in profiles.items()
                if isinstance(value, dict)
            },
        }

    def _save_config(self, config: dict) -> None:
        atomic_write_json(self.config_path, config)
        self.acl_ok = ensure_private_dir(self.home)

    # -- 查询 ---------------------------------------------------------
    def configured_netid(self, profile: str | None = None) -> str | None:
        config = self._load_config()
        name = profile or config["default_profile"]
        entry = config["profiles"].get(name)
        if not entry:
            return None
        netid = entry.get("netid")
        return netid or None

    def resolve_profile(self, profile: str | None = None) -> str:
        if profile:
            return profile
        return self._load_config()["default_profile"]

    def get_password(self, profile: str | None = None) -> str | None:
        config = self._load_config()
        name = profile or config["default_profile"]
        netid = config["profiles"].get(name, {}).get("netid")
        if not netid:
            return None
        try:
            return self.backend.get_password(f"{SERVICE_PREFIX}/{name}", netid)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(
                CREDENTIAL_BACKEND_UNAVAILABLE,
                f"读取凭据失败：{type(exc).__name__}",
            ) from exc

    def get(self, profile: str | None = None) -> Credentials | None:
        config = self._load_config()
        name = profile or config["default_profile"]
        netid = config["profiles"].get(name, {}).get("netid")
        if not netid:
            return None
        password = self.get_password(name)
        if password is None:
            return None
        return Credentials(netid=netid, password=password)

    def list_profiles(self) -> list[dict[str, object]]:
        config = self._load_config()
        result: list[dict[str, object]] = []
        for name, entry in sorted(config["profiles"].items()):
            netid = entry.get("netid", "")
            try:
                has_password = bool(self.get_password(name))
            except AppError:
                has_password = False
            result.append(
                {
                    "profile": name,
                    "netid": mask_identifier(netid),
                    "has_password": has_password,
                    "default": name == config["default_profile"],
                }
            )
        return result

    # -- 修改 ---------------------------------------------------------
    def set(
        self,
        profile: str | None,
        netid: str,
        password: str,
    ) -> dict[str, object]:
        name = profile or DEFAULT_PROFILE
        if not netid.strip():
            raise AppError(CREDENTIALS_MISSING, "NetID 不能为空")
        if not password:
            raise AppError(CREDENTIALS_MISSING, "密码不能为空")
        try:
            self.backend.set_password(
                f"{SERVICE_PREFIX}/{name}", netid.strip(), password
            )
        except AppError:
            raise
        except Exception as exc:
            raise AppError(
                CREDENTIAL_BACKEND_UNAVAILABLE,
                f"写入凭据失败：{type(exc).__name__}",
            ) from exc
        config = self._load_config()
        first_profile = not config["profiles"]
        config["profiles"][name] = {"netid": netid.strip()}
        if first_profile:
            config["default_profile"] = name
        self._save_config(config)
        return {
            "ok": True,
            "action": "account_set",
            "profile": name,
            "netid": mask_identifier(netid.strip()),
            "backend": self.backend_label(),
            "config": str(self.config_path),
            "acl_ok": self.acl_ok,
        }

    def delete(self, profile: str | None = None) -> dict[str, object]:
        config = self._load_config()
        name = profile or config["default_profile"]
        entry = config["profiles"].pop(name, None)
        if entry is None:
            return {"ok": False, "action": "account_delete", "profile": name}
        netid = str(entry.get("netid", ""))
        errors: list[str] = []
        if netid:
            try:
                self.backend.delete_password(f"{SERVICE_PREFIX}/{name}", netid)
            except Exception as exc:  # noqa: BLE001 - 后端可能报告凭据不存在
                errors.append(type(exc).__name__)
        if name == config["default_profile"]:
            remaining = sorted(config["profiles"])
            config["default_profile"] = remaining[0] if remaining else DEFAULT_PROFILE
        self._save_config(config)
        return {
            "ok": True,
            "action": "account_delete",
            "profile": name,
            "backend_errors": errors,
        }

    def test(self, profile: str | None = None) -> dict[str, object]:
        name = self.resolve_profile(profile)
        netid = self.configured_netid(name)
        if not netid:
            return {
                "ok": False,
                "action": "account_test",
                "profile": name,
                "error": {"code": CREDENTIALS_MISSING, "message": "未配置该 profile"},
            }
        try:
            password = self.get_password(name)
        except AppError as exc:
            return {
                "ok": False,
                "action": "account_test",
                "profile": name,
                "error": exc.to_dict(),
            }
        if password is None:
            return {
                "ok": False,
                "action": "account_test",
                "profile": name,
                "netid": mask_identifier(netid),
                "error": {
                    "code": CREDENTIALS_MISSING,
                    "message": "系统凭据库中没有该账号的密码",
                },
            }
        return {
            "ok": True,
            "action": "account_test",
            "profile": name,
            "netid": mask_identifier(netid),
            "backend": self.backend_label(),
        }


def resolve_credentials(
    store: CredentialStore,
    profile: str | None = None,
    environ: Mapping[str, str] | None = None,
    password_reader: Callable[[str], str] | None = None,
    allow_prompt: bool = False,
) -> Credentials:
    """按 环境变量 > 系统凭据库 > 交互输入 解析凭据。

    环境变量覆盖只用于本次进程，不写入配置或凭据库。
    """
    env = dict(os.environ if environ is None else environ)
    name = store.resolve_profile(profile)

    netid = (env.get(NETID_ENV) or "").strip() or store.configured_netid(name) or ""
    if not netid:
        raise AppError(
            CREDENTIALS_MISSING,
            "尚未配置 NetID，请先运行 account set",
            {"profile": name},
        )

    password = env.get(PASSWORD_ENV) or ""
    if not password:
        stored = store.get_password(name)
        if stored is not None and store.configured_netid(name) == netid:
            password = stored
        elif stored is not None and store.configured_netid(name) != netid:
            # NetID 来自环境变量覆盖时，不再复用另一账号的密码。
            password = ""

    if not password and allow_prompt and password_reader is not None:
        password = password_reader(f"请输入 {mask_identifier(netid)} 的密码：") or ""

    if not password:
        raise AppError(
            CREDENTIALS_MISSING,
            "缺少密码，请先运行 account set 或设置 SYSU_PASSWORD",
            {"profile": name, "netid": mask_identifier(netid)},
        )

    return Credentials(netid=netid, password=password)
