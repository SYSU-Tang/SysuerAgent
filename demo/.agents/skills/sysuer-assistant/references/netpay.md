# 网费业务参考

## 适用范围

查询个人网络服务、服务状态与账单信息。账户信息和账单属于个人数据，只返回用户所问的必要内容。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| Cookie `JSESSIONID` | 必需 | 网费会话唯一依据 |
| 登录附带的其它 Cookie | 可省 | 缺失仍成功 |
| 头 `User-Agent` / `Referer` | 可省 | 缺失仍成功 |
| 头 `Content-Type` | 可省 | 表单 body 仍被解析；建议保留 `application/x-www-form-urlencoded` |

最简请求：仅 `Cookie: JSESSIONID=<值>` + 表单 body。注意响应为**多个拼接的 JSON 对象**且 Content-Type 为 `text/html`，判活须用 `raw_decode` 取首个对象（含 `netid`/`id`），不能直接 `resp.json()`。

## 查询接口

本业务请求均为表单参数，第 4 列以 form-urlencoded 串给出；括号内标注含义与必填性。语义常量保留并标注含义，不写真实个人值或订单号。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询当前网络服务 | POST | `/netpay/c/site/bills` | `personal=1（本人服务·必填；0 为单位服务）&sortValue=排序方式（可选，服务升降序或过期日期升降序）&pageNo=页码（可选，从 1 开始）&pageSize=每页条数（可选）&account=列表重载标记（可选，取值来自页面配置）` | 只读 |
| 查询停用或恢复状态的服务 | POST | `/netpay/c/site/stopAndResumeList` | `personal=1（本人服务·必填）` | 只读 |
| 查询可选网络服务 | POST | `/netpay/c/site/listServices` | `personal=0（单位服务·必填；非单位角色可能返回空）` | 只读 |
| 查询当前服务资源信息 | POST | `/netpay/c/site/resource` | `personal=1（本人服务·必填；本接口按来源说明不区分个人/单位）` | 只读 |
| 查询本人订单列表 | POST | `/netpay/c/site/orders` | `pageNo=页码（可选，从 1 开始）` | 只读；本人订单 |
| 查询本人订单明细 | POST | `/netpay/c/site/order` | `id=订单标识（必填，来自本人订单列表）` | 只读；本人订单 |

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 修改联系信息 | POST | `/netpay/c/site/saveInfo` | `email=电子邮箱（必填，合法邮箱格式）&mobile=手机号（必填，11 位数字）&homePhone=家庭电话（可选，8 位数字）&officePhone=办公电话（可选，8 位数字）&address=联系地址（可选，最长 30 字符）`（具体值由用户提供，不在文档记录） | 写入；字段写入行为有记录，当前可用性未确认 |
| 停用或恢复服务 | POST | `/netpay/c/site/stop`；`/netpay/c/site/resume` | `serviceId=目标服务标识（必填，来自服务列表；暂停需剩余有效期达标，恢复需暂停时长达标）` | 写入；具体执行结果证据不足 |
| 准备续费订单 | POST | `/netpay/c/site/prepareOrder`；`/netpay/c/site/prepareOrder2` | prepareOrder：`type=web（网银场景·必填，取值来自页面配置）&serviceIds=服务标识（必填，数组以重复键展开，来自服务列表）&months=续费月数（必填，与服务一一对应，支持小数月）&moneys=金额（必填，与服务一一对应，按单价预算）`；prepareOrder2：`type=financial（校内转账场景·必填，取值来自页面配置）&serviceIds=服务标识（必填）&months=续费月数（必填）&moneys=金额（必填）&remark=备注（可选，开户场景含手续费语义，取值来自页面配置）` | 产生订单/财务影响；仅记录路径，不等同支付完成 |
| 继续支付 | POST | `/netpay/c/site/continueToPay`；`/netpay/c/site/continueToPay2` | `out_trade_no=待支付订单标识（必填，来自订单列表；continueToPay2 对应校内转账订单）` | 财务操作；未确认可执行 |
| 取消订单 | POST | `/netpay/c/site/cancelOrder` | `orderId=待取消订单标识（必填，来自订单列表）&type=订单类型（必填，web 网银/financial 校内转账，须与订单实际类型一致）` | 写入；未确认可执行 |

## 结果解释

查询结果用于概括个人服务项目、状态、期限、资源及本人订单状态。订单列表与明细只反映系统记录；订单准备、继续支付或取消等返回内容不能仅凭接口响应推断为最终支付或结算结果。

## 限制

文档只保留业务路径和语义参数，不包含个人账号字段或真实交易数据。写操作需有明确的当前执行能力；付款、停复服务、修改信息及取消订单必须先向用户说明事项与影响并获得明确确认。