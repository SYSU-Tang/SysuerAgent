# 综合能源业务参考

## 适用范围

查询普通用户可见的水电账单、用量、房间余额及用户通知。仅在当前 Agent 确有相应调用工具和授权时使用；不要将管理员、设备控制或不可用服务端点作为用户能力。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| 头 `Authorization: Bearer <token>` | 必需 | 缺失报 `code=1000 token格式错误`；token 经 CAS ticket → `/kbp/auth/third/h5/casLogin/{ticket}` 换取（JWT `tokenType=Mobile`） |
| Cookie | 无需 | 仅带 Cookie 不带 Authorization 报 1000 |
| 头 `User-Agent` / `Referer` | 可省 | 缺失不改变鉴权判定 |

已知限制：经 CAS 换取的 Mobile token 会被服务端判为过期（`code=1002`），本系统查询当前不可用；在澄清服务端时效/会话绑定问题前不要依赖该 token。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架；括号内标注含义与必填性。用户与房间标识只能从授权上下文取得，不写具体值。以下路径均相对于综合能源 H5 的 `/kbp` 服务前缀；页面实际请求需保留该前缀。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询水费账单列表 | POST | `/cwbs/mobile/room/bill/list` | `{"roomCode":"授权房间标识（必填，缺失报错）","billStatus":"账单状态筛选（可选，取值来自页面配置）","startDate":"起始日期（可选）","endDate":"结束日期（可选）"}` | 只读 |
| 查询水费账单详情 | GET | `/cwbs/mobile/room/bill/get/{billId}` | 路径参数 `{billId}=账单标识（必填，来自本人账单列表）`；无查询参数 | 只读；页面实测返回成功 |
| 查询每日用水明细 | POST | `/cwbs/day/usage/stats` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","startDate":"起始日期（必填，yyyy-MM-dd）","endDate":"结束日期（必填，yyyy-MM-dd）","useWaterType":"用水类型（可选；页面“全部”不传，具体类型取值来自字典）"}` | 只读；页面实测返回成功 |
| 查询月度用水统计 | POST | `/cwbs/month/usage/stats` | `{"roomCode":"授权房间标识（必填，缺失报错）","staticsMonth":"统计月份（必填，yyyy-MM）"}` | 只读 |
| 查询用户用水量统计 | POST | `/cwbs/user/usage/stats` | `{}`（无参数） | 只读 |
| 查询用水余额预警状态 | GET | `/cwbs/balanceWarningConfig/isNeedWarn` | 无参数 | 只读 |
| 查询用电账单列表或详情 | POST | `/ele/mobile/billRecord` | `{"roomCode":"授权房间标识（必填，缺失报错）","id":"记录主键（可选；传入时查询本人单条账单详情）","useEleType":"用电类型（可选，取值来自页面配置）","billStatus":"账单状态（可选，取值来自页面配置）","startDate":"起始日期（可选）","endDate":"结束日期（可选）","billType":"账单类型（可选，取值来自页面配置）"}` | 只读；列表与详情均经页面实测返回成功 |
| 查询每日用电明细 | POST | `/ele/wechat/eleConsume` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","startDate":"起始日期（必填，yyyy-MM-dd）","endDate":"结束日期（必填，yyyy-MM-dd）","useEleType":"用电类型（可选；页面“全部”不传，具体类型取值来自字典）"}` | 只读；页面实测返回成功 |
| 查询用电量概况 | GET | `/ele/wechat/eleSituation` | `username=用户标识（必填，仅从授权上下文取得，不写具体值）` | 只读 |
| 查询用电余额预警状态 | GET | `/ele/wechat/ele/isWarningBalance` | 无参数 | 只读 |
| 查询房间钱包余额 | GET | `/pay/roomBalance` | `roomCode=授权房间标识（必填，来自授权上下文）` | 只读 |
| 查询余额账单 | POST | `/record/balance/bill` | `{"billType":"账单类型筛选（必填，取值来自页面配置）"}` | 只读 |
| 查询房间余额交易明细 | POST | `/record/roomBalance/detail` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","dateType":"账期类型（必填，页面按月份查询时使用 MONTH）","dateRange":"账期范围（必填，yyyy-MM）","id":"记录标识（可选，取值来自页面配置）","tradeTime":"交易时间（可选，取值来自页面配置）"}` | 只读；页面实测返回成功 |
| 查询本人综合能源通知分页 | POST | `/kbmp/base/system/notice/user/page` | `{"page":"页码（必填）","size":"每页条数（必填）"}` | 只读 |
| 查询通知详情 | GET | `/kbmp/base/system/notice/details/query` | `id=通知标识（必填，来自通知列表）` | 只读 |
| 查询校园卡订单 | GET | `/pay/order/weCard/query` | `outTradeNo=外部订单流水标识（必填，来自订单记录）` | 只读；接口路径有记录，当前响应受会话/订单状态限制 |
| 查询微信订单 | GET | `/pay/order/wx/query` | `outTradeNo=外部订单流水标识（必填，来自订单记录）` | 只读；接口路径有记录，响应可用性未确认 |
| 查询本人授权房间列表 | POST | `/admin/sys/personRoom/list` | `{"username":"用户标识（必填，仅从授权上下文取得）"}` | 只读；用于取得后续水电、账单和余额查询所需的授权房间标识 |
| 查询房间信息 | POST | `/ele/wechat/area/getRoom` | `{"roomCode":"授权房间标识（必填，来自本人授权房间列表）"}` | 只读；页面实测返回成功 |
| 查询当前登录用户信息 | GET | `/auth/userInfo` | 无参数 | 只读；仅使用当前授权会话 |
| 查询移动端用户信息 | GET | `/admin/applet/sys/user/getUserInfo` | 无参数 | 只读；仅使用当前授权会话 |
| 查询用户角色 | GET | `/auth/app/getRole` | `username=用户标识（必填，仅从授权上下文取得）` | 只读；用于普通用户页面初始化，不扩展管理员能力 |
| 校验用户区域登录状态 | GET | `/auth/verifyUserLoginByArea` | `username=用户标识（必填，仅从授权上下文取得）` | 只读；页面实测返回成功 |
| 查询普通用户应用菜单 | POST | `/auth/app/menu2` | `{"appChannel":"应用渠道（必填，H5 页面使用数值 2）","memberType":"成员类型（必填，普通用户页面使用数值 1）","roleType":"角色类型（必填，普通用户页面传空字符串）"}` | 只读；仅返回当前用户可见菜单 |
| 查询能源类型字典 | GET | `/admin/sys/dateDictionary/group` | `group=energy_type（必填，固定分组）` | 只读；用于水费、电费账单分类展示 |
| 查询用水类型字典 | GET | `/cwbs/pbs/sys/dataDictionary/group` | `groups=useWaterType（必填，固定分组）` | 只读；用于水费详情和每日用水筛选 |
| 查询用电类型字典 | GET | `/ele/pbs/sys/dataDictionary/group` | `groups=USE_ELE_TYPE（必填，固定分组）` | 只读；用于电费详情和每日用电筛选 |
| 查询充值方式配置 | GET | `/ele/mobile/h5/rechargeMethod` | 无参数 | 只读；仅查询配置，不发起充值 |

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 支付水费账单 | POST | `/cwbs/mobile/room/bill/pay` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","billAmount":"账单金额（必填，元，按待付账单汇总）","idList":["待支付账单标识（必填，来自本人账单列表）"],"isMobile":"是否移动端（必填，固定语义，取值来自页面配置）","rechargeChannel":"充值渠道（必填，固定语义，取值来自页面配置）","rechargeMethod":"充值方式（必填，固定语义，取值来自页面配置）"}` | 财务写入；未执行验证，不可据此视为可用 |
| 支付电费账单 | POST | `/ele/mobile/pay/bill/recharge` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","actualBillAmount":"实缴金额（必填，元）","useTypeEleAndMoneyList":["用电类型与金额明细（必填，来自账单选择；内部字段名未确认）"],"rechargeType":"充值类型（必填，固定语义，取值来自页面配置）"}` | 财务写入；未执行验证 |
| 充值房间钱包 | POST | `/pay/recharge/zdPay` | `{"payAmount":"支付金额（必填，分）","body":"充值描述（必填，文本）","rechargeChannel":"充值渠道（必填，固定语义，取值来自页面配置）","accountType":"账户类型（必填，固定语义，取值来自页面配置）","rechargeType":"充值类型（必填，固定语义，取值来自页面配置）","params":{"roomCode":"授权房间标识（必填）"},"remark":"备注（可选，文本）"}` | 财务写入；未执行验证 |
| 扣费模式余额操作 | POST | `/pay/balance` | `{"deductionMode":"扣费模式（必填，取值来自页面配置）"}` | 可能影响账户；未执行验证 |

## 结果解释

水电账单接口返回账单记录及状态；每日明细接口按日期范围返回用量，类型筛选取值为空时页面省略对应字段；统计接口返回用量或月度变化；余额接口返回账户可用余额，钱包明细按 `MONTH` 与 `yyyy-MM` 查询；通知接口返回本人可见公告及详情。房间列表先提供授权房间标识，字典接口提供水电类型展示值。只呈现与用户查询相关的金额、日期、状态和汇总。

## 限制

账单、房间及用量结果属于个人/居住信息。本次已通过授权页面验证水费账单列表与详情、用电账单列表与详情、每日水电明细、月度用水统计、用户用水量统计、房间余额、钱包明细、通知分页与详情，以及上表所列初始化和字典查询；其他仅有源记录的统计或订单路径仍需以服务端实际响应为准。水电缴费和充值接口均未执行验证，不能当作可用能力。管理员审批、房间维护、设备控制及不可用服务不纳入。