# 体育场馆预订系统接口参考

中山大学体育场馆预订系统 `gym.sysu.edu.cn` 的接口索引。每个接口都标注了
2026-11-29 用学生账号实测的结果，并给出请求参数与响应字段的含义和示例。

共 114 个接口：34 个读取接口实测拿到 `200`/`204`，13 个管理员专属接口在学生账号下
返回 `401`，4 个按 id 探测返回 `404`，1 个缺参返回 `500`，5 个无法确认，
57 个写操作（`POST`/`PUT`/`DELETE`）按约定未执行，避免改动预约与账务数据。

> 本文只整理**体育系统自身**的接口。CAS 统一身份认证 `cas.sysu.edu.cn/esc-sso/*`、
> 聚合支付网关 `fee.sysu.edu.cn` 属于外部系统，只记录 gym 侧的跳转与回调，不展开其内部接口。

## 调用硬规则

1. **鉴权是 `Authorization: Bearer <access_token>`，不是 Cookie。**
   token 由 CAS 回跳到 `https://gym.sysu.edu.cn/#access_token=...` 时带出，
   前端存进 `localStorage['scientia-session-authorization']`（JSON：
   `{access_token, token_type:"Bearer", expires_in:"3600"}`）。
   `expires_in` 是前端写死的字符串，**服务端实际有效期未验证**；实测拿到 token 后
   立即调用全部接口均通过。
2. **必须同时带 WAF 挑战 Cookie `safeline_bot_challenge_ans`。**
   只带 token、不带该 Cookie 时，服务端返回的是 **HTTP 200 + 挑战页 HTML**，
   不是 JSON —— 这一步最容易误判成「接口挂了」。实测返回的是
   `<title>WEB 应用防火墙</title>` 页面。
   挑战应答是 Hashcash 式：页面内 `prefix = '...'`，对 `prefix + 后缀` 求 sha1，
   找到前导 0 bit 满足要求的后缀，写回 `safeline_bot_challenge_ans`。
   现成实现见 `sysu_assistant/sysu_auth/targets/gym.py` 的 `SafelineAnswer`。

   **两条实测得到的细节（很容易踩）**：

   - **应答是一次性的，缓存里的旧值会失效**。重新解一次挑战前必须先清掉
     旧的 `safeline_*` Cookie，否则服务端直接返回挑战页。
   - **挑战页从站点根路径 `GET /` 取**（200 直返）。访问
     `/authsport/Account/Auth?...` 会直接 302 回 `/#access_token=...`，
     那个响应里没有 `prefix`。
3. **取 token 还必须带目标域会话 Cookie `.AspNetCore.CasSample`。**
   只带 CAS 域 Cookie（`TGC` 等）会被踢回 CAS 登录页，拿不到 token（实测）。
   `login gym` 建立的目标域会话就是这个。
4. **GET 的参数放 URL 查询串**，POST/PUT 的参数放 JSON body，并显式
   `Content-Type: application/json`。前端统一用一个 headers 对象
   `{Authorization: "Bearer ...", Content-Type: "application/json"}`，GET 也带这个头。
5. **没有统一响应信封**。成功时直接返回业务 JSON（数组或对象）；
   失败时返回 RFC 7807 `application/problem+json`：
   `{"type":"...rfc7235...","title":"Unauthorized","status":401,"traceId":"..."}`。
   **例外**：预约创建/候补接口（`POST /api/BookingRequestVenue`）返回
   `{"Code":200,"Result":{...}}`，前端判 `Code === 200`。
6. **`401` 同时表示「没带 token」和「这个 token 没权限」。**
   管理员接口对学生账号一律返回 `401`（不是 403），实测：`/api/admin`、
   `/api/blacklist`、`/api/occupancy`、`/api/swimmer/applications`、
   `/api/FeeTemplate`、`/api/Credit`、`/api/Credit/Find`。
   遇到 401 先确认 token 是否有效，再判断是否是权限问题。
7. **`204 No Content` 表示「接口存在，但当前身份没有数据」**，实测：
   `GET /api/Campus`、`GET /api/venuetype`、`GET /api/venue` 都返回 204。
   对应的公开/启用版本分别是 `/api/Campus/active`、`/api/venuetype/all`、
   `/api/venue/type/{typeId}`。**不要用「返回 204」判定接口不存在**。
8. **时间是 UTC**（响应里都是 `...Z`），前端按 +8 显示。
   实测：`StartDateTime: "2026-11-29T00:00:00Z"` 对应界面上的 08:00–09:00 时段。
   自己拼时间时要么传 UTC，要么保证时区一致，否则会错 8 小时。
9. **分页有三种写法，混用会静默失效**（服务端不报错，按默认值返回）：
   `Page`/`PageSize`（`/api/transaction*`、`/api/Credit`）、
   `page`/`itemsPerPage`（`/api/User`、`/api/News`、`/api/FeeTemplate`）、
   `page`/`pageSize`（`api/messagemanagement`）。
   实测 `/api/User?page=1&itemsPerPage=2` 返回 `ItemsPerPage: 2`；
   而 `/api/User?page=1&pageSize=2` 返回 `ItemsPerPage: 10`。
10. **路径大小写敏感且不统一**：`/api/BookingRequestVenue`（大写）与
   `/api/bookingrequestvenue`（小写）都存在，指的**不是同一组路由**
   （后者只挂在支付/订单/现金流水下）。抄路径时按本文原样复制。

## 状态码与错误处理

