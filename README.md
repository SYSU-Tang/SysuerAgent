<p align="center">
<img src="pets/先知鸭.png" alt="SysuerAgent" width="200" height="200">
</p>

<h1 align="center">SysuerAgent</h1>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-lightgrey" alt="macOS, Windows, and Linux">
</p>

<p align="center">
  <a href="#安装">安装</a>
  <a href="#快速开始">快速开始</a>
  <a href="#宠物">领养鸭鸭</a>
</p>

面向中山大学学生的校园助手 Agent：把 14 个校园系统的接口整理成该 Agent 可直接查阅的业务参考，补充无需登录即可获取的校园公开知识，并提供统一的会话与凭据管理模块，附带一个可直接运行的 demo。

## 解决什么问题

| 问题 | 本项目的做法 |
| --- | --- |
| 校园助手 Agent 知道用户要查什么，但不知道该调哪个接口 | `skill/references/` 按业务事项组织接口目录，给出方法、路径、请求参数与操作性质 |
| 校历、转专业、办事流程这类问题没有接口可调 | `knowledge/` 收录无需登录即可获取的公开信息与学生经验参考，与接口目录分开放置，互不混用 |
| 各系统登录方式不同，凭据容易散落或被写进日志 | `script/` 统一 CAS 登录、会话复用与凭据保管，密码只进系统凭据库 |
| 想验证校园助手 Agent 能否真的跑通 | `demo/` 是样例，含系统提示词、Skill 与 Python 包 |

## 安装

1. 克隆仓库到本地（要求系统安装 Git）：

```bash
git clone https://github.com/yourusername/SysuerSkills.git
cd SysuerSkills
```

或直接下载压缩包解压到项目目录：

2. 在仓库根目录按平台执行安装脚本：

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File install.ps1
```

```sh
# macOS / Linux / WSL
sh install.sh
```

默认装到当前项目的 `.agents/skills/sysuer-assistant`，加 `-Global` / `--global` 则装到用户主目录下的同名目录，所有项目可用：

```powershell
# Windows（全局安装）
powershell -ExecutionPolicy Bypass -File install.ps1 -Global
```

```sh
# macOS / Linux / WSL（全局安装）
sh install.sh --global
```

### 安装选项

| PowerShell | sh | 作用 |
| --- | --- | --- |
| `-Target <目录>` | `--target <目录>` | 指定安装目录，默认为当前项目下的 skills 目录 |
| `-Global` | `--global` | 安装到用户主目录下的 skills 目录 |
| `-Python <命令>` | `--python <命令>` | 指定 Python 解释器，需 3.11+，默认自动选择 |
| `-NoDeps` | `--no-deps` | 跳过依赖安装 |
| `-NoCheck` | `--no-check` | 跳过安装后的 doctor 自检 |
| `-WithPrompt <文件>` | `--with-prompt <文件>` | 同时把面向终端用户的校园助手 Agent 提示词复制为指定文件 |
| `-Force` | `--force` | 目标目录已有其他内容时强制覆盖 |

> 重复执行会更新已安装的 Skill，虚拟环境与已保存的账号不受影响。

安装最后会自动运行 `doctor`，检查 Python 版本、依赖、数据目录权限、凭据库后端与账号状态：

- `ready: true` —— 环境就绪，按输出的下一步设置账号即可。
- `ready: false` —— 安装以非零退出码结束，按输出中的 `next_steps` 处理后重跑安装。
- 同时指定了 `-NoDeps` / `--no-deps` 时，未就绪只作警告（依赖由用户自行安装）。

跳过自检加 `-NoCheck` / `--no-check`；安装后也可随时手动运行：

```sh
python -m sysuer_assistant doctor
```

## 卸载

在仓库根目录执行卸载脚本，默认只删除 Skill 目录，**账号凭据与数据目录会保留**：

```sh
# macOS / Linux / WSL
sh uninstall.sh
```

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File uninstall.ps1
```

如需连账号与数据一起清除：

