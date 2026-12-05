# 综合能源业务参考

## 适用范围

查询普通用户可见的水费、电费账单与用量、房间钱包（余额、交易明细、充值）及用户通知。仅在当前 Agent 确有相应调用工具和授权时使用；不要将管理员、设备控制或不可用服务端点作为用户能力。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| 头 `Authorization: Bearer <token>` | 必需 | 缺失报 `code=1000 token格式错误`；token 经 CAS ticket → `/kbp/auth/third/h5/casLogin/{ticket}` 换取（JWT `tokenType=Mobile`） |
| Cookie | 无需 | 仅带 Cookie 不带 Authorization 报 1000 |
| 头 `User-Agent` / `Referer` | 可省 | 缺失不改变鉴权判定 |
| 支付网关域名的会话 Cookie | 提交支付网关时使用 | `fee.sysu.edu.cn` 的表单提交沿用该域名下已建立的 Cookie，不携带 Bearer |

已知限制：经 CAS 换取的 Mobile token 会被服务端判为过期（`code=1002`），本系统查询当前不可用；在澄清服务端时效/会话绑定问题前不要依赖该 token。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架；括号内标注含义与必填性。用户与房间标识只能从授权上下文取得，不写具体值。以下路径除支付网关外均相对于综合能源 H5 的 `/kbp` 服务前缀；页面实际请求需保留该前缀。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询当前登录用户信息 | GET | `/auth/userInfo` | 无参数 | 只读；返回姓名与用户标识 |
| 查询移动端用户信息，包括用户房间和用户标识 | GET | `/admin/applet/sys/user/getUserInfo` | 无参数 | 只读；返回姓名、用户标识、房间标识 |
| 查询本人授权房间列表 | POST | `/admin/sys/personRoom/list` | `{"username":"用户标识（必填，取自 userInfo）"}` | 只读 |
| 查询水费账单列表 | POST | `/cwbs/mobile/room/bill/list` | `{"roomCode":"授权房间标识（必填，缺失报错）"}`；`billStatus`、`startDate`、`endDate` 为可选筛选（页面未使用，取值来自页面配置） | 只读；返回该房间全部账单，不随月份变化 |
| 查询水费账单详情 | GET | `/cwbs/mobile/room/bill/get/{billId}` | 路径参数 `{billId}=账单标识（必填，来自本人账单列表）`；无查询参数 | 只读 |
| 查询每日用水明细 | POST | `/cwbs/day/usage/stats` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","startDate":"起始日期（必填，yyyy-MM-dd）","endDate":"结束日期（必填，yyyy-MM-dd）","useWaterType":"用水类型（可选；页面“全部”不传，具体类型取值来自字典）"}` | 只读 |
| 查询月度用水统计 | POST | `/cwbs/month/usage/stats` | `{"roomCode":"授权房间标识（必填，缺失报错）","staticsMonth":"统计月份（必填，yyyy-MM，取自页面月份选择）"}` | 只读 |
| 查询用户用水量统计 | POST | `/cwbs/user/usage/stats` | 空请求体（无参数） | 只读；返回上月、本月用水量与变化量 |
| 查询用水余额预警状态 | GET | `/cwbs/balanceWarningConfig/isNeedWarn` | 无参数 | 只读 |
| 查询用电账单列表 | POST | `/ele/mobile/billRecord` | `{"roomCode":"授权房间标识（必填，缺失报错）","billType":"账单类型（必填，默认为 1）"}` | 只读 |
| 查询用电账单详情 | POST | `/ele/mobile/billRecord` | `{"id":"记录主键（必填，来自本人账单列表）","roomCode":"授权房间标识（必填）"}` | 只读；与列表同一路径，按是否传 `id` 区分 |
| 查询每日用电明细 | POST | `/ele/wechat/eleConsume` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","startDate":"起始日期（必填，yyyy-MM-dd，取所选月份首日）","endDate":"结束日期（必填，yyyy-MM-dd，取所选月份末日）","useEleType":"用电类型（可选；页面“全部”不传，具体类型取值来自字典）"}` | 只读 |
| 查询用电量概况 | GET | `/ele/wechat/eleSituation` | `username=用户标识（必填，取自 userInfo，不写具体值）` | 只读；返回上月、本月用电量与变化量 |
| 查询用电余额预警状态 | GET | `/ele/wechat/ele/isWarningBalance` | 无参数 | 只读 |
| 查询房间钱包余额 | GET | `/pay/roomBalance` | `roomCode=授权房间标识（必填，来自授权上下文）` | 只读 |
| 查询余额账单 | POST | `/record/balance/bill` | `{"billType":"账单类型筛选（必填，取值来自页面配置）"}` | 只读 |
| 查询房间余额交易明细 | POST | `/record/roomBalance/detail` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","dateType":"账期类型（必填，按月份查询时固定传 month）","dateRange":"账期范围（必填，yyyy-MM）","id":null,"tradeTime":""}`；`id` 与 `tradeTime` 为占位字段，按空值提交 | 只读 |
| 查询本人综合能源通知分页 | POST | `/kbmp/base/system/notice/user/page` | `{"page":"页码（必填）","size":"每页条数（必填）"}` | 只读 |
| 查询通知详情 | GET | `/kbmp/base/system/notice/details/query` | `id=通知标识（必填，来自通知列表）` | 只读 |
| 查询校园卡订单 | GET | `/pay/order/weCard/query` | `outTradeNo=外部订单流水标识（必填，来自订单记录）` | 只读；接口路径有记录，当前响应受会话/订单状态限制 |
| 查询微信订单 | GET | `/pay/order/wx/query` | `outTradeNo=外部订单流水标识（必填，来自订单记录）` | 只读；接口路径有记录，响应可用性未确认 |
| 查询房间信息 | POST | `/ele/wechat/area/getRoom` | `{"roomCode":"授权房间标识（必填，来自本人授权房间列表）"}` | 只读 |
| 查询用户角色 | GET | `/auth/app/getRole` | `username=用户标识（必填）` | 只读；用于普通用户页面初始化，不扩展管理员能力 |
| 校验用户区域登录状态 | GET | `/auth/verifyUserLoginByArea` | `username=用户标识（必填）` | 只读 |
| 查询能源类型字典 | GET | `/admin/sys/dateDictionary/group` | `group=energy_type（必填，固定分组）` | 只读；用于水费、电费账单分类展示 |
| 查询用水类型字典 | GET | `/cwbs/pbs/sys/dataDictionary/group` | `groups=useWaterType（必填，固定分组）` | 只读；用于水费详情和每日用水筛选 |
| 查询用电类型字典 | GET | `/ele/pbs/sys/dataDictionary/group` | `groups=USE_ELE_TYPE（必填，固定分组）` | 只读；用于电费详情和每日用电筛选 |
| 查询充值方式配置 | GET | `/ele/mobile/h5/rechargeMethod` | 无参数 | 只读；仅查询配置，不发起充值 |

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 支付水费账单 | POST | `/cwbs/mobile/room/bill/pay` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","billAmount":"账单金额（必填，数值，元，取自所选账单）","idList":["待支付账单标识（必填，单张账单时为一个元素）"],"isMobile":"是否移动端（必填，固定取布尔值 true）","rechargeChannel":"充值渠道（必填，固定取数值 6）","rechargeMethod":"充值方式（必填，固定取数值 16）"}` | 财务写入 |
| 支付电费账单 | POST | `/ele/mobile/pay/bill/recharge` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","actualBillAmount":"实缴金额（必填，数值，元，两位小数）","useTypeEleAndMoneyList":[{"billAmount":"分项金额（必填，数值，元，两位小数）","useEleType":"用电类型（必填，固定取数值 1）","idList":["待支付账单标识（必填，单张账单时为一个元素）"]}],"rechargeType":"充值类型（必填，固定取数值 16）"}` | 财务写入 |
| 充值房间钱包 | POST | `/pay/recharge/zdPay` | `{"payAmount":"支付金额（必填，数值，分，需大于 0）","body":"充值描述（必填，固定取文本“房间钱包充值”）","rechargeChannel":"充值渠道（必填，固定取数值 6）","accountType":"账户类型（必填，固定取数值 7）","rechargeType":"充值类型（必填，固定取数值 7）","params":{"roomCode":"授权房间标识（必填，取授权房间列表的第一项）"},"remark":"备注（可选，文本，取自用户输入）"}` | 财务写入；响应 `data` 对象为支付网关参数 |
| 提交支付网关 | POST | `https://fee.sysu.edu.cn/gateway/unifiedorder/pagepay` | `application/x-www-form-urlencoded`：将上一接口响应 `data` 的全部键值原样作为表单字段（必填，来自充值响应）；不跟随重定向 | 财务写入；支付地址在响应头 `Location` |
| 扣费模式余额操作 | POST | `/pay/balance` | `{"deductionMode":"扣费模式（必填，取值来自页面配置）"}` | 可能影响账户 |