| HTTP | 含义 | 处理 |
| --- | --- | --- |
| 200 | 成功 | 读 body（数组或对象） |
| 204 | 成功但无数据 | 当作空集合，常见于管理员全量列表 |
| 401 | 未授权 / 无该接口权限 | 先查 token；再确认是否是管理员接口 |
| 404 | 资源不存在 | 例：`GET /api/BookingRequestVenue/{id}` 返回纯文本 `Booking with ID x not found.` |
| 405 | 方法不允许 | 未观测到；写接口用错动词时前端会先挂 |
| 500 | 服务端异常 | 实测 `GET /api/News`（管理端列表，缺参数）返回 500 空体 |

前端在 `createBooking` 里把 `Code !== 200` 视为业务失败，`Result` 作为错误详情。

## 通用数据约定

| 约定 | 说明 |
| --- | --- |
| `Identity` | 业务主键，GUID 字符串（`1bc10dc9-...`）；用户实体的 `Identity` 是 NetID |
| `UserId` / `NetId` | NetID（学工号），形如 `student01`（本文示例均脱敏） |
| `HostKey` | 数据中心人员编号（数字字符串） |
| `Charge` / `CreditFee` / `CashFee` | 金额，单位：元（整数多为 5 的倍数） |
| `Status` | 预约：`Accepted`/`WaitingList`/`Cancelled`；游泳证：`approved`/`pending`/`rejected` |
| `IsCash` | 运动时余额不足时为 `true`，走现金收费模式 |

> **安全提醒**：
> `GET /api/User` 返回的用户对象里带 `Password` 字段。调用方不要打印、不要落盘、
> 不要写进日志。本文所有示例都已脱敏，不含真实姓名、NetID、密码。

---

## 1. 认证、WAF 与会话

| 方法 | 路径 | 实测 | 说明 |
| --- | --- | --- | --- |
| `GET` | `/authsport/Account/Auth?response_type=token&client_id=sysu_2021&redirect_uri=https%3A%2%2gym.sysu.edu.cn%2F%23&client_id=unnc&scope=PE` | 302 → CAS | 发起 OAuth 隐式流程；未登录会跳到 CAS |
| `GET` | `https://cas.sysu.edu.cn/esc-sso/login?service=<urlencoded>` | 200 | CAS 登录页；登录成功后回跳 |
| `GET` | `/authsport/signin-cas?state=<state>` | 302 → `/#access_token=...` | CAS 回调入口；最后一跳把 token 放在 fragment 里 |

**token 获取链路**

1. 请求 `/authsport/Account/Auth?...`；未登录时 302 到
   `cas.sysu.edu.cn/esc-sso/login?service=http%3A%2F%2Fgym.sysu.edu.cn%2Fauthsport%2Fsignin-cas%3Fstate%3D...`。
2. 带 CAS 会话（`TGC`）再请求一次，CAS 直接 302 回
   `https://gym.sysu.edu.cn/authsport/signin-cas?state=...`，再 302 到
   `https://gym.sysu.edu.cn/#access_token=...&token_type=Bearer&expires_in=3600`。
3. 从最后一跳 URL 的 fragment 里取 `access_token`（实测长度 1469 字节）。

**示例（fragment，已脱敏）**

```
https://gym.sysu.edu.cn/#access_token=eyJ0eXAiOiJKV1Qi...&token_type=Bearer&expires_in=3600
```

**WAF 挑战（Safeline）**

未带 `safeline_bot_challenge_ans` 时，任何路径（含 `/api/*`）都返回挑战页：

```html
<script>window.__SFLBCC__ = 'eyJfX0JPVF9fQ09PS0lFX05BTUVTX18iOnsiYWN0aXZlX3Rva2VuIjoi...';</script>
...
```

同一响应下发 Cookie `safeline_bot_challenge`；页面 JS 里有 `prefix = '....'`，
对 `prefix + n` 求 sha1 使结果满足前导零 bit 约束，把答案写入
`safeline_bot_challenge_ans`（域 `gym.sysu.edu.cn`，路径 `/`）后即可正常访问。

---

## 2. 校区

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/Campus` | 204 | 无；学生身份无数据（管理端全量） |
| `GET` | `/api/Campus/active` | 200 | 无；只返回启用的校区 |
| `POST` | `/api/Campus` | 未执行 | body：校区对象（`Name`/`ImageUrl`/`IsActive`） |
| `PUT` | `/api/Campus/{Identity}` | 未执行 | body：同上 |
| `DELETE` | `/api/Campus/{Identity}` | 未执行 | 无 |

**响应字段（`/api/Campus/active`）**

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `Identity` | string | 校区 GUID，其他接口的 `Campus`/`Location` 都引用它 |
| `Name` | string | 校区名（如「广州校区南校园」） |
| `ImageUrl` | string | 校区配图（`/uploads/...` 绝对地址） |
| `IsActive` | bool | 是否启用；停用校区不出现在 `/active` |

**示例**

```json
[
  {
    "ImageUrl": "https://gym.sysu.edu.cn/uploads/....jpg",
    "IsActive": true,
    "Identity": "159b8632-5a9c-4578-8b75-cd5b333e8042",
    "Name": "广州校区南校园"
  },
  {
    "ImageUrl": "https://gym.sysu.edu.cn/uploads/....jpg",
    "IsActive": true,
    "Identity": "2eb97732-e4c9-4785-9605-35fc882b56d3",
    "Name": "广州校区北校园"
  }
]
```

---

## 3. 场馆类型、运动项目与费用模板

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/venuetype` | 204 | 无；管理端全量 |
| `GET` | `/api/venuetype/all` | 200 | 无；**学生端首选**，含排期与规则 |
| `GET` | `/api/venuetype/{Identity}` | 200 | 路径参数：场馆类型 GUID |
| `GET` | `/api/venuetype/{Identity}/feetemplates` | 200 | 路径参数：场馆类型 GUID；返回该类型的费用模板 |
| `GET` | `/api/sporttypes` | 200 | 无；运动项目字符串数组（如「乒乓球」） |
| `POST` | `/api/venuetype` | 未执行 | body：场馆类型对象 |
| `PUT` | `/api/venuetype/{Identity}` | 未执行 | body：同 `POST` |
| `DELETE` | `/api/venuetype/{Identity}` | 未执行 | 无 |
| `GET` | `/api/FeeTemplate` | 401 | 管理员专属；参数 `page`、`itemsPerPage` |

