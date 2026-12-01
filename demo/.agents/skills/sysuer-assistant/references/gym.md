# 体育场馆业务参考

## 适用范围

查询普通用户可见的校区、运动项目、场馆类型、费用规则、场地、开放时段、本人预约与候补信息；创建与取消本人预约。目录仅供 Agent 查阅；实际调用还须具备对应工具与权限。

## 请求头与 Cookie（最简要求）

| 要素 | Python 客户端 | curl 命令行 | 说明 |
|---|---|---|---|
| 头 `Authorization: Bearer <access_token>` | 必需 | 必需 | 缺失被 WAF/鉴权拒绝 |
| Cookie `safeline_bot_token` | 必需 | 必需 | WAF 机器人放行凭据 |
| Cookie `safeline_bot_challenge_ans` | 可省 | 可省 | 仅首次解挑战换 bot_token 时需要 |
| Cookie `.AspNetCore.*` | 可省 | 可省 | 缺失仍成功 |
| 头 `Referer: https://gym.sysu.edu.cn/` | 可省 | **必需** | curl 缺它被 nginx 拒为 403 |
| 头 `User-Agent`（浏览器） | 可省 | **必需** | curl 缺它被 nginx 拒为 403 |
| 头 `Origin: https://gym.sysu.edu.cn` | 可省 | **写操作必需** | 创建/取消预约缺它被业务层拒绝 |
| 头 `Accept: application/json, text/plain, */*` | 可省 | **写操作必需** | 同上 |
| 请求压缩 | 自动处理 | **必需 `--compressed`** | 服务端要求 `Accept-Encoding`；curl 不带则拿不到可解析响应 |

最简请求：`Authorization: Bearer <token>` + `Cookie: safeline_bot_token=<值>`；curl 另需 `Referer`、浏览器 `User-Agent` 与 `--compressed`。

## 注意事项