## 缴费与充值流程

**房间钱包充值（两步）**：先调用 `/pay/recharge/zdPay` 取得支付参数，再把 `data` 对象整体作为表单提交到支付网关；网关返回 302，响应头 `Location` 即支付页面地址，需交由用户在浏览器中打开完成支付。两步之间不能替换参数，也不能自行拼接支付地址。金额以分传入且必须大于 0，否则请求不发出；充值对象固定为授权房间列表的第一项，不是水电页当前选中的房间，多房间时需先向用户确认目标房间。

**水费/电费缴费（单步）**：直接向对应缴费接口提交一次请求，响应 `msg` 为结果提示，随后重新查询账单列表确认状态变化。

**可支付判定**：账单列表中 `paymentStatus`（水费）或 `billStatus`（电费）为 `1` 的账单可发起支付；状态取值依次为 `1` 待缴费、`2` 缴费中、`3` 已缴费、`4` 缴费失败、`5` 无需缴费。仅对 `1` 展示支付入口，其余状态不重复提交。

**页面初始化顺序**：`/auth/userInfo` → `/admin/sys/personRoom/list` → 以第一个授权房间并行查询月度用量、账单列表、余额与钱包明细。多房间时每次请求都需携带所选房间的标识。

## 结果解释

- 水费账单列表：`billList[]`，含 `id`、`originalBillStartDate`/`originalBillEndDate`、`paymentStatus`、`useWaterTypeName`、`finalWaterUsage`、`waterPayment`、`paidPayment`。
- 水费账单详情：`paymentStatus`、账单起止日期、`currMeterReading`/`lastMeterReading`、`finalWaterUsage`、`unitPrice`、`waterPayment`、`paidPayment`、`unpaidPayment`、`remark`、`createTime`。
- 电费账单：`list[]`，含 `id`、`billPeriod`、`billStatus`、`currReportElectric`/`lastReportElectric`、`useElectric`、`name`、`campusName`、`areaInfo`、`unitPrice`、`totalUseAmount`、`payedUseAmount`、`billTime`；用量按“本次读数−上次读数”得出。
- 每日用电：`useEleByDayList[]`，含日期与当日用电量；月用水统计返回按日或按时的用量序列，用于绘制柱状图。
- 用量概况：用水统计返回 `lastMonthUsage`、`thisMonthUsage`、`growthUsage`；用电概况返回 `lastMonthUsage`、`currentMonthUsage`、`usageChange`。
- 钱包明细：`records[]` 按日期分组，含 `date` 与 `detailRecords[]`（`tradeTypeDesc`、`tradeTime`、`tradeAmount`、`name`、`username`）。
- 余额接口返回 `balance`；房间列表返回 `roomName`、`roomCode`、`areaInfo`。

只呈现与用户查询相关的金额、日期、状态和汇总。

## 限制

账单、房间及用量结果属于个人/居住信息。可用范围包括水费账单列表与详情、用电账单列表与详情、每日水电明细、月度用水统计、用户用水量统计、房间余额、钱包明细、通知分页与详情，以及上表所列初始化和字典查询；其他仅有源记录的统计或订单路径仍需以服务端实际响应为准。缴费与充值属财务写入，接口结构来自客户端实现，未经服务端验证，执行前须取得用户对金额与对象的明确确认；支付网关属外部域名，最终支付由用户在浏览器中完成，不代为提交或确认支付结果。