**`/api/venuetype/all` 单个元素字段**

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `Identity` | string | 场馆类型 GUID（预约、时段查询的 `venueTypeId`） |
| `Name` | string | 类型名（如「南校园新体育馆乒乓球室」） |
| `Campus` | string | 所属校区 `Identity` |
| `Address` | string | 文字地址（如「南校园新体育馆」） |
| `Description` | string | 富文本说明（含扣费规则、停开通知） |
| `SportType` | string | 运动项目 |
| `ImageUrl` | string | 配图 |
| `BookingType` | string | 预约模型，实测值 `Resource`（按场地资源预约） |
| `Schedules` | array | 开放排期：`StartDate`/`EndDate`/`Days`（0=周日）/`TimeSlots[{Start,End}]` |
| `DefaultFeeTemplateIds` | array | 默认费用模板 GUID 列表 |
| `BlockedDates` | array | 停用日期 |
| `BookingRules` | object | 预约规则（人数上限、提前天数等，按场馆配置） |

**示例（截断）**

```json
{
  "Identity": "1bc10dc9-7a16-4f82-8cb7-5ce755a0ab40",
  "Name": "南校园新体育馆乒乓球室",
  "Campus": "159b8632-5a9c-4578-8b75-cd5b333e8042",
  "Address": "南校园新体育馆",
  "Description": "……<strong>扣费规则</strong>：1.预约发起时预约者与接受邀请者均需预付场地全额费用……",
  "SportType": "乒乓球",
  "ImageUrl": "https://gym.sysu.edu.cn/uploads/....jpg",
  "BookingType": "Resource",
  "Schedules": [
    {
      "StartDate": "2025-01-02",
      "EndDate": "2029-12-31",
      "Days": [1, 2, 3, 4, 5, 6, 0],
      "TimeSlots": [{ "Start": "08:00", "End": "09:00" }, { "Start": "09:00", "End": "10:00" }]
    }
  ],
  "DefaultFeeTemplateIds": ["13919ca6-a28c-4f5a-a720-1650bcfcd9d2"],
  "BlockedDates": [],
  "BookingRules": { "...": "按场馆配置" }
}
```

**费用模板字段（`/feetemplates`）**

| 字段 | 含义 |
| --- | --- |
| `Identity` | 模板 GUID |
| `Name` | 模板名（如「5/10-学生」＝运动时 5 元 / 现金 10 元） |
| `UserRole` | 适用身份：`学生` / `教职工` |
| `Timeslot` | 适用时段：`DayType`（如「全周」）、`StartTime`、`EndTime` |
| `CreditFee` | 运动时扣费（元） |
| `CashFee` | 现金收费（元） |

```json
[
  {
    "Identity": "13919ca6-a28c-4f5a-a720-1650bcfcd9d2",
    "Name": "5/10-教职工",
    "UserRole": "教职工",
    "Timeslot": { "DayType": "全周", "StartTime": "08:00", "EndTime": "22:30" },
    "CreditFee": 5,
    "CashFee": 10
  }
]
```

---

## 4. 场地与可用时段

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/venue` | 204 | 无；管理端全量 |
| `GET` | `/api/venue/{Identity}` | 200 | 路径参数：场地 GUID |
| `GET` | `/api/venue/type/{typeId}` | 200 | 路径参数：场馆类型 GUID；返回该类型下所有场地 |
| `GET` | `/api/venue/available-slots/range` | 200 | `venueTypeId`、`start`、`end`（`yyyy-MM-dd`） |
| `POST` | `/api/venue` | 未执行 | body：场地对象 |
| `PUT` | `/api/venue/{Identity}` | 未执行 | body：同上 |
| `DELETE` | `/api/venue/{Identity}` | 未执行 | 无 |
| `PUT` | `/api/venue/{Identity}/togglestatus` | 未执行 | body：`{"IsActive": true}` |
| `PUT` | `/api/venue/bulk-edit` | 未执行 | body：`{"Identities": [...], "UpdateData": {...}}` |

**场地字段（`/api/venue/{id}`）**

| 字段 | 含义 |
| --- | --- |
| `Identity` | 场地 GUID（预约 payload 的 `VenueId`） |
| `Name` | 场地名（如「南校园新体育馆乒乓球室-场地1」） |
| `TypeIdentity` | 所属场馆类型 GUID |
| `Capacity` | 单场地容量（人） |
| `Location` | 校区 GUID |
| `FeeTemplateIds` | 该场地绑定的费用模板 |
| `Schedules` | 场地级排期（结构与场馆类型一致） |
| `BlockedDates` | 停用日期 |
| `IsActive` | 是否启用 |

**可用时段（`/api/venue/available-slots/range`）**

返回「场地 → 该区间的每个时段」，端点是预约页的核心数据源。

| 字段 | 含义 |
| --- | --- |
| `VenueId` | 场地 GUID |
| `VenueName` | 场地名 |
| `Timeslots[]` | 时段列表 |
| `Timeslots[].Date` | 日期 `yyyy-MM-dd` |
| `Timeslots[].Start` / `End` | 时段起止 `HH:mm` |
| `Timeslots[].AvailableCapacity` | **剩余可约人数**；0 表示已满 |

```json
[
  {
    "VenueId": "3762dda3-1dce-43c9-a97b-7b9fa43a5a16",
    "VenueName": "南校园新体育馆乒乓球室-场地1",
    "Timeslots": [
      { "Date": "2026-11-30", "Start": "08:00", "End": "09:00", "AvailableCapacity": 3 },
      { "Date": "2026-11-30", "Start": "09:00", "End": "10:00", "AvailableCapacity": 3 }
    ]
  }
]
```

---

## 5. 预约（核心）

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/BookingRequestVenue` | 200 `[]` | `all`、`startDate`、`endDate`、`waitingList` |
| `GET` | `/api/BookingRequestVenue/VenueType/{venueTypeId}` | 200 | `startDate`、`endDate`、`waitingList`（该类型的占用表） |
| `GET` | `/api/BookingRequestVenue/{Identity}` | 404（示例 id） | 路径参数：预约 GUID |
| `GET` | `/api/BookingRequestVenue/Participants` | 200 `[]` | 无；我被邀请并待确认的预约 |
| `POST` | `/api/BookingRequestVenue` | 未执行 | body 见下（约 12 个字段） |
| `POST` | `/api/BookingRequestVenue/Occupancy` | 未确认 | body：占用对象；GET 会落到 `{id}` 路由，拿不到 405 证据 |
| `POST` | `/api/BookingRequestVenue/{Identity}/Participants` | 未执行 | body：`{"Participants": [...]}`（邀请同伴） |
| `POST` | `/api/BookingRequestVenue/{Identity}/Participants/Accept` | 未执行 | 无 body（`null`） |
| `POST` | `/api/BookingRequestVenue/{Identity}/Participants/Reject` | 未执行 | 无 body（`null`） |
| `DELETE` | `/api/BookingRequestVenue/{Identity}` | 未执行 | 无；取消预约 |
| `POST` | `/api/BookingRequestVenue/BatchCancel/{Identity}` | 未执行 | 无；按场馆类型批量取消 |
| `POST` | `/api/BookingRequestVenue/OccupancyinBatch` | 未执行 | body：批量占用对象 |
| `GET` | `/api/BookingRequestVenue/OccupancyinBatch?id={id}` | 200 `[]` | `id`：批量占用批次 GUID |

