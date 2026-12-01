# 缴费大厅业务参考

## 适用范围

查询当前账号的待缴、选交费用，交费情况，付款记录，退费记录及个人信息，并导出付款凭据或已开具票据的 PDF。只在当前 Agent 可调用且用户具备访问权限时使用。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| 头 `token: <token>` | 必需 | **裸值，非 Bearer**；token 经 CAS ticket → `/client/api/client/auth/netId/login` 换取 |
| Cookie | 无需 | `JSESSIONID`/`sessionId` 均可省 |
| 头 `User-Agent` / `Referer` | 可省 | 缺失仍 200 |
| 头 `Content-Type` | 可省 | 建议保留 `application/json` |

最简请求：仅 `token: <值>` + JSON body。成功判据 `code==200`。

## 查询接口

第 4 列按请求格式给出参数：本业务为 JSON 请求体，以单行 JSON 骨架呈现；括号内标注含义与必填性。以下路径均相对于 `/client/api`，请求需携带 `Content-Type: application/json`。除“导出付款凭据 PDF”直接返回文件流外，本表接口返回 JSON。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询待缴费用列表 | POST | `/client/necessary/list` | `{}`（无业务参数，查询当前账号可见待缴项目） | 只读 |
| 查询默认票据抬头 | POST | `/base/title/getdefaultTitleByCode` | `{"code":"TICKET_BILL_RISE"}`（票据抬头类型代码，必填；待缴费用页使用该固定值） | 只读 |
| 查询注册缴费凭证类型 | POST | `/client/combo/reg/credential/type/list` | `{}`（无业务参数，查询页面使用的注册缴费凭证类型） | 只读 |
| 查询缴费凭证类型 | POST | `/client/combo/credential/type/list` | `{}`（无业务参数，查询页面使用的缴费凭证类型） | 只读 |
| 查询选交费用列表 | POST | `/client/chooce/list` | `{}`（无业务参数，查询当前账号可见选交项目） | 只读 |
| 查询年度交费情况 | POST | `/client/record/feelist` | `{"year":2026}`（年度，必填；具体年份为四位整数，`null` 表示全部，`-1` 表示无区间年度） | 只读 |
| 查询交费情况详情 | POST | `/client/record/feelist/detail` | `{"arrearId":"欠费记录 ID（必填，取自交费情况列表）"}` | 只读 |
| 查询付款记录 | POST | `/client/record/paymentlist` | `{"startTime":"开始时间（必填，格式 YYYY-MM-DD HH:mm:ss）","overTime":"结束时间（必填，格式 YYYY-MM-DD HH:mm:ss）"}` | 只读 |
| 查询付款记录详情 | POST | `/client/record/paymentlist/detail` | `{"orderNo":"订单编号（必填，取自付款记录列表）","outPayNo":"外部支付流水号（必填，取自付款记录列表）"}` | 只读 |
| 查询退费记录 | POST | `/client/refund/list` | `{}`（无业务参数，查询当前账号退费记录） | 只读 |
| 查询退费及原交费详情 | POST | `/client/refund/refund/detail` | `{"refundDetailId":"退费明细 ID（必填，取自退费记录列表）"}` | 只读 |
| 查询个人信息 | POST | `/client/person/getUserInfo` | `{}`（无业务参数，查询当前账号人员与票据信息） | 只读 |
| 查询系统参数 | POST | `/sys/param/get` | `{"code":"REFUND_FILE_REMARK","paramType":101}`（参数代码与类型均必填；交费情况页使用该固定组合查询退费说明） | 只读 |
| 获取票据导出令牌 | POST | `/client/record/feelist/ticket` | `{"arrearId":"欠费记录 ID（必填，取自交费情况列表）"}` | 只读 |
| 导出付款凭据 PDF | POST | `/client/record/exportPdf` | `{"downloadToken":"下载令牌（必填，取自付款记录详情响应的 data.downloadToken）"}` | 只读导出 |

### 导出 PDF

付款凭据导出：在付款记录页先调用 `/client/record/paymentlist/detail` 获取 `data.downloadToken`，再将其作为 JSON 请求体调用 `/client/record/exportPdf`。该接口直接返回 PDF 文件流，不是 JSON；已确认响应类型为 `application/pdf`，文件内容以 `%PDF-` 开头，页面保存文件名为“支付凭据.pdf”。

