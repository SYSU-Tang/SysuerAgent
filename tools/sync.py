"""把源码侧的 Skill、脚本与 Agent 规则同步到 demo。"""

from __future__ import annotations

import filecmp
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_SKILL, DST_SKILL = ROOT / "skill", ROOT / "demo/.agents/skills/sysuer-assistant"
SRC_PKG, DST_PKG = ROOT / "script", DST_SKILL / "scripts"
SRC_AGENTS, DST_AGENTS = ROOT / "agents", ROOT / "demo"
SRC_KNOWLEDGE, DST_KNOWLEDGE = ROOT / "knowledge", ROOT / "demo/.agents/skills/sysuer-assistant/knowledge"


def mirror(src: Path, dst: Path, patterns: tuple[str, ...]) -> None:
    changed = []
    for pattern in patterns:
        for f in src.glob(pattern):
            if "__pycache__" in f.parts:
                continue
            rel = f.relative_to(src)
            target = dst / rel
            if not target.exists() or not filecmp.cmp(f, target, shallow=False):
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target)
                changed.append(str(rel))
    print(
        "synced:\n  " + "\n  ".join(sorted(changed)) if changed else "already in sync"
    )


if __name__ == "__main__":
    mirror(SRC_SKILL, DST_SKILL, ("SKILL.md", "references/*.md"))
    mirror(SRC_PKG, DST_SKILL, ("README.md",))
    mirror(
        SRC_PKG,
        DST_PKG,
        ("README.md", "pyproject.toml", "requirements.txt", "sysuer_assistant/**/*.py"),
    )
    mirror(SRC_AGENTS, DST_AGENTS, ("AGENTS.md",))
    mirror(SRC_KNOWLEDGE, DST_KNOWLEDGE, ("*.md",))

