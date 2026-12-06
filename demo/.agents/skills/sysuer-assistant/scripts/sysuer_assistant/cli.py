"""统一命令行入口。"""

from __future__ import annotations

import argparse
import contextlib
import getpass
import json
import os
import sys
from collections.abc import Callable, Sequence

from requests import Session

from .api import ALL_METHODS, call
from .auth.tokens import get_ticket
from .cookie_store import SessionKey
from .credentials import NETID_ENV, PASSWORD_ENV, CredentialStore
from .doctor import diagnose
from .models import CAPTCHA_REQUIRED, NOT_SUPPORTED, AppError, mask_identifier
from .session import SessionManager
from .targets import TARGET_NAMES, TOKEN_TARGET_NAMES, get_target, get_token_target

PromptReader = Callable[[str], str]


def read_password(prompt_text: str = "密码：") -> str:
    """读取密码：优先 getpass，非 TTY/PowerShell 宿主失败时回退 stdin 行。

    getpass 在 IDE 内置终端、CI、某些 PowerShell 宿主中无法访问控制台，
    会抛 OSError 或 EOFError。此时改为从 stdin 读一行（兼容管道输入）。
    密码不回显、不落盘；仍失败时给出明确错误码而非 INTERNAL_ERROR。
    """
    try:
        return getpass.getpass(prompt_text)
    except (OSError, EOFError):
        data = sys.stdin.readline()
        if not data:
            raise AppError(
                "CREDENTIALS_MISSING",
                "无法从终端读取密码，请改用 SYSU_PASSWORD 环境变量",
            )
        return data.rstrip("\r\n")



