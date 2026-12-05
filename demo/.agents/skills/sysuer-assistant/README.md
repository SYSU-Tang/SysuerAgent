# sysuer_assistant 使用指南

中山大学学习与生活助手的统一会话层：一次登录，教务、门户和其他校园系统共用一套凭据与 Cookie 管理。

**它解决什么问题**

- `status` 只探测已有会话，不会触发登录；`login` 优先复用有效缓存。
- 密码不放在明文文件或命令行参数里，只存系统加密凭据库（Windows 凭据管理器 / macOS 钥匙串 / Linux Secret Service、KWallet）。
- Cookie 按账号、目标服务、直连/WebVPN 分桶持久化，进程重启后不用重登。
- 只有目标服务的只读接口确认会话有效，才返回成功并落盘——CAS 中间态不算登录成功。

**目录约定**：以下命令都在 `scripts` 下执行（源码仓库中对应 `script/`）。使用 `python`（需 3.11+）；首次先执行 `python -m pip install -r requirements.txt` 装齐依赖。

---

## 1. 安装

要求 Python 3.11+：

```powershell
cd scripts
python -m pip install -r requirements.txt
```

依赖：`requests`、`cryptography`、`truststore`、`keyring`。

首次自检（不需要账号，不会登录或发起校园请求，也不会输出凭据值）：

```powershell
python -m sysuer_assistant doctor
```

`doctor` 返回 `ready`、`checks` 与 `next_steps`：`ready` 为 `true` 才继续登录；为 `false` 时按 `next_steps` 处理。`checks` 覆盖 Python 版本、依赖、系统凭据库后端、账号配置和数据目录权限。`account list` 的 `backend` 字段应为对应平台的系统凭据库后端，如 Windows 上的 `keyring.backends.Windows.WinVaultKeyring`、macOS 上的 `keyring.backends.macOS.Keyring`、Linux 上的 `keyring.backends.SecretService.Keyring`。

账号检查中，`configured` 表示配置里是否存在 profile，`password_stored` 表示能否从系统凭据库读取密码，`source` 表示本次可用凭据来自 `store` 还是 `env`。`credential_error` / `credential_unreadable` 表示凭据库读取失败，不能据此判断密码未设置。若 `data_dir.redirected` 为 `true`，说明当前进程的 `LOCALAPPDATA` 与普通用户目录不同，`doctor` 只检查了隔离目录；应在普通终端重试，或用 `--home` 指向实际数据目录。

## 2. 设置账号

```powershell
python -m sysuer_assistant account set --netid <学号>
```

回车后按提示输入密码（不回显）。成功后返回：

```json
{"ok": true, "action": "account_set", "profile": "default", "netid": "20****01", "backend": "keyring.backends.Windows.WinVaultKeyring", "acl_ok": true}   # Windows；macOS/Linux 上 backend 为对应平台后端
```

其他账号操作：

| 命令 | 作用 |
| --- | --- |
| `account list` | 列出 profile，NetID 脱敏显示 |
| `account test` | 检查能否从凭据库取回密码，不输出密码 |
| `account delete` | 删除该 profile 的密码与配置 |
| `account set --netid <新学号>` | 覆盖/改密，重复执行即可 |

多账号：`--profile` 是全局参数，放在子命令**前面**：

```powershell
python -m sysuer_assistant --profile second account set --netid <另一个学号>
python -m sysuer_assistant --profile second login jwxt
```

第一个创建的 profile 自动成为默认；之后 `login/status` 不带 `--profile` 就用默认账号。

## 3. 登录与查询

### 3.1 登录

```powershell
python -m sysuer_assistant login jwxt            # 校内直连
python -m sysuer_assistant login jwxt --webvpn   # 校外 WebVPN
python -m sysuer_assistant login portal
```

行为规则：

- 缓存仍有效 → 直接返回 `"action": "cached"`，不发 CAS 请求。
- 缓存失效或不存在 → 读取凭据登录，远端验证通过后写缓存，返回 `"action": "login"`。
- `--force` → 跳过缓存强制重新认证。
- CAS 要验证码 → 退出码 2，加 `--captcha <验证码>` 重试；验证码只能人工提供。

### 3.2 检查会话

```powershell
python -m sysuer_assistant status jwxt             # 验证远端有效性
python -m sysuer_assistant status jwxt --no-remote # 只看本地缓存
```

`status` **不会触发登录**。无缓存返回 `SESSION_MISSING`，远端失效返回 `SESSION_EXPIRED` 并清掉该缓存。

