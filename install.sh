#!/bin/sh
# install.sh — 把 sysuer-assistant Agent Skill 安装到 Agent 的 skills 目录，并装齐 Python 依赖。
#
# 在仓库根目录执行：
#   sh install.sh                 # 装到当前项目的 .agents/skills/sysuer-assistant
#   sh install.sh --global        # 装到 ~/.agents/skills/sysuer-assistant，所有项目可用

set -eu

SKILL_NAME=sysuer-assistant
REPO_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

usage() {
	cat <<EOF
用法：sh install.sh [选项]

选项：
  -t, --target <目录>     安装目录（默认 ./.agents/skills/$SKILL_NAME）
  -g, --global            安装到 ~/.agents/skills/$SKILL_NAME
  -p, --python <命令>     指定 Python 解释器（默认自动选择 python3 / python，需 3.11+）
      --no-deps           跳过 Python 依赖安装
      --no-check          跳过安装后的自检
      --with-prompt <文件>  同时把 agents/AGENTS.md 复制为指定的系统提示词文件
  -f, --force             目标目录已存在且内容不属于本 Skill 时强制覆盖
  -h, --help              显示本帮助

安装内容：
  <目标目录>/SKILL.md                Skill 入口
  <目标目录>/references/             14 份系统业务参考，另含 1 份校园公开知识
  <目标目录>/README.md               模块使用指南
  <目标目录>/scripts/                Python 包 sysuer_assistant 及其依赖声明
EOF
}

die() {
	printf '错误：%s\n' "$1" >&2
	exit 1
}

warn() {
	printf '注意：%s\n' "$1" >&2
}