- **`--compressed` 必须带**。服务端要求请求声明 `Accept-Encoding`，但 curl 声明后不会自动解压，不加 `--compressed` 得到的是 gzip 二进制流；只有 `-H "Accept-Encoding: ..."` 而不加 `--compressed` 仍无法解析响应。
- **`Referer` 与 `User-Agent` 对 curl 必需**。服务端 nginx 对 curl 默认头会返回 `403 Access Forbidden`；用 curl 发请求时需带 `Referer: https://gym.sysu.edu.cn/` 与浏览器 `User-Agent`。
- **写操作还需 `Origin` 与 `Accept`**。创建、取消预约只带 `Authorization` 会被服务端以业务话术拒绝：创建返回 `{"Code":400,"Result":"系统繁忙，请重试。当前系统时间：…"}`，或纯文本「您的当前页面已不是最新，请刷新后再次提交」。补齐 `Origin: https://gym.sysu.edu.cn` 与 `Accept: application/json, text/plain, */*` 后一次通过。查询接口不需要这两个头。
- **`safeline_bot_token` 会过期**。过期后业务接口返回 WAF 挑战 HTML；重新 `login gym` 解挑战刷新，不要重试旧值。建议写操作前先 `login gym --force` 刷新一次，再立即取令牌调用。
- **`--noproxy '*'`**：本机代理转发不了 `*.sysu.edu.cn`，curl 必须绕过；走代理会落到校园统一 403 页。
- 取凭据：`login gym --show-cookies` 取 `safeline_bot_token`，`token get gym --show` 取 `Authorization` 令牌。令牌字段名是 `token`；**`--show` 不可省**，否则只得到占位值（长度约 19，会被服务端拒绝）。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架；括号内标注含义与必填性。路径参数在路径列给出，并在第 4 列注明其含义与必填性。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询启用校区 | GET | `/api/Campus/active` | 无参数 | 只读 |
| 查询全部可用场馆类型及排期规则 | GET | `/api/venuetype/all` | 无参数 | 只读 |
| 查询指定场馆类型详情 | GET | `/api/venuetype/{Identity}` | 路径参数 `{Identity}=场馆类型标识（必填，来自类型列表）`；无查询参数 | 只读 |
| 查询场馆类型费用规则 | GET | `/api/venuetype/{Identity}/feetemplates` | 路径参数 `{Identity}=场馆类型标识（必填，来自类型列表）`；无查询参数 | 只读 |
| 查询运动项目 | GET | `/api/sporttypes` | 无参数 | 只读 |
| 查询类型下的场地 | GET | `/api/venue/type/{typeId}` | 路径参数 `{typeId}=场馆类型标识（必填，来自类型列表）`；无查询参数 | 只读 |
| 查询场地详情 | GET | `/api/venue/{Identity}` | 路径参数 `{Identity}=场地标识（必填，来自场地列表；预约时段查询以此为准）`；无查询参数 | 只读 |
| 查询指定日期范围可预约时段 | GET | `/api/venue/available-slots/range` | `venueTypeId=场馆类型标识（必填，来自类型列表）&start=起始日期（必填，yyyy-MM-dd）&end=结束日期（必填，yyyy-MM-dd）` | 只读 |
| 查询本人预约/候补记录 | GET | `/api/BookingRequestVenue` | `all=查询范围（可选，false 只查本人预约/true 查全部）&startDate=起始日期（可选，yyyy-MM-dd）&endDate=结束日期（可选，yyyy-MM-dd）&waitingList=是否候补（可选，false 正式预约/true 候补队列）` | 只读 |
| 查询指定场馆类型预约占用 | GET | `/api/BookingRequestVenue/VenueType/{venueTypeId}` | 路径参数 `{venueTypeId}=场馆类型标识（必填，来自类型列表）`；查询串 `startDate=起始日期（可选，yyyy-MM-dd）&endDate=结束日期（可选，yyyy-MM-dd）&waitingList=是否候补（可选，同预约列表）` | 只读 |
| 查询待确认参与邀请 | GET | `/api/BookingRequestVenue/Participants` | 无参数（返回本人被邀请待确认的预约） | 只读 |
| 查询批次占用信息 | GET | `/api/BookingRequestVenue/OccupancyinBatch` | `id=批量占用批次标识（必填，来自相应预约场景）` | 只读；仅在用户询问相应预约占用时使用 |
| 查询本人运动时余额 | GET | `/api/Credit/Me` | 无参数 | 只读；构造预约时用于判定 `IsCash` |

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 创建场馆预约 | POST | `/api/BookingRequestVenue` | `{"Identity":"客户端生成的预约标识（必填，算法见「预约构造算法」）","BookingId":"对外单号（必填，算法见「预约构造算法」）","VenueTypeId":"场馆类型标识（必填，来自类型列表）","VenueBookings":[{"VenueId":"场地标识（必填，候补时置 null）","VenueName":"场地名称（必填，候补时置 null）","TimeSlots":[{"Date":"预约日期（必填，取当日零点的 UTC ISO 串）","Start":"起始时刻（必填，HH:mm）","End":"结束时刻（必填，HH:mm）"}]}],"Participants":"参与者数组（正式预约为空数组；邀请时填对方 NetID）","Status":"预约状态（必填，正式预约 Accepted / 候补 WaitingList）","Description":"场馆类型名称（必填，正式预约取类型名；候补为 候补排队: <类型名>）","CreatedAt":"创建时间（必填，ISO 串）","UpdatedAt":"更新时间（必填，ISO 串）","ActionedBy":"操作人 NetID（必填，取自授权上下文，与预约人一致）","IsCash":"是否现金支付（必填，预算运动时总额 > 余额时为 true）","Charge":"费用（必填，按费用模板预算，见下）"}` | 写入；实测成功 |
| 取消场馆预约 | DELETE | `/api/BookingRequestVenue/{Identity}` | 路径参数 `{Identity}=预约标识（必填，取自本人预约记录的 `Identity` 字段，**不是** `BookingId`）`；**无请求体** | 写入；实测成功，成功返回 `204` |
| 邀请预约参与者 | POST | `/api/BookingRequestVenue/{Identity}/Participants` | 路径参数 `{Identity}=预约标识（必填，来自本人预约记录）`；请求体 `{"Participants":["被邀请人标识（必填，数组）"]}` | 写入；未执行验证 |

候补变更与支付操作路径未在此确认。管理员维护接口不纳入普通用户能力。

> 创建预约的请求体**不要包含 `UserId` 字段**。该字段在旧版本记录里列为必填，但实测带上它会被拒；预约人身份由 `Authorization` 令牌与 `ActionedBy` 确定。

> 取消预约在页面上无二次确认弹窗，点击即生效并返回 `204`；调用方须自行承担确认责任，不要在没有明确授权时调用。

## 预约Payload构造算法

创建预约的请求体不能手工拼，下列字段均由页面算法得出。

### 预约标识 Identity

标准 UUID v4：模板 `xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx`，其中 `x` 取随机十六进制，`y` 取 `8`/`9`/`a`/`b`（即 `(随机值 & 3) | 8`）。每次提交都重新生成一个，不复用。

### 预约单号 BookingId

```
BookingId = md5_hex("SYSU888BOOKING-" + Identity + str(epoch_seconds))
          + "." + str(epoch_seconds) + "." + hashStr
```