def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sysuer-assistant",
        description="中山大学统一会话与凭据管理",
    )
    parser.add_argument("--home", default=None, help="用户数据目录")
    parser.add_argument("--profile", default=None, help="账号 profile 名")
    parser.add_argument(
        "--insecure", action="store_true", help="禁用 TLS 校验（仅诊断）"
    )
    parser.add_argument(
        "--show-cookies", action="store_true", help="输出会话 Cookie（默认隐藏）"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="首次使用前的环境与账号自检")

    account = sub.add_parser("account", help="管理账号密码")
    account_sub = account.add_subparsers(dest="account_action", required=True)
    set_parser = account_sub.add_parser("set", help="写入系统凭据库")
    set_parser.add_argument("--netid", default=None, help="NetID")
    account_sub.add_parser("list", help="列出 profile")
    delete_parser = account_sub.add_parser("delete", help="删除 profile")
    delete_parser.add_argument("--profile", dest="delete_profile", default=None)
    test_parser = account_sub.add_parser("test", help="检查凭据可用性")
    test_parser.add_argument("--profile", dest="test_profile", default=None)

    login = sub.add_parser("login", help="登录目标服务")
    login.add_argument("target", choices=list(TARGET_NAMES))
    login.add_argument("--webvpn", action="store_true")
    login.add_argument("--captcha", default=None)
    login.add_argument("--force", action="store_true", help="忽略缓存强制登录")
    login.add_argument(
        "--show-cookies",
        action="store_true",
        default=argparse.SUPPRESS,
        help="输出 Cookie",
    )

    status = sub.add_parser("status", help="检查已有会话")
    status.add_argument("target", choices=list(TARGET_NAMES))
    status.add_argument("--webvpn", action="store_true")
    status.add_argument("--no-remote", action="store_true", help="不验证远端会话")
    status.add_argument(
        "--show-cookies",
        action="store_true",
        default=argparse.SUPPRESS,
        help="输出 Cookie",
    )

    logout = sub.add_parser("logout", help="清除本地会话缓存")
    logout.add_argument("target", choices=[*TARGET_NAMES, "all"])
    logout.add_argument("--webvpn", action="store_true")

    ticket = sub.add_parser("ticket", help="管理 CAS 一次性票据")
    ticket_sub = ticket.add_subparsers(dest="ticket_action", required=True)
    ticket_new = ticket_sub.add_parser("new", help="用当前会话换一个 ticket（不消费）")
    ticket_new.add_argument("--service", required=True, help="目标服务 HTTPS 地址")

    token = sub.add_parser("token", help="管理各系统的 Authorization / Token")
    token_sub = token.add_subparsers(dest="token_action", required=True)
    token_sub.add_parser("list", help="列出支持令牌观测的目标")
    token_get = token_sub.add_parser("get", help="登录目标并返回它签发的令牌")
    token_get.add_argument("target", choices=list(TOKEN_TARGET_NAMES))
    token_get.add_argument(
        "--webvpn",
        action="store_true",
        help="使用校外访问方式（仅对配置了 WebVPN 入口的目标生效）",
    )
    token_get.add_argument(
        "--show",
        action="store_true",
        default=argparse.SUPPRESS,
        help="输出完整令牌值（默认脱敏）",
    )

    api = sub.add_parser("api", help="按已建立的会话请求校园接口")
    api.add_argument("target", nargs="?", default=None, help="目标子系统；传完整地址时可省略，从地址主机推断")
    api.add_argument("path", help="接口路径（可含查询串），或完整的校园 HTTPS 地址")
    api.add_argument(
        "--method",
        default="GET",
        type=str.upper,
        choices=list(ALL_METHODS),
        help="HTTP 方法（默认 GET）",
    )
    api.add_argument(
        "--query",
        action="append",
        default=None,
        metavar="K=V",
        help="查询参数，可重复；GET 参数只能写在这里",
    )
    api.add_argument(
        "--header",
        action="append",
        default=None,
        dest="headers",
        metavar="名称: 值",
        help="额外请求头，可重复；Cookie/Authorization 等由会话层生成，不得指定",
    )
    api.add_argument("--json", default=None, metavar="TEXT", help="JSON 请求体；传 - 从 stdin 读")
    api.add_argument("--json-file", default=None, metavar="FILE", help="从文件读 JSON 请求体")
    api.add_argument("--form", default=None, metavar="TEXT", help="form-urlencoded 请求体")
    api.add_argument("--form-file", default=None, metavar="FILE", help="从文件读表单请求体")
    api.add_argument(
        "--data",
        default=None,
        metavar="TEXT",
        help="原样发送的请求体（不解析）；类型由 --content-type 决定，传 - 从 stdin 读",
    )
    api.add_argument("--data-file", default=None, metavar="FILE", help="从文件读原样请求体")
    api.add_argument(
        "--content-type",
        default=None,
        metavar="TYPE",
        help="请求体类型，如 application/xml；缺省由 --json/--form/--data 决定",
    )
    api.add_argument("--webvpn", action="store_true", help="使用校外访问方式")
    api.add_argument("--captcha", default=None, help="CAS 验证码")
    api.add_argument(
        "--no-login",
        action="store_true",
        help="只用已有会话，缺失即报错（不触发登录）",
    )
    api.add_argument(
        "--read-only",
        action="store_true",
        help="声明本次 POST 是只读查询（如 pay/netpay/library 的查询接口）；与 --confirm 互斥",
    )
    api.add_argument(
        "--confirm",
        action="store_true",
        help="声明已取得用户确认的写操作；执行前需先说明操作与后果",
    )
    api.add_argument("--dry-run", action="store_true", help="只输出将要发送的请求，不发送")
    api.add_argument("--output", default=None, metavar="FILE", help="把响应体原样写入文件")
    api.add_argument(
        "--show-headers",
        action="store_true",
        help="回显响应头（Set-Cookie 等敏感头默认脱敏）",
    )
    api.add_argument(
        "--no-follow",
        action="store_true",
        help="不跟随重定向，返回首个响应（配合 --show-headers 可取 Location）",
    )
    api.add_argument(
        "--select",
        default=None,
        metavar="字段",
        help="只回显 JSON 顶层字段，逗号分隔；与 --summary 互斥",
    )
    api.add_argument(
        "--summary",
        action="store_true",
        help="只返回结构、字段名与数量摘要；与 --select 互斥",
    )
    api.add_argument("--max-chars", type=int, default=20000, help="响应体回显上限")
    api.add_argument(
        "--timeout",
        type=float,
        default=None,
        help="超时秒数（默认按目标取值，通用 15 秒、检索类 60 秒）",
    )
    return parser


def _emit(payload: dict, stream=None) -> None:
    stream = stream or sys.stdout
    stream.write(json.dumps(payload, ensure_ascii=False) + "\n")
    stream.flush()