**列表查询参数**

| 参数 | 取值 | 含义 |
| --- | --- | --- |
| `all` | `true`/`false` | `false`＝只查自己的预约；`true`＝查全部（前端「所有预定」视图用） |
| `startDate` / `endDate` | `yyyy-MM-dd` | 时间窗；实测首页请求传的是 `2026-11-25~2026-12-10` 与 `2026-11-28~2026-12-05` |
| `waitingList` | `true`/`false` | `false`＝正式预约；`true`＝候补队列 |

> `all=true` 与 `waitingList=true` 的组合在本账号下都返回空数组（该账号无预约、无候补），
> 语义按前端调用点判断，属**推断**而非实测差异。

**预约对象字段（`VenueType/{id}` 占用表实测样本，已脱敏）**

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `Identity` | string | 预约 GUID |
| `Name` | string | 预约人姓名（实际接口返回真实姓名，示例已改） |
| `BookingId` | string | 对外单号，形如 `#RB-OBT2ANJVWM` |
| `UserId` | string | 预约人 NetID |
| `HostKey` | string | 预约人数据中心编号 |
| `VenueTypeId` | string | 场馆类型 GUID |
| `VenueId` | string | 场地 GUID |
| `VenueName` | string | 场地名 |
| `StartDateTime` / `EndDateTime` | string | **UTC** 起止时间 |
| `Participants` | array | 同伴（NetID 或用户对象列表） |
| `Status` | string | `Accepted`（已接受）/ `WaitingList`（候补）/ `Cancelled`（已取消） |
| `Description` | string | 描述；候补时为 `候补排队: <场馆名>` |
| `CreatedAt` / `UpdatedAt` | string | UTC 创建/更新时间 |
| `ActionedBy` | string | 操作人 `Identity` |
| `Charge` | number | 本单金额（元） |
| `IsCash` | bool | 是否现金模式（运动时余额不足） |

```json
[
  {
    "Identity": "cff43c7f-736c-4163-812a-32f96416cac2",
    "Name": "张三",
    "BookingId": "#RB-OBT2ANJVWM",
    "UserId": "student01",
    "HostKey": "26100001",
    "VenueTypeId": "1bc10dc9-7a16-4f82-8cb7-5ce755a0ab40",
    "VenueId": "3762dda3-1dce-43c9-a97b-7b9fa43a5a16",
    "VenueName": "南校园新体育馆乒乓球室-场地1",
    "StartDateTime": "2026-11-29T00:00:00Z",
    "EndDateTime": "2026-11-29T01:00:00Z",
    "Participants": [],
    "Status": "Accepted",
    "Description": "南校园新体育馆乒乓球室",
    "CreatedAt": "2026-11-27T04:28:24.789Z",
    "UpdatedAt": "2026-11-27T04:28:24.874Z",
    "ActionedBy": "student01",
    "Charge": 5,
    "IsCash": false
  }
]
```

**创建预约的请求体（未执行）**

```json
{
  "Identity": "c1a2b3c4-1111-4abc-9def-0123456789ab",
  "BookingId": "<genToken(Identity)>",
  "UserId": "student01",
  "VenueTypeId": "1bc10dc9-7a16-4f82-8cb7-5ce755a0ab40",
  "VenueBookings": [
    {
      "VenueId": "3762dda3-1dce-43c9-a97b-7b9fa43a5a16",
      "VenueName": "南校园新体育馆乒乓球室-场地1",
      "TimeSlots": [{ "Date": "2026-11-30T00:00:00.000Z", "Start": "08:00", "End": "09:00" }]
    }
  ],
  "Participants": [],
  "Status": "Accepted",
  "Description": "南校园新体育馆乒乓球室",
  "CreatedAt": "2026-11-29T02:00:00.000Z",
  "UpdatedAt": "2026-11-29T02:00:00.000Z",
  "ActionedBy": "student01",
  "IsCash": false,
  "Charge": 5
}
```

