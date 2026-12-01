# 体育场馆业务参考

## 适用范围

查询普通用户可见的校区、运动项目、场馆类型、费用规则、场地、开放时段、本人预约与候补信息。目录仅供 Agent 查阅；实际调用还须具备对应工具与权限。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| 头 `Authorization: Bearer <access_token>` | 必需 | 缺失被 WAF/鉴权拒绝 |
| Cookie `safeline_bot_token` | 必需 | WAF 机器人放行凭据 |
| Cookie `safeline_bot_challenge_ans` | 可省 | 仅首次解挑战换 bot_token 时需要；缓存复用阶段可省 |
| Cookie `.AspNetCore.*` | 可省 | 缺失仍成功 |
| 头 `User-Agent` / `Referer` | 可省 | 缺失仍成功 |

最简请求：`Authorization: Bearer <token>` + `Cookie: safeline_bot_token=<值>`。注意 `safeline_bot_token` 会过期，过期后需重新 `login gym` 解挑战刷新，否则返回 WAF 挑战 HTML。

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

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 创建场馆预约 | POST | `/api/BookingRequestVenue` | `{"Identity":"客户端生成的预约标识（必填，取值来自页面配置）","BookingId":"对外单号（必填，由页面令牌算法生成，取值来自页面配置）","UserId":"预约人标识（必填，仅从授权上下文取得）","VenueTypeId":"场馆类型标识（必填，来自类型列表）","VenueBookings":[{"VenueId":"场地标识（必填，候补时按页面规则置空）","VenueName":"场地名称（必填，候补时按页面规则置空）","TimeSlots":[{"Date":"预约日期（必填）","Start":"起始时刻（必填）","End":"结束时刻（必填）"}]}],"Participants":["参与者标识（可选，邀请同伴时提供）"],"Status":"预约状态（必填，正式预约或候补，取值来自页面配置）","Description":"场馆描述（必填，来自所选场馆）","CreatedAt":"创建时间（必填，由页面生成，取值来自页面配置）","UpdatedAt":"更新时间（必填，由页面生成，取值来自页面配置）","ActionedBy":"操作人（必填，由页面生成，取值来自页面配置）","IsCash":"是否现金支付（必填，按账户余额预算，取值来自页面配置）","Charge":"费用（必填，按费用模板预算，取值来自页面配置）"}` | 写入；源档案未执行验证，不可据此认定当前可用 |
| 邀请预约参与者 | POST | `/api/BookingRequestVenue/{Identity}/Participants` | 路径参数 `{Identity}=预约标识（必填，来自本人预约记录）`；请求体 `{"Participants":["被邀请人标识（必填，数组）"]}` | 写入；未执行验证 |

取消、候补变更与支付操作路径未在此确认。管理员维护接口不纳入普通用户能力。

## 结果解释

场馆类型与场地接口说明开放安排和空间信息；费用模板说明相应场馆收费规则；可用时段接口用于查询给定范围的可预约时间；预约与参与者接口用于查询本人预约、候补及待确认邀请。查询到空结果只表示该查询范围没有返回记录。

## 限制

多条管理端路径在普通用户角色下不可见，未纳入。预约创建/参与者邀请未执行验证；其请求体字段大部分由页面生成或预算，取值来自页面配置，不能手工编造。查询到可用时段不等于预约成功，也不保证后续仍有名额。