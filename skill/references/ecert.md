# 电子证明平台业务参考

## 适用范围

查询与申请电子成绩单、电子证明、在学证明、英语四六级成绩证明、录取证明、勤工助学证明、获奖证明、保密审查证明、推免资格证明、住宿证明、助教经历证明、高考成绩证明等电子文件。使用前需确认存在实际执行工具和适用权限。

## 登录与会话（由 Python 模块获取）

会话不自行拼装：按 Skill 的「会话与认证」，用随 Skill 提供的 `sysuer_assistant` 模块取得 ecert 会话；模块内部完成整条登录链路、远端验证并缓存令牌，调用方不得自行实现登录或拼认证参数。

| 命令 | 作用 |
|---|---|
| `python -m sysuer_assistant login ecert` | 取得 ecert 会话（优先复用有效缓存，`--force` 强制重登） |
| `python -m sysuer_assistant status ecert` | 只读检查已有会话，不触发登录 |
| `python -m sysuer_assistant token get ecert` | 取本目标 JWT（默认脱敏，`--show` 输出完整值） |

模块内部链路（仅作说明，不要求调用方实现）：

1. **CAS 会话**：service 指向 `GET https://ecert.sysu.edu.cn/api/engine-system/cas/mangeLogin`（注意拼写为 `mangeLogin`，非 `manageLogin`），CAS 登录后消费 ticket 回跳。
2. **取回调签名**：CAS 回跳落地页为 `/Integrated_platform/login?err=0&signature=<128 位十六进制>`，signature 只存在于这一跳的查询串。
3. **signature 换令牌**：`POST /api/User/login`，请求体 `{"roleId": 3, "signature": <signature>, "loginType": 4}`（`roleId=3` 学生、`loginType=4` 统一身份认证），响应 `result.data[0].token` 为 489 字符 JWT。前端把它写进 `sessionStorage['X-Authorization']`。

模块把令牌随会话缓存落盘，回放时还原成 `X-Authorization` 头。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| 头 `X-Authorization` | 必需 | JWT 令牌，服务端鉴权唯一依据；仅带该头、不带任何 Cookie 即可通过全部 `/api/*` 接口；由 `sysuer_assistant` 模块取得，见上节 |
| Cookie `ecert_token` | 仅缓存用 | 本地会话缓存里借用的 Cookie 名，服务端不读；回放时还原成 `X-Authorization` 头 |
| 头 `Referer` | 必需 | 缺失返回 403（WAF） |
| 头 `User-Agent` | 建议保留 | WAF 存在 UA 黑名单策略，保留浏览器 UA 更稳妥 |
| 头 `Content-Type: application/json` | 仅 POST JSON 需要 | GET 不需要 |

最简请求：`X-Authorization: <JWT>` + `Referer: https://ecert.sysu.edu.cn/Integrated_platform/`；POST 请求体为 JSON。

## 查询接口

以下接口全部经浏览器实际操作触发捕获、并用 Python 独立复验（真实账号、只带 `X-Authorization` 头）；仅供网页渲染的前端初始化调用（语言、菜单、权限、字典、系统配置、纸张类型、发送模式等）未收录。第 4 列为单行 JSON 请求体骨架；括号内标注含义与必填性。

**申请链路辅助**

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询可申请文件类型列表 | POST | `/api/engine-dzpz/ElectronicFile/getFilePrintType` | `{"userId":"学号（必填，来自 getCASLoginData 或 JWT 载荷 iss）"}`（实测返回全部文件类型，每项含 `vcPrintTypeId`、`printType`（类型名）、`fileProerty`（文件属性）、`vcReportName`（报表名）、`vcentity`、`certSort`、`isMs`、`printer` 等） | 只读（申请链路第 1 步） |
| 申请预检（计费与产品信息） | POST | `/api/engine-dzpz/ElectronicFile/getPayProductInfoEx` | `{"userId":"学号（必填）","products":[<文件类型项>]}`（products 元素来自 getFilePrintType 响应项，补 `checkout:false`、`productName`（=printType）、`vcid`（=vcPrintTypeId）、`productNum`（份数）；实测返回 `free`（是否免费）、`payCountPrice`（总价）、products（含 `vcid`、`productName`、`productNum`、`msg`、`status`）） | 只读（申请链路第 2 步，不产生订单） |
| 查询文件预览图与文件标识 | POST | `/api/engine-dzpz/ElectronicFile/getPrintFilePictures` | `{"userId":"学号（必填）","list":[{"fileProperty":"文件类型标识（必填）","userId":"学号（必填）"}]}`（实测返回 `pdfFile`、`pdfSerialId`、`fileUrl`、`smallImageList`；`pdfSerialId` 与 `fileUrl` 是后续 `webDownloadDoc` 必需的入参） | 只读（申请链路第 3 步） |

