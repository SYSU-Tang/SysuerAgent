# 缴费大厅接口参考（EGO 浏览器实测）

中山大学缴费大厅 `pay.sysu.edu.cn` 页面 `#/pay/unpaid-fee` 的接口记录。于 2026-11-29 使用 EGO 浏览器登录会话观察网络请求，并对待缴费用列表做了只读复核。

页面加载自动请求共确认 4 个接口：2 个页面系统配置接口、1 个待缴费用列表接口、1 个默认票据抬头接口；它们均为 `POST` JSON，实测 HTTP 状态均为 `200`。项目登录适配器还使用 1 个 ticket 兑换接口，见「登录与 Token 交换」。待缴费用列表的响应业务码为 `200`，当前会话没有待缴记录。

## 调用规则

1. API 基址为 `https://pay.sysu.edu.cn/client/api`。
2. 页面请求使用 `POST`，请求体为 JSON，`Content-Type: application/json`。
3. 登录态请求还带 `token`、`language` 请求头。`token` 由页面从登录态 Cookie 读取；实测 `language` 为 `ZH`。不要把令牌值写入脚本、日志或文档。
4. 常见响应外层为 `{"code":200,"data":...,"message":"..."}`。HTTP 200 只表示 HTTP 请求成功，仍应检查业务字段 `code`。
5. 缺少 `token` 请求头时调用待缴列表，接口返回业务码 `1003`、消息“尚未登录。”；需使用页面登录态的令牌请求。

## 1. 页面系统配置

| 方法 | 接口 | 请求 | 实测 | 用途 |
| --- | --- | --- | --- | --- |
| `POST` | `/sys/dbparam/getChineseBytes` | `{}` | HTTP 200；`code=200` | 前端初始化 `chineseBytes` 系统配置 |
| `POST` | `/getSysCode` | `{}` | HTTP 200；`code=200` | 获取当前系统代码 |

### 1.1 获取中文字符字节配置

**请求示例**

```http
POST /client/api/sys/dbparam/getChineseBytes
Content-Type: application/json
```

```json
{}
```

**响应字段**

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `code` | number | 业务结果码；成功为 `200` |
| `data` | number | 前端保存为 `chineseBytes` 的系统配置值。本次返回 `2`；含义按接口名和前端状态字段推断 |
| `message` | string / null | 结果说明；本次为“处理成功” |

**实测响应示例**

```json
{"code":200,"data":2,"message":"处理成功"}
```

前端在 `data` 为空时会回退为 `2`。

### 1.2 获取系统代码

**请求示例**

```http
POST /client/api/getSysCode
Content-Type: application/json
```

```json
{}
```

**响应字段**

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `code` | number | 业务结果码；成功为 `200` |
| `data` | string | 当前缴费系统代码；本次实测为 `App053` |
| `message` | string / null | 结果说明；本次为“操作成功。” |

**实测响应示例**

```json
{"code":200,"data":"App053","message":"操作成功。"}
```

## 2. 待交费用

| 方法 | 接口 | 请求 | 实测 |
| --- | --- | --- | --- |
| `POST` | `/client/necessary/list` | `{}` | HTTP 200；`code=200`；当前 `data=[]` |

### 2.1 获取待缴费用列表

**请求示例**

```http
POST /client/api/client/necessary/list
Content-Type: application/json
token: <从当前登录 Cookie 读取的令牌>
language: ZH
```

```json
{}
```

**响应字段**

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `code` | number | 业务结果码；本次为 `200` |
| `data` | array | 待缴项目列表；本次为空数组，因此本次响应没有可直接验证的列表项字段 |
| `message` | string / null | 结果说明；本次为“处理成功” |

**实测响应示例**

```json
{"code":200,"data":[],"message":"处理成功"}
```

**前端可确认的列表项字段（推断，未由本次响应实测）**

当前列表为空，不能据此确认完整项目结构。前端代码对项目对象有以下用法：

| 字段 | 前端用法 | 含义判断 |
| --- | --- | --- |
| `itemId` | 作为选中项目的匹配标识 | 项目标识 |
| `nowMoney` | 加总为已选费用金额 | 当前应缴金额 |
| `arrearId` | 打开费用详情时传入详情接口 | 欠费记录标识 |
| `orderNo` | 打开费用详情时传入详情接口 | 订单号 |

这些字段名和用途来自前端组件逻辑；字段是否必返、完整类型及其它字段仍未知。

## 3. 票据抬头