说明（均来自同一个调用点）：

- `Identity` 由前端 `generateUUID()` 生成（标准 UUID v4：`xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx`，
  `x` 取随机十六进制，`y` 取 `8|9|a|b`）。
- `BookingId` 由 `genToken(Identity)` 生成，**不能自己编**——算法见下。
- 候补预约把 `Status` 设为 `WaitingList`、`VenueId`/`VenueName` 设为 `null`，
  `Description` 写 `候补排队: <场馆名>`。
- `Charge`/`IsCash` 由前端按费用模板与「运动时余额」预算：余额不足→ `IsCash: true`
  且 `Charge` 用现金价。
- 响应形如 `{"Code":200,"Result":{...}}`；`Code` 非 200 即失败，`Result` 为原因。

### 5.1 `BookingId` 是怎么生成的（客户端）

前端把 `genToken` 放在一个 Rust 编译的 WebAssembly 模块里（`/wasm.wasm`，
导出 `gen_token`）。算法如下：

```
BookingId = md5_hex("SYSU888BOOKING-" + Identity + str(epoch_seconds)) + "." + str(epoch_seconds) + "." + hashStr
```

- `Identity`：客户端刚生成的 UUID v4 字符串（含连字符）。
- `epoch_seconds`：`Math.floor(Date.now() / 1000)`，即**客户端当前秒级时间戳**。
- `hashStr`：组件的 `hashStr` 数据字段，实测为 `null` → 传空串，所以第三段通常是空的。
- 盐 `SYSU888BOOKING-` 是 wasm 里的常量。

**等价实现（不需要 wasm）**

```python
import hashlib, time

def gen_token(identity: str, hash_str: str = "") -> str:
    epoch = int(time.time())
    h = hashlib.md5(f"SYSU888BOOKING-{identity}{epoch}".encode()).hexdigest()
    return f"{h}.{epoch}.{hash_str}"
```

**实测输出**

```
gen_token("c1a2b3c4-1111-4abc-9def-0123456789ab", 1795913442)
  -> 7c75c335e191996d83f31f5bc474141c.1795913442.
gen_token("student01", 1795913442)
  -> e665a9a264047fabf4a01ecc99af4c56.1795913442.
```

输出固定三段：`md5 十六进制(32 位)` + `.` + `epoch` + `.` + `hashStr`。
最后一段为空时，字符串以 `.` 结尾。

**两个必须注意的边界**

1. **epoch 按 i32 截断**。wasm 里的时间戳是 32 位有符号数；实测传入
   `99999999999` 时，wasm 实际按 `99999999999 & 0xFFFFFFFF = 1215752191` 计算 md5，
   输出尾部也显示 `1215752191`。正常时间戳（2026 年 ≈ 1.79e9）不会触发，但
   自己实现时**先截断再算 md5**，否则与前端不一致。
2. **同一秒内同一 `Identity` 必然得到相同 `BookingId`**（md5 无随机盐）。
   要生成不同的单，必须换 `Identity`（新 UUID）或跨秒。

---

## 6. 支付与订单

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/payment/CreateOrder/{bookingIdentity}` | 200（**有副作用**） | `attempt`（重试次数/序号） |
| `POST` | `/api/payment/Verification` | 未执行 | body：支付回调校验对象 |
| `POST` | `/api/bookingrequestvenue/pay` | 未执行 | body：`{"OrderId","BookingIdentity","Amount",...}` |
| `GET` | `/api/bookingrequestvenue/order/{orderId}` | 404（示例 id） | 路径参数：订单号 |
| `PUT` | `/api/bookingrequestvenue/order/{orderId}/status` | 未执行 | body：`{"Status":"...","UpdatedDate":"<ISO>"}` |
| `GET` | `/api/bookingrequestvenue/cashtransaction` | 200 `[]` | 无；当前用户的现金待缴流水 |

> **注意：`CreateOrder` 是 GET 但会写数据。** 实测用不存在的预约 id 调用，
> 服务端仍生成了一条订单并返回 `{"Identity":"202611290025244212368","Name":"x"}`。
> 做只读探测时**不要**把它放进批量爬取列表。

**`/api/payment/CreateOrder/{id}` 响应字段**

| 字段 | 含义 |
| --- | --- |
| `Identity` | 支付订单号（时间戳风格字符串） |
| `Name` | 订单名/标题（实测取的是传入的 booking id 文本） |

其余字段随支付渠道返回，实测样本被服务端裁剪，未完整观测。

---

## 7. 运动时（信用额度）

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/Credit/Me` | 200 | 无；**当前用户钱包** |
| `GET` | `/api/Credit` | 401 | 管理员：`Page`、`PageSize`、`SearchFilter`、`TypeFilter`、`WalletId` |
| `GET` | `/api/Credit/Find` | 401 | 管理员：同上 |
| `PUT` | `/api/Credit/{netId}` | 未执行 | body：钱包更新对象 |
| `DELETE` | `/api/Credit/{netId}` | 未执行 | 无 |
| `POST` | `/api/Credit/batch-add` | 未执行 | body：批量发放对象 |
| `POST` | `/api/Credit/batch-clear` | 未执行 | 无 body（`null`） |
| `POST` | `/api/Credit/upload-excel` | 未执行 | `multipart/form-data`，字段 `file` |