```sh
# macOS / Linux / WSL
sh uninstall.sh --purge
```

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File uninstall.ps1 -Purge
```

### 卸载选项

| PowerShell | sh | 作用 |
| --- | --- | --- |
| `-Target <目录>` | `--target <目录>` | 指定要卸载的目录，默认为当前项目下的 skills 目录 |
| `-Global` | `--global` | 卸载用户主目录下的 skills 目录 |
| `-WithPrompt <文件>` | `--with-prompt <文件>` | 同时删除 `install` 时 `--with-prompt` 复制出的提示词文件 |
| `-Purge` | `--purge` | 删除系统凭据库中的账号与用户数据目录 |
| `-KeepData` | `--keep-data` | 与 `-Purge` 连用，只删凭据、保留数据目录 |
| `-Force` | `--force` | 目录存在但内容不属于本 Skill 时仍执行删除 |

卸载行为说明：

- 删除前会校验目标目录的 `SKILL.md` 归属，不属于本 Skill 的目录默认拒绝删除，避免误删其他 Skill。
- `--purge` 会先删除凭据再删除目录（凭据清理依赖模块代码，顺序反了就清不掉），逐个 profile 调用 `account delete`。
- 数据目录按模块的解析顺序查找：`SYSUER_ASSISTANT_HOME` → `%LOCALAPPDATA%\SysuAssistant` → `$XDG_DATA_HOME/SysuAssistant` → `~/.local/share/SysuAssistant`。
- 卸载后仓库本身不受影响；重新安装直接再跑一次 `install.sh` 即可。


> 卸载

## 快速开始

1. 将本项目的 demo 文件夹作为工作目录打开任一智能体，或者在任意项目中将 `agents/AGENTS.md` 作为项目指令并引用该 Skill对话；
2. 按智能体提示设置 NetID，密码经交互方式写入系统加密凭据库；
3. 与智能体对话即可体验课表、成绩、账单等各项功能；
4. 按需可以在 Codex 中领养先知鸭宠物，领养方式见下节。

## 宠物

<p align="center">
<img src="pets/先知鸭宠物.png" alt="先知鸭宠物" >
</p>

校园助手 Agent 的形象是**先知鸭**，形象素材在 `pets/`（先知鸭、得意鸭、疑惑鸭、悠闲鸭、可爱鸭、知道鸭、喊话鸭的表情与立绘）。目前支持在Codex上在线收养：打开 [收养链接](https://chatgpt.com/sharepet_6b155b15670c8191a49f2895af43c387) 即可收养一只鸭鸭。

## 目录结构

```
.
├── install.ps1                     ← Windows 安装脚本（PowerShell 5.1+）
├── install.sh                      ← macOS / Linux / WSL 安装脚本（POSIX sh）
├── uninstall.sh                    ← macOS / Linux / WSL 卸载脚本
├── uninstall.ps1                   ← Windows 卸载脚本（PowerShell 5.1+）
├── agents/
│   └── AGENTS.md                   ← SysuerAgent 系统提示词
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
    ├── AGENTS.md                   ← SysuerAgent 系统提示词
    ├── README.md
    └── .agents/skills/sysuer-assistant/
        ├── SKILL.md
        ├── references/             ← 业务参考
        ├── knowledge/              ← 校园公开知识
        └── scripts/                ← Python 模块
