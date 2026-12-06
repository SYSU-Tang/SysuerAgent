import sys

sys.path.insert(0, r"E:\SysuerSkills\script")

import sysuer_assistant.http as http_mod

_orig = http_mod.request


def traced(session, method, url, **kwargs):
    print(f">> {method} {url[:100]}")
    r = _orig(session, method, url, **kwargs)
    print(f"   <- {r.status_code} final={r.url[:80]}")
    if r.history:
        for h in r.history:
            loc = h.headers.get("Location", "")
            print(f"      302 -> {loc[:80]}")
    return r


http_mod.request = traced
for mod in ("sysuer_assistant.targets.news", "sysuer_assistant.auth.cas", "sysuer_assistant.auth.tokens"):
    m = __import__(mod, fromlist=["request"])
    m.request = traced

from sysuer_assistant.session import SessionManager

manager = SessionManager()
try:
    print(manager.ensure_session(target="news", webvpn=False, force_login=True, allow_prompt=False))
except Exception as exc:
    print("FAILED:", type(exc).__name__, exc)