def main(
    argv: Sequence[str] | None = None,
    *,
    manager_factory: Callable[[argparse.Namespace], SessionManager] | None = None,
    prompt: PromptReader | None = None,
    out=None,
    err=None,
) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    if hasattr(out, "reconfigure"):
        with contextlib.suppress(AttributeError, ValueError):
            out.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

    parser = build_parser()
    args = parser.parse_args(argv)
    prompt = prompt or read_password

    try:
        if args.command == "doctor":
            _emit(diagnose(home=args.home, profile=args.profile), out)
            return 0

        manager = (
            manager_factory(args)
            if manager_factory is not None
            else SessionManager(
                home=args.home,
                verify_tls=not args.insecure,
                environ=os.environ,
            )
        )

        if args.command == "account":
            return _handle_account(args, manager, prompt, out)
        if args.command == "ticket":
            return _handle_ticket(args, manager, out)
        if args.command == "token":
            return _handle_token(args, manager, out)
        if args.command == "api":
            payload = call(
                manager,
                target=args.target,
                path=args.path,
                method=args.method,
                query=args.query,
                headers=args.headers,
                json_text=args.json,
                json_file=args.json_file,
                form_text=args.form,
                form_file=args.form_file,
                data_text=args.data,
                data_file=args.data_file,
                content_type=args.content_type,
                webvpn=args.webvpn,
                captcha=args.captcha,
                no_login=args.no_login,
                profile=args.profile,
                read_only=args.read_only,
                confirm=args.confirm,
                dry_run=args.dry_run,
                output=args.output,
                show_headers=args.show_headers,
                no_follow=args.no_follow,
                select=args.select,
                summary=args.summary,
                max_chars=args.max_chars,
                timeout=args.timeout,
                allow_prompt=sys.stdin.isatty(),
                password_reader=prompt,
            )
            _emit(payload, out)
            return 0 if payload.get("ok") or payload.get("dry_run") else 1
        if args.command == "login":
            payload = manager.ensure_session(
                profile=args.profile,
                target=args.target,
                webvpn=args.webvpn,
                force_login=args.force,
                captcha=args.captcha,
                show_cookies=args.show_cookies,
                allow_prompt=sys.stdin.isatty(),
                password_reader=prompt,
            )
        elif args.command == "status":
            payload = manager.get_status(
                profile=args.profile,
                target=args.target,
                webvpn=args.webvpn,
                verify_remote=not args.no_remote,
                show_cookies=args.show_cookies,
            )
        else:
            payload = manager.logout(
                profile=args.profile,
                target=args.target,
                webvpn=args.webvpn,
                all_targets=args.target == "all",
            )
    except AppError as exc:
        _emit({"ok": False, "action": args.command, "error": exc.to_dict()}, out)
        return 2 if exc.code == CAPTCHA_REQUIRED else 1
    except Exception as exc:  # 未预期缺陷也不输出栈回溯中的敏感上下文
        if os.environ.get("SYSU_DEBUG"):
            raise
        _emit(
            {
                "ok": False,
                "action": args.command,
                "error": {"code": "INTERNAL_ERROR", "message": type(exc).__name__},
            },
            out,
        )
        return 1

    _emit(payload, out)
    return 0 if payload.get("ok") else 1


def _handle_account(
    args: argparse.Namespace,
    manager: SessionManager,
    prompt: PromptReader,
    out,
) -> int:
    store: CredentialStore = manager.credentials
    action = args.account_action
    if action == "list":
        payload = {
            "ok": True,
            "action": "account_list",
            "backend": store.backend_label(),
            "profiles": store.list_profiles(),
        }
        _emit(payload, out)
        return 0

    if action == "set":
        profile = args.profile
        netid = (args.netid or os.environ.get(NETID_ENV) or "").strip()
        if not netid:
            netid = store.configured_netid(profile) or ""
        if not netid:
            _emit(
                {
                    "ok": False,
                    "action": "account_set",
                    "error": {
                        "code": "CREDENTIALS_MISSING",
                        "message": "请提供 --netid",
                    },
                },
                out,
            )
            return 1
        password = os.environ.get(PASSWORD_ENV) or prompt(
            f"请输入 {mask_identifier(netid)} 的密码："
        )
        payload = store.set(profile, netid, password)
        _emit(payload, out)
        return 0 if payload.get("ok") else 1

    if action == "delete":
        payload = store.delete(args.delete_profile or args.profile)
        _emit(payload, out)
        return 0 if payload.get("ok") else 1

    payload = store.test(args.test_profile or args.profile)
    _emit(payload, out)
    return 0 if payload.get("ok") else 1