### 3.3 查接口（推荐：`api` 子命令）

`api` 直接用已建立的会话发请求，代替手工拼 curl：Cookie 与令牌自动补齐，
不必导出凭据、不必写临时 JSON 文件、不受 PowerShell 引号处理影响。

```powershell
# GET：参数只能放 --query（对应 curl 的查询串）
python -m sysuer_assistant api jwxt "/jwxt/base-info/acadyearterm/showNewAcadlist"

# POST JSON：--json - 从 stdin 读，不要写临时文件
'{"pageNo":1,"pageSize":10}' | python -m sysuer_assistant api `
  jwxt "/jwxt/schedule/agg/schoolOpeningCoursesSchedule/querySchoolOpeningCourses" `
  --method POST --read-only --json -

# 传完整校园地址时 target 可省略，按地址主机推断
python -m sysuer_assistant api "https://jwxt.sysu.edu.cn/jwxt/base-info/acadyearterm/showNewAcadlist"
```

常用选项：

| 选项 | 作用 |
| --- | --- |
| `target` | 目标子系统；传完整地址时可省略，从地址主机推断 |
| `--method` | HTTP 方法，默认 `GET` |
| `--query K=V` | 查询参数，可重复 |
| `--json -` / `--json-file` | JSON 请求体（`-` 表示 stdin） |
| `--form` / `--form-file` | form-urlencoded 请求体 |
| `--data` / `--data-file` | 原样发送的请求体（`-` 表示 stdin），不解析 |
| `--content-type` | 请求体类型，如 `application/xml`；缺省由请求体来源决定 |
| `--header "名称: 值"` | 额外请求头，可重复 |
| `--read-only` | 声明本次 POST 是只读查询 |
| `--confirm` | 声明已取得用户确认的写操作 |
| `--dry-run` | 只输出将要发送的请求，不登录不发请求 |
| `--no-login` | 只用已有会话，缺失即报错 |
| `--select <字段>` | 只回显 JSON 顶层字段，逗号分隔 |
| `--summary` | 不返回完整数据，只返回结构、字段名与数量摘要 |
| `--output <文件>` | 把响应体原样写入文件（如导出 PDF） |

规则：

- **操作性质看语义不看方法**：`pay`、`netpay`、`library` 的只读查询也是 POST。
  POST/PUT/PATCH/DELETE 必须显式加 `--read-only` 或 `--confirm`，两者互斥。
- `--header` 不能指定 `Cookie`、`Authorization`、`X-Authorization`、`token`、
  `User-Agent`：这些由会话层按目标生成，手工覆盖会与自动鉴权冲突。
- 只允许 `https://*.sysu.edu.cn`；`path` 既可写相对路径（按目标基址补全，
  此种写法必须给出 `target`），也可写完整校园地址。
- 传完整地址时 `target` 可省略，按地址主机推断（含校外 `*-443.webvpn` 主机，
  同时推断为校外会话）；无法识别的主机报 `UNKNOWN_TARGET`，需显式指定。
- `target` 与完整地址同时给出且主机不一致时，会话用 `target`，请求头用地址主机；
  结果里的 `placement` 字段标明实际采用了哪个子系统的配置。
- 写完整地址时，`Referer` 与鉴权头位置按**地址主机**选择：地址落在别的子系统
  （如 `news` 的 `iportal`）就用该子系统的配置；令牌仍只取自当前目标的会话，
  不跨子系统发送。结果里的 `placement` 字段标明实际采用了哪个子系统的配置。
- 请求体类型不受限于 JSON 与表单：`--data` 配合 `--content-type` 可发送 XML、
  纯文本等任意类型，内容按 UTF-8 原样发送，不做编码猜测。
- 各目标的鉴权放置与路径基址取自 `references/<目标>.md` 的「请求头与 Cookie」
  一节；参考文档变更时 `AUTH_PLACEMENTS` 需同步。
- 输出为 JSON，凭据值与敏感查询参数一律以 `***` 回显；超长 JSON 不截断成不可解析文本，改为返回结构摘要并标注 `truncated`。
- `outcome` 给出统一结果状态：`ok`、`empty`、`no_permission`、`session_expired`、`not_verified`、`unavailable`、`failed`。HTTP 200 但业务码失败时，`ok` 为 `false`。
- 列表响应尽量给出 `total` 与 `returned`；需要限制字段时用 `--select`，需要只看规模时用 `--summary`。
- 非文本响应（PDF、ZIP 等）不回显正文；用 `--output` 保存后按文件类型处理。