**记录与个人信息**

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询订单列表（申请记录） | POST | `/api/engine-dzpz/ElectronicFile/userOrderList` | `{"size":20,"page":1}`（size=每页数量（必填），page=页码（必填，从 1 起）；实测返回本人订单，含 `orderId`、`createTime`、`payWay`、`tradeStatus` 等） | 只读 |
| 查询订单详情 | POST | `/api/engine-dzpz/ElectronicFile/userOrderDetails` | `{"orderId":"订单标识（必填，来自 userOrderList 响应）"}`（实测返回订单完整信息：`orderId`、`productName`、`createTime`、`sendStatus`、`sendNum`、`downloadType`、`blockId`、`fileStatus`、`effectiveTime` 等） | 只读 |
| 查询推免生记录 | POST | `/api/engine-middleware/candidateOrder/listByStudent` | `{"page":1,"size":10}`（实测返回「没有数据」，接口本身可用） | 只读 |
| 查询学历学位申请记录 | POST | `/api/engine-middleware/certificatePrintApply/getListByStudent` | `{"userId":"学号（必填）"}`（实测返回「没有数据」，接口本身可用） | 只读 |
| 查询学历学位申请日志 | POST | `/api/engine-middleware/certificatePrintApply/getLogsListByStudent` | `{}`（实测返回「没有数据」，接口本身可用） | 只读 |
| 查询用户 CAS 登录数据 | POST | `/api/User/getCASLoginData` | `{}`（实测返回本人信息：`userId`、`name`、`schoolCode`、`roleId`、`identityType`、`printer`、`profession` 等，以及 `token`） | 只读；含个人资料，仅必要时最小化使用 |

## 操作接口（文件下载）

以下接口经浏览器真实操作触发捕获并复验。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 下载已申请的电子文件（本地） | POST | `/api/engine-dzpz/Pay/webDownloadDoc` | `{"userId":"学号（必填）","fileName":"文件名（必填，如 排名证明_）","products":[{"vcid":"文件类型标识（必填）","productName":"产品名（必填）","productNum":"份数（必填）","msg":"产品编码（必填，来自 getPayProductInfoEx 响应）","status":"状态码（必填，来自 getPayProductInfoEx 响应，实测为 0）","pdfSerialId":"文件序列号（必填，来自 getPrintFilePictures 响应）","fileUrl":"文件哈希（必填，来自 getPrintFilePictures 响应）"}]}`（实测返回 ZIP 二进制流（PK 头），即下载的电子文件包） | 写入（下载文件；需先经预检与预览步骤，且免费或已支付） |

## 结果解释

- 文件申请链路分四步：① `getFilePrintType` 拿类型列表（键为 `vcPrintTypeId`）；② `getPayProductInfoEx` 预检（返回 `free:true` / 总价 0 / 产品 `msg` / `status`，免费直接可下载）；③ `getPrintFilePictures` 拿 `pdfSerialId` / `fileUrl`；④ `webDownloadDoc` 下载 ZIP（PK 头二进制流）。「发送到邮箱」分支需 `toEmail` 等字段，未深入（避免真实发邮件）。
- 订单列表（`userOrderList`）即「申请记录」页数据源，`orderId` 是单笔申请的标识。
- 「推免生记录」「学历学位申请记录」对应各自接口，无数据时返回 `errcode:1「没有数据」`，属正常空结果，不是鉴权失败。

## 限制

- `manageMenu`、`getListByStudent`、`getLogsListByStudent`、`candidateOrder/listByStudent` 等接口存在，但未收录渲染用途条目；空数据（`errcode:1「没有数据」`）属正常结果，不是鉴权失败。
- 登录与会话一律通过 `sysuer_assistant` 模块取得（`login ecert` / `status ecert` / `token get ecert`），不自行实现登录或拼认证参数；认证失败时说明当前会话不可用及可行的下一步。
- 涉及个人成绩、学籍、申请记录时只返回用户请求所需字段。