TARGET=
GLOBAL=0
PYTHON=
DO_DEPS=1
DO_CHECK=1
FORCE=0
PROMPT_DEST=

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
	--no-deps)
		DO_DEPS=0
		shift
		;;
	--no-check)
		DO_CHECK=0
		shift
		;;
	--with-prompt)
		[ $# -ge 2 ] || die "$1 需要目标文件路径"
		PROMPT_DEST=$2
		shift 2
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

SRC_SKILL="$REPO_DIR/skill"
SRC_PKG="$REPO_DIR/script"
SRC_PROMPT="$REPO_DIR/agents/AGENTS.md"

[ -f "$SRC_SKILL/SKILL.md" ] || die "缺少 $SRC_SKILL/SKILL.md，请在仓库根目录运行本脚本"
[ -f "$SRC_PKG/requirements.txt" ] || die "缺少 $SRC_PKG/requirements.txt，请在仓库根目录运行本脚本"
[ -f "$SRC_PKG/sysuer_assistant/__main__.py" ] || die "缺少 Python 包源码 $SRC_PKG/sysuer_assistant"

if [ -z "$PYTHON" ]; then
	if command -v python3 >/dev/null 2>&1; then
		PYTHON=python3
	elif command -v python >/dev/null 2>&1; then
		PYTHON=python
	else
		die "未找到 python3 或 python，请先安装 Python 3.11 或更高版本"
	fi
fi

command -v "$PYTHON" >/dev/null 2>&1 || die "指定的解释器不可用：$PYTHON"
"$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info[:2] >= (3, 11) else 1)' ||
	die "$("$PYTHON" -V 2>&1) 版本过低，需要 Python 3.11 或更高版本"

if [ -e "$TARGET/SKILL.md" ] && [ "$FORCE" = 0 ]; then
	if ! grep -q "^name: *$SKILL_NAME" "$TARGET/SKILL.md" 2>/dev/null; then
		die "$TARGET 已存在且内容不属于 $SKILL_NAME，确认覆盖请加 --force"
	fi
fi

if [ -e "$PROMPT_DEST" ] && [ "$FORCE" = 0 ]; then
	die "$PROMPT_DEST 已存在，确认覆盖请加 --force"
fi

mkdir -p "$TARGET/scripts"
rm -rf "$TARGET/references"
mkdir -p "$TARGET/references"

cp "$SRC_SKILL/SKILL.md" "$TARGET/SKILL.md"
cp "$SRC_PKG/README.md" "$TARGET/README.md"
cp "$SRC_PKG/pyproject.toml" "$SRC_PKG/requirements.txt" "$TARGET/scripts/"

copied=0
for ref in "$SRC_SKILL/references/"*.md; do
	[ -f "$ref" ] || continue
	cp "$ref" "$TARGET/references/"
	copied=$((copied + 1))
done
[ "$copied" -gt 0 ] || die "未找到业务参考文档 $SRC_SKILL/references/*.md"

rm -rf "$TARGET/scripts/sysuer_assistant"
cp -R "$SRC_PKG/sysuer_assistant" "$TARGET/scripts/sysuer_assistant"
find "$TARGET/scripts/sysuer_assistant" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$TARGET/scripts/sysuer_assistant" -name '*.pyc' -delete

TARGET_ABS=$(CDPATH= cd -- "$TARGET" && pwd)
RUN_PY=$PYTHON

if [ -x "$TARGET_ABS/scripts/.venv/bin/python" ]; then
	RUN_PY="$TARGET_ABS/scripts/.venv/bin/python"
fi

if [ "$DO_DEPS" = 1 ]; then
	"$PYTHON" -m pip --version >/dev/null 2>&1 ||
		die "$PYTHON 缺少 pip，无法安装依赖（可改用 --python 指定其他解释器，或加 --no-deps 自行安装）"

	printf '正在安装 Python 依赖……\n'
	if "$PYTHON" -m pip install --disable-pip-version-check -r "$TARGET_ABS/scripts/requirements.txt"; then
		RUN_PY=$PYTHON
	else
		warn "当前 Python 环境不允许直接安装依赖，改用虚拟环境"
		rm -rf "$TARGET_ABS/scripts/.venv"
		"$PYTHON" -m venv "$TARGET_ABS/scripts/.venv" || die "创建虚拟环境失败"
		RUN_PY="$TARGET_ABS/scripts/.venv/bin/python"
		"$RUN_PY" -m pip install --disable-pip-version-check -r "$TARGET_ABS/scripts/requirements.txt" ||
			die "依赖安装失败，请检查网络或代理后重试"
	fi
fi

if [ "$DO_CHECK" = 1 ]; then
	(
		cd "$TARGET_ABS/scripts" &&
			"$RUN_PY" -m sysuer_assistant --help >/dev/null
	) || die "自检失败：sysuer_assistant 模块无法启动（是否漏装依赖？）"

	# doctor 覆盖环境、依赖、凭据库与账号检查，替代原先零散的 account list 探测
	printf '正在运行 doctor 环境自检……\n'
	set +e
	doctor_out=$(
		cd "$TARGET_ABS/scripts" &&
			"$RUN_PY" -m sysuer_assistant doctor
	)
	doctor_code=$?
	set -e

	printf '%s\n' "$doctor_out"

	if [ "$doctor_code" -ne 0 ]; then
		if [ "$DO_DEPS" = 0 ]; then
			warn "doctor 未通过；因指定了 --no-deps，请自行安装依赖后重跑 doctor"
		else
			die "doctor 自检未通过，按输出中的 next_steps 处理后重试"
		fi
	fi
	case "$doctor_out" in
	*"\"ready\": true"*)
		: # 环境就绪
		;;
	*"\"ready\": false"*)
		if [ "$DO_DEPS" = 0 ]; then
			warn "doctor 报告环境未就绪（ready: false）；因指定了 --no-deps，请自行安装依赖后重跑 doctor"
		else
			die "doctor 报告环境未就绪（ready: false），按上方 next_steps 处理后重试"
		fi
		;;
	*)
		warn "doctor 输出中没有 ready 字段，请人工确认"
		;;
	esac
fi

if [ -n "$PROMPT_DEST" ]; then
	mkdir -p "$(dirname -- "$PROMPT_DEST")"
	cp "$SRC_PROMPT" "$PROMPT_DEST"
fi

cat <<EOF

安装完成。

  安装目录：$TARGET_ABS
  解释器：  $RUN_PY
  参考文档：$copied 份
EOF

if [ "$RUN_PY" != "$PYTHON" ]; then
	cat <<EOF
  依赖位置：$TARGET_ABS/scripts/.venv（虚拟环境）
EOF
fi

cat <<EOF

下一步（在 $TARGET_ABS/scripts 下执行）：

  python -m sysuer_assistant doctor                           # 首次检查 Python、依赖、凭据库与账号
  python -m sysuer_assistant account set --netid <NetID>    # 首次设置账号，密码只写入系统凭据库
  python -m sysuer_assistant login jwxt                    # 取得会话，验证连通性

把该 Skill 交给支持 skills 目录的 Agent 使用即可；仓库 demo/AGENTS.md 是可直接作为系统提示词的样例。
EOF

if [ "$RUN_PY" != "$PYTHON" ]; then
	cat <<EOF

依赖装在虚拟环境里，执行上面命令前先激活（或让 Agent 直接用 $RUN_PY）：

  . "$TARGET_ABS/scripts/.venv/bin/activate"
EOF
fi
