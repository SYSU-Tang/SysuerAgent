# SysuerAgent

面向中山大学学生的校园助手 Agent：把 14 个校园系统的接口整理成该 Agent 可直接查阅的业务参考，补充无需登录即可获取的校园公开知识，并提供统一的会话与凭据管理模块，附带一个可直接运行的 demo。

## 解决什么问题

| 问题 | 本项目的做法 |
| --- | --- |
| 校园助手 Agent 知道用户要查什么，但不知道该调哪个接口 | `skill/references/` 按业务事项组织接口目录，给出方法、路径、请求参数与操作性质 |
| 校历、转专业、办事流程这类问题没有接口可调 | `knowledge/` 收录无需登录即可获取的公开信息与学生经验参考，与接口目录分开放置，互不混用 |
| 各系统登录方式不同，凭据容易散落或被写进日志 | `script/` 统一 CAS 登录、会话复用与凭据保管，密码只进系统凭据库 |
| 想验证校园助手 Agent 能否真的跑通 | `demo/` 是样例，含系统提示词、Skill 与 Python 包 |

## 目录结构

```
.
├── install.ps1                     ← Windows 安装脚本（PowerShell 5.1+）
├── install.sh                      ← macOS / Linux / WSL 安装脚本（POSIX sh）
├── agents/
│   └── AGENTS.md                   ← 面向终端用户的校园助手 Agent 系统提示词
├── skill/                          ← Skill 源（业务参考与工作流）
│   ├── SKILL.md                    ← 入口：工作流程、业务参考表、会话与认证
│   └── references/                 ← 14 份系统业务参考（接口目录，按事项组织）
├── knowledge/                      ← 校园公开知识（官方公开信息 + 学生经验参考）
│   ├── official.md                 ← 学校概况、校区与官方公开入口
│   ├── study.md                    ← 校历、转专业、辅修、奖助等学习相关
│   └── life.md                     ← 军训、宿舍、美食、交通等生活相关
├── script/                         ← 统一会话层（Python 包 sysuer_assistant）
│   ├── sysuer_assistant/           ← CLI、CAS 认证、会话与凭据存储、各系统适配器
│   │   └── targets/library.py      ← 图书馆检索匿名令牌生成（无需 CAS）
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── README.md                   ← 模块使用指南（命令、存储、安全边界）
├── tools/
│   └── sync.py                     ← 把 skill / knowledge / agents / script 源同步到 demo
├── pets/                           ← 鸭鸭形象素材（先知鸭、得意鸭、疑惑鸭等表情与立绘）
├── reports/                        ← 竞赛材料（原创承诺书、作品说明文档）
└── demo/                           ← Agent 样例
    ├── AGENTS.md                   ← 面向终端用户的校园助手 Agent 系统提示词（副本）
    ├── README.md
    └── .agents/skills/sysuer-assistant/
        ├── SKILL.md
        ├── references/             ← 业务参考（副本）
        ├── knowledge/              ← 校园公开知识（副本）
        └── scripts/                ← Python 模块（副本）
```

`agents/AGENTS.md` 是面向终端用户的校园助手 Agent 提示词源，`skill/` 是业务参考与工作流维护源，`knowledge/` 是校园公开知识维护源；`demo/` 内的对应文件是副本，改动源之后用 `python tools/sync.py` 同步到 demo。

## 安装到校园助手 Agent

仓库提供两个等价的安装脚本，按平台选一个，都在仓库根目录执行：

| 平台 | 脚本 | 命令 |
| --- | --- | --- |
| Windows | `install.ps1` | `powershell -ExecutionPolicy Bypass -File install.ps1` |
| macOS / Linux / WSL | `install.sh` | `sh install.sh` |

默认装到当前项目的 `.agents/skills/sysuer-assistant`，加 `-Global` / `--global` 则装到用户主目录下的同名目录，所有项目可用。