| 方法 | 接口 | 请求 | 实测 |
| --- | --- | --- | --- |
| `POST` | `/base/title/getdefaultTitleByCode` | `{"code":"TICKET_BILL_RISE"}` | HTTP 200；JSON 响应中 `data` 为对象 |

### 3.1 获取默认票据抬头

**请求示例**

```http
POST /client/api/base/title/getdefaultTitleByCode
Content-Type: application/json
```

```json
{"code":"TICKET_BILL_RISE"}
```

**请求参数**

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `code` | string | 要查询的默认抬头类型；本页面请求值为 `TICKET_BILL_RISE` |

**响应字段**

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `code` | number | 业务结果码 |
| `data` | object | 默认抬头信息 |
| `data.code` | string | 抬头类型代码；按请求参数和字段名推断 |
| `data.name` | string | 抬头名称；具体业务定义未从空页面确认 |
| `data.value` | string | 保存的抬头值；可能包含账号个人信息，示例已脱敏 |
| `message` | string / null | 结果说明 |

**响应结构示例（值为占位示意，个人抬头值已脱敏）**

```json
{
  "code": 200,
  "data": {
    "code": "TICKET_BILL_RISE",
    "name": "<抬头名称>",
    "value": "<已脱敏>"
  },
  "message": "<结果说明>"
}
```

## 4. 登录与 Token 交换

本节记录项目 `PayAdapter` 的登录实现。该兑换接口不属于前面 EGO 页面加载时捕获的 4 个请求；请求结构来自适配器源码，未在本次页面抓包中单独复测。

### 4.1 CAS ticket 获取

登录适配器先对 CAS 发起 `GET`：

```text
https://cas.sysu.edu.cn/esc-sso/login?service=https://pay.sysu.edu.cn/sso
```

请求禁止自动跟随重定向，并从 `Location` 响应头提取一次性 `ticket`。若 CAS 将请求导向 MFA 页面或没有签发 ticket，公共 `get_ticket` 会返回认证错误；此时需要先完成相应认证并重新建立会话。

### 4.2 用 ticket 换缴费平台 Token

**请求**

| 方法 | 接口 | 请求头 | JSON 参数 |
| --- | --- | --- | --- |
| `POST` | `/client/api/client/auth/netId/login` | `Referer: https://pay.sysu.edu.cn/` | `key`：CAS `serviceValidate` 地址 |

`key` 的结构如下，`<CAS_TICKET>` 是刚取得的一次性票据：

```text
https://cas.sysu.edu.cn/cas/serviceValidate?service=https://pay.sysu.edu.cn/sso&ticket=<CAS_TICKET>
```

```json
{
  "key": "https://cas.sysu.edu.cn/cas/serviceValidate?service=https://pay.sysu.edu.cn/sso&ticket=<CAS_TICKET>"
}
```

**响应处理**

适配器从 JSON 的 `data` 字段读取缴费平台原始 Token。登录流程把 `ticket` 与 `token` 放在 `AuthContext.extras` 内存中，不写入 Cookie 持久化缓存。`collect_token` 使用同一兑换接口，成功时返回 `host="pay.sysu.edu.cn"`、`kind="raw"` 的 `TokenInfo`；响应 JSON 无法解析或没有 `data` 时返回认证错误。登录后的缴费 API 请求把该 Token 放入 `token` 请求头，并带 `language: ZH`。

登录接口的完整响应结构与业务码没有由本次浏览器抓包确认；适配器当前实现只消费 `data`，不依赖其它响应字段。

## 验证摘要

| 方法 | 接口 | HTTP | 响应类型 | 请求体 | 结果 |
| --- | --- | --- | --- | --- | --- |
| `POST` | `/sys/dbparam/getChineseBytes` | 200 | JSON | `{}` | `code=200`，`data=2` |
| `POST` | `/getSysCode` | 200 | JSON | `{}` | `code=200`，`data="App053"` |
| `POST` | `/client/necessary/list` | 200 | JSON | `{}` | `code=200`，`data=[]` |
| `POST` | `/base/title/getdefaultTitleByCode` | 200 | JSON | `{"code":"TICKET_BILL_RISE"}` | `data` 为含 `code`、`name`、`value` 的对象；值未写入示例 |

## 尚未确认

- 当前账号待缴列表为空，待缴项目的完整响应对象、字段类型和字段含义需要在有待缴记录的会话中复核。
- 默认票据抬头的 `data.name`、`data.value` 业务定义和真实值未在文档中展开；示例中的抬头值已脱敏。
- 本文只涵盖 `#/pay/unpaid-fee` 页面加载时捕获的接口，不包括点击其它导航、提交缴费或跳转支付网关后产生的请求。
