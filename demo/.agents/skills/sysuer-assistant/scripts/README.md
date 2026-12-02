# sysuer_assistant 使用指南

中山大学学习与生活助手的统一会话层：一次登录，教务、门户和其他校园系统共用一套凭据与 Cookie 管理。

**它解决什么问题**

- `status` 只探测已有会话，不会触发登录；`login` 优先复用有效缓存。
- 密码不放在明文文件或命令行参数里，只存系统加密凭据库（Windows 凭据管理器 / macOS 钥匙串 / Linux Secret Service、KWallet）。
- Cookie 按账号、目标服务、直连/WebVPN 分桶持久化，进程重启后不用重登。
- 只有目标服务的只读接口确认会话有效，才返回成功并落盘——CAS 中间态不算登录成功。

**目录约定**：以下命令都在 `script` 下执行。使用 `python`（需 3.11+）；首次先执行 `python -m pip install -r requirements.txt` 装齐依赖。

---

## 1. 安装

要求 Python 3.11+：

```powershell
cd script
python -m pip install -r requirements.txt
```

依赖：`requests`、`cryptography`、`truststore`、`keyring`。

自检（不需要账号）：

```powershell
python -m sysuer_assistant --help
python -m sysuer_assistant account list
```

`account list` 的 `backend` 字段应为对应平台的系统凭据库后端，如 Windows 上的 `keyring.backends.Windows.WinVaultKeyring`、macOS 上的 `keyring.backends.macOS.Keyring`、Linux 上的 `keyring.backends.SecretService.Keyring`。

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

`status` **永远不会触发登录**。无缓存返回 `SESSION_MISSING`，远端失效返回 `SESSION_EXPIRED` 并清掉该缓存。

### 3.3 拿到 Cookie 去查接口

统一 CLI 默认不打印 Cookie。需要时加 `--show-cookies`：

```powershell
$s = python -m sysuer_assistant login jwxt --show-cookies | ConvertFrom-Json
$cookie = "LYSESSIONID=$($s.cookies.LYSESSIONID)"
curl.exe -sS --noproxy '*' -H "Cookie: $cookie" `
  -H "Referer: https://jwxt.sysu.edu.cn/" `
  -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36" `
  "https://jwxt.sysu.edu.cn/jwxt/base-info/acadyearterm/showNewAcadlist"
```

注意：

- 教务只需要 `LYSESSIONID`：服务端鉴权只校验它。
- 用 `curl.exe`，不要用 `Invoke-RestMethod`（校园 WAF 会 401）。
- 若环境代理无法转发 `*.sysu.edu.cn`，加 `--noproxy '*'` 直连。
- POST 请求把 JSON 写进文件后用 `--data-binary "@文件"`（`-d` 会被 PowerShell 吃引号）。
- 具体接口路径与参数见业务参考文档 `references/jwxt.md`。

门户同理，只需要 `sid`：

```powershell
$p = python -m sysuer_assistant login portal --show-cookies | ConvertFrom-Json
curl.exe -sS --noproxy '*' -H "Cookie: sid=$($p.cookies.sid)" `
  -H "Referer: https://portal.sysu.edu.cn/newClient/" `
  "https://portal.sysu.edu.cn/newClient/api/global/template/currentUser?type=newIndex"
```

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
python -m sysuer_assistant token list        # pay / zhny / news / gym / lms / xgxt

# 登录目标系统并返回它签发的令牌（默认脱敏）
python -m sysuer_assistant token get pay     # 缴费平台 Token（经 ticket）
python -m sysuer_assistant token get news    # 资讯门户 Authorization
python -m sysuer_assistant token get lms     # LMS sesskey

# 需要完整值时（输出到 stdout，自行重定向保存）
python -m sysuer_assistant token get pay --show
```

规则：

- ticket 是一次性的：签发后带它访问 service 即作废；`ticket new` 只提取不消费，
  方便把它交给别的调用方。
- `token get` 内部会先完成 CAS 会话，再按目标执行 LoginManager.kt 同款流程
  （ticket → 令牌接口），令牌只在 stdout 出现，不写任何文件。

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
| `login` | 仅建立 CAS 会话 | — |
| `ketangpie` | 课堂派（独立登录，不走 CAS） | — |

实测状态：**教务、门户、khxt 的真实登录已跑通**（认证、票据消费、远端探活、缓存复用、强制重登）；
其余 13 个目标已实测登录成功，WebVPN 模式尚未实测。

`khxt` 与其他目标不同：它不用学校 CAS 直接鉴权，而是四段式登录（学校 CAS →
校园账号桥接下发讯飞平台凭据 → 讯飞 iplat CAS → 预热业务接口取得会话 Cookie）。
整条链路由适配器内部完成，用法与其他目标一致：`login khxt` / `status khxt`。

课堂派需要先设置服务端约定的 AES 参数，否则明确报错：

```powershell
$env:SYSU_KTP_AES_KEY = "<16字节密钥>"
$env:SYSU_KTP_AES_IV  = "<16字节向量>"
python -m sysuer_assistant login ketangpie
```

## 5. 输出与退出码

所有命令输出单行 JSON。关键字段：

| 字段 | 含义 |
| --- | --- |
| `ok` | 是否成功 |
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
- 换数据目录：`--home <路径>` 或环境变量 `SYSU_ASSISTANT_HOME`。

环境变量速查：

| 变量 | 作用 |
| --- | --- |
| `SYSU_NETID` / `SYSU_PASSWORD` | 临时覆盖账号密码，仅本进程，不落盘 |
| `SYSU_ASSISTANT_HOME` | 覆盖数据目录 |
| `SYSU_KTP_AES_KEY` / `SYSU_KTP_AES_IV` | 课堂派 AES 参数 |
| `SYSU_DEBUG` | 设为 1 时未预期异常抛出完整栈（排错用） |

注意：`SYSU_NETID` 指向另一账号时，不会复用凭据库里旧账号的密码。

## 7. 安全边界

- 默认校验 TLS 证书，忽略系统代理（`trust_env=False`），系统证书库经 `truststore` 注入。`--insecure` 只用于诊断。
- 服务地址必须是 HTTPS，且限定 `*.sysu.edu.cn` 与既有第三方域名。
- 验证码只接受人工输入，不识别、不绕过。
- 密码不进 argv、配置、Cookie、日志、异常；失败信息只含错误码、主机名与远端业务码。
- 统一 CLI 默认隐藏 Cookie，需要时显式加 `--show-cookies`。

## 8. 已知限制

- WebVPN 模式与教务/门户之外的目标尚未真实联网验证。
- 资讯/缴费/体育/LMS 的令牌只在本次进程内有效，不写入缓存；跨进程需重新登录。
- 体育系统的人机挑战应答沿用既有算法，服务端策略变化时需更新。
- 课堂派 AES 参数需自行提供，源码不内置。
- 教务探活用学籍总览接口（学生账号对 `base-info/currentUser` 无权限，返回 `53000012`）；门户探活用 `template/currentUser?type=newIndex`。