以下路径均相对于站点根目录；票据详情页返回 HTML，PDF 下载接口返回文件流：

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 打开电子票据详情页 | GET | `/client/api/client/record/getTicketImg` | 查询参数 `token`（必填，取自票据导出令牌响应的 `data[0].token`） | 只读 |
| 下载电子票据 PDF | GET | `/colleges-proxy/peripheral/queryBill/downloadFile.do` | 查询参数 `fbillBatchCode`（票据代码，必填）、`fbillNo`（票据号码，必填）、`appId`（应用标识，必填）、`ciphertext`（票据访问密文，必填）、`method=DISPLAYH5`（固定值，必填）；均从电子票据详情页上下文取得，不得自行构造 | 只读导出 |

票据导出顺序：先按欠费记录获取票据令牌，再打开电子票据详情页，最后使用页面生成的下载链接获取 PDF。已确认下载响应为 `application/pdf`，文件内容以 `%PDF-` 开头。

## 操作接口

未收录已确认可执行的缴费、票据修改或订单提交接口。待缴列表查询不代表可代用户付款。

## 结果解释

JSON 查询接口返回包含 `code`、`data`、`message` 的对象；PDF 导出接口返回文件流，不按该结构解析。待缴费用与选交费用列表位于 `data`；空列表表示当前查询未返回对应项目。两个凭证类型接口的 `data` 为类型列表，已确认条目包含 `id`、`code`、`name`、`englishName`、`type` 字段。默认票据抬头接口返回抬头信息，仅按用户问题展示必要字段。

已确认的列表与详情字段：

- 年度交费情况 `data` 条目：`itemName`、`itemId`、`intervalId`、`realPay`、`orderNo`、`ticketed`、`personCode`、`webShowRefund`、`onlyApplyRefundMoney`、`default`；详情 `data` 包含 `intervalName`、`intervalEnglishName`、`itemName`、`itemEnglishName`、`isPursued`、`itemId`、`needMoney`、`delayMoney`、`needAllMoney`、`payRecordVOS`、`alreadymoney`、`nowMoney`，其中 `payRecordVOS` 条目包含 `payTypeName`、`payMoney`、`payTime`。
- 付款记录 `data` 条目：`orderNo`、`money`、`payTypeName`、`payTime`、`outPayNo`；详情 `data` 包含 `orderNo`、`money`、`stateStr`、`createTime`、`payType`、`payTime`、`ticketTitle`、`downloadToken`、`details`，其中 `details` 条目包含 `itemName`、`payMoney`。`downloadToken` 用于导出付款凭据 PDF，不应在回复中展示。
- 退费记录 `data` 条目：`itemName`、`itemId`、`intervalId`、`refundMoney`、`refundDate`、`statusStr`、`refundDetailId`、`orderDetailId`、`webShowRefund`；详情 `data` 分为 `pay` 与 `refund`，分别包含原交费和退费金额、方式、日期及明细 ID。
- 个人信息 `data`：`id`、`code`、`name`、`deptName`、`credentialNo`、`mobile`、`email`、`title`、`taxNumber`、`userType`。其中证件号码、手机号、邮箱、票据抬头和税号属于个人信息，只按用户问题展示必要字段。
- 系统参数 `data` 条目：`id`、`code`、`value`、`paramType`、`displayed`。
- 票据导出令牌 `data` 条目：`itemName`、`payMoney`、`payTime`、`ticketNum`、`ticketCode`、`token`。`token` 仅用于当次票据详情访问，不应在回复中展示。

## 限制

待缴与选交项目的完整字段结构无法从空列表响应确认。付款记录页面默认查询当前月份，调用时应按用户指定范围构造起止时间。付款凭据 PDF 导出应使用目标付款记录详情返回的 `downloadToken`；票据 PDF 导出仅适用于已开具票据，`appId` 与 `ciphertext` 必须取自对应票据详情页，不得复用其他票据或自行生成。修改密码、保存个人信息、缴费及退费申请不属于本文档已收录能力。缴费行为会产生财务影响；如 Agent 无明确可用的缴费操作能力，应说明无法代缴，不得根据列表查询构造缴费请求。