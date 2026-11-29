# 综合能源业务参考

## 适用范围

查询普通用户可见的水电账单、用量、房间余额及用户通知。仅在当前 Agent 确有相应调用工具和授权时使用；不要将管理员、设备控制或不可用服务端点作为用户能力。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架；括号内标注含义与必填性。用户与房间标识只能从授权上下文取得，不写具体值。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询水费账单列表 | POST | `/cwbs/mobile/room/bill/list` | `{"roomCode":"授权房间标识（必填，缺失报错）","billStatus":"账单状态筛选（可选，取值来自页面配置）","startDate":"起始日期（可选）","endDate":"结束日期（可选）"}` | 只读 |
| 查询水费账单详情 | GET | `/cwbs/mobile/room/bill/get/{billId}` | 路径参数 `{billId}=账单标识（必填，来自本人账单列表）`；无查询参数 | 只读；详情路径有记录，但需服务实际返回 |
| 查询月度用水统计 | POST | `/cwbs/month/usage/stats` | `{"roomCode":"授权房间标识（必填，缺失报错）","staticsMonth":"统计月份（必填，yyyy-MM）"}` | 只读 |
| 查询用户用水量统计 | POST | `/cwbs/user/usage/stats` | `{}`（无参数） | 只读 |
| 查询用水余额预警状态 | GET | `/cwbs/balanceWarningConfig/isNeedWarn` | 无参数 | 只读 |
| 查询用电账单列表 | POST | `/ele/mobile/billRecord` | `{"roomCode":"授权房间标识（必填，缺失报错）","id":"记录主键（可选，来自账单列表）","useEleType":"用电类型（可选，取值来自页面配置）","billStatus":"账单状态（可选，取值来自页面配置）","startDate":"起始日期（可选）","endDate":"结束日期（可选）","billType":"账单类型（可选，取值来自页面配置）"}` | 只读 |
| 查询每日用电明细 | POST | `/ele/wechat/eleConsume` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","startDate":"起始日期（必填）","endDate":"结束日期（必填）"}` | 只读 |
| 查询用电量概况 | GET | `/ele/wechat/eleSituation` | `username=用户标识（必填，仅从授权上下文取得，不写具体值）` | 只读 |
| 查询用电余额预警状态 | GET | `/ele/wechat/ele/isWarningBalance` | 无参数 | 只读 |
| 查询房间钱包余额 | GET | `/pay/roomBalance` | `roomCode=授权房间标识（必填，来自授权上下文）` | 只读 |
| 查询余额账单 | POST | `/record/balance/bill` | `{"billType":"账单类型筛选（必填，取值来自页面配置）"}` | 只读 |
| 查询房间余额交易明细 | POST | `/record/roomBalance/detail` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","dateType":"账期类型（必填，取值来自页面配置）","dateRange":"账期范围（必填，取值来自页面配置）","id":"记录标识（可选，取值来自页面配置）","tradeTime":"交易时间（可选，取值来自页面配置）"}` | 只读；响应可用性未确认 |
| 查询本人综合能源通知分页 | POST | `/kbmp/base/system/notice/user/page` | `{"page":"页码（必填）","size":"每页条数（必填）"}` | 只读 |
| 查询通知详情 | GET | `/kbmp/base/system/notice/details/query` | `id=通知标识（必填，来自通知列表）` | 只读 |
| 查询校园卡订单 | GET | `/pay/order/weCard/query` | `outTradeNo=外部订单流水标识（必填，来自订单记录）` | 只读；接口路径有记录，当前响应受会话/订单状态限制 |
| 查询微信订单 | GET | `/pay/order/wx/query` | `outTradeNo=外部订单流水标识（必填，来自订单记录）` | 只读；接口路径有记录，响应可用性未确认 |

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 支付水费账单 | POST | `/cwbs/mobile/room/bill/pay` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","billAmount":"账单金额（必填，元，按待付账单汇总）","idList":["待支付账单标识（必填，来自本人账单列表）"],"isMobile":"是否移动端（必填，固定语义，取值来自页面配置）","rechargeChannel":"充值渠道（必填，固定语义，取值来自页面配置）","rechargeMethod":"充值方式（必填，固定语义，取值来自页面配置）"}` | 财务写入；未执行验证，不可据此视为可用 |
| 支付电费账单 | POST | `/ele/mobile/pay/bill/recharge` | `{"roomCode":"授权房间标识（必填，来自授权上下文）","actualBillAmount":"实缴金额（必填，元）","useTypeEleAndMoneyList":["用电类型与金额明细（必填，来自账单选择；内部字段名未确认）"],"rechargeType":"充值类型（必填，固定语义，取值来自页面配置）"}` | 财务写入；未执行验证 |
| 充值房间钱包 | POST | `/pay/recharge/zdPay` | `{"payAmount":"支付金额（必填，分）","body":"充值描述（必填，文本）","rechargeChannel":"充值渠道（必填，固定语义，取值来自页面配置）","accountType":"账户类型（必填，固定语义，取值来自页面配置）","rechargeType":"充值类型（必填，固定语义，取值来自页面配置）","params":{"roomCode":"授权房间标识（必填）"},"remark":"备注（可选，文本）"}` | 财务写入；未执行验证 |
| 扣费模式余额操作 | POST | `/pay/balance` | `{"deductionMode":"扣费模式（必填，取值来自页面配置）"}` | 可能影响账户；未执行验证 |

## 结果解释

水电账单接口返回账单记录及状态；统计接口返回用量或月度变化；余额接口返回账户可用余额；通知接口返回本人可见公告及详情。只呈现与用户查询相关的金额、日期、状态和汇总。

## 限制

账单、房间及用量结果属于个人/居住信息。部分账单和统计路径的源记录只观察到缺参响应，完整成功结果未确认；订单详情接口也未确认稳定可用。水电缴费和充值接口均未执行验证，不能当作可用能力。管理员审批、房间维护、设备控制及不可用服务不纳入。