```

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
| 体测系统 | `references/tice.md` | `tice` | 体测成绩、游泳达标、体育积分 |
| 学工 | `references/xgxt.md` | `xgxt` | 待办与办理、奖助学金、勤工助学、宿舍、贷款、假期、第二课堂 |
| 综合能源 | `references/zhny.md` | `zhny` | 水电账单与用量、余额与交易明细、通知 |
| 评教 | `references/pjxt.md` | `pjxt` | 评价任务、被评课程、问卷题目与作答、保存与提交 |
| 电子证明 | `references/ecert.md` | `ecert` | 电子成绩单、电子证明、在学证明、各类证明文件的查询与申请 |
| 图书馆检索 | `references/library.md` | 匿名令牌 | 高级检索、文献详情与相关文献、同义词扩展、第三方数据库检索 |

模块另外支持 `login`（纯 CAS 会话）、`ketangpie`（课堂派）、`xinfang`（信访平台）等登录目标，暂无对应业务参考文档。

> **接口目录是知识索引，不等于调用能力**：实际能否调用取决于当前 SysuerAgent 的工具、账号权限与服务状态。

## 中大公开知识库

`knowledge/` 下三份文件是中大公开知识库，随 Skill 一并安装：

| 知识文件 | 内容 |
| --- | --- |
| `official.md` | 学校概况与校训、三校区五校园与地址、学生规模、官方公开入口速查 |
| `study.md` | 校历与关键时间节点、场馆与自习、转专业与二次遴选、辅修与微专业、境外交流、选课与学分、奖助体系 |
| `life.md` | 军训与新生、宿舍与生活服务、美食与饭堂、娱乐与打卡、各校区周边商圈、校区间交通 |

> 它只用于背景信息与办事入口说明，不是接口目录，也不能作为接口可用性的依据；其中标注【经验参考】的内容来自学生分享，不是官方规定，涉及时间、条件与流程时以学校最新通知为准。

## 会话与凭据

在安装后的 Skill 的 `scripts/` 目录下执行，要求在 Python 3.11+ 环境下运行：

| 用途 | 命令 |
| --- | --- |
| 首次自检 | `python -m sysuer_assistant doctor` |
| 设置账号 | `python -m sysuer_assistant account set --netid <NetID>` |
| 查看账号 | `python -m sysuer_assistant account list` |
| 取得会话 | `python -m sysuer_assistant login <目标>` |
| 只探测不登录 | `python -m sysuer_assistant status <目标>` |
| 清除会话缓存 | `python -m sysuer_assistant logout <目标>` 或 `logout all` |
| 取目标令牌 | `python -m sysuer_assistant token get <目标>` |
| 取 CAS 票据 | `python -m sysuer_assistant ticket new --service <服务地址>` |
| 查接口 | `python -m sysuer_assistant api <目标> "<路径>"` |

常用选项：`--webvpn`（校园网外访问）、`--force`（忽略缓存重登）、`--captcha <验证码>`、`--profile <名称>`（多账号，放在子命令前）、`--home <路径>`（换数据目录）。

- `login` 优先复用有效缓存，返回 `action` 为 `cached` 表示未重新登录；`status` 不会触发登录。
- 校外（无校园网）必须加 `--webvpn`：直连被校外网关拦截时会报 `NEEDS_WEBVPN` 并提示加 `--webvpn` 重试。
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

> 缓存按账号、目标服务、直连/WebVPN 分桶，互不串用；可用 `SYSUER_ASSISTANT_HOME` 覆盖数据目录。完整命令、错误码与环境变量见 [script/README.md](script/README.md)。

## 安全边界

- 默认只做只读查询；缴费、预约、选退课、提交申请、修改资料等写入操作须先说明后果并取得用户明确确认。
- 密码只进系统凭据库，不进命令行参数、配置、日志与异常信息。
- 会话 Cookie 与令牌默认不输出；仅在调试或交付给其它工具时显式加 `--show-cookies` / `--show`。
- 个人数据按需最小化：只取完成请求所需字段，只回答用户所问内容，不扩展输出他人信息。
- 用户、房间、申请等标识只能来自当前授权上下文或本人列表。
- 默认校验 TLS 证书，服务地址限定 HTTPS 与既有校园域名。

## 已知限制

- WebVPN 模式尚未完整联网验证，可能存在 BUG。
- 部分系统的令牌仅在单次进程内有效，跨进程需重新登录。
- 参考文档中未执行的写入接口、参数或响应未确认的条目均已如实标注。
- 凭据后端限定系统加密凭据库（Windows 凭据管理器 / macOS 钥匙串 / Linux Secret Service、KWallet），chainer / fail / null 等其它后端会被拒绝，不降级为明文存储。

## 文档维护约定

`skill/`、`knowledge/` 与 `agents/AGENTS.md` 面向使用校园助手的终端用户，撰写时遵循：

- 不加入开发、调试、测试过程与测试时间。
- 不写入个人隐私信息；参数只写语义名、含义与必填性，取值来自页面配置的字段不写具体值。
- 不使用绝对路径，不描述具体机器环境。
- 接口路径与参数须有来源依据，未确认的照实标注，不推测、不编造。
- 只读查询与写入操作分列，写入操作标注验证状态。

## 致谢

感谢以下开源项目与资料：

- [SYSU-Anything](https://github.com/qybaihe/SYSU-Anything)
- [Sysuer](https://github.com/SYSU-Tang/Sysuer)
- [SysuGuide](https://sysuguide.cn/)
- [康乐园生存导航 2026](https://blog.fffcx.com/project/kangleyuan-2026/#digital)

## 开源许可

该项目基于 [MIT License](LICENSE) 开源，欢迎同学贡献代码、文档、测试与反馈。
