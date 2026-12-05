"""``python -m sysuer_assistant`` 入口。"""

from __future__ import annotations

import sys

from .doctor import main as doctor_main


def _doctor_args(args: list[str]) -> list[str] | None:
    """识别 doctor 子命令，并保留它支持的全局选项。"""
    leading: list[str] = []
    index = 0
    while index < len(args):
        token = args[index]
        if token == "doctor":
            return leading + args[index + 1 :]
        if token in ("--home", "--profile"):
            if index + 1 >= len(args):
                return None
            leading += [token, args[index + 1]]
            index += 2
            continue
        if token in ("--insecure", "--show-cookies"):
            index += 1
            continue
        return None
    return None


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    # 自检必须在依赖缺失时也能运行，因此不能先导入需要第三方依赖的 CLI。
    doctor_args = _doctor_args(args)
    if doctor_args is not None:
        return doctor_main(doctor_args)
    from .cli import main as cli_main

    return cli_main(args)

if __name__ == "__main__":
    raise SystemExit(main())
