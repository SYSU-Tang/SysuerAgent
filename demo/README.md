# sysuer-assistant Demo

面向中山大学学生的校园助手 Agent 的自包含 demo，结构：

```
demo/
├── AGENTS.md                       ← 面向终端用户的校园助手 Agent 系统提示词（放在 demo 根部）
├── README.md                       ← 本说明
└── .agents/skills/sysuer-assistant/
    ├── SKILL.md                    ← skill 入口（工作流程 + 参考查阅规则）
    ├── README.md                   ← 安装与使用指南
    ├── references/                 ← 14 个系统的业务参考（接口目录）
    ├── knowledge/                  ← 校园公开知识（官方公开信息 + 学生经验参考）
    └── scripts/                    ← 完整 Python 包（sysuer_assistant）
```

`references/` 是接口目录，用于确定调哪个接口、带什么参数；`knowledge/` 是校园公开知识，用于回答校历、转专业、办事流程这类没有接口可调的问题。两者不混用，后者也不能作为接口可用性的依据。

把 `demo\AGENTS.md` 作为 system prompt 交给任意能执行 PowerShell 的 Agent，即可开始使用面向终端用户的校园助手。
