import sys
import time

sys.path.insert(0, r"E:\SysuerSkills\script")

import sysuer_assistant.http as http_mod

_orig = http_mod.request


def traced(session, method, url, **kwargs):
    t0 = time.monotonic()
    print(f">> {method} {url[:100]}", flush=True)
    try:
        r = _orig(session, method, url, **kwargs)
        print(f"   <- {r.status_code} {int((time.monotonic()-t0)*1000)}ms", flush=True)
        return r
    except Exception as exc:
        print(f"   !! {type(exc).__name__} {int((time.monotonic()-t0)*1000)}ms {str(exc)[:140]}", flush=True)
        raise


for mod in (
    "sysuer_assistant.targets.base",
    "sysuer_assistant.targets.news",
    "sysuer_assistant.targets.campus_base",
    "sysuer_assistant.auth.cas",
    "sysuer_assistant.auth.tokens",
):
    m = __import__(mod, fromlist=["request"])
    m.request = traced

from sysuer_assistant.cli import _target_session_payload
from sysuer_assistant.session import SessionManager
from sysuer_assistant.targets import get_token_target


class Args:
    profile = None
    webvpn = True


manager = SessionManager()
session, code = _target_session_payload(manager, Args(), "token_get", sys.stdout, "news")
print("session ready:", session is not None, "code:", code)
if session is not None:
    adapter = get_token_target("news", webvpn=True)
    try:
        info = adapter.collect_token(session)
        print("token:", info.kind, info.display if info else None)
    except Exception as exc:
        print("FAILED:", type(exc).__name__, exc)
