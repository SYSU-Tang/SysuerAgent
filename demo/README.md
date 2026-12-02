# sysuer-assistant Demo

中山大学校园助手 agent 的自包含 demo，结构：

```
demo/
├── AGENTS.md                       ← agent 系统提示词（放在 demo 根部）
└── .agents/skills/sysuer-assistant/
    ├── SKILL.md                    ← skill 入口（工作流程 + 参考查阅规则）
    ├── README.md                   ← 安装与使用指南
    ├── references/                 ← 11 份业务参考（jwxt/portal/lms/gym/khxt/news/
    │                                 netpay/pay/tice/xgxt/zhny）
    └── scripts/                    ← 完整 Python 包（sysuer_assistant）
```

## 运行

```powershell
cd demo\.agents\skills\sysuer-assistant\scripts
python -m pip install -r requirements.txt
python -m sysuer_assistant account set --netid <学号>   # 首次，密码存系统加密凭据库（Windows 凭据管理器 / macOS 钥匙串 / Linux Secret Service、KWallet）
python -m sysuer_assistant login jwxt --show-cookies
```

把 `demo\AGENTS.md` 作为 system prompt 交给任意能执行 PowerShell 的 agent 即可开始查询。