仍需要原始 Cookie 时（如交给其它工具），才用 `--show-cookies`：

```powershell
$s = python -m sysuer_assistant login jwxt --show-cookies | ConvertFrom-Json
$cookie = "LYSESSIONID=$($s.cookies.LYSESSIONID)"
```

用 curl 手工请求时的注意事项：教务只需要 `LYSESSIONID`；不要用 `Invoke-RestMethod`
（校园 WAF 会 401）；代理无法转发 `*.sysu.edu.cn` 时加 `--noproxy '*'`；
POST 用 `--data-binary "@文件"`。

### 3.4 退出登录

```powershell
python -m sysuer_assistant logout jwxt    # 只清教务缓存
python -m sysuer_assistant logout all     # 清当前 profile 全部缓存
```

只删本地 Cookie 缓存，不动凭据库里的密码。

### 3.5 管理ticket与令牌（auth/ticket）

对应 Android 端 LoginManager.kt 的授权体系：Cookie 会话由 login/status 管理；
CAS 一次性 ticket 与各系统的 Authorization/Token 由独立命令管理，只存在于
本次进程，不落盘。

```powershell
# 用当前 CAS 会话换一个一次性 ticket（只提取、不消费）
python -m sysuer_assistant ticket new --service "https://jwxt.sysu.edu.cn/jwxt/api/sso/cas/login?pattern=student-login"

# 列出支持令牌观测的目标
python -m sysuer_assistant token list        # pay / zhny / news / gym / lms / xgxt / ecert / library

# 登录目标系统并返回它签发的令牌（默认脱敏）
python -m sysuer_assistant token get pay     # 缴费平台 Token（经 ticket）
python -m sysuer_assistant token get news    # 资讯门户 Authorization
python -m sysuer_assistant token get lms     # LMS sesskey

# 需要完整值时（输出到 stdout，自行重定向保存）
python -m sysuer_assistant token get pay --show

# 图书馆检索：匿名签发 Bearer 令牌（不走 CAS，无需账号）
python -m sysuer_assistant token get library
```

规则：

- ticket 是一次性的：签发后带它访问 service 即作废；`ticket new` 只提取不消费，
  方便把它交给别的调用方。
- `token get` 内部会先完成 CAS 会话，再按目标执行 LoginManager.kt 同款流程
  （ticket → 令牌接口），令牌只在 stdout 出现，不写任何文件。
- 图书馆检索不走 CAS：`python -m sysuer_assistant token get library` 匿名签发 Bearer 令牌，过期重新签发。

## 4. 支持的目标

| 目标 | 说明 | WebVPN |
| --- | --- | --- |
| `jwxt` | 教务系统 | ✅ |
| `portal` | 校园门户 | — |
| `pay` | 缴费平台 | — |
| `gym` | 体育系统 | ✅ |
| `news` | 资讯门户 | ✅ |
| `netpay` | 网费缴纳 | — |
| `xgxt` | 学工系统 | ✅ |
| `tice` | 体测系统 | ✅ |
| `pjxt` | 评教系统 | ✅ |
| `zhny` | 综合能源系统 | — |
| `lms` | 在线教学平台 | — |
| `xinfang` | 信访平台 | ✅ |
| `khxt` | 课程考核管理系统（讯飞 AI 考，查分/成绩） | — |
| `ecert` | 电子证明平台（成绩单与各类电子证明） | — |
| `library` | 图书馆检索（匿名令牌，不走 CAS） | — |
| `login` | 仅建立 CAS 会话 | — |
| `ketangpie` | 课堂派（独立登录，不走 CAS） | — |

`khxt` 与其他目标不同：它不用学校 CAS 直接鉴权，而是四段式登录（学校 CAS →
校园账号桥接下发讯飞平台凭据 → 讯飞 iplat CAS → 预热业务接口取得会话 Cookie）。
整条链路由适配器内部完成，用法与其他目标一致：`login khxt` / `status khxt`。

## 5. 输出与退出码

所有命令输出单行 JSON。关键字段：

| 字段 | 含义 |
| --- | --- |
| `ok` | 是否成功 |
| `ready` | 仅 `doctor`：环境与账号是否已满足首次使用条件 |
| `checks` | 仅 `doctor`：Python、依赖、凭据后端、账号与数据目录检查 |
| `next_steps` | 仅 `doctor`：按检查结果给出的下一步 |
| `outcome` | `api` 的统一结果状态：`ok` / `empty` / `no_permission` / `session_expired` / `not_verified` / `unavailable` / `failed` |
| `verified` | `api` 是否已由目标业务码确认结果；写操作未确认时为 `false` |
| `business.code` / `business.message` | `api` 响应中的业务码与提示（仅在有值时出现） |
| `action` | `login`（新登录）/ `cached`（复用缓存）/ `status` / `logout` 等 |
| `validated` | 是否通过目标服务远端验证 |
| `validation` | `remote`（已探活）/ `skipped`（未探活） |
| `netid` | 脱敏账号 |
| `error.code` | 稳定错误码，见下表 |
| `cookies` | 仅在 `--show-cookies` 时出现 |

