"""account set 业务独立调试脚本。

把 CLI 的 account set 流程拆成逐步执行，每步打印状态；任何一步抛异常时
打印完整堆栈与上下文，不再被 CLI 兜底压缩成 INTERNAL_ERROR/OSError。
只打印账号脱敏值与密码长度，不打印密码明文。

用法（在 script 目录下）：
    py -3.14 debug_account_set.py --netid <学号> --profile default

环境变量方式：
    set SYSU_NETID=学号
    set SYSU_PASSWORD=密码
    py -3.14 debug_account_set.py --from-env
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from sysuer_assistant.credentials import (
    NETID_ENV,
    PASSWORD_ENV,
    CredentialStore,
    backend_name,
    resolve_default_backend,
)
from sysuer_assistant.models import mask_identifier
from sysuer_assistant.storage import resolve_home


def step(label: str) -> None:
    print(f"\n[{label}]", flush=True)


def mask(value: str) -> str:
    return value[:2] + "***" + value[-2:] if len(value) > 4 else "***"


def main() -> int:
    ap = argparse.ArgumentParser(description="逐步调试 account set")
    ap.add_argument("--netid", default=None)
    ap.add_argument("--profile", default="default")
    ap.add_argument("--from-env", action="store_true", help="从环境变量读账号与密码")
    ap.add_argument("--no-write", action="store_true", help="只诊断不写入凭据库")
    args = ap.parse_args()

    print("Python:", sys.version.split()[0])
    print("stdin.isatty:", sys.stdin.isatty())
    print("stdout.isatty:", sys.stdout.isatty())

    # 1. 环境变量检查
    step("1. 环境变量")
    env_netid = os.environ.get(NETID_ENV)
    env_pass = os.environ.get(PASSWORD_ENV)
    print(f"  {NETID_ENV}: {'存在' if env_netid else '缺失'} len={len(env_netid or '')}")
    print(f"  {PASSWORD_ENV}: {'存在' if env_pass else '缺失'} len={len(env_pass or '')}")
    print(f"  SYSUER_ASSISTANT_HOME: {os.environ.get('SYSUER_ASSISTANT_HOME') or '(未设置)'}")

    netid = (args.netid or env_netid or "").strip()
    if args.from_env:
        password = env_pass or ""
    else:
        password = env_pass or ""
        if not password:
            try:
                password = getpass.getpass(f"请输入 {mask_identifier(netid) or '账号'} 的密码：")
                print("  getpass 成功")
            except (OSError, EOFError) as exc:
                print(f"  getpass 失败：{type(exc).__name__}: {exc}")
                print("  尝试从 stdin 读取一行…")
                password = sys.stdin.readline().rstrip("\r\n")
                print(f"  stdin 读取：len={len(password)}")
    print(f"  netid: {mask(netid)} len={len(netid)}")
    print(f"  password: len={len(password)}")
    if not netid or not password:
        print("  !! 账号或密码为空，终止")
        return 1

    # 2. 数据目录
    step("2. 数据目录")
    home = resolve_home(None)
    print(f"  home: {home}")
    print(f"  exists: {home.exists()}")
    try:
        home.mkdir(parents=True, exist_ok=True)
        probe = home / ".write-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        print("  写入测试: 通过")
    except OSError as exc:
        print(f"  写入测试失败: {type(exc).__name__}: {exc}")
        traceback.print_exc()

    # 3. 凭据后端
    step("3. 凭据后端")
    try:
        backend = resolve_default_backend()
        print(f"  backend: {backend_name(backend)}")
    except Exception:
        print("  后端解析失败:")
        traceback.print_exc()
        return 1

    # 4. 写入凭据库
    step("4. 写入凭据库")
    if args.no_write:
        print("  --no-write 跳过")
    else:
        try:
            backend.set_password(f"SysuerAssistant/{args.profile}", netid, password)
            print("  写入成功")
        except Exception:
            print("  写入失败:")
            traceback.print_exc()

    # 5. 回读验证
    step("5. 回读验证")
    try:
        got = backend.get_password(f"SysuerAssistant/{args.profile}", netid)
        if got is None:
            print("  回读为空（凭据未写入）")
        else:
            print(f"  回读成功: len={len(got)} 与输入一致={got == password}")
    except Exception:
        print("  回读失败:")
        traceback.print_exc()

    # 6. 配置保存
    step("6. 配置保存")
    if args.no_write:
        print("  --no-write 跳过")
    else:
        try:
            store = CredentialStore()
            payload = store.set(args.profile, netid, password)
            print(f"  store.set: {payload}")
        except Exception:
            print("  store.set 失败:")
            traceback.print_exc()

    print("\n完成。若某步打印了堆栈，即为报错根因。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