**`/api/Credit/Me` 字段**

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `Identity` / `UserId` | string | NetID |
| `HostKey` | string | 数据中心编号 |
| `WalletId` | string | 钱包类型，实测 `SPORT` |
| `Name` | string | 姓名（已脱敏） |
| `Type` | string | 身份，实测 `学生` |
| `Credits` | number | 运动时余额（元） |
| `CashWallet` | number | 现金钱包余额（元） |
| `validSwimmer` | bool | 是否持有有效游泳证（深水池准入） |
| `IsCashOnly` | bool | 是否只能用现金（欠费/异常账户） |
| `IsAdmin` | bool | 是否管理员 |

```json
{
  "Identity": "student01",
  "UserId": "student01",
  "HostKey": "26100001",
  "WalletId": "SPORT",
  "Name": "张三",
  "Type": "学生",
  "Credits": 485,
  "CashWallet": 0,
  "validSwimmer": true,
  "IsCashOnly": false,
  "IsAdmin": false
}
```

---

## 8. 游泳证

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/swimmer/me` | 200 | 无；当前用户的证（数组） |
| `GET` | `/api/swimmer` | 200 | 管理员；全部游泳证 |
| `GET` | `/api/swimmer/applications` | 401 | 管理员；待审申请 |
| `POST` | `/api/swimmer` | 未执行 | body：申请对象（含健康证明） |
| `POST` | `/api/swimmer/approve/{id}?date={yyyy-MM-dd}` | 未执行 | 审批通过并写有效期 |
| `POST` | `/api/swimmer/reject/{id}?reason={text}` | 未执行 | 驳回原因 |
| `DELETE` | `/api/swimmer/{id}` | 未执行 | 删除 |

**`/api/swimmer/me` 字段**

| 字段 | 含义 |
| --- | --- |
| `Identity` | 证件 GUID |
| `UserId` / `Name` / `HostKey` | 持证人 |
| `Campus` / `Notes` | 校区、备注 |
| `ValidUntil` | 有效期（UTC） |
| `Type` | 类型，实测 `student` |
| `Status` | `approved` / `pending` / `rejected` |
| `ApplicationDate` | 申请时间（UTC） |
| `PhysicalExamDate` | 体检日期（UTC） |
| `HealthCertificationUrl` | 健康证明图片地址 |

```json
[
  {
    "Identity": "6a7d3811-13e3-4d33-a1b2-38df7be68f8e",
    "UserId": "student01",
    "Name": "张三",
    "Campus": null,
    "Notes": null,
    "ValidUntil": "2027-09-29T16:00:00Z",
    "HostKey": "26100001",
    "Type": "student",
    "Status": "approved",
    "ApplicationDate": "2025-04-26T09:16:47.276Z",
    "PhysicalExamDate": "2026-01-01T00:00:00Z",
    "HealthCertificationUrl": "https://gym.sysu.edu.cn/uploads/....jpg"
  }
]
```

---

## 9. 交易流水

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/transaction` | 200 | `UserId`、`StartDate`、`EndDate`、`Page`、`PageSize` |
| `GET` | `/api/transaction/Me` | 200 | 无（或 `Page`/`PageSize`）；当前用户分页流水 |
| `GET` | `/api/transaction/{Identity}` | 404（示例 id） | 交易 GUID；不存在时返回 `Transaction with Identity ... not found.` |
| `GET` | `/api/transaction/Booking/{bookingIdentity}` | 200 `[]` | 按预约查流水 |
| `GET` | `/api/transaction/UserId/{netId}` | 200 | 按用户查流水（不分页，返回数组） |
| `GET` | `/api/Transaction/cashTransaction` | 200 | `startDate`、`endDate`；现金流水（返回体很大） |
| `POST` | `/api/transaction` | 未执行 | body：交易对象 |
| `PUT` | `/api/transaction/{Identity}` | 未执行 | body：同上 |
| `DELETE` | `/api/transaction/{Identity}` | 未执行 | 无 |

**分页响应（`/api/transaction/Me`）**

| 字段 | 含义 |
| --- | --- |
| `Transactions` | 交易数组（空时为 `[]`） |
| `TotalCount` | 总条数 |
| `Page` / `PageSize` | 当前页 / 页大小（默认 1 / 10） |

```json
{ "Transactions": [], "TotalCount": 0, "Page": 1, "PageSize": 10 }
```

**单条交易字段（`/api/transaction/UserId/{netId}` 实测，27 条）**

| 字段 | 含义 |
| --- | --- |
| `Identity` | 交易 GUID |
| `UserId` | 用户 NetID |
| `HostKey` | 数据中心编号（实测为 `null`） |
| `Date` | 交易时间（UTC） |
| `Description` | 摘要（如「初始化」） |
| `BookingId` | 关联预约 GUID（充值时 `null`） |
| `Amount` | 本次变动金额（元） |
| `Balance` | 变动后余额（元） |
| `TransactionType` | 类型，实测 `Credit`（运动时充值） |

```json
[
  {
    "Identity": "6fcab99b-a7be-4ca4-af86-da5ef4e5f8ef",
    "UserId": "student01",
    "HostKey": null,
    "Date": "2025-01-15T10:47:04.037Z",
    "Description": "初始化",
    "BookingId": null,
    "Amount": 500,
    "Balance": 500,
    "TransactionType": "Credit"
  }
]
```

> `/api/Transaction/cashTransaction`（大写 T）能取到 2 MB 级数据，其中混有他人记录，
> 本文不引用其内容。

---