def _target_session_payload(
    manager: SessionManager, args, action: str, out, target_name: str | None = None
) -> tuple[Session | None, int]:
    """为 ticket/token 命令准备带「目标域 + CAS 域」Cookie 的会话。

    返回 (session, 0) 或 (None, 退出码)。用缓存 jar 而非公开 payload——
    login 目标的公开状态只含 TGC，而 CAS 签发 ticket 还需要 SESSION 等
    同域 Cookie。

    目标自身的会话 Cookie 不能省：实测 gym 的 token 流需要目标域的
    ``.AspNetCore.CasSample``，只带 CAS 域 Cookie 会被踢回 CAS 登录页。
    ``ticket new`` 只签发票据、不需要目标会话，故不加载目标域 Cookie。
    匿名目标（``requires_cas=False``，如 library）无需 CAS 会话，跳过登录。
    """
    adapter = (
        get_token_target(target_name, webvpn=getattr(args, "webvpn", False))
        if target_name
        else None
    )

    if adapter is None or adapter.spec.requires_cas:
        state = manager.ensure_session(
            profile=args.profile,
            target="login",
            show_cookies=False,
            allow_prompt=sys.stdin.isatty(),
        )
        if not state.get("ok"):
            _emit({"ok": False, "action": action, "error": state.get("error")}, out)
            return None, 1

    profile = manager.credentials.resolve_profile(args.profile)
    session = manager.http_factory(manager.verify_tls)

    # 目标域 Cookie（如 gym 的 .AspNetCore.CasSample）；按适配器实际模式取对应缓存桶
    if adapter is not None:
        target_jar = manager.cookies.load(
            SessionKey(profile, adapter.service_url, adapter.mode)
        )
        if target_jar is not None:
            for cookie in target_jar:
                session.cookies.set_cookie(cookie)

    if adapter is None or adapter.spec.requires_cas:
        # CAS 域 Cookie（login 目标缓存的完整 jar）
        cas_jar = manager.cookies.load(
            SessionKey(profile, get_target("login").service_url, "direct")
        )
        if cas_jar is None:
            _emit(
                {
                    "ok": False,
                    "action": action,
                    "error": {"code": "SESSION_MISSING", "message": "CAS 会话缓存为空"},
                },
                out,
            )
            return None, 1
        for cookie in cas_jar:
            session.cookies.set_cookie(cookie)
    return session, 0


def _handle_ticket(args, manager: SessionManager, out) -> int:
    """ticket new：用当前会话换一个一次性票据（不消费）。"""
    if args.ticket_action != "new":  # argparse 已枚举，防御性检查
        return 1
    session, code = _target_session_payload(manager, args, "ticket_new", out)
    if session is None:
        return code
    ticket = get_ticket(session, args.service)
    _emit(
        {
            "ok": True,
            "action": "ticket_new",
            "service": args.service,
            "ticket": ticket,
            "note": "ticket 是一次性的；带它访问 service 后立即作废",
        },
        out,
    )
    return 0


def _handle_token(args, manager: SessionManager, out) -> int:
    """token list / token get：观测目标系统签发的 Authorization / Token。"""
    if args.token_action == "list":
        _emit(
            {
                "ok": True,
                "action": "token_list",
                "targets": list(TOKEN_TARGET_NAMES),
                "note": "令牌只存在于本次进程，不落盘；get --show 才输出完整值",
            },
            out,
        )
        return 0

    session, code = _target_session_payload(
        manager, args, "token_get", out, args.target
    )
    if session is None:
        return code
    adapter = get_token_target(args.target, webvpn=args.webvpn)
    info = adapter.collect_token(session)
    if info is None:
        _emit(
            {
                "ok": False,
                "action": "token_get",
                "target": args.target,
                "error": {
                    "code": NOT_SUPPORTED,
                    "message": "该目标没有可观测的独立令牌",
                },
            },
            out,
        )
        return 1
    show = getattr(args, "show", False)
    _emit(
        {
            "ok": True,
            "action": "token_get",
            "target": args.target,
            "host": info.host,
            "kind": info.kind,
            "webvpn": adapter.webvpn,
            "token": info.display if not show else info.value,
            "shown": bool(show and info.value),
        },
        out,
    )
    return 0


__all__ = ["TOKEN_TARGET_NAMES", "build_parser", "main"]
