# sysu-study-assistant Demo

中山大学教务/门户助手 agent 的自包含 demo，结构：

```
demo/
├── AGENTS.md                       ← agent 系统提示词（放在 demo 根部）
└── .agents/skills/sysu-study-assistant/
    ├── SKILL.md                    ← skill 入口（固定流程 + 请求规范）
    ├── README.md                   ← 安装与使用指南
    ├── references/                 ← jwxt-api.md + jwxt-verification.json、
    │                                 netpay.md + netpay-verification.json、
    │                                 news.md + news-verification.json
    ├── docs/                       ← jwxt.md、portal.md
    └── scripts/                    ← 完整 Python 包（sysu_assistant）
```

## 运行

```powershell
cd demo\.agents\skills\sysu-study-assistant\scripts
py -3.14 -m pip install -r requirements.txt
py -3.14 -m sysu_assistant account set --netid <学号>   # 首次，密码存 Windows 凭据管理器
py -3.14 -m sysu_assistant login jwxt --show-cookies
```

把 `demo\AGENTS.md` 作为 system prompt 交给任意能执行 PowerShell 的 agent 即可开始查询。