## 10. 收藏

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/favorites` | 200 | 无；当前用户收藏列表 |
| `GET` | `/api/favorites/{venueId}` | 200 `true` | 是否已收藏该场地（返回布尔标量） |
| `POST` | `/api/favorites/{venueId}` | 未执行 | 无 body（`null`） |
| `DELETE` | `/api/favorites/{venueId}` | 未执行 | 无 |

**字段（`/api/favorites`）**

| 字段 | 含义 |
| --- | --- |
| `Identity` | 收藏记录 GUID |
| `UserId` | 用户 NetID |
| `VenueId` | 场地 GUID |
| `CreatedAt` | 收藏时间（UTC） |

```json
[
  {
    "Identity": "0d907d22-6886-4669-ba9d-fa4166f0f469",
    "UserId": "student01",
    "VenueId": "802fbfda-f9f6-41c8-9c72-685247f07c73",
    "CreatedAt": "2026-03-17T15:13:59.802Z"
  }
]
```

---

## 11. 消息

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/messagemanagement` | 200 | `page`、`pageSize`、`searchQuery` |
| `GET` | `/api/messagemanagement/{Identity}` | 200 | 消息 GUID |
| `POST` | `/api/messagemanagement` | 未执行 | body：`{Recipients, Subject, Content, ...}` |
| `PUT` | `/api/messagemanagement/{Identity}` | 未执行 | body：同上 |

**响应结构**

| 字段 | 含义 |
| --- | --- |
| `TotalCount` / `Page` / `PageSize` | 分页信息 |
| `Messages[]` | 消息数组 |
| `Messages[].Identity` | 消息 GUID |
| `Messages[].Recipients` | 收件 NetID 数组 |
| `Messages[].Subject` / `Content` | 标题 / 正文 |
| `Messages[].SentAt` / `UpdatedAt` | 发送 / 更新时间（UTC） |
| `Messages[].Status` | 状态 |
| `Messages[].Sender` | 发件人 |

```json
{
  "TotalCount": 82,
  "Page": 1,
  "PageSize": 2,
  "Messages": [
    {
      "Identity": "f51ee023-e40d-4072-b720-0acc32357503",
      "Recipients": ["student01", "student02"],
      "Subject": "……",
      "Content": "……",
      "SentAt": "2026-11-20T02:00:00Z",
      "UpdatedAt": "2026-11-20T02:00:00Z",
      "Status": "Sent",
      "Sender": "admin01"
    }
  ]
}
```

> 收件人列表是真实 NetID 集合，属于个人信息，采集时只取结构与条数。

---

## 12. 通知与新闻

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/News/active` | 200 | 无；首页通知（含长正文） |
| `GET` | `/api/News/hidden` | 401 | 管理员；被隐藏的公告 id |
| `GET` | `/api/News/{Identity}` | 200 | 公告 GUID |
| `GET` | `/api/News` | 500 | 管理端列表；`typeFilter`、`searchQuery`、`page`、`itemsPerPage`（缺参会 500） |
| `POST` | `/api/News` | 未执行 | body：公告对象 |
| `PUT` | `/api/News/{Identity}` | 未执行 | body：同上 |
| `DELETE` | `/api/News/{Identity}` | 未执行 | 无 |

**字段**

| 字段 | 含义 |
| --- | --- |
| `Identity` | 公告 GUID |
| `Title` | 标题 |
| `Type` | 类型，实测 `announcement` |
| `Content` | 富文本正文（含 `<br/>`、`<strong>`） |
| `PublishDate` | 发布时间（UTC） |
| `ValidTo` | 有效期截止（UTC） |
| `IsPublished` | 是否已发布 |
| `IsPopUp` | 是否弹窗提示 |
| `Owner` | 发布者 |

```json
[
  {
    "Identity": "e2d29f91-a392-49b4-afac-88e16dd1fd21",
    "Title": "现金支付使用说明",
    "Type": "announcement",
    "Content": "当用户的运动时账户少于等于0时，系统自动启动现金收费模式。……",
    "PublishDate": "2026-09-01T00:00:00Z",
    "ValidTo": "2027-09-01T00:00:00Z",
    "IsPublished": true,
    "IsPopUp": false,
    "Owner": "admin01"
  }
]
```

---

## 13. 日程模板

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/scheduletemplate` | 200 | 无 |
| `POST` | `/api/scheduletemplate` | 未执行 | body：模板对象 |
| `PUT` | `/api/scheduletemplate/{Identity}` | 未执行 | body：同上 |
| `DELETE` | `/api/scheduletemplate/{Identity}` | 未执行 | 无 |

**字段**

| 字段 | 含义 |
| --- | --- |
| `Identity` | 模板 GUID |
| `Name` | 模板名（如「游泳池时段」「通用时段」） |
| `Schedule` | 排期对象，结构与场馆类型的 `Schedules[0]` 相同 |

```json
[
  {
    "Identity": "2f3da8a4-00dc-4230-8dbd-9a7fe317995c",
    "Name": "游泳池时段",
    "Schedule": {
      "StartDate": "2025-01-02",
      "EndDate": "2025-12-31",
      "Days": [1, 2, 3, 4, 5, 6, 0],
      "TimeSlots": [
        { "Start": "06:30", "End": "08:00" },
        { "Start": "16:30", "End": "18:00" },
        { "Start": "19:30", "End": "21:00" }
      ]
    }
  }
]
```

---

## 14. 占用（临时占用/排期）

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/occupancy` | 401 | 管理员；无查询参数 |
| `GET` | `/api/occupancy/available-capacity` | 401 | 管理员；`venueId`、`date`、`startTime`、`endTime` |
| `GET` | `/api/occupancy/available-venues` | 401 | 管理员；`venueTypeId`、`startDateTime`、`endDateTime` |
| `POST` | `/api/occupancy` | 未执行 | body：占用对象 |
| `DELETE` | `/api/occupancy/{Identity}` | 未执行 | 无 |
| `POST` | `/api/occupancy/batch-cancel` | 未执行 | body：批量取消对象 |

查询参数名取自前端调用点的 `params` 对象（`venueId`/`date`/`startTime`/`endTime`、
`venueTypeId`/`startDateTime`/`endDateTime`），因学生账号 401，**未做参数有效性实测**。

---

## 15. 黑名单

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/blacklist` | 401 | 管理员；无查询参数 |
| `POST` | `/api/blacklist` | 未执行 | body：黑名单对象 |
| `PUT` | `/api/blacklist/{Identity}` | 未执行 | body：同上 |
| `DELETE` | `/api/blacklist/{Identity}` | 未执行 | 无 |

