#!/bin/sh
# uninstall.sh — 卸载已安装的 sysuer-assistant Agent Skill，可选清除账号与数据。
#
# 在仓库根目录执行：
#   sh uninstall.sh                   # 卸载当前项目的 .agents/skills/sysuer-assistant
#   sh uninstall.sh --global          # 卸载 ~/.agents/skills/sysuer-assistant
#   sh uninstall.sh --target <目录>    # 卸载指定目录
#
# 账号与数据默认保留；确认不再使用时加 --purge 一并清除。

set -eu

SKILL_NAME=sysuer-assistant
APP_DIR_NAME=SysuerAssistant

usage() {
	cat <<EOF
用法：sh uninstall.sh [选项]

选项：
  -t, --target <目录>      卸载目录（默认 ./.agents/skills/$SKILL_NAME）
  -g, --global             卸载 ~/.agents/skills/$SKILL_NAME
  -p, --python <命令>      指定 Python 解释器（默认自动选择 python3 / python）
      --with-prompt <文件>   同时删除 install.sh --with-prompt 复制出的提示词文件
      --purge              连同账号凭据与数据目录一起清除
      --keep-data          与 --purge 连用，只删凭据、保留数据目录
  -f, --force              目录存在但内容不属于本 Skill 时仍执行删除
  -h, --help               显示本帮助

默认行为：
  删除 <目标目录> 整个目录（SKILL.md、references、knowledge、scripts 与 .venv）。
  系统凭据库中的账号与用户数据目录不受影响，需显式加 --purge。
EOF
}

die() {
	printf '错误：%s\n' "$1" >&2
	exit 1
}

warn() {
	printf '注意：%s\n' "$1" >&2
}

info() {
	printf '%s\n' "$1"
}

TARGET=
GLOBAL=0
PYTHON=
PROMPT_DEST=
PURGE=0
KEEP_DATA=0
FORCE=0

while [ $# -gt 0 ]; do
	case "$1" in
	-t | --target)
		[ $# -ge 2 ] || die "$1 需要目录参数"
		TARGET=$2
		shift 2
		;;
	-g | --global)
		GLOBAL=1
		shift
		;;
	-p | --python)
		[ $# -ge 2 ] || die "$1 需要解释器参数"
		PYTHON=$2
		shift 2
		;;
	--with-prompt)
		[ $# -ge 2 ] || die "$1 需要目标文件路径"
		PROMPT_DEST=$2
		shift 2
		;;
	--purge)
		PURGE=1
		shift
		;;
	--keep-data)
		KEEP_DATA=1
		shift
		;;
	-f | --force)
		FORCE=1
		shift
		;;
	-h | --help)
		usage
		exit 0
		;;
	*)
		die "未知参数：$1（--help 查看用法）"
		;;
	esac
done

if [ -n "$TARGET" ]; then
	:
elif [ "$GLOBAL" = 1 ]; then
	TARGET="$HOME/.agents/skills/$SKILL_NAME"
else
	TARGET="./.agents/skills/$SKILL_NAME"
fi

# 归属校验：只卸载本 Skill 的目录，避免误删其他内容
if [ -d "$TARGET" ]; then
	if [ -f "$TARGET/SKILL.md" ] && grep -q "^name: *$SKILL_NAME" "$TARGET/SKILL.md" 2>/dev/null; then
		:
	elif [ "$FORCE" = 1 ]; then
		warn "$TARGET 内容不属于 $SKILL_NAME，按 --force 继续删除"
	else
		die "$TARGET 存在但内容不属于 $SKILL_NAME；确认删除请加 --force"
	fi
fi

# 凭据与数据目录需要在删除模块代码之前处理，否则无法调用 account delete
if [ "$PURGE" = 1 ]; then
	if [ -z "$PYTHON" ]; then
		if command -v python3 >/dev/null 2>&1; then
			PYTHON=python3
		elif command -v python >/dev/null 2>&1; then
			PYTHON=python
		fi
	fi

	if [ -d "$TARGET/scripts" ] && [ -n "$PYTHON" ] && command -v "$PYTHON" >/dev/null 2>&1; then
		# 优先使用安装时创建的虚拟环境解释器
		purge_py=$PYTHON
		if [ -x "$TARGET/scripts/.venv/bin/python" ]; then
			purge_py="$TARGET/scripts/.venv/bin/python"
		fi

		# account list 返回单行 JSON，先按对象切行再取 profile 名，避免贪婪匹配只拿到最后一个
		profiles=$(
			cd "$TARGET/scripts" &&
				"$purge_py" -m sysuer_assistant account list 2>/dev/null |
				sed 's/},[[:space:]]*{/}\n{/g' |
				sed -n 's/.*"profile": *"\([^"]*\)".*/\1/p'
		) || profiles=

		if [ -n "$profiles" ]; then
			for profile in $profiles; do
				(
					cd "$TARGET/scripts" &&
						"$purge_py" -m sysuer_assistant account delete --profile "$profile" >/dev/null
				) && info "已删除账号凭据：$profile" || warn "删除账号凭据失败：$profile"
			done
		else
			info "未发现已保存的账号凭据"
		fi
	else
		warn "目标目录缺少模块代码或找不到 Python，跳过凭据删除；可先运行 account delete 再卸载"
	fi

	if [ "$KEEP_DATA" = 0 ]; then
		# 与模块 storage.resolve_home 的解析顺序保持一致
		if [ -n "${SYSUER_ASSISTANT_HOME:-}" ]; then
			data_dir=$SYSUER_ASSISTANT_HOME
		elif [ -n "${LOCALAPPDATA:-}" ]; then
			data_dir=$LOCALAPPDATA/$APP_DIR_NAME
		elif [ -n "${XDG_DATA_HOME:-}" ]; then
			data_dir=$XDG_DATA_HOME/$APP_DIR_NAME
		else
			data_dir=$HOME/.local/share/$APP_DIR_NAME
		fi

		if [ -d "$data_dir" ]; then
			rm -rf "$data_dir"
			info "已删除数据目录 $data_dir"
		else
			info "未找到数据目录 $data_dir（可能从未生成）"
		fi
	else
		info "按 --keep-data 保留数据目录"
	fi
fi

if [ -d "$TARGET" ]; then
	rm -rf "$TARGET"
	info "已删除 $TARGET"
else
	info "未找到 $TARGET，跳过目录删除。"
fi

if [ -n "$PROMPT_DEST" ]; then
	if [ -f "$PROMPT_DEST" ]; then
		rm -f "$PROMPT_DEST"
		info "已删除提示词文件 $PROMPT_DEST"
	else
		warn "提示词文件不存在：$PROMPT_DEST"
	fi
fi

printf '\n卸载完成。\n\n'

if [ "$PURGE" = 0 ]; then
	cat <<EOF
账号凭据与数据目录已保留。确认不再使用时执行：

  sh uninstall.sh --purge

EOF
fi