安装后的 Skill 以 `SKILL.md` front matter 中的 `name: sysuer-assistant` 标识；Agent 应按该名称定位，不要只凭目录显示名或其它 `SKILL.md` 猜测。

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -Global
```

```sh
sh install.sh --global
```

脚本依次做四件事：把 `SKILL.md`、业务参考、模块使用指南与 Python 包复制到目标目录；安装 `requirements.txt` 中的依赖（当前 Python 环境不允许写入时自动改建虚拟环境）；用 `--help` 与 `account list` 自检模块能否启动、凭据库后端是否可用；打印设置账号与登录的命令。

| PowerShell | sh | 作用 |
| --- | --- | --- |
| `-Target <目录>` | `--target <目录>` | 指定安装目录，默认为当前项目下的 skills 目录 |
| `-Global` | `--global` | 安装到用户主目录下的 skills 目录 |
| `-Python <命令>` | `--python <命令>` | 指定 Python 解释器，需 3.11+，默认自动选择 |
| `-NoDeps` | `--no-deps` | 跳过依赖安装 |
| `-NoCheck` | `--no-check` | 跳过安装后的自检 |
| `-WithPrompt <文件>` | `--with-prompt <文件>` | 同时把面向终端用户的校园助手 Agent 提示词复制为指定文件 |
| `-Force` | `--force` | 目标目录已有其他内容时强制覆盖 |

重复执行会更新已安装的 Skill，虚拟环境与已保存的账号不受影响。

Windows 版在选择解释器时额外排除了 free-threaded 构建（如 `python3.14t`）：该构建下导入本模块会直接崩溃，脚本会跳过它并在只能找到这类构建时报错说明原因。


## 快速开始

要求 Python 3.11+。密码存放在系统加密凭据库：Windows 凭据管理器、macOS 钥匙串或 Linux 的 Secret Service / KWallet，由 keyring 自动选择对应平台后端，拒绝明文降级。

```powershell
cd script
python -m pip install -r requirements.txt

# 首次使用：检查 Python、依赖、凭据后端与账号
python -m sysuer_assistant doctor

# 首次设置账号：交互输入密码，不回显，只写入系统凭据库
python -m sysuer_assistant account set --netid <NetID>

# 取得目标系统会话（优先复用有效缓存）
python -m sysuer_assistant login jwxt