---

## 16. 管理员与用户

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/admin` | 401 | 管理员列表，无查询参数 |
| `GET` | `/api/admin/{Identity}` | 401 | 单个管理员 |
| `GET` | `/api/admin/userProfile` | 401 | 当前登录者的管理员档案 |
| `GET` | `/api/admin/audit/{Identity}` | 401 | 审计记录 |
| `POST` | `/api/admin` | 未执行 | body：管理员对象 |
| `DELETE` | `/api/admin/{Identity}` | 未执行 | 无 |
| `GET` | `/api/User` | 200 | `page`、`itemsPerPage`、`typeFilter`、`searchQuery` |
| `GET` | `/api/User/Staff/{netId}` | 404 | 路由存在但参数不是 NetID（实测 404），参数名未确认 |
| `POST` | `/api/User` | 未执行 | body：用户对象 |
| `PUT` | `/api/User/{Identity}` | 未执行 | body：同上 |
| `DELETE` | `/api/User/{Identity}` | 未执行 | 无 |
| `GET` | `https://booking.sysu.edu.cn/external/api/User/datacenter/user?xgh={netId}` | 未验证 | 数据中心人员查询（跨域子系统） |

**`/api/User` 分页字段**

| 字段 | 含义 |
| --- | --- |
| `TotalPages` / `CurrentPage` | 总页数 / 当前页 |
| `ItemsPerPage` | 每页条数（实测默认 10，用 `itemsPerPage` 可改） |
| `TotalUsers` | 总人数 |
| `Users[]` | 用户数组 |

**`Users[]` 字段**：`Identity`、`Name`、`NetId`、`HostKey`、`UserType`、`Email`、
`Password`、`Description`、`IsActive`、`Accounts`。

> `Password` 是服务端原样返回的字段，本文不给出任何值，也不建议在实际调用中读取。

---

## 17. 报表与上传

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/api/Reports/BookingRequestVenue/export` | 超时（大文件） | `startDate`、`endDate` 等导出参数 |
| `POST` | `/api/Reports/BookingRequestVenue/close/{Identity}` | 未执行 | 关闭某批次报表 |
| `POST` | `/api/upload-image` | 未执行 | `multipart/form-data`，字段 `file` |
| `POST` | `/api/Credit/upload-excel` | 未执行 | `multipart/form-data`，字段 `file` |

导出接口在本机 20 秒内没有返回（响应体为表格文件），**未取得文件格式与字段**。

---

## 调用方法

### 取 token

用统一会话层的 CLI：

```powershell
cd E:\SysuerSkills\sysu_assistant
py -3.14 -m sysu_auth token get gym          # 脱敏输出
py -3.14 -m sysu_auth token get gym --show   # 输出完整 token
```

输出：

```json
{"ok": true, "action": "token_get", "target": "gym",
 "host": "gym.sysu.edu.cn", "kind": "bearer",
 "token": "<前8位>…(1469 chars)", "shown": false}
```

**token 只在本次进程内存活，不落盘。** 每次调用都要重新取。

会话失效时重登：

```powershell
py -3.14 -m sysu_auth login gym --force
```

### 调用接口

```powershell
curl.exe -sS --noproxy '*' -H "Authorization: Bearer <token>" `
  -H "Referer: https://gym.sysu.edu.cn/" `
  "https://gym.sysu.edu.cn/api/Credit/Me"
```

> **只带 token 不够。** WAF 还需要 `safeline_bot_challenge_ans` Cookie。
> `curl.exe` 这条命令能通，是因为 curl 会带上系统里已有的 Cookie——
> 但**前提是那个 Cookie 是新解的**。若返回的是 HTML 挑战页（`Content-Type:
> text/html`）而不是 JSON，就是这个原因：重新解一次挑战（`login gym --force`），
> 或用 `sysu_auth` 的会话发请求（它已带应答 Cookie）。

Python 侧注意：`requests` 直连 `*.sysu.edu.cn` 会因证书链报
`CERTIFICATE_VERIFY_FAILED`，需用 `sysu_auth.http.build_session()`
（内部注入系统证书库）而不是裸 `requests.get`。

### 响应判读

| 现象 | 原因 |
| --- | --- |
| `Content-Type: text/html` 且内容是 `WEB 应用防火墙` | WAF 挑战——token 或应答 Cookie 缺失/过期 |
| `Content-Type: application/problem+json` + `401` | token 无效或该接口需要管理员权限 |
| `Content-Type: application/json` | 正常 |

## 已知未覆盖

- **写接口的完整请求体**：预约创建已从调用点完整还原；其余写接口（消息、公告、
  费用模板、黑名单、管理员、用户、占用）的 body 由各表单组件拼装，未逐字段验证。
- **token 有效期**：前端写死 `expires_in: 3600`，服务端实际策略未验证。
- **`all` / `waitingList` 的真实差异**：本账号无预约记录，两种取值都返回 `[]`。
- **报表导出**：文件格式、字段、大小限制未确认。
- **支付链路**：`fee.sysu.edu.cn` 网关与 `Verification` 回调的报文未展开（属外部系统）。
- **`/api/payment/CreateOrder` 的副作用边界**：已确认它会创建订单，但重复调用的幂等性未验证。