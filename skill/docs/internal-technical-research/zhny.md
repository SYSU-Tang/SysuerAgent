# 综合能源 H5 接口参考

中山大学综合能源系统 `zhny.sysu.edu.cn` 的接口索引。

## 调用规则

1. **所有接口都在 `/kbp` 前缀下**，完整地址形如 `https://zhny.sysu.edu.cn/kbp/<path>`。
2. **鉴权靠 `Authorization` 请求头**，值是一枚 JWT（HS512），**不要加 `Bearer` 前缀**——直接放裸令牌。缺该头返回 `{"code":1000,"msg":"验证失败：token格式错误"}`。
3. **令牌通过Python脚本获取**。
4. **同一用户只认最新签发的令牌**。同时用两个会话登录会让先前的令牌立即失效，表现为 `code=1002 验证失败：过期的token`。
5. **GET 的参数放查询串，POST 的参数放 JSON body**（`Content-Type: application/json`）。把 POST 参数放进查询串会返回 `code=406 数据格式有误`；把 GET 参数放进 body 会返回 `code=204` + `Required request parameter 'xxx' ... is not present`。
6. 统一响应体是 `{"code":200,"msg":"操作成功","data":...}`；分页返回 `data.records`/`data.rows` + `data.total` + `data.size` + `data.current`。参数缺失类错误统一是 `code=204`，`msg` 里用 `|` 分隔缺哪几个字段（如 `username must not be null.|楼层编号不能为空`）。
7. `404` 与 `503` 表示后端路由已下线或对应微服务不在线，不是参数问题。
8. 带路径参数的接口（如 `/cwbs/mobile/room/bill/get/{billId}`）把 `{billId}` 换成真实账单 ID。

## 错误码

| code | 含义 | 处理 |
| --- | --- | --- |
| 200 | 成功 | 读 `data` |
| 204 | 必填参数缺失 | `msg` 用 `\|` 分隔缺哪几个字段 |
| 406 | 数据格式有误 | POST 参数放错位置（应在 body 而非查询串） |
| 500 | 业务异常 | 读 `msg`；可能是权限、房间未绑定设备、二维码过期等 |
| 1000 | 令牌格式错误 | 请求头缺少 `Authorization` 或令牌不可解析 |
| 1002 | 令牌过期 | 令牌被新登录顶掉了，重新用 ticket 换一枚 |
| 6011 | 退出登录 | `POST /kbp/auth/userLogout` 的正常返回 |
| 405 | 方法不支持 | 该路径实际用的是另一种 HTTP 方法 |
| HTTP 404 | 路由不存在 | 后端路由已下线 |
| HTTP 503 | 服务不可用 | 对应微服务未在线 |

## 1. 登录、鉴权与用户信息

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `GET` | `/auth/app/getRole` | 用户角色；参数：`username`=<学号>（学号/工号） | `{"code": 200, "msg": "操作成功", "data": {}}` |
| `POST` | `/auth/app/menu2` | 用户菜单；请求体：`appChannel`=<appChannel>、`memberType`=<memberType>、`roleType`=<roleType> | `{"code": 500, "msg": "系统繁忙请稍后再试!", "data": {}}` |
| `GET` | `/auth/cas/auth/getJsApiSign` | JS-API 签名；参数：`url`=<url>（跳转地址）；请求体：`url`=<url>（跳转地址） | `{"code": 500, "msg": "系统验证异常，请与管理员联系！", "data": {}}` |
| `GET` | `/auth/h5/getLoginUrl` | 登录跳转地址；参数：无 | `{"code": 200, "msg": "获取成功", "data": "https://cas.sysu.edu.cn/esc-sso/login?service=https://zhny.sysu.edu.cn/h5"}` |
| `GET` | `/auth/third/h5/casLogin/{ticket}` | CAS ticket 换令牌；路径参数：`{ticket}` 为 CAS 一次性票据，响应 `data` 即 JWT | `{"code": 200, "msg": "登录成功", "data": "<JWT>"}` |
| `GET` | `/auth/userInfo` | 当前用户信息；参数：无。响应 `data` 字段：`userId`、`username`、`name`、`status`、`password`、`remark`、`roleCodes`、`isVisitor` | `{"code": 200, "msg": "操作成功", "data": {"userId": 86630, "username": "24308152", "name": "唐贤标", "status": 1, "password": null, "remark": null, "roleCodes": [], "isVisitor": false, "personType": 0, "isMortal": 0, "serviceList": [], "startDate": null, "endDate": null, "loginApp": null, "promptChangeP...` |
| `GET` | `/auth/verifyUserLoginByArea` | 校验用户登录区域；参数：`username`=<学号>（学号/工号） | `{"code": 200, "msg": "操作成功", "data": {}}` |

## 2. 系统配置与房间

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `GET` | `/admin/sys/macro/getSysLogo` | 系统 Logo（base64）；参数：无 | `{"code": 200, "msg": "操作成功", "data": "BO9Y67/4al6vwZixX/d/iD1ri5xwAfvrU/6RrceQ9wpD+AP2j2IBYpOoad1iXFDiG1PXGGuwKaUWuKtuEcQ9x5hWoktFKeOwZvqxkpSuYJsuynVVpBBW7et/cSz/e6gvQbOGVutaI70nHVXfXasvV2VNID9P9lna5crKve1QwOE822uooe0WEt+BJcZHWMJN7gq2W4qdBY37fQCNFPCtJQ9yt5bczji6lb2OpUSqlBh5p/80VzMQdaXXxPQAakKpO1E...` |
| `POST` | `/admin/sys/personRoom/list` | 用户房间列表；请求体：`username`=<学号>（学号/工号）。响应 `data` 字段：`id`、`roomCode`、`roomName`、`areaInfo` | `{"code": 200, "msg": "操作成功", "data": [{"id": null, "roomCode": "4af4c0f962f769680162fbd6956433ea", "roomName": "602", "areaInfo": "广州校区东校园->至善园二号->602"}]}` |

## 3. 区域字典

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `GET` | `/admin/bus/area/listCampus` | 校区列表；参数：无。响应 `data` 字段：`id`、`code`、`name`、`sort`、`schoolCode` | `{"code": 200, "msg": "操作成功", "data": [{"id": 1, "creator": "huangjianfei", "createTime": "2025-02-26 10:09:37", "editor": null, "updateTime": "2025-12-05 18:12:44", "code": "XQ1", "name": "广州校区南校园", "sort": 1, "schoolCode": "SC0", "isDeleted": 0}, {"id": 2, "creator": null, "createTime": "2025-02...` |
| `GET` | `/admin/bus/area/listBuildingType` | 楼栋类型列表；参数：`campusCode`=<campusCode>（校区编码） | `{"code": 200, "msg": "操作成功", "data": [{"id": 1, "code": "BT101", "name": "学生宿舍", "parentCode": null, "parentName": null, "areaType": null, "flag": null, "tag": null, "creator": null, "createTime": null, "areaInfoName": null, "sort": 1}, {"id": 22, "code": "BT109", "name": "教师宿舍", "parentCode": nu...` |
| `GET` | `/admin/bus/area/listBuilding` | 楼栋列表；参数：`buildingTypeCode`=<buildingTypeCode>（楼栋类型编码） | `{"code": 200, "msg": "操作成功", "data": [{"id": 1, "code": "5D89833A7B156242E0537F2B16AC56F0", "name": "103", "parentCode": null, "parentName": null, "areaType": null, "flag": null, "tag": null, "creator": null, "createTime": null, "areaInfoName": null, "sort": 1}, {"id": 11, "code": "5D89833A7B1662...` |
| `GET` | `/admin/bus/area/listFloor` | 楼层列表；参数：`buildingCode`=<buildingCode>（楼栋编码） | `{"code": 200, "msg": "操作成功", "data": [{"id": 1, "code": "LC10110302", "name": "02层", "parentCode": null, "parentName": null, "areaType": null, "flag": null, "tag": null, "creator": null, "createTime": null, "areaInfoName": null, "sort": 0}, {"id": 11, "code": "LC10110303", "name": "03层", "parentC...` |
| `POST` | `/admin/bus/area/listRoom` | 房间列表；请求体：`floorCode`=<floorCode>（楼层编码）、`roomName`=<roomName>、`username`=<学号>（学号/工号） | `{"code": 200, "msg": "操作成功", "data": [{"id": null, "code": "2c96ab125fdd7f6c015fde39e49d01c5", "name": "201", "parentCode": null, "parentName": null, "areaType": null, "flag": null, "tag": null, "creator": null, "createTime": null, "areaInfoName": "广州校区南校园-103-201", "sort": 1}, {"id": null, "code...` |
| `GET` | `/admin/bus/area/getAreaInfo` | 房间区域信息；参数：`roomCode`=<roomCode>（房间编码）。响应 `data` 字段：`areaInfo` | `{"code": 200, "msg": "操作成功", "data": {"areaInfo": null}}` |
| `GET` | `/admin/bus/room/getAreaInfo` | 房间区域信息（另一形态）；参数：`roomCode`=<roomCode>（房间编码） | `{"code": 200, "msg": null, "data": {}}` |

## 4. 管理端：审批与反馈

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `POST` | `/admin/bus/approvedMemo/checkInfo` | 审批单核对信息；请求体：`applicant`=<applicant>。响应 `data` 为数组 | `{"code": 200, "msg": "操作成功", "data": []}` |
| `POST` | `/admin/bus/approvedMemo/userApplyInfo` | 用户申请列表；请求体：`applicant`=<applicant>、`approvedType`=<approvedType> | 写操作未执行 |
| `GET` | `/admin/bus/approvedMemo/userInfoDetail` | 申请详情；参数：`id`=<id>（记录主键） | `{"code": 204, "msg": "Required request parameter 'id' for method parameter type Long is present but converted to null", "data": {}}` |
| `GET` | `/admin/applet/sys/user/getUserInfo` | 用户详细信息；参数：无。响应 `data` 字段：`username`、`sex`、`name`、`cardCode`、`cardStatus`、`nationCode`、`identityId`、`mobile`、`birthday`、`roomName`、`roomNames`、`classOrOrgInfo` | `{"code": 200, "msg": "操作成功", "data": {"id": 86630, "image": "", "personType": 0, "xghType": null, "isMortal": 0, "username": "24308152", "sex": 1, "name": "唐贤标", "cardCode": null, "cardStatus": null, "nationCode": null, "identityId": null, "mobile": null, "birthday": null, "roomName": "广州校区东校园-学生...` |

## 5. 空调与设备控制

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `GET` | `/acbs/wechat/area/listCampus` | 空调区域校区列表；参数：`isAll`=false（是否查全部） | HTTP 503（Spring 默认错误体，含 timestamp/path/error/requestId） |
| `GET` | `/acbs/wechat/control/detail/` | 空调控制详情；路径参数：`{deviceCode}` 设备编码 | HTTP 503（Spring 默认错误体，含 timestamp/path/error/requestId） |
| `POST` | `/cmbs/user/consume/getCode` | 获取消费验证码；请求体：`type`=<type>（业务类型） | HTTP 503（Spring 默认错误体，含 timestamp/path/error/requestId） |

## 6. 冷水与饮用水

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `GET` | `/cwbs/balanceWarningConfig/isNeedWarn` | 是否需要余额预警；参数：无 | 响应体为空（HTTP 200，无 Content-Type） |
| `GET` | `/cwbs/mobile/room/bill/get/{billId}` | 水费账单详情；路径参数：`{billId}` 账单 ID | `{"code": 500, "msg": "该账单不存在", "data": {}}` |
| `POST` | `/cwbs/mobile/room/bill/list` | 水费账单列表；请求体：`roomCode`=<roomCode>（房间编码）、`billStatus`=<billStatus>、`startDate`=<startDate>（开始日期）、`endDate`=<endDate>（结束日期）。响应 `data` 字段：`billList`、`areaInfo` | `{"msg": "roomCode: 房间编号不能为空; ", "code": 500, "errorMessage": "roomCode: 房间编号不能为空; ", "errorCode": 500}` |
| `POST` | `/cwbs/mobile/room/bill/pay` | 水费账单缴费；请求体：`roomCode`=<roomCode>（房间编码）、`billAmount`=<billAmount>（账单金额，元）、`idList`=[账单 ID 数组]、`isMobile`=true、`rechargeChannel`=6、`rechargeMethod`=16 | 写操作未执行 |
| `POST` | `/cwbs/month/usage/stats` | 月度用水统计；请求体：`roomCode`=<roomCode>（房间编码）、`staticsMonth`=<staticsMonth>（统计月份 yyyy-MM） | `{"msg": "roomCode: 房间编号不能为空; ", "code": 500, "errorMessage": "roomCode: 房间编号不能为空; ", "errorCode": 500}` |
| `POST` | `/cwbs/user/usage/stats` | 用水用量统计；参数：无。响应 `data` 字段：`lastMonthUsage`（上月用量）、`thisMonthUsage`（本月用量）、`growthUsage`（增长用量） | `{"code": 200, "msg": "操作成功", "data": {"lastMonthUsage": 13.0, "thisMonthUsage": 15.0, "growthUsage": 2.0}}` |

## 7. 热水与浴室

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `POST` | `/wbs/rest/hotWater/isBeingUsed` | 是否正在用水；参数：无 | HTTP 503（Spring 默认错误体，含 timestamp/path/error/requestId） |
| `POST` | `/wbs/rest/hotWater/issueAuthorizationMoney` | 热水授权金额；参数：无 | HTTP 503（Spring 默认错误体，含 timestamp/path/error/requestId） |
| `POST` | `/wbs/rest/hotWater/useHistory` | 用水历史；参数：无 | HTTP 503（Spring 默认错误体，含 timestamp/path/error/requestId） |

## 8. 用电

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `POST` | `/ele/mobile/billRecord` | 电费账单列表；请求体：`id`=<id>（记录主键）、`roomCode`=<roomCode>（房间编码）、`useEleType`=<useEleType>（用电类型）、`billStatus`=<billStatus>（账单状态）、`startDate`=<startDate>（开始日期）、`endDate`=<endDate>（结束日期）、`billType`=<billType>（账单类型）。响应 `data` 字段：`list`、`repaymentTime`、`isFeedback` | `{"msg": "房间编号不能为空", "code": 500, "errorMessage": "房间编号不能为空", "errorCode": 500}` |
| `POST` | `/ele/mobile/pay/bill/recharge` | 电费账单缴费；请求体：`roomCode`=<roomCode>（房间编码）、`actualBillAmount`=<actualBillAmount>（实缴金额，元）、`useTypeEleAndMoneyList`=[用电类型与金额明细]、`rechargeType`=16 | 写操作未执行 |
| `GET` | `/ele/wechat/ele/isWarningBalance` | 是否余额预警；参数：无 | 响应体为空（HTTP 200，无 Content-Type） |
| `POST` | `/ele/wechat/eleConsume` | 用电明细；请求体：`roomCode`=<roomCode>（房间编码）、`startDate`=<startDate>（开始日期）、`endDate`=<endDate>（结束日期） | `{"code": 200, "msg": "操作成功", "data": {"useEleByDayList": [], "totalUseElectric": 0}}` |
| `GET` | `/ele/wechat/eleSituation` | 用电概况；参数：`username`=<学号>（学号/工号）。响应 `data` 字段：`currentMonthUsage`（本月用量）、`lastMonthUsage`（上月用量）、`usageChange`（用量变化） | `{"code": 200, "msg": "操作成功", "data": {"currentMonthUsage": 64.3, "lastMonthUsage": 64.0, "usageChange": 0.3}}` |

## 9. 考勤与会议

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `GET` | `/attence/approval/all` | 全部审批；参数：`selectType`=<selectType>、`approvalTypes`=<approvalTypes>、`take`=<take>（取条数）、`skip`=<skip>（跳过条数） | HTTP 404（Spring 默认错误体，含 timestamp/path/error/requestId） |
| `GET` | `/attence/approval/notReview` | 待审批列表；参数：`teacherId`=<teacherId>、`take`=<take>、`skip`=<skip> | HTTP 404（Spring 默认错误体，含 timestamp/path/error/requestId） |
| `GET` | `/attence/approval/review` | 已审批列表；参数：`teacherId`=<teacherId>、`take`=<take>、`skip`=<skip> | HTTP 404（Spring 默认错误体，含 timestamp/path/error/requestId） |
| `GET` | `/attence/plan/manageList` | 考勤计划列表；参数：`type`=<type>、`teacherId`=<teacherId>、`id`=<id> | HTTP 404（Spring 默认错误体，含 timestamp/path/error/requestId） |
| `POST` | `/attence/plan/page` | 考勤计划分页；请求体：分页与筛选字段 | HTTP 404（Spring 默认错误体，含 timestamp/path/error/requestId） |
| `POST` | `/attence/record/person/checkInStatus` | 个人签到状态；请求体：考勤计划与日期字段 | HTTP 404（Spring 默认错误体，含 timestamp/path/error/requestId） |

## 10. 预约区域配置

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `GET` | `/area/appointment/getAppointmentDetail` | 预约详情；参数：`id`=<id>（预约记录主键） | HTTP 404（Spring 默认错误体，含 timestamp/path/error/requestId） |

## 11. 支付与充值

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `GET` | `/pay/applets/openId` | 换取 openid；参数：`code`=<code>（业务编码） | `{"code": 500, "msg": "用户授权失败!", "data": {}}` |
| `GET` | `/pay/applet/getWxPublicAppid` | 微信公众号 appid；参数：无 | `{"code": 200, "msg": "wx2bbc73112411b50f", "data": {}}` |
| `POST` | `/pay/balance` | 扣费模式余额；请求体：`deductionMode`=<deductionMode>（扣费模式） | 写操作未执行 |
| `GET` | `/pay/order/weCard/query` | 校园卡订单查询；参数：`outTradeNo`=<outTradeNo>（外部流水号） | `{"code": 1002, "msg": "验证失败：过期的token", "data": {}}` |
| `GET` | `/pay/order/wx/query` | 微信订单查询；参数：`outTradeNo`=<outTradeNo>（外部流水号） | `{"code": 500, "msg": "系统繁忙请稍后再试!", "data": {}}` |
| `POST` | `/pay/recharge/zdPay` | 房间钱包充值；请求体：`payAmount`=<payAmount>（支付金额，分）、`body`=<body>（充值描述）、`rechargeChannel`=6（充值渠道）、`accountType`=7（账户类型）、`rechargeType`=7（充值类型）、`params`={"roomCode": <roomCode>}（业务参数）、`remark`=<remark>（备注） | 写操作未执行 |
| `GET` | `/pay/roomBalance` | 房间钱包余额；参数：`roomCode`=<roomCode>（房间编码）。响应 `data` 字段：`balance` | `{"code": 200, "msg": "操作成功", "data": {"balance": 0.0}}` |

## 12. 账单与记录

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `POST` | `/record/balance/bill` | 余额账单列表；请求体：`billType`=<billType>（账单类型）。响应 `data` 字段：`recordId`、`billType`、`alipayAccount`、`amount`、`status`、`operateTime` | `{"code": 200, "msg": "操作成功", "data": [{"recordId": 10061584, "billType": 1, "alipayAccount": null, "amount": 38.81, "status": "已充值", "operateTime": "2026-11-04 21:50:25"}]}` |
| `POST` | `/record/roomBalance/detail` | 房间余额明细；请求体：`dateType`=<dateType>（账期类型，如 month）、`roomCode`=<roomCode>（房间编码）、`dateRange`=<dateRange>（账期范围）、`id`=null、`tradeTime`=""（交易时间）。响应 `data` 字段：`detailRecords` | `{"code": 500, "msg": "系统繁忙请稍后再试!", "data": {}}` |

## 13. 看板与通知

| 方法 | 路径 | 说明 | 响应 |
| --- | --- | --- | --- |
| `GET` | `/kbmp/base/system/notice/details/query` | 通知详情；参数：`id`=<id>（通知 ID） | `{"code": "400", "msg": "参数 'id' 缺失", "success": false, "timestamp": 1795879370486, "data": null}` |
| `POST` | `/kbmp/base/system/notice/user/page` | 用户通知分页；请求体：`page`=<page>（页码）、`size`=<size>（每页条数） | `{"code": "200", "msg": "ok", "success": true, "timestamp": 1795879370525, "data": {"list": [{"id": "10", "createUserString": null, "createTime": "2025-12-18 15:07:07", "updateUserString": null, "updateTime": null, "title": "综合能源管理系统全面上线，使用方法请收藏", "content": "<p><span style=\"font-size: 16px\">综合能...` |

