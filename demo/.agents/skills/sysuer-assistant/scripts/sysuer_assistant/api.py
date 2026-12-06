"""按已建立的会话请求校园接口。

命令负责补齐 Cookie、令牌、``Referer`` 与浏览器 ``User-Agent``，调用方只需
给出目标、路径和请求参数。主要约定：

* ``--json`` / ``--json-file`` 发送 JSON 请求体；``--json -`` 直接读 stdin。
* ``target`` 可省略：传完整校园地址时按主机推断目标，校外主机
  （``*-443.webvpn.sysu.edu.cn``）同时推断为校外会话。
* GET 参数只放查询串，POST 参数只放请求体。
* 请求头按地址主机选择：完整地址指向别的子系统时，用该子系统的 ``Referer``
  与鉴权头位置，令牌仍只取自当前目标的会话。
* ``--data`` 原样发送请求体，配合 ``--content-type`` 支持任意请求体类型。
* ``--show-headers`` 回显响应头（``Set-Cookie`` 脱敏）；``--no-follow`` 不跟随
  重定向，返回首个响应并在输出里给出脱敏后的 ``location``。
* 响应统一给出 ``outcome``；HTTP 200 但业务码失败时 ``ok`` 为 ``false``。
* 回显中的凭据、敏感查询参数与二进制正文不直接输出。

鉴权放置方式与 ``references/<目标>.md`` 的「请求头与 Cookie」一节一一对应，
参考文档变更时 ``AUTH_PLACEMENTS`` 必须同步。
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

from requests import Response, Session

from .cookie_store import SessionKey
from .http import DEFAULT_TIMEOUT, OFFCAMPUS_GATEWAY_HOST, needs_webvpn, request
from .models import (
    INVALID_SERVICE_URL,
    NOT_SUPPORTED,
    RATE_LIMITED,
    SESSION_MISSING,
    UNKNOWN_TARGET,
    WRITE_NOT_CONFIRMED,
    AppError,
)
from .session import SessionManager
from .targets import TOKEN_TARGET_NAMES, TargetAdapter, get_target

READ_ONLY_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
ALL_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")

OUTCOMES = (
    "ok",
    "empty",
    "no_permission",
    "session_expired",
    "needs_webvpn",
    "not_verified",
    "unavailable",
    "failed",
)

SUCCESS_OUTCOMES = frozenset({"ok", "empty"})

# 查询串与请求体里可能出现的凭据字段；回显时只保留字段名。
SENSITIVE_QUERY_NAMES = frozenset(
    {
        "token",
        "access_token",
        "accesstoken",
        "sesskey",
        "ticket",
        "authorization",
        "auth",
        "secret",
        "password",
    }
)
SENSITIVE_BODY_KEYS = frozenset(
    {
        "token",
        "access_token",
        "accesstoken",
        "sesskey",
        "ticket",
        "authorization",
        "password",
        "passwd",
        "pwd",
        "cookie",
        "secret",
    }
)

SESSION_CODES = frozenset(
    {"53000007", "1002", "1000", "496", "401", "4010", "NOT_LOGIN", "UNLOGIN"}
)
PERMISSION_CODES = frozenset({"53000012", "403", "4030"})
UNAVAILABLE_CODES = frozenset({"404", "410", "501", "503", "SERVICENOTAVAILABLE"})

SESSION_MARKERS = (
    "登录已失效",
    "登录信息已失效",
    "会话已过期",
    "会话失效",
    "请重新登录",
    "未登录",
    "session expired",
    "invalid session",
    "not logged in",
    "login required",
    "token已过期",
    "token 已过期",
    "token过期",
    "token 过期",
)
PERMISSION_MARKERS = (
    "没有权限",
    "无权限",
    "无权访问",
    "权限不足",
    "未注册",
    "不能注册本课程",
    "禁止访问",
    "permission denied",
    "forbidden",
    "access denied",
)
UNAVAILABLE_MARKERS = (
    "servicenotavailable",
    "service not available",
    "not implemented",
    "接口不存在",
    "服务不可用",
    "服务暂不可用",
    "功能未开放",
    "已下线",
)
FAILURE_MARKERS = (
    "失败",
    "错误",
    "异常",
    "无效",
    "不存在",
    "繁忙",
    "超时",
    "failed",
    "failure",
    "invalid",
    "denied",
)

_MISSING = object()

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
        token_prefix="",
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
        # 高级检索耗时较长，留出余量。
        timeout=60.0,
    ),
}


def placement_for(target: str) -> AuthPlacement:
    """未知目标退化为「只回放 Cookie」，不猜测鉴权头。"""
    return AUTH_PLACEMENTS.get(target, AuthPlacement())


def _url_host(url: str | None) -> str:
    return (urlsplit(url or "").hostname or "").lower()


# 主机 → AUTH_PLACEMENTS 的键。参考文档里 ``referer`` 就是该子系统的站点根，
# 由它反推即可，新增目标时不必再维护第二张表。
PLACEMENT_HOSTS: dict[str, str] = {
    _url_host(placement.referer): name
    for name, placement in AUTH_PLACEMENTS.items()
    if placement.referer
}


def placement_for_url(target: str, url: str) -> tuple[str, AuthPlacement]:
    """按地址主机选择请求配置；主机不属于已知子系统时退回目标配置。

    同一目标的接口可能落在别的主机（如 ``news`` 在 ``iportal``），把完整地址
    交给命令行时以地址主机为准，才能补上该子系统要求的 ``Referer`` 与鉴权头。
    """
    name = PLACEMENT_HOSTS.get(_url_host(url))
    if name:
        return name, AUTH_PLACEMENTS[name]
    # 校外访问的主机形如 jwxt-443.webvpn.sysu.edu.cn，剥掉 -443.webvpn 后缀
    # 再匹配一次；跨子系统取配置只影响请求头，会话仍由目标决定。
    host = _url_host(url).removesuffix(".webvpn.sysu.edu.cn")
    if host.endswith("-443"):
        name = PLACEMENT_HOSTS.get(host[:-4] + ".sysu.edu.cn")
        if name:
            return name, AUTH_PLACEMENTS[name]
    return target, placement_for(target)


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


def _read_stdin(source) -> str:
    if source is None:
        import sys

        source = sys.stdin
    return source.read()


def read_body(
    json_text: str | None,
    json_file: str | None,
    form_text: str | None,
    form_file: str | None,
    stdin=None,
    *,
    data_text: str | None = None,
    data_file: str | None = None,
    content_type: str | None = None,
) -> tuple[object | None, str | None]:
    """解析请求体，返回 ``(body, content_type)``。

    ``--json``/``--form`` 会被解析成结构化请求体；``--data`` 原样返回字符串，
    类型由 ``--content-type`` 决定，因此 XML、纯文本等自定义类型也能发送。
    """
    given = [
        x
        for x in (json_text, json_file, form_text, form_file, data_text, data_file)
        if x
    ]
    if len(given) > 1:
        raise AppError(
            NOT_SUPPORTED,
            "请求体只能指定一种：--json / --json-file / --form / --form-file"
            " / --data / --data-file",
        )

    if data_file:
        data_text = Path(data_file).read_text(encoding="utf-8")
    elif data_text == "-":
        data_text = _read_stdin(stdin)
    if data_text is not None:
        # 原样发送：不做编码猜测，字符集交给 --content-type 声明。
        return data_text, content_type or "text/plain;charset=UTF-8"

    if json_file:
        json_text = Path(json_file).read_text(encoding="utf-8")
    elif json_text == "-":
        json_text = _read_stdin(stdin)

    if json_text is not None and json_text != "":
        try:
            return json.loads(json_text), content_type or "application/json"
        except ValueError as exc:
            raise AppError(NOT_SUPPORTED, "JSON 请求体无法解析") from exc

    if form_file:
        form_text = Path(form_file).read_text(encoding="utf-8")
    if form_text:
        return (
            dict(parse_qsl(form_text, keep_blank_values=True)),
            content_type or "application/x-www-form-urlencoded",
        )
    return None, content_type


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


def mask_url(url: str) -> str:
    """隐去查询串中的令牌、票据与会话密钥。"""
    parts = urlsplit(url)
    if not parts.query:
        return url
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    masked = [
        (key, "***" if key.lower() in SENSITIVE_QUERY_NAMES and value else value)
        for key, value in pairs
    ]
    # 让回显保持可读；掩码值不参与实际请求。
    query = urlencode(masked).replace("%2A%2A%2A", "***")
    return parts._replace(query=query).geturl()


_FRAGMENT_PARAM_RE = re.compile(r"([a-zA-Z_]+)=([^&]*)")


def mask_redirect_location(url: str) -> str:
    """脱敏重定向 Location：查询串沿用 mask_url，fragment 中的凭据键值同样隐去。

    例如体育系统的令牌藏在 ``#access_token=...``，直接回显会漏。
    """
    masked = mask_url(url)
    parts = urlsplit(masked)
    if not parts.fragment:
        return masked

    def _mask_pair(match: re.Match[str]) -> str:
        key, value = match.group(1), match.group(2)
        if key.lower() in SENSITIVE_QUERY_NAMES and value:
            return f"{key}=***"
        return match.group(0)

    fragment = _FRAGMENT_PARAM_RE.sub(_mask_pair, parts.fragment)
    return parts._replace(fragment=fragment).geturl()


def _mask_data(value: object, depth: int = 0) -> object:
    """递归隐去请求体中的凭据字段。"""
    if depth > 8:
        return "…"
    if isinstance(value, dict):
        return {
            key: (
                "***"
                if str(key).lower() in SENSITIVE_BODY_KEYS and item
                else _mask_data(item, depth + 1)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_mask_data(item, depth + 1) for item in value]
    return value


def preview_body(body: object, limit: int = 2000) -> object | None:
    """回显请求体：结构化内容脱敏后预览，文本超长截断，二进制只报大小。"""
    if body is None:
        return None
    if isinstance(body, (bytes, bytearray)):
        return {"binary": True, "bytes": len(body)}
    if isinstance(body, (dict, list)):
        masked = _mask_data(body)
        dumped = json.dumps(masked, ensure_ascii=False)
        if len(dumped) <= limit:
            return masked
        return {
            "truncated": True,
            "size": len(dumped),
            "preview": f"{dumped[:limit]}…",
        }
    if isinstance(body, str):
        stripped = body.lstrip()
        if stripped[:1] in ("{", "["):
            try:
                parsed = json.loads(stripped)
            except ValueError:
                pass
            else:
                masked = _mask_data(parsed)
                dumped = json.dumps(masked, ensure_ascii=False)
                if len(dumped) <= limit:
                    return masked
                return {
                    "truncated": True,
                    "size": len(dumped),
                    "preview": f"{dumped[:limit]}…",
                }
        if "=" in body and ("&" in body or "\n" not in body):
            pairs = parse_qsl(body, keep_blank_values=True)
            if pairs:
                masked_pairs = [
                    (
                        key,
                        "***"
                        if key.lower() in SENSITIVE_BODY_KEYS and value
                        else value,
                    )
                    for key, value in pairs
                ]
                masked = urlencode(masked_pairs).replace("%2A%2A%2A", "***")
                return masked if len(masked) <= limit else f"{masked[:limit]}…"
        return body if len(body) <= limit else f"{body[:limit]}…"
    return None


def _sensitive_header(name: str) -> bool:
    lowered = name.lower()
    return (
        lowered in PROTECTED_HEADERS
        or "token" in lowered
        or "authorization" in lowered
        or "cookie" in lowered
    )


def mask_headers(headers: dict[str, str]) -> dict[str, str]:
    """回显请求头时隐去凭据值。"""
    return {
        key: ("***" if _sensitive_header(key) and value else value)
        for key, value in headers.items()
    }


# 响应头中可能携带会话或定位信息的字段；回显时只保留字段名，不输出值。
SENSITIVE_RESPONSE_HEADERS = frozenset({"set-cookie"})


def mask_response_headers(headers) -> dict[str, str]:
    """回显响应头；同名多值头合并为逗号分隔（HTTP 规范允许的表示法）。"""
    masked: dict[str, str] = {}
    for key, value in headers.items():
        if key.lower() in SENSITIVE_RESPONSE_HEADERS:
            masked[key] = "***"
        elif key in masked:
            masked[key] = f"{masked[key]}, {value}"
        else:
            masked[key] = value
    return masked


def parse_select(value: str | None) -> list[str]:
    """解析 ``--select`` 的逗号分隔字段名。"""
    if not value:
        return []
    fields: list[str] = []
    for item in value.split(","):
        name = item.strip()
        if name and name not in fields:
            fields.append(name)
    if not fields:
        raise AppError(NOT_SUPPORTED, "--select 需要至少一个字段名")
    return fields


def _get(data: object, *names: str) -> object:
    """按给定名称取字典字段；名称大小写不敏感。"""
    if not isinstance(data, dict):
        return _MISSING
    for name in names:
        if name in data:
            return data[name]
    lowered = {str(key).lower(): value for key, value in data.items()}
    for name in names:
        if name.lower() in lowered:
            return lowered[name.lower()]
    return _MISSING


def _code_text(value: object) -> str | None:
    if value is _MISSING or value is None or isinstance(value, (dict, list, bool)):
        return None
    text = str(value).strip()
    return text or None


def _contains_any(text: str, markers: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(marker.lower() in lowered for marker in markers)


def _message_of(data: object) -> str | None:
    """取顶层业务提示；不遍历数据内容，避免把正文里的词当状态。"""
    for name in (
        "message",
        "msg",
        "errorMsg",
        "errmsg",
        "exception",
        "error",
        "Result",
        "statusText",
    ):
        value = _get(data, name)
        if value is _MISSING or value is None:
            continue
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return str(value)
    return None


def _success_flag(data: object) -> bool | None:
    for name in ("success", "ok", "status"):
        value = _get(data, name)
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.strip().lower() in ("true", "false"):
            return value.strip().lower() == "true"
    return None


def _error_value(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip().lower() not in ("", "0", "false", "none", "null")
    return bool(value)


def _has_error_field(data: object) -> bool:
    value = _get(data, "error")
    return value is not _MISSING and _error_value(value)


def _looks_like_login(response: Response, text: str) -> bool:
    """判断响应是否被重定向到 CAS 登录页。"""
    host = _url_host(response.url)
    if host == "cas.sysu.edu.cn" or host.endswith(".cas.sysu.edu.cn"):
        return True
    lowered = text[:6000].lower()
    if "cas/login" in lowered or "login?service=" in lowered:
        return True
    return "统一身份认证" in lowered and (
        "password" in lowered or "密码" in lowered
    )


def _record_list(data: object) -> list | None:
    """找列表型业务记录；只查常见容器，避免把深层字段误判为空列表。"""
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        return None
    for name in ("rows", "records", "items", "list", "content", "results"):
        value = _get(data, name)
        if isinstance(value, list):
            return value
    page = _get(data, "page", "pageInfo")
    if isinstance(page, dict):
        for name in ("rows", "records", "items", "list", "content"):
            value = _get(page, name)
            if isinstance(value, list):
                return value
    for name in ("data", "result"):
        value = _get(data, name)
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            for child in ("rows", "records", "items", "list", "content", "results"):
                nested = _get(value, child)
                if isinstance(nested, list):
                    return nested
            page = _get(value, "page", "pageInfo")
            if isinstance(page, dict):
                for child in ("rows", "records", "items", "list", "content"):
                    nested = _get(page, child)
                    if isinstance(nested, list):
                        return nested
    return None


def _as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def _find_total(data: object) -> int | None:
    """找分页总数；只查常见容器。"""
    if not isinstance(data, dict):
        return None
    for name in (
        "total",
        "totalCount",
        "totalElements",
        "totalNum",
        "totalRows",
        "recordCount",
        "count",
    ):
        number = _as_int(_get(data, name))
        if number is not None:
            return number
    for container in ("page", "pageInfo", "data", "result", "meta"):
        value = _get(data, container)
        if isinstance(value, dict):
            number = _find_total(value)
            if number is not None:
                return number
    return None


def _type_name(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return type(value).__name__


def _summarize(value: object, depth: int = 0) -> object:
    """返回结构摘要：只保留字段名、类型与数量，不回显值。"""
    if depth >= 3:
        return {"type": _type_name(value)}
    if isinstance(value, dict):
        items = list(value.items())
        result: dict[str, object] = {
            "type": "object",
            "key_count": len(items),
            "keys": {
                str(key): _summarize(item, depth + 1) for key, item in items[:50]
            },
        }
        if len(items) > 50:
            result["truncated"] = True
        return result
    if isinstance(value, list):
        return {
            "type": "array",
            "count": len(value),
            "item": _summarize(value[0], depth + 1) if value else None,
        }
    return {"type": _type_name(value)}


def _select_item(item: object, fields: list[str]) -> object:
    if not isinstance(item, dict):
        return item
    return {name: item[name] for name in fields if name in item}


def _select_fields(data: object, fields: list[str]) -> object:
    if isinstance(data, list):
        return [_select_item(item, fields) for item in data]
    return _select_item(data, fields)


@dataclass(frozen=True)
class BusinessStatus:
    """业务层结果判定。"""

    outcome: str
    code: str | None = None
    message: str | None = None
    verified: bool = True


def _lms_status(data: object) -> BusinessStatus:
    def error_status(message: object) -> BusinessStatus:
        text = str(message) if message is not None else ""
        if text:
            if _contains_any(text, UNAVAILABLE_MARKERS):
                return BusinessStatus("unavailable", message=text)
            if _contains_any(text, SESSION_MARKERS):
                return BusinessStatus("session_expired", message=text)
            if _contains_any(text, PERMISSION_MARKERS):
                return BusinessStatus("no_permission", message=text)
        return BusinessStatus("failed", message=text or None)

    def item_status(item: object) -> BusinessStatus | None:
        if not isinstance(item, dict):
            return None
        if _error_value(item.get("error")):
            message = (
                item.get("exception")
                or item.get("message")
                or item.get("error")
            )
            return error_status(message)
        if _success_flag(item) is False or _has_error_field(item):
            return error_status(_message_of(item))
        return None

    if isinstance(data, list):
        for item in data:
            status = item_status(item)
            if status is not None:
                return status
        return BusinessStatus("ok" if data else "empty")
    if isinstance(data, dict):
        status = item_status(data)
        if status is not None:
            return status
    return BusinessStatus("ok", verified=False)


def _business_status(target: str, data: object) -> BusinessStatus:
    """按目标解析业务码；识别不了的状态不强行当作成功。"""
    if target == "lms":
        return _lms_status(data)
    if isinstance(data, list):
        return BusinessStatus("ok" if data else "empty")
    if not isinstance(data, dict):
        return BusinessStatus("ok", verified=False)

    code_value = _get(data, "code", "Code", "statusCode", "errorCode", "errcode")
    meta = _get(data, "meta")
    if isinstance(meta, dict):
        meta_code = _get(meta, "statusCode", "code")
        if meta_code is not _MISSING:
            code_value = meta_code
    code = _code_text(code_value)
    message = _message_of(data)
    upper = code.upper() if code else None

    if upper in SESSION_CODES:
        return BusinessStatus("session_expired", code, message)
    if upper in PERMISSION_CODES:
        return BusinessStatus("no_permission", code, message)
    if upper in UNAVAILABLE_CODES:
        return BusinessStatus("unavailable", code, message)
    if message:
        if _contains_any(message, SESSION_MARKERS):
            return BusinessStatus("session_expired", code, message)
        if _contains_any(message, PERMISSION_MARKERS):
            return BusinessStatus("no_permission", code, message)
        if _contains_any(message, UNAVAILABLE_MARKERS):
            return BusinessStatus("unavailable", code, message)

    success = _success_flag(data)
    if success is False:
        return BusinessStatus("failed", code, message)
    if _has_error_field(data):
        return BusinessStatus("failed", code, message)

    if target == "jwxt":
        if code is None:
            return BusinessStatus("ok", verified=False)
        return BusinessStatus("ok" if code == "200" else "failed", code, message)

    if target == "pay":
        if code is None:
            return BusinessStatus("ok", verified=False)
        return BusinessStatus("ok" if code == "200" else "failed", code, message)

    if target == "gym":
        if code is None:
            return BusinessStatus("ok", verified=False)
        return BusinessStatus("ok" if code == "200" else "failed", code, message)

    if target == "news":
        if code in ("10000", "0000"):
            return BusinessStatus("ok", code, message)
        if code is None:
            return BusinessStatus("ok", verified=False)
        return BusinessStatus("failed", code, message)

    if target == "portal" and isinstance(meta, dict):
        meta_code = _code_text(_get(meta, "statusCode"))
        if meta_code is not None:
            return BusinessStatus(
                "ok" if meta_code == "200" else "failed", meta_code, message
            )

    if target == "ecert":
        errcode = _code_text(_get(data, "errcode"))
        if errcode is not None:
            if errcode in ("0", "200"):
                return BusinessStatus("ok", errcode, message)
            if errcode == "1" and message and "没有数据" in message:
                return BusinessStatus("empty", errcode, message)
            return BusinessStatus("failed", errcode, message)
        status_code = _code_text(_get(data, "statusCode"))
        if status_code is not None:
            return BusinessStatus(
                "ok" if status_code == "200" else "failed", status_code, message
            )

    if target == "library":
        status_code = _code_text(_get(data, "statusCode"))
        if status_code is not None:
            return BusinessStatus(
                "ok" if status_code == "200" else "failed", status_code, message
            )

    if target == "zhny":
        if message and _contains_any(message, FAILURE_MARKERS):
            return BusinessStatus("failed", code, message)
        if code is None:
            return BusinessStatus("ok", verified=False)
        return BusinessStatus("ok", code, message, verified=False)

    if message and _contains_any(message, FAILURE_MARKERS):
        return BusinessStatus("failed", code, message)
    if code is None:
        return BusinessStatus("ok", verified=success is True)
    if code in ("0", "200", "SUCCESS", "OK"):
        return BusinessStatus("ok", code, message)
    if code in ("400", "500", "600", "-1"):
        return BusinessStatus("failed", code, message)
    return BusinessStatus("ok", code, message, verified=False)


def _http_outcome(status: int) -> BusinessStatus:
    if status == 401:
        return BusinessStatus("session_expired", str(status))
    if status == 403:
        return BusinessStatus("no_permission", str(status))
    if status in (404, 410, 501, 503):
        return BusinessStatus("unavailable", str(status))
    return BusinessStatus("failed", str(status))


@dataclass
class BodyInfo:
    """响应体解析结果。"""

    payload: dict[str, object] = field(default_factory=dict)
    data: object | None = None
    json_ok: bool = False
    binary: bool = False
    html: bool = False
    text: str = ""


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


def resolve_target(target: str | None, path: str) -> str:
    """确定目标名；未指定时从地址主机推断，仅接受完整校园地址。

    相对路径（如 ``/jwxt/x``）没有主机信息，缺 ``target`` 时无法定位会话，
    必须明确报错而不是猜测。
    """
    name = (target or "").strip()
    if name:
        return name.lower()
    host = _url_host(path)
    if not host:
        raise AppError(
            UNKNOWN_TARGET,
            "未指定目标：相对路径需要 target，或改传完整校园地址（含 https:// 与主机）",
            {"path": path},
        )
    # 校外访问的主机形如 jwxt-443.webvpn.sysu.edu.cn，剥掉 -443.webvpn 后缀
    # 再匹配一次；无法识别时必须显式指定 target。
    inferred = PLACEMENT_HOSTS.get(host)
    if not inferred:
        stripped = host.removesuffix(".webvpn.sysu.edu.cn")
        if stripped.endswith("-443"):
            inferred = PLACEMENT_HOSTS.get(stripped[:-4] + ".sysu.edu.cn")
    if not inferred:
        raise AppError(
            UNKNOWN_TARGET,
            f"无法从主机 {host} 识别目标子系统，请显式指定 target",
            {"host": host},
        )
    return inferred


def call(
    manager: SessionManager,
    *,
    target: str | None = None,
    path: str,
    method: str = "GET",
    query: list[str] | None = None,
    headers: list[str] | None = None,
    json_text: str | None = None,
    json_file: str | None = None,
    form_text: str | None = None,
    form_file: str | None = None,
    data_text: str | None = None,
    data_file: str | None = None,
    content_type: str | None = None,
    webvpn: bool = False,
    captcha: str | None = None,
    no_login: bool = False,
    profile: str | None = None,
    read_only: bool = False,
    confirm: bool = False,
    dry_run: bool = False,
    output: str | None = None,
    show_headers: bool = False,
    no_follow: bool = False,
    select: str | None = None,
    summary: bool = False,
    max_chars: int = 20000,
    timeout: float | None = None,
    allow_prompt: bool = False,
    password_reader=None,
    stdin=None,
) -> dict:
    """执行一次接口请求，返回结构化结果。"""
    select_fields = parse_select(select)
    if select_fields and summary:
        raise AppError(NOT_SUPPORTED, "--select 与 --summary 只能二选一")

    target_given = bool((target or "").strip())
    target = resolve_target(target, path)
    if not target_given and _url_host(path).endswith(".webvpn.sysu.edu.cn"):
        # 省略 target 时地址即事实来源：校外主机要求校外会话，Cookie 才对得上。
        webvpn = True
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
        json_text or json_file or form_text or form_file or data_text or data_file
    ):
        raise AppError(
            NOT_SUPPORTED,
            "GET 参数必须放查询串（--query），请求体对 GET 无效",
        )

    if dry_run:
        # 不登录、不取令牌，只把地址与请求头结构告诉调用方。
        url = build_url(
            get_target(target, webvpn=webvpn, environ=manager.environ).host,
            path,
            query,
            placement_for(target).base_path,
        )
        placement_name, placement = placement_for_url(target, url)
        body_preview, content_type_preview = read_body(
            json_text,
            json_file,
            form_text,
            form_file,
            stdin,
            data_text=data_text,
            data_file=data_file,
            content_type=content_type,
        )
        preview_headers = merge_headers(headers)
        if placement.referer:
            preview_headers.setdefault("Referer", placement.referer)
        if content_type_preview:
            preview_headers.setdefault("Content-Type", content_type_preview)
        # 与实发一致：令牌只来自当前目标，地址指向别的子系统时不会补鉴权头。
        if placement.token_header and placement_name == target:
            preview_headers[placement.token_header] = f"{placement.token_prefix}***"
        return {
            "ok": True,
            "action": "api",
            "target": target,
            "placement": placement_name,
            "method": verb,
            "url": mask_url(url),
            "mutating": mutating,
            "read_only_claimed": bool(read_only),
            "dry_run": True,
            "request": {
                "headers": mask_headers(preview_headers),
                "body": preview_body(body_preview),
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
    placement_name, placement = placement_for_url(adapter.name, url)
    body, content_type = read_body(
        json_text,
        json_file,
        form_text,
        form_file,
        stdin,
        data_text=data_text,
        data_file=data_file,
        content_type=content_type,
    )

    # 令牌由当前目标的会话签发；地址指向别的子系统时不把 A 的令牌发给 B。
    token = _fetch_token(adapter, session) if placement_name == adapter.name else ""
    if token and placement.token_query:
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
        "placement": placement_name,
        "method": verb,
        "url": mask_url(url),
        "mutating": mutating,
        "read_only_claimed": bool(read_only),
        "auth": {
            "mode": "token" if (token and placement.token_header) else (
                "query" if (token and placement.token_query) else "cookie"
            ),
        },
        "request": {
            "headers": mask_headers(request_headers),
            "body": preview_body(body),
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
        allow_redirects=not no_follow,
    )
    elapsed_ms = int((time.monotonic() - started) * 1000)

    payload["status"] = response.status_code
    payload["elapsed_ms"] = elapsed_ms
    payload["content_type"] = response.headers.get("Content-Type", "")
    if no_follow:
        payload["followed"] = False
        if response.is_redirect or response.is_permanent_redirect:
            payload["location"] = mask_redirect_location(
                response.headers.get("Location", "")
            )
    if show_headers:
        payload["response_headers"] = mask_response_headers(response.headers)

    body_info = _render_body(
        response,
        max_chars,
        select=select_fields or None,
        summary=summary,
    )
    status = _inspect_response(
        placement_name,
        response,
        body_info,
        write_operation=mutating and not read_only,
    )
    _apply_outcome(payload, status)

    if output:
        Path(output).write_bytes(response.content)
        payload["saved_to"] = output
        payload["bytes"] = len(response.content)
        if body_info.binary:
            payload["binary"] = True
        return payload

    payload.update(body_info.payload)
    return payload


def _send(
    session: Session,
    verb: str,
    url: str,
    headers: dict,
    body,
    timeout: float,
    allow_redirects: bool = True,
) -> Response:
    """发请求；对限流与瞬时 5xx 做有限重试。"""
    extra: dict = {"headers": headers}
    if body is not None:
        declared = (headers.get("Content-Type") or "").lower()
        if isinstance(body, (dict, list)) and "json" in declared:
            extra["json"] = body
        elif isinstance(body, str):
            # 自定义类型（XML、纯文本等）按 UTF-8 原样发送，不参与表单编码。
            extra["data"] = body.encode("utf-8")
        else:
            extra["data"] = body

    def once() -> Response:
        return request(
            session,
            verb,
            url,
            allow_redirects=allow_redirects,
            timeout=timeout,
            **extra,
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
            {"status": 429, "url": mask_url(url)},
        )
    return response


def _binary_response(response: Response) -> bool:
    """判断响应是否为二进制；不调用 ``response.text``。"""
    content_type = (response.headers.get("Content-Type") or "").lower()
    if not content_type:
        sample = response.content[:2048]
        return b"\x00" in sample
    textual = (
        "json",
        "text/",
        "xml",
        "javascript",
        "x-www-form-urlencoded",
    )
    if any(marker in content_type for marker in textual):
        return False
    binary = (
        "application/octet-stream",
        "application/pdf",
        "application/zip",
        "application/x-zip",
        "application/x-7z",
        "application/x-rar",
        "application/msword",
        "application/vnd.",
        "image/",
        "audio/",
        "video/",
    )
    if any(marker in content_type for marker in binary):
        return True
    return b"\x00" in response.content[:2048]


def _inspect_response(
    target: str,
    response: Response,
    info: BodyInfo,
    *,
    write_operation: bool,
) -> BusinessStatus:
    """结合 HTTP 状态与业务响应给出统一结果。"""
    if needs_webvpn(response):
        return BusinessStatus(
            "needs_webvpn",
            message=f"直连被校外网关拦截（{OFFCAMPUS_GATEWAY_HOST}），当前不在校园网",
        )
    if info.binary:
        if response.status_code >= 400:
            return _http_outcome(response.status_code)
        return BusinessStatus("ok")

    if info.json_ok:
        status = _business_status(target, info.data)
        if status.outcome == "ok":
            records = _record_list(info.data)
            if records is not None and not records:
                status = BusinessStatus(
                    "empty", status.code, status.message, status.verified
                )
        if response.status_code >= 400:
            if status.outcome in (
                "session_expired",
                "no_permission",
                "unavailable",
                "failed",
            ):
                return status
            return _http_outcome(response.status_code)
        if (
            status.outcome == "ok"
            and not status.verified
            and write_operation
        ):
            return BusinessStatus(
                "not_verified", status.code, status.message, verified=False
            )
        return status

    text = info.text or ""
    if _looks_like_login(response, text):
        return BusinessStatus("session_expired", message="响应跳转到登录页")
    if _contains_any(text, UNAVAILABLE_MARKERS):
        return BusinessStatus("unavailable")
    if _contains_any(text, PERMISSION_MARKERS):
        return BusinessStatus("no_permission")
    if _contains_any(text, SESSION_MARKERS):
        return BusinessStatus("session_expired")
    if response.status_code >= 400:
        return _http_outcome(response.status_code)
    if write_operation:
        return BusinessStatus("not_verified", verified=False)
    return BusinessStatus("ok", verified=False)


def _apply_outcome(payload: dict[str, object], status: BusinessStatus) -> None:
    """把统一结果状态写入输出。"""
    payload["outcome"] = status.outcome
    payload["ok"] = status.outcome in SUCCESS_OUTCOMES
    payload["verified"] = status.verified
    if status.code is not None or status.message:
        business: dict[str, object] = {}
        if status.code is not None:
            business["code"] = status.code
        if status.message:
            business["message"] = status.message[:200]
        payload["business"] = business


def _render_body(
    response: Response,
    max_chars: int,
    *,
    select: list[str] | None = None,
    summary: bool = False,
) -> BodyInfo:
    """按 Content-Type 渲染响应；大 JSON 返回结构摘要而不是截断文本。"""
    content_type = (response.headers.get("Content-Type") or "").lower()
    if _binary_response(response):
        return BodyInfo(
            payload={
                "binary": True,
                "bytes": len(response.content),
                "note": "非文本响应，未回显正文；需要文件时用 --output 保存",
            },
            binary=True,
        )

    try:
        text = response.content.decode(response.encoding or "utf-8", errors="replace")
    except LookupError:
        text = response.content.decode("utf-8", errors="replace")
    stripped = text.lstrip()
    html = "html" in content_type or stripped.lower().startswith(
        ("<!doctype", "<html")
    )
    is_json = "json" in content_type or (
        not content_type and stripped[:1] in ("{", "[")
    )

    if is_json:
        try:
            data = json.loads(text.lstrip("\ufeff"))
        except ValueError:
            return BodyInfo(
                payload={
                    "body": text[:max_chars],
                    "truncated": len(text) > max_chars,
                    "note": "Content-Type 声明为 JSON 但内容无法解析",
                },
                html=html,
                text=text,
            )

        result: dict[str, object] = {}
        records = _record_list(data)
        total = _find_total(data)
        returned = len(data) if isinstance(data, list) else (
            len(records) if records is not None else None
        )

        if select:
            selected = _select_fields(data, select)
            result["json"] = selected
            result["selected"] = select
            if isinstance(selected, list):
                returned = len(selected)
        elif summary:
            result["summary"] = _summarize(data)
        else:
            dumped = json.dumps(data, ensure_ascii=False)
            if len(dumped) <= max_chars:
                result["json"] = data
            else:
                result["summary"] = _summarize(data)
                result["truncated"] = True
                result["note"] = (
                    "响应超过回显上限，已返回结构摘要；"
                    "可用 --select 或 --summary 收窄"
                )
        if returned is not None:
            result["returned"] = returned
        if total is not None:
            result["total"] = total
        return BodyInfo(
            payload=result,
            data=data,
            json_ok=True,
            html=html,
            text=text,
        )

    result = {
        "body": text[:max_chars],
        "truncated": len(text) > max_chars,
    }
    if html:
        result["note"] = "响应为 HTML；未登录时常返回登录页，需按参考文档判读"
    return BodyInfo(payload=result, html=html, text=text)


__all__ = [
    "ALL_METHODS",
    "AUTH_PLACEMENTS",
    "OUTCOMES",
    "READ_ONLY_METHODS",
    "AuthPlacement",
    "build_url",
    "call",
    "mask_url",
    "placement_for",
]
