# sysuer-assistant Demo

面向中山大学学生的校园助手 Agent 的自包含 demo，结构：

```
demo/
├── AGENTS.md                       ← 面向终端用户的校园助手 Agent 系统提示词（放在 demo 根部）
└── .agents/skills/sysuer-assistant/
    ├── SKILL.md                    ← skill 入口（工作流程 + 参考查阅规则）
    ├── README.md                   ← 安装与使用指南
    ├── references/                 ← 14 个系统的业务参考，另含校园公开知识
    └── scripts/                    ← 完整 Python 包（sysuer_assistant）
```

## 运行

```powershell
cd demo\.agents\skills\sysuer-assistant\scripts
python -m pip install -r requirements.txt
python -m sysuer_assistant doctor                      # 首次检查 Python、依赖、凭据后端与账号
python -m sysuer_assistant account set --netid <学号>   # 首次，密码存系统加密凭据库（Windows 凭据管理器 / macOS 钥匙串 / Linux Secret Service、KWallet）
python -m sysuer_assistant login jwxt
```

把 `demo\AGENTS.md` 作为 system prompt 交给任意能执行 PowerShell 的 Agent，即可开始使用面向终端用户的校园助手。