- `Identity`：上一步刚生成的 UUID 串（含连字符）。
- `epoch_seconds`：`floor(当前时间 / 1000)`，即客户端秒级时间戳。
- `hashStr`：**可留空**。页面自身的 `hashStr` 状态初值即 `null`，提交时按 `this.hashStr || ''` 传空串，因此第三段为空，单号以 `.` 结尾。留空不影响预约，实测可正常创建成功。
- 盐 `SYSU888BOOKING-` 是固定常量。

参考实现：

```python
import hashlib, time


def gen_booking_id(identity: str, hash_str: str = "") -> str:
    """hash_str 默认留空，与服务端页面行为一致。"""
    epoch = int(time.time())
    digest = hashlib.md5(f"SYSU888BOOKING-{identity}{epoch}".encode()).hexdigest()
    return f"{digest}.{epoch}.{hash_str}"
```

两个边界：

1. **时间戳按 32 位有符号整数截断**。超出 i32 范围时先按 `epoch & 0xFFFFFFFF` 取低 32 位再参与 md5，否则与服务端不一致。正常时间戳不会触发。
2. **同一秒内同一 Identity 会得到相同单号**（md5 无随机盐）。要产生不同单号，必须换 Identity 或跨秒。

> 服务端存储的 `BookingId` 并不保留客户端提交的值，而是回写为短码 `#RB-<10 位 base36>`（如 `#RB-IRC94W6Z11`）。因此单号只需格式合法，不必与服务端回写值一致。

### 时间字段

| 字段 | 取值 |
|---|---|
| `TimeSlots[].Date` | 预约日期当天**零点的 UTC ISO 串**，如 `2026-11-30T00:00:00.000Z` |
| `TimeSlots[].Start` / `End` | 本地时刻 `HH:mm`，直接取时段接口返回的值 |
| `CreatedAt` / `UpdatedAt` | 提交时刻的 ISO 串 |

查询结果里的 `StartDateTime`/`EndDateTime` 是 **UTC**：本地 14:00–15:00 对应 `06:00:00Z`–`07:00:00Z`。核对预约是否落在正确日期时，必须按 UTC 换算，不要直接读本地时刻。

### 费用与支付方式

1. 取该场馆类型的费用模板（`/api/venuetype/{Identity}/feetemplates`），每个模板含 `UserRole`、`Timeslot{DayType,StartTime,EndTime}`、`CreditFee`、`CashFee`。
2. 按当天星期几判定 `DayType`：周六/周日 → `周末`，其余 → `工作日`。
3. 选中满足 `StartTime <= Start 且 EndTime >= End`，且 `DayType` 等于当天类型或为 `全周` 的模板；无匹配时**回退到第一个模板**。
4. 对每个选中时段累加得到两个总额：运动时总额（`CreditFee`）与现金总额（`CashFee`）。
5. 比较运动时总额与账户余额（`/api/Credit/Me` 的 `Credits`）：
   - 总额 ≤ 余额：`IsCash=false`，`Charge=运动时总额`
   - 总额 > 余额：`IsCash=true`，`Charge=现金总额`

### 正式预约与候补的差异

| 字段 | 正式预约 | 候补 |
|---|---|---|
| `Status` | `Accepted` | `WaitingList` |
| `VenueBookings[].VenueId` | 场地标识 | `null` |
| `VenueBookings[].VenueName` | 场地名称 | `null` |
| `Description` | 场馆类型名称 | `候补排队: <场馆类型名称>` |

候补仍保留 `TimeSlots` 的日期与起止时刻，仅场地置空。

### 响应判定

响应为 `{"Code":200,"Result":{...}}`：`Code == 200` 表示预约成功；否则 `Result` 为失败原因。成功且 `Result.IsCash` 为 `true` 时，需在运动开始后至当天 24:00 前完成现金支付。

失败响应的两种形态：

| 形态 | 示例 | 常见原因 |
|---|---|---|
| JSON | `{"Code":400,"Result":"系统繁忙，请重试。当前系统时间：…"}` | 缺 `Origin`/`Accept` 头，或目标时段已被占用 |
| 纯文本 | `您的当前页面已不是最新，请刷新后再次提交` | 缺 `Origin`/`Accept` 头 |

> 创建成功响应里的 `Charge` 会显示为负数（如 `-5`），而列表接口回显为正值 `5`；这是创建响应的表示方式，实际按正值从运动时扣减，不要误判为退款。

场馆类型与场地接口说明开放安排和空间信息；费用模板说明相应场馆收费规则；可用时段接口用于查询给定范围的可预约时间；预约与参与者接口用于查询本人预约、候补及待确认邀请。查询到空结果只表示该查询范围没有返回记录。

## 限制

查询到可用时段不等于预约成功，也不保证后续仍有名额。取消操作无二次确认，调用前须取得用户明确授权。