退出码：`0` 成功；`1` 普通失败；`2` 需要验证码或参数被拒绝。

常见错误码与处理：

| 错误码 | 含义 | 怎么办 |
| --- | --- | --- |
| `CREDENTIALS_MISSING` | 没配置账号/密码 | 先 `account set` |
| `CREDENTIAL_BACKEND_UNAVAILABLE` | keyring 后端不是系统加密凭据库 | 检查 keyring 配置与平台依赖；程序拒绝明文降级 |
| `SESSION_MISSING` | 没有缓存会话 | 运行 `login` |
| `SESSION_EXPIRED` | 会话已失效 | 运行 `login` |
| `CAPTCHA_REQUIRED` | CAS 要验证码 | 人工看图后 `login --captcha <code>` |
| `AUTH_FAILED` | CAS 认证失败 | 核对账号密码；看 `cas_code` |
| `TARGET_VALIDATION_FAILED` | 登录走完但目标验证失败 | 看 `reason`；不会写缓存 |
| `NETWORK_ERROR` / `TLS_ERROR` | 网络/证书问题 | 检查网络；不要急着 `--insecure` |
| `INVALID_SERVICE_URL` | 服务地址不在白名单 | 只允许 HTTPS 的校园/既有第三方域名 |
| `CONFIG_INVALID` | 配置文件损坏 | 手动检查或删除 `config.json` |
| `INTERNAL_ERROR` | 未预期缺陷 | 设 `SYSU_DEBUG=1` 重跑看完整异常 |

## 6. 数据存在哪里

| 内容 | 位置 | 保护 |
| --- | --- | --- |
| 密码 | 系统加密凭据库（Windows 凭据管理器 / macOS 钥匙串 / Linux Secret Service、KWallet），服务名 `SysuAssistant/<profile>` | 系统加密（DPAPI / Keychain / Secret Service） |
| 配置（schema、profile、NetID） | `%LOCALAPPDATA%\SysuAssistant\config.json` | 目录 ACL 收紧 |
| Cookie 缓存 | `%LOCALAPPDATA%\SysuAssistant\sessions\<sha256>.json` | 目录 ACL 收紧 |

- 缓存键 = SHA-256(profile) + 规范化服务地址 + `direct|webvpn`；文件名不含 NetID，不同账号/目标/网络模式互不串用。
- 写入用临时文件 + 原子替换，失败保留旧文件；损坏、过期、版本或身份不匹配的缓存一律视为不存在。
- 目录用 `icacls` 尽力限制为当前用户；若返回 `acl_ok: false`，说明权限收紧失败，Cookie 文件的保护强度不等同凭据库。
- 换数据目录：`--home <路径>` 或环境变量 `SYSUER_ASSISTANT_HOME`。

环境变量速查：

| 变量 | 作用 |
| --- | --- |
| `SYSU_NETID` / `SYSU_PASSWORD` | 临时覆盖账号密码，仅本进程，不落盘 |
| `SYSUER_ASSISTANT_HOME` | 覆盖数据目录 |
| `SYSU_DEBUG` | 设为 1 时未预期异常抛出完整栈（排错用） |

注意：`SYSU_NETID` 指向另一账号时，不会复用凭据库里旧账号的密码。

## 7. 安全边界

- 默认校验 TLS 证书，忽略系统代理（`trust_env=False`），系统证书库经 `truststore` 注入。`--insecure` 只用于诊断。
- 服务地址必须是 HTTPS，且限定 `*.sysu.edu.cn` 与既有第三方域名。
- 验证码只接受人工输入，不识别、不绕过。
- 密码不进 argv、配置、Cookie、日志、异常；失败信息只含错误码、主机名与远端业务码。
- 统一 CLI 默认隐藏 Cookie，需要时显式加 `--show-cookies`。

## 8. 已知限制

- WebVPN 模式尚未真实联网验证。
- 资讯/缴费/体育/LMS 的令牌只在本次进程内有效，不写入缓存；跨进程需重新登录。