# 只检查会话，不重新登录
python -m sysuer_assistant status jwxt
```

要直接试用面向终端用户的校园助手 Agent，把 `demo/AGENTS.md` 作为系统提示词交给能执行 PowerShell 的 Agent，命令在 `demo/.agents/skills/sysuer-assistant/scripts` 下执行。

## 覆盖的系统

| 系统 | 业务参考 | 登录目标 | 主要业务 |
| --- | --- | --- | --- |
| 教务 | `references/jwxt.md` | `jwxt` | 课表、成绩与排名、考试、选课、学籍、培养方案、毕业要求、通知 |
| 校园门户 | `references/portal.md` | `portal` | 日程与冲突、校历假期、新闻消息、校车天气与借阅卡片、服务大厅、待办 |
| 在线教学平台 | `references/lms.md` | `lms` | 课程与内容、作业与提交状态、日历待办、消息、网络课堂、数据统计 |
| 体育场馆 | `references/gym.md` | `gym` | 场馆与场地、费用规则、可预约时段、本人预约与候补 |
| 课程考核 | `references/khxt.md` | `khxt` | 应用入口、通知与指南、本人考试成绩 |
| 逸讯资讯 | `references/news.md` | `news` | 栏目内容、全站搜索、AI 问答、订阅与收藏 |
| 网费 | `references/netpay.md` | `netpay` | 网络服务与期限费用、服务状态、本人订单 |
| 缴费大厅 | `references/pay.md` | `pay` | 待缴与选交费用、交费与付款退费记录、凭据 PDF |
| 体测与游泳 | `references/tice.md` | `tice` | 体测成绩、游泳达标、课外积分 |
| 学工 | `references/xgxt.md` | `xgxt` | 待办与办理、奖助学金、勤工助学、宿舍、贷款、假期、第二课堂 |
| 综合能源 | `references/zhny.md` | `zhny` | 水电账单与用量、余额与交易明细、通知 |
| 评教 | `references/pjxt.md` | `pjxt` | 评价任务、被评课程、问卷题目与作答、保存与提交 |
| 电子证明 | `references/ecert.md` | `ecert` | 电子成绩单、电子证明、在学证明、各类证明文件的查询与申请 |
| 图书馆检索 | `references/library.md` | 匿名令牌 | 高级检索、文献详情与相关文献、同义词扩展、第三方数据库检索 |

模块另外支持 `login`（纯 CAS 会话）、`ketangpie`（课堂派）、`xinfang`（信访平台）等登录目标，暂无对应业务参考文档。

`knowledge/` 下三份文件是校园公开知识，随 Skill 一并安装：`official.md` 收录学校概况、校区地址与官方公开入口，`study.md` 收录校历、转专业、辅修与奖助等学习相关事项，`life.md` 收录军训、宿舍、餐饮与交通等生活相关事项。它只用于背景信息与办事入口说明，不是接口目录，也不能作为接口可用性的依据；其中标注【经验参考】的内容来自学生分享，不是官方规定，涉及时间、条件与流程时以学校最新通知为准。

**接口目录是知识索引，不等于调用能力**：实际能否调用取决于当前校园助手 Agent 的工具、账号权限与服务状态。参考文档中标注「未验证」的写入操作不得当作可用能力。

## 会话与凭据

| 用途 | 命令 |
| --- | --- |
| 设置账号 | `python -m sysuer_assistant account set --netid <NetID>` |
| 首次自检 | `python -m sysuer_assistant doctor` |
| 查看账号 | `python -m sysuer_assistant account list` |
| 取得会话 | `python -m sysuer_assistant login <目标>` |
| 只探测不登录 | `python -m sysuer_assistant status <目标>` |
| 清除会话缓存 | `python -m sysuer_assistant logout <目标>` 或 `logout all` |
| 取目标令牌 | `python -m sysuer_assistant token get <目标>` |
| 取 CAS 票据 | `python -m sysuer_assistant ticket new --service <服务地址>` |
| 生成图书馆令牌 | `python -m sysuer_assistant token get library`（匿名签发，约两小时有效） |
| 查接口 | `python -m sysuer_assistant api <目标> "<路径>"` |

常用选项：`--webvpn`（校外访问）、`--force`（忽略缓存重登）、`--captcha <验证码>`、`--profile <名称>`（多账号，放在子命令前）、`--home <路径>`（换数据目录）。

- `login` 优先复用有效缓存，返回 `action` 为 `cached` 表示未重新登录；`status` 不会触发登录。
- 需要验证码时命令以退出码 2 返回，由用户提供后用 `--captcha` 重试；不识别、不绕过验证码。
- 支持令牌观测的目标：`pay`、`zhny`、`news`、`lms`、`xgxt`、`gym`、`ecert`、`library`。令牌只存在于当前进程，不落盘。
- 图书馆检索不走 CAS 与账号体系：`python -m sysuer_assistant token get library` 匿名签发 Bearer 令牌，过期重新签发。
- 查接口用 `api` 子命令：复用已有会话，按目标自动补齐 Cookie、令牌与请求头，不必手工拼 curl。
  GET 参数放 `--query`，JSON 请求体用 `--json -` 从 stdin 读；非 GET 请求必须声明性质：
  只读查询加 `--read-only`，写操作加 `--confirm`。完整选项见 [script/README.md](script/README.md)。

数据存放：

| 内容 | 位置 | 保护 |
| --- | --- | --- |
| 密码 | 系统加密凭据库（Windows 凭据管理器 / macOS 钥匙串 / Linux Secret Service、KWallet），服务名 `SysuAssistant/<profile>` | 系统加密 |
| 配置与 Cookie 缓存 | `%LOCALAPPDATA%\SysuAssistant\` | 目录权限收紧 |

缓存按账号、目标服务、直连/WebVPN 分桶，互不串用；可用 `SYSUER_ASSISTANT_HOME` 覆盖数据目录。完整命令、错误码与环境变量见 [script/README.md](script/README.md)。

## 安全边界

- 默认只做只读查询；缴费、预约、选退课、提交申请、修改资料等写入操作须先说明后果并取得用户明确确认。
- 密码只进系统凭据库，不进命令行参数、配置、日志与异常信息。
- 会话 Cookie 与令牌默认不输出；仅在调试或交付给其它工具时显式加 `--show-cookies` / `--show`。
- 个人数据按需最小化：只取完成请求所需字段，只回答用户所问内容，不扩展输出他人信息。
- 用户、房间、申请等标识只能来自当前授权上下文或本人列表。
- 默认校验 TLS 证书，服务地址限定 HTTPS 与既有校园域名。

## 已知限制

- WebVPN 模式尚未完整联网验证。
- 部分系统的令牌仅在单次进程内有效，跨进程需重新登录。
- 参考文档中未执行的写入接口、参数或响应未确认的条目均已如实标注。
- 凭据后端限定系统加密凭据库（Windows 凭据管理器 / macOS 钥匙串 / Linux Secret Service、KWallet），chainer / fail / null 等其它后端会被拒绝，不降级为明文存储。

## 宠物：先知鸭

形象素材在 `pets/`（先知鸭、得意鸭、疑惑鸭、悠闲鸭、可爱鸭、知道鸭、喊话鸭的表情与立绘）。其中**先知鸭**支持在线收养：打开 [收养链接](https://chatgpt.com/sharepet_6b155b15670c8191a49f2895af43c387) 即可收养一只先知鸭。

## 文档维护约定

`skill/` 与 `agents/AGENTS.md` 面向使用校园助手的终端用户，撰写时遵循：

- 不加入开发、调试、测试过程与测试时间。
- 不写入个人隐私信息；参数只写语义名、含义与必填性，取值来自页面配置的字段不写具体值。
- 不使用绝对路径，不描述具体机器环境。
- 接口路径与参数须有来源依据，未确认的照实标注，不推测、不编造。
- 只读查询与写入操作分列，写入操作标注验证状态。
