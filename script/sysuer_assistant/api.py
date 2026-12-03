"""按已建立的会话请求校园接口，替代手工拼 curl。

把 ``agents/AGENTS.md`` 的 PowerShell 请求约定固化成一条命令，调用方不必再
关心 Cookie、令牌、User-Agent、Referer 与临时 JSON 文件。

约定映射：

* ``--json`` / ``--json-file`` 对应 ``--data-binary "@文件"``；``--json -``
  直接读 stdin，连临时文件都不需要，绕开 PowerShell 的引号处理。
* ``User-Agent`` / ``Accept`` 由 :func:`sysuer_assistant.http.build_session`
  统一设置；``Referer`` 与鉴权头按目标自动补齐。
* 会话 ``trust_env=False``，等价于 curl 的 ``--noproxy '*'``。
* GET 参数只放查询串，POST 参数只放请求体——与参考文档的列定义一致。

鉴权放置方式与 ``references/<目标>.md`` 的「请求头与 Cookie」一节一一对应，
参考文档变更时 ``AUTH_PLACEMENTS`` 必须同步。
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

from requests import Response, Session

from .cookie_store import SessionKey
from .http import DEFAULT_TIMEOUT, request
from .models import (
    INVALID_SERVICE_URL,
    NOT_SUPPORTED,
    RATE_LIMITED,
    SESSION_MISSING,
    WRITE_NOT_CONFIRMED,
    AppError,
)
from .session import SessionManager
from .targets import TOKEN_TARGET_NAMES, TargetAdapter, get_target

READ_ONLY_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
ALL_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")

# 这些头由会话层按目标生成；允许命令行覆盖会与自动鉴权冲突，也容易把凭据
# 写进 shell 历史，因此一律拒绝。
PROTECTED_HEADERS = frozenset(
    {"cookie", "authorization", "x-authorization", "token", "user-agent"}
)

RETRY_STATUS = frozenset({429, 500, 502, 503, 504})
MAX_RETRIES = 2


@dataclass(frozen=True)
class AuthPlacement:
    """一个目标的请求配置。"""

    #: 接口路径的基址（不含域名）。参考文档里的路径若是相对写法，就填在这里。
    base_path: str = ""
    token_header: str | None = None
    token_prefix: str = ""
    token_query: str | None = None
    referer: str | None = None
    #: 本目标的默认超时（秒）；检索类接口较慢，需要比通用值更长。
    timeout: float | None = None
    # 写操作额外必需的请求头，如体育系统要求 Origin 与 Accept。
    write_headers: tuple[tuple[str, str], ...] = field(default=())


# 与 references/ 各文档「请求头与 Cookie（最简要求）」一一对应；base_path 来自
# 各文档里「路径均相对于 …」的说明，未提及前缀的系统留空。
AUTH_PLACEMENTS: dict[str, AuthPlacement] = {
    # 仅会话 Cookie 即可。
    "jwxt": AuthPlacement(referer="https://jwxt.sysu.edu.cn/"),
    "portal": AuthPlacement(referer="https://portal.sysu.edu.cn/"),
    "tice": AuthPlacement(referer="https://tice.sysu.edu.cn/"),
    "netpay": AuthPlacement(referer="https://netpay.sysu.edu.cn/"),
    "pjxt": AuthPlacement(referer="https://pjxt.sysu.edu.cn/"),
    "khxt": AuthPlacement(referer="https://khxt.sysu.edu.cn/"),
    "xgxt": AuthPlacement(referer="https://xgxt.sysu.edu.cn/"),
    # 裸令牌放自定义头；接口路径相对 /client/api。
    "pay": AuthPlacement(
        base_path="/client/api",
        token_header="token",
        referer="https://pay.sysu.edu.cn/",
    ),
    # Bearer 令牌。
    "news": AuthPlacement(
        token_header="Authorization",
        token_prefix="Bearer ",
        referer="https://iportal.sysu.edu.cn/",
    ),
    "zhny": AuthPlacement(
        base_path="/kbp",
        token_header="Authorization",
        token_prefix="Bearer ",
        referer="https://zhny.sysu.edu.cn/",
    ),
    "gym": AuthPlacement(
        token_header="Authorization",
        token_prefix="Bearer ",
        referer="https://gym.sysu.edu.cn/",
        # 查询接口不需要，写操作缺这两个头会被业务层拒绝。
        write_headers=(
            ("Origin", "https://gym.sysu.edu.cn"),
            ("Accept", "application/json, text/plain, */*"),
        ),
    ),
    # 令牌放 X-Authorization 头。
    "ecert": AuthPlacement(
        token_header="X-Authorization",
        referer="https://ecert.sysu.edu.cn/Integrated_platform/",
    ),
    # 会话 Cookie + 查询串 sesskey。
    "lms": AuthPlacement(token_query="sesskey", referer="https://lms.sysu.edu.cn/"),
    # 匿名取 JWT；业务接口路径均相对于检索网关基址。
    "library": AuthPlacement(
        base_path="/gateway/articlesearch/api",
        token_header="Authorization",
        token_prefix="Bearer ",
        referer="https://libis.sysu.edu.cn/",
        # 高级检索实测约 14 秒，留出余量。
        timeout=60.0,
    ),
}


def placement_for(target: str) -> AuthPlacement:
    """未知目标退化为「只回放 Cookie」，不猜测鉴权头。"""
    return AUTH_PLACEMENTS.get(target, AuthPlacement())


def _require_campus_host(url: str) -> None:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not (
        host == "sysu.edu.cn" or host.endswith(".sysu.edu.cn")
    ):
        raise AppError(
            INVALID_SERVICE_URL,
            "只允许请求 HTTPS 的校园域名",
            {"host": host or "(空)"},
        )


def build_url(
    host: str, path: str, query: list[str] | None = None, base_path: str = ""
) -> str:
    """把接口路径拼成完整地址；``base_path`` 是参考文档约定的相对前缀。"""
    value = (path or "").strip()
    if not value:
        raise AppError(INVALID_SERVICE_URL, "缺少接口路径")
    if value.startswith(("http://", "https://")):
        url = value
    else:
        prefix = (base_path or "").strip().strip("/")
        segments = [seg for seg in (prefix, value.lstrip("/")) if seg]
        url = f"https://{host}/{'/'.join(segments)}"
    _require_campus_host(url)
    extra = parse_qsl("&".join(query or []), keep_blank_values=True)
    if not extra:
        return url
    parts = urlsplit(url)
    merged = parse_qsl(parts.query, keep_blank_values=True) + extra
    return parts._replace(query=urlencode(merged)).geturl()


def add_query_param(url: str, name: str, value: str) -> str:
    """补一个查询参数；同名参数已存在时不覆盖。"""
    if not value:
        return url
    parts = urlsplit(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    if any(key == name for key, _ in pairs):
        return url
    return parts._replace(query=urlencode(pairs + [(name, value)])).geturl()


def read_body(
    json_text: str | None,
    json_file: str | None,
    form_text: str | None,
    form_file: str | None,
    stdin=None,
) -> tuple[object | None, str | None]:
    """解析请求体，返回 ``(body, content_type)``；``--json -`` 从 stdin 读。"""
    given = [x for x in (json_text, json_file, form_text, form_file) if x]
    if len(given) > 1:
        raise AppError(
            NOT_SUPPORTED, "请求体只能指定一种：--json / --json-file / --form / --form-file"
        )

    if json_file:
        json_text = Path(json_file).read_text(encoding="utf-8")
    elif json_text == "-":
        source = stdin
        if source is None:
            import sys

            source = sys.stdin
        json_text = source.read()

    if json_text is not None and json_text != "":
        try:
            return json.loads(json_text), "application/json"
        except ValueError as exc:
            raise AppError(NOT_SUPPORTED, "JSON 请求体无法解析") from exc

    if form_file:
        form_text = Path(form_file).read_text(encoding="utf-8")
    if form_text:
        return (
            dict(parse_qsl(form_text, keep_blank_values=True)),
            "application/x-www-form-urlencoded",
        )
    return None, None


def merge_headers(extra: list[str] | None) -> dict[str, str]:
    """解析 ``-H "K: V"``；拒绝受保护的头。"""
    headers: dict[str, str] = {}
    for item in extra or []:
        if ":" not in item:
            raise AppError(NOT_SUPPORTED, "请求头格式应为 \"名称: 值\"")
        name, _, value = item.partition(":")
        key = name.strip()
        if not key:
            raise AppError(NOT_SUPPORTED, "请求头名称不能为空")
        if key.lower() in PROTECTED_HEADERS:
            raise AppError(
                NOT_SUPPORTED,
                f"请求头 {key} 由会话层生成，不能手工覆盖",
                {"protected": sorted(PROTECTED_HEADERS)},
            )
        headers[key] = value.strip()
    return headers


def mask_headers(headers: dict[str, str]) -> dict[str, str]:
    """回显请求头时隐去凭据值。"""
    hidden = PROTECTED_HEADERS
    return {
        key: ("***" if key.lower() in hidden and value else value)
        for key, value in headers.items()
    }


def _prepare(
    manager: SessionManager,
    target: str,
    *,
    profile: str | None,
    webvpn: bool,
    captcha: str | None,
    no_login: bool,
    allow_prompt: bool,
    password_reader,
) -> tuple[Session, TargetAdapter]:
    """取目标会话：优先复用缓存；``no_login`` 时缺失即报错。"""
    adapter = get_target(target, webvpn=webvpn, environ=manager.environ)
    if no_login:
        state = manager.get_status(
            profile=profile,
            target=target,
            webvpn=webvpn,
            verify_remote=True,
            show_cookies=False,
        )
        if not state.get("ok"):
            raise AppError(
                SESSION_MISSING,
                "没有可用会话缓存，请先运行 login，或去掉 --no-login",
                {"target": target},
            )
    else:
        state = manager.ensure_session(
            profile=profile,
            target=target,
            webvpn=webvpn,
            captcha=captcha,
            allow_prompt=allow_prompt,
            password_reader=password_reader,
            show_cookies=False,
        )
        if not state.get("ok"):
            error = state.get("error") or {}
            raise AppError(
                error.get("code", SESSION_MISSING),
                error.get("message", "无法取得目标会话"),
                {"target": target, "reason": error.get("reason")},
            )

    profile_name = manager.credentials.resolve_profile(profile)
    key = SessionKey(profile_name, adapter.service_url, adapter.mode)
    session = manager.http_factory(manager.verify_tls)
    jar = manager.cookies.load(key)
    if jar is not None:
        for cookie in jar:
            session.cookies.set_cookie(cookie)
    return session, adapter


def _fetch_token(adapter: TargetAdapter, session: Session) -> str:
    """取目标令牌；无独立令牌的目标返回空串。"""
    if adapter.name not in TOKEN_TARGET_NAMES:
        return ""
    info = adapter.collect_token(session)
    if info is None:
        return ""
    return info.value


def call(
    manager: SessionManager,
    *,
    target: str,
    path: str,
    method: str = "GET",
    query: list[str] | None = None,
    headers: list[str] | None = None,
    json_text: str | None = None,
    json_file: str | None = None,
    form_text: str | None = None,
    form_file: str | None = None,
    webvpn: bool = False,
    captcha: str | None = None,
    no_login: bool = False,
    profile: str | None = None,
    read_only: bool = False,
    confirm: bool = False,
    dry_run: bool = False,
    output: str | None = None,
    max_chars: int = 20000,
    timeout: float | None = None,
    allow_prompt: bool = False,
    password_reader=None,
    stdin=None,
) -> dict:
    """执行一次接口请求，返回结构化结果。"""
    verb = (method or "GET").strip().upper()
    if verb not in ALL_METHODS:
        raise AppError(NOT_SUPPORTED, f"不支持的方法：{method}", {"methods": list(ALL_METHODS)})

    # 操作性质看语义不看 HTTP 方法：pay/netpay/library 的只读查询也是 POST。
    if read_only and confirm:
        raise AppError(NOT_SUPPORTED, "--read-only 与 --confirm 只能二选一")
    mutating = verb not in READ_ONLY_METHODS
    if mutating and not (read_only or confirm):
        raise AppError(
            WRITE_NOT_CONFIRMED,
            "该请求可能改变状态：只读查询加 --read-only，写操作加 --confirm 并先向用户确认",
            {"method": verb},
        )
    if verb in ("GET", "HEAD") and (
        json_text or json_file or form_text or form_file
    ):
        raise AppError(
            NOT_SUPPORTED,
            "GET 参数必须放查询串（--query），JSON 请求体对 GET 无效",
        )

    if dry_run:
        # 不登录、不取令牌，只把地址与请求头结构告诉调用方。
        url = build_url(
            get_target(target, webvpn=webvpn, environ=manager.environ).host,
            path,
            query,
            placement_for(target).base_path,
        )
        body_preview, content_type_preview = read_body(
            json_text, json_file, form_text, form_file, stdin
        )
        preview_headers = merge_headers(headers)
        placement = placement_for(target)
        if placement.referer:
            preview_headers.setdefault("Referer", placement.referer)
        if content_type_preview:
            preview_headers.setdefault("Content-Type", content_type_preview)
        if placement.token_header:
            preview_headers[placement.token_header] = f"{placement.token_prefix}***"
        return {
            "ok": True,
            "action": "api",
            "target": target,
            "method": verb,
            "url": url,
            "mutating": mutating,
            "read_only_claimed": bool(read_only),
            "dry_run": True,
            "request": {
                "headers": mask_headers(preview_headers),
                "body": body_preview if isinstance(body_preview, dict) else None,
            },
        }

    session, adapter = _prepare(
        manager,
        target,
        profile=profile,
        webvpn=webvpn,
        captcha=captcha,
        no_login=no_login,
        allow_prompt=allow_prompt,
        password_reader=password_reader,
    )

    url = build_url(adapter.host, path, query, placement_for(adapter.name).base_path)
    body, content_type = read_body(json_text, json_file, form_text, form_file, stdin)
    placement = placement_for(adapter.name)

    token = _fetch_token(adapter, session)
    if placement.token_query:
        url = add_query_param(url, placement.token_query, token)

    request_headers = merge_headers(headers)
    if placement.referer:
        request_headers.setdefault("Referer", placement.referer)
    if content_type:
        request_headers.setdefault("Content-Type", content_type)
    if token and placement.token_header:
        request_headers[placement.token_header] = f"{placement.token_prefix}{token}"
    if verb not in READ_ONLY_METHODS and not read_only:
        for key, value in placement.write_headers:
            request_headers.setdefault(key, value)

    payload: dict[str, object] = {
        "ok": True,
        "action": "api",
        "target": adapter.name,
        "method": verb,
        "url": url,
        "mutating": mutating,
        "read_only_claimed": bool(read_only),
        "auth": {
            "mode": "token" if (token and placement.token_header) else (
                "query" if placement.token_query else "cookie"
            ),
        },
        "request": {
            "headers": mask_headers(request_headers),
            "body": body if isinstance(body, dict) else None,
        },
    }

    started = time.monotonic()
    response = _send(
        session,
        verb,
        url,
        request_headers,
        body,
        timeout if timeout is not None else (placement.timeout or DEFAULT_TIMEOUT),
    )
    elapsed_ms = int((time.monotonic() - started) * 1000)

    payload["status"] = response.status_code
    payload["elapsed_ms"] = elapsed_ms
    payload["content_type"] = response.headers.get("Content-Type", "")
    payload["ok"] = response.status_code < 400

    if output:
        Path(output).write_bytes(response.content)
        payload["saved_to"] = output
        payload["bytes"] = len(response.content)
        return payload

    payload.update(_render_body(response, max_chars))
    return payload


def _send(
    session: Session,
    verb: str,
    url: str,
    headers: dict,
    body,
    timeout: float,
) -> Response:
    """发请求；对限流与瞬时 5xx 做有限重试。"""
    extra: dict = {"headers": headers}
    if body is not None:
        if isinstance(body, dict) and headers.get("Content-Type") == "application/json":
            extra["json"] = body
        else:
            extra["data"] = body

    def once() -> Response:
        return request(
            session, verb, url, allow_redirects=True, timeout=timeout, **extra
        )

    response = once()
    for attempt in range(MAX_RETRIES):
        if response.status_code not in RETRY_STATUS:
            return response
        time.sleep(0.6 * (2**attempt))
        response = once()
    if response.status_code == 429:
        raise AppError(
            RATE_LIMITED,
            "请求被限流；请降低请求频率后重试",
            {"status": 429, "url": url},
        )
    return response


def _render_body(response: Response, max_chars: int) -> dict[str, object]:
    """按 Content-Type 渲染响应；超长截断并标注。"""
    content_type = (response.headers.get("Content-Type") or "").lower()
    text = response.text
    result: dict[str, object] = {}
    if "json" in content_type:
        try:
            data = response.json()
        except ValueError:
            result["body"] = text[:max_chars]
            result["truncated"] = len(text) > max_chars
            result["note"] = "Content-Type 声明为 JSON 但内容无法解析"
            return result
        dumped = json.dumps(data, ensure_ascii=False)
        if len(dumped) <= max_chars:
            result["json"] = data
        else:
            result["body"] = dumped[:max_chars]
            result["truncated"] = True
        return result
    result["body"] = text[:max_chars]
    result["truncated"] = len(text) > max_chars
    if "html" in content_type or text.lstrip()[:1] in ("<", "!"):
        result["note"] = "响应为 HTML；未登录时常返回登录页，需按参考文档判读"
    return result


__all__ = [
    "ALL_METHODS",
    "AUTH_PLACEMENTS",
    "READ_ONLY_METHODS",
    "AuthPlacement",
    "build_url",
    "call",
    "placement_for",
]
