# 门户系统网络请求

本文只整理中山大学门户 `portal.sysu.edu.cn` 的接口。示例均使用有效学生会话 Cookie `sid=<会话值>;` 于 2026-11-26 实际请求得到，并已去除姓名、电话、地址等敏感值。仅保留门户前端实际调用且学生账号可用的接口；静态 bundle 中未验证的管理端、写操作与无权限接口不再收录。

## 通用约定

- 基础地址：`https://portal.sysu.edu.cn/newClient/`
- 请求头：`Cookie: sid=...;`、`Referer: https://portal.sysu.edu.cn/newClient/`
- 有请求体的接口使用 `Content-Type: application/json`；无请求体时为 GET，业务参数放 query string。
- 方法与路径必须匹配：同一接口用错方法会返回 `401 您正在尝试访问未授权的功能!`，不代表账号无权限。
- GET 请求常带 `_t=<10位秒级时间戳>` 防缓存参数，服务端忽略，可省略。
- `mportal.sysu.edu.cn` 会 301 跳转到 `portal.sysu.edu.cn`，接口可互换使用。

成功响应通常是：

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{}}
```

news 与 service 模块例外，外层是 `{"code":200,"message":"...","data":...}`。

已验证的状态码：

| code | 含义 | 示例场景 |
| --- | --- | --- |
| 200 | 成功 | 正常查询 |
| 302 | 会话失效 | `meta.statusCode=302` 或 HTTP 302，需重新登录 |
| 401 | 方法或权限不匹配 | news 接口误用 POST |
| 403 | WAF 拦截，返回 HTML | `template/currentUser?type=1`；真实取值是 `newIndex` |
| 500 | 缺少必填参数 | `Required String parameter 'type' is not present` |

TLS 说明：本机 `HTTPS_PROXY=http://127.0.0.1:10808` 代理无法转发 `*.sysu.edu.cn`，会在握手阶段中断连接（表现为 `UNEXPECTED_EOF_WHILE_READING` / `SSL_ERROR_SYSCALL`）。这不是证书问题：证书链完整，`verify=True` 可通过，`--insecure` 不需要。解决方式：Python `requests` 设 `session.trust_env = False`（`login_manager.py` 已修改）；curl 加 `--noproxy '*'`；Hoppscotch 桌面端关闭系统代理。服务端只支持 TLSv1.2。

门户前端按模块拆分接口前缀：

| 模块 | 接口前缀 | 章节 |
| --- | --- | --- |
| 日程 | `api/schedule/*` | 2 |
| 新闻 | `api/news/*` | 3 |
| 消息 | `api/message/*` | 4 |
| 全局配置 | `api/global/*` | 5 |
| 扩展卡片 | `api/extraCard/*` | 6 |
| 服务大厅 | `api/service/*` | 7 |
| 待办与反馈 | `api/transactionClient/*`、`api/feedback/*` | 8 |

## 1. 登录与会话

### 1.1 CAS 回跳签发会话

- 方法：`GET`
- 路径：`newClient/shiro-cas?ticket=ST-...`
- CAS 登录成功后 302 回跳时自动附加 ticket，无需手工构造。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| ticket | CAS 签发的一次性票据 | `ST-xxxx-cas` | 否 |

响应为 302：`Location: /newClient/` 表示成功并签发 `sid` Cookie；`Location` 指向 `esc-sso/login` 表示票据无效。

### 1.2 二次认证

- 方法：`GET`
- 路径：`newClient/auth?service=<URL编码跳转地址>`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| service | 认证成功后跳转地址，需 URL 编码 | `https%3A%2F%2Fportal.sysu.edu.cn%2FnewClient%2F%23%2FnewPortal%2Findex` | 否 |

302 到 `/newClient/` 表示 sid 有效；302 到 CAS 表示需要重新登录。

### 1.3 会话失效判断

sid 失效后业务接口返回 `meta.statusCode=302` 或 HTTP 302。客户端据此重新走 CAS 登录。`rememberMe=deleteMe` 只是 Shiro 清除标记，不是有效凭证。

### 1.4 命令行登录

```text
python python/portal_session.py login
```

```json
{"ok":true,"cookies":{"sid":"<UUID>","rememberMe":"deleteMe"},"host":"portal.sysu.edu.cn"}
```

## 2. 日程 schedule

### 2.1 日程视图初始化状态

- 方法：`GET`
- 路径：`api/schedule/initScheduleView`
- 参数：无

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":true}
```

| 字段 | 含义 |
| --- | --- |
| data | 是否已初始化日程视图，`true` 表示已初始化 |

### 2.2 按时间范围查询日程

- 方法：`POST`
- 路径：`api/schedule/newSchedule/getScheduleByTimeZone`
- Android 端 AgendaViewModel 使用此接口。一次可取约两个月，实测 61 天返回约 179 KB。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| startTime | 起始时间，格式 `YYYY-MM-DD HH:mm:ss` | `"2026-10-27 00:00:00"` | 否 |
| endTime | 结束时间，同上 | `"2026-12-26 23:59:59"` | 否 |
| uid | 用户学号；查看他人日程传对方 ID | `"24308152"` | 否 |
| types | 日程类型 ID 数组；空数组表示全部 | `[]` 或 `["5"]` | 是 |
| isMine | `"1"` 本人、`"0"` 他人 | `"1"` | 否 |
| teamWorkDeptId | 协作部门 ID，仅 `isMine="0"` 时有值 | `null` | 是 |

```json
{"startTime":"2026-10-27 00:00:00","endTime":"2026-12-26 23:59:59","uid":"24308152","types":[],"isMine":"1","teamWorkDeptId":null}
```

只传 `{}` 也返回 200 但 `data` 为空。

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"weekDay":"星期四","showScheduleTime":"2026年11月26日","status":"0","isNeedFeedback":"0","feedbackStatus":"0","isNeedRemind":"0","isSignIn":"0","fileCount":0,"conflictNum":0,"isCanDelete":"1","isCanEdit":"1","newUserScheduleDetailList":[{"title":"数字信号处理","timeZone":"08:55 - 11:50","startTime":"08:55:00","endTime":"11:50:00","place":"公共教学楼C栋东C105","typeId":"5","typeName":"课表","isAllDay":"0"}]}]}
```

| 字段 | 含义 |
| --- | --- |
| weekDay / showScheduleTime | 星期名称 / 展示日期 |
| conflictNum / fileCount | 当日冲突数 / 附件数 |
| isCanDelete / isCanEdit | 是否可删除 / 可编辑 |
| newUserScheduleDetailList | 当日日程明细数组 |
| title / place | 日程标题 / 地点（可为 null） |
| timeZone / startTime / endTime | 展示时段 / 开始时间 / 结束时间 |
| typeId / typeName | 日程类型 ID / 名称，见 2.7 |
| isAllDay | 是否全天日程，`"0"` 否 |

### 2.3 未来日程（明日课表）

- 方法：`POST`
- 路径：`api/schedule/newSchedule/getNextDaySchedule`
- Android 端 TomorrowClassWidget 经 `mportal.sysu.edu.cn` 调用此接口。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| types | 日程类型 ID 数组；空数组表示全部 | `[]` | 是 |
| startTime | 起始日期（明天），格式 `YYYY-MM-DD` | `"2026-11-27"` | 否 |
| endTime | 结束日期，通常起始 +32 天 | `"2026-12-28"` | 否 |

```json
{"types":[],"startTime":"2026-11-27","endTime":"2026-12-28"}
```

缺 `startTime`/`endTime` 仍返回 200 但 `list` 为空。

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"chooseTime":"2026-11-27","list":[{"id":"2117558638463586316","title":"数字信号处理","place":"公共教学楼C栋东C105","typeId":"5","startTime":"2026-11-27 10:10","endTime":"2026-11-27 11:50","isAllDay":"0","creator":"24308152","timeZone":"10:10~11:50","isCanDelete":"1","isCanEdit":"1"}]}}
```

| 字段 | 含义 |
| --- | --- |
| chooseTime | 最近有日程的日期 |
| list[].id | 日程 ID，冲突查询用 |
| list[].title / place | 标题 / 地点 |
| list[].startTime / endTime | 起止时间，格式 `YYYY-MM-DD HH:mm` |
| list[].timeZone | 展示时段 |
| list[].creator | 创建者学号 |
| list[].newScheduleDetail | 完整日程对象（约 74 字段，含 remindTimeSetting 提醒设置） |

### 2.4 当日日程冲突

- 方法：`POST`
- 路径：`api/schedule/newSchedule/getScheduleConflictDaily`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| startTime | 当天 0 点 | `"2026-10-27 00:00:00"` | 否 |
| endTime | 当天末尾 | `"2026-10-27 23:59:59"` | 否 |

```json
{"startTime":"2026-10-27 00:00:00","endTime":"2026-10-27 23:59:59"}
```

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[]}
```

`data` 是冲突日程数组，无冲突时为 `[]`；元素含 `id`、`title`、`startTime`、`endTime`、`typeId`、`typeName`、`place`、`belongName`（归属人姓名）。

### 2.5 指定日程的冲突列表

- 方法：`POST`
- 路径：`api/schedule/newSchedule/getScheduleConflictById`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 日程 ID，来自日程列表 | `"2117558875563397178"` | 否 |
| userId | 用户学号 | `"24308152"` | 否 |
| startDate | 日程所在日期 | `"2026-11-27"` | 否 |
| isMine | `"1"` 本人 | `"1"` | 是 |
| isDetail | `"1"` 返回明细 | `"1"` | 是 |

空 body 返回 `meta.statusCode=500`「根据日程id获取与该日程冲突的日程列表失败」。响应结构同 2.4，另含 `conflictNum`。

### 2.6 用户日程类型显示设置

- 方法：`POST`
- 路径：`api/schedule/newSchedule/getUserScheduleTypeSetting`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| isMine | `"1"` 本人 | `"1"` | 否 |
| userId | 用户学号 | `"24308152"` | 否 |

```json
{"isMine":"1","userId":"24308152"}
```

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"typeId":"5","typeName":"课表","isShow":"1","sort":1}]}
```

| 字段 | 含义 |
| --- | --- |
| typeId / typeName | 类型 ID / 名称 |
| isShow | `"1"` 显示、`"0"` 隐藏 |
| sort | 排序号 |

未设置过时 `data` 为 `[]`，前端回落为显示全部类型。

### 2.7 全部日程类型

- 方法：`POST`
- 路径：`api/schedule/newSchedule/schedule/getAllScheduleType`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| isMine | `"1"` 本人；`"0"` 时需带 belonger | `"1"` | 否 |
| belonger | 日程归属人，仅 `isMine="0"` 时传 | `"24308152"` | 是 |

```json
{"isMine":"1"}
```

| 字段 | 含义 |
| --- | --- |
| id / typeName | 类型 ID / 名称 |
| typeColor | 类型颜色 |
| sort | 排序号 |
| isSystem | 是否系统内置类型 |
| isChoose | 是否默认选中 |
| isScheduleListPage | 是否出现在日程列表页 |
| belonger | 归属人 |

内置 7 种类型：

| id | typeName | typeColor | isScheduleListPage |
| --- | --- | --- | --- |
| 1 | 会议 | #EA8736 | 0 |
| 2 | 活动 | #54A8F1 | 0 |
| 3 | 其他 | #B08FCF | 0 |
| 4 | 校历 | #7ED84D | 1 |
| 5 | 课表 | #695FEA | 1 |
| 8 | 任务 | #b193cf | 1 |
| 9 | 通知 | #C280FF | 1 |

### 2.8 用户所属部门

- 方法：`POST`
- 路径：`api/schedule/newSchedule/schedule/getUserAllDepartment`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| userId | 用户学号 | `"24308152"` | 否 |
| isMine | `"1"` 本人 | `"1"` | 否 |

```json
{"userId":"24308152","isMine":"1"}
```

| 字段 | 含义 |
| --- | --- |
| deptId / deptName | 部门编号 / 名称，如 `"76120"` 电子与信息工程学院 |
| isMainDept | 是否主部门，`1` 是 |
| isCreatByPortal | 是否门户创建的部门 |
| isOut | 是否外部单位 |

### 2.9 协作人相关

三个接口均为 POST，学生账号无协作关系时 `data` 均为 `[]`：

| 接口 | 请求体 | 说明 |
| --- | --- | --- |
| `api/schedule/newSchedule/schedule/getAllTeamWorkUser` | `{}` | 全部协作人 |
| `api/schedule/newSchedule/schedule/getTeamWorkByUserId` | `{}` | 当前用户的协作关系 |
| `api/schedule/newSchedule/schedule/getTeamWorkUserAllDepartment` | `{"userId":"24308152","isMine":"1"}` | 协作人所属部门 |

元素字段：`userId`、`userName`、`departmentId`、`departmentName`、`isMine`。

### 2.10 日程快捷方式分页

- 方法：`POST`
- 路径：`api/schedule/newSchedule/shortcut/page`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNum | 页码，从 `1` 开始 | `1` | 否 |
| pageSize | 每页条数 | `10` | 否 |

```json
{"pageNum":1,"pageSize":10}
```

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"pageNum":1,"pageSize":10,"total":0,"pageCount":0,"list":[]}}
```

`list` 元素含 `id`、`title`、`content`、`typeId`、`typeName`、`sort`。

### 2.11 简化日程列表 V2

- 方法：`POST`
- 路径：`api/schedule/newSchedule/attain/schedule/listV2`
- 分页参数放 query string，关键字放 JSON body。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNum（query） | 页码 | `1` | 否 |
| pageSize（query） | 每页条数 | `5` | 否 |
| keyword（body） | 标题关键字 | `""` | 是 |

```json
{"keyword":""}
```

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"total":334,"size":5,"pages":67,"current":1,"records":[]}}
```

| 字段 | 含义 |
| --- | --- |
| total / pages / current / size | 总数 / 总页数 / 当前页 / 每页条数 |
| records | 日程数组，元素结构同 2.3 的 `list` |

旧版 `attain/schedule/list` 空 body 返回 500「获取简化日程列表失败」，应使用 listV2。

### 2.12 首页聚合日程

- 方法：`GET`
- 路径：`api/schedule/newSchedule/newGetAllSchedule`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| isHideCalendar | 是否隐藏校历事件，`1` 隐藏 | `1` | 是 |
| types | 类型 ID 逗号串 | `5,1` | 是 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"isHaveConflict":false,"allNewCount":0,"isWorkDay":"1","calendarEvent":[],"allSchedule":[],"scheduleCount":0}}
```

| 字段 | 含义 |
| --- | --- |
| isHaveConflict | 是否存在日程冲突 |
| allNewCount / scheduleCount | 新增日程数 / 日程总数 |
| isWorkDay | 今天是否工作日 |
| calendarEvent / allSchedule | 校历事件 / 日程数组 |

### 2.13 校历事件与学期信息

- 方法：`GET`
- 路径：`api/schedule/event/getCalendarEventAndTilte`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| attachmentId | 固定值，取校历附件 | `schoolCalendarImg` | 否 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"calendarToday":[],"calendarEventDetails":{"calendarId":"42187735-8926-434e-97db-edc23aff05f3","termTitle":"2026学年第一学期","termStartTime":"2026-09-07","termEndTime":"2027-01-17","holidayTitle":"寒假时间","holidayStartTime":"2027-01-18","holidayEndTime":"2027-02-21"},"calendarNext":{"eventDescribe":"元旦"},"calendarAttachment":[{"attachmentName":"中山大学2026学年第一学期校历.jpg","attachmentLink":"group1/M00/19/5E/xxx.jpg","attachmentId":"d4896df3-xxxx"}]}}
```

| 字段 | 含义 |
| --- | --- |
| calendarToday | 今日校历事件 |
| termTitle / termStartTime / termEndTime | 学期名称 / 起止日期 |
| holidayTitle / holidayStartTime / holidayEndTime | 假期名称 / 起止日期 |
| calendarNext.eventDescribe | 下一个校历事件描述 |
| calendarAttachment | 校历图片附件；`attachmentLink` 拼文件服务前缀取图 |

### 2.14 节日图片

- 方法：`GET`
- 路径：`api/schedule/schedule/newGetHolidayPictureByDateId`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| dateId | 日期，格式 `YYYY-MM-DD` | `2026-11-26` | 否 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"attachmentPath":"group1/M00/xx/xx/xxx.png","attachmentName":"元旦.png","dateId":"2026-01-01"}}
```

非节日返回 `data:null`。`attachmentPath` 用于拼图片地址。

### 2.15 假期与工作日日历

- 方法：`GET`
- 路径：`api/schedule/schedule/systemManageUser/getVacationData`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| startDate | 起始日期 | `2026-09-01` | 否 |
| endDate | 结束日期 | `2027-02-28` | 否 |

缺任一参数返回 500。响应是逐天数组：

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"theDate":"2025-10-01","dateType":0,"name":"国庆节"},{"theDate":"2025-10-02","dateType":0,"name":null}]}
```

| 字段 | 含义 |
| --- | --- |
| theDate | 日期 |
| dateType | `-1` 普通工作日、`0` 法定假日、`2` 周末休息日 |
| name | 节日名称，仅节日首日有值，其余日为 null |

未配置校历的年份整段返回 `-1`。

## 3. 新闻 news

本模块必须用 GET，POST 一律返回 401。响应外层是 `{"code":200,"message":"...","data":...}`，与其他模块不同。

### 3.1 手机端推荐新闻

- 方法：`GET`
- 路径：`api/news/news/query/getPhoneRecommendNews`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNum | 页码，从 `1` 开始 | `1` | 否 |
| pageSize | 每页条数 | `8` | 否 |

```json
{"code":200,"data":{"page":1,"pageNum":1,"pageSize":8,"total":200,"totalPage":25,"list":[{"id":"3c48142c971cd13483562364125aaca5","title":"湾区医学前沿论坛举行","source":"中山医学院","publishTime":"2026-11-26 11:52:20","url":"https://iportal.sysu.edu.cn/#/accessLogin?redirectUrl=detail","isHeadNews":"0","isWechat":"1","thumb":null,"imageUrl":null,"readingCount":null}]}}
```

| 字段 | 含义 |
| --- | --- |
| total / totalPage | 总条数 / 总页数，实测 200 条 25 页 |
| list[].id | 新闻 ID，32 位 hex |
| list[].title / source | 标题 / 来源单位 |
| list[].publishTime | 发布时间 |
| list[].url | 详情跳转地址（经 iportal 免登） |
| list[].isHeadNews / isWechat | 是否头条 / 是否微信公众号文章 |
| list[].thumb / imageUrl / readingCount | 缩略图 / 配图 / 阅读数，列表页多为 null |

另有 40 余字段（classificationId、keyWordReadCount、recommendValue、topTime、meetType 等）在列表页均为 null，是列表与详情共用的 VO。

### 3.2 板块动态推荐

- 方法：`GET`
- 路径：`api/news/news/query/newsRecommend`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| param | URL 编码的 JSON 查询对象 | `{"type":"newsDataIntegrationImpl","operationType":"all","childrenQueryType":""}` | 否 |

`param` 内字段：`type` 固定为 `newsDataIntegrationImpl`；`operationType=all` 取全部板块；`childrenQueryType` 可空。

```json
{"code":200,"data":{"plateDynamic":[{"classificationId":"9870ad7319e55826b0fec30660ee348c","classificationName":"中山医学院","changeCount":0,"isWechat":"1"}]}}
```

| 字段 | 含义 |
| --- | --- |
| classificationId / classificationName | 板块（院系）ID / 名称 |
| changeCount | 更新条数 |
| isWechat | 是否公众号来源 |

### 3.3 用户订阅站点

- 方法：`GET`
- 路径：`api/news/news/getUserSiteByDeptId`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| loginUserId | 登录用户学号 | `24308152` | 否 |
| type | 站点类型，`1` 为新闻站点 | `1` | 否 |

```json
{"code":200,"data":{"deptList":[],"wechatData":[{"id":"cce110f624bc85b9d1b810aa7f0c9c4e","siteName":"中山大学团委","isFollow":"0","firstWord":"g","status":"1","newsDataVOList":[]}]}}
```

| 字段 | 含义 |
| --- | --- |
| deptList | 按部门分组的站点 |
| wechatData | 公众号站点数组，实测 163 个 |
| siteName / isFollow | 站点名称 / 是否已关注 |
| firstWord | 名称拼音首字母，前端分组用 |
| newsDataVOList | 站点最新新闻 |

### 3.4 热门关键词 Top5

- 方法：`GET`
- 路径：`api/news/news/query/keywordTop5`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| loginUserId | 登录用户学号 | `24308152` | 否 |

```json
{"code":200,"data":{"result":[{"keywordName":"学生工作","isSubscribed":"0"}]}}
```

| 字段 | 含义 |
| --- | --- |
| keywordName | 关键词 |
| isSubscribed | 是否已订阅 |

### 3.5 新闻未读数

- 方法：`GET`
- 路径：`api/news/news/unReadCount`
- 参数：无

```json
{"code":200,"data":0}
```

`data` 是整数未读数，为 0 时前端不显示角标。

### 3.6 关键词搜索

- 方法：`GET`
- 路径：`api/news/news/query/keywordSearch`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| keyword | 搜索关键词 | `教务` | 否 |

响应 `data` 含 `isSubscribedList`（已订阅命中）与 `isNotSubscribedList`（未订阅命中）两个数组。

### 3.7 头条新闻

- 方法：`GET`
- 路径：`api/news/news/query/headlines`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNum | 页码 | `1` | 否 |
| pageSize | 每页条数 | `5` | 否 |

响应 `data.result` 是新闻数组，元素结构同 3.1 的 `list`。

## 4. 消息 message

### 4.1 系统维护与升级通知

- 方法：`GET`
- 路径：`api/message/getNotice`
- 参数：无

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"maintainList":[],"upgradeList":[]}}
```

| 字段 | 含义 |
| --- | --- |
| maintainList | 系统维护通知数组 |
| upgradeList | 升级公告数组 |

### 4.2 分类未读消息简报

- 方法：`GET`
- 路径：`api/message/message/classification/brief/unread`
- 参数：无

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"source":"transaction","total":0,"items":[]},{"source":"schedule","total":0,"items":[]},{"source":"others","total":0,"items":[]}]}
```

| 字段 | 含义 |
| --- | --- |
| source | 消息来源：`transaction` 待办、`schedule` 日程、`others` 其他 |
| total | 该来源未读总数 |
| items | 未读消息摘要数组 |

## 5. 全局配置 global

### 5.1 页面卡片模板

- 方法：`GET`
- 路径：`api/global/template/currentUser`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| type | 页面模板类型：`newIndex` 首页、`taskManager` 待办页 | `newIndex` | 否 |

`type=1` 触发 WAF 403；不带 type 返回 500 `Required MouldType parameter 'type'`。

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"id":"e3e4c500-78e0-296c-8f9a-2a33a87689e8","name":"日程安排","path":"/schedule","extra":"{\"id\":\"schedule\"}","index":"0","enable":0,"rowNumber":1,"columnNumber":1,"isSwitch":"0","cardMode":"0","isNew":"0","themeId":null,"previewPhoto":null,"describe":null}]}
```

| 字段 | 含义 |
| --- | --- |
| id / name / path | 卡片 ID / 名称 / 前端路由 |
| extra | JSON 字符串形式的扩展配置 |
| index / rowNumber / columnNumber | 排序号 / 占行数 / 占列数 |
| enable / isSwitch | 是否启用 / 是否可开关 |
| cardMode / isNew | 卡片模式 / 是否新卡片 |

`taskManager` 模板返回 3 张卡：日程安排（/schedule）、审批事项（/test）、我的任务（/task）。

### 5.2 首页主题横幅

- 方法：`GET`
- 路径：`api/global/cardTheme/getAllIndexThemeBanner`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| type | `1` 首页、`2` 服务页 | `1` | 否 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"id":"c97aacf8-9348-ea79-23f8-f27fdca0ba38","title":"图书馆数据库","url":"#/newPortal/dataBaseServices","contentUrl":"#/newPortal/dataBaseServices","showType":"1","imageUrl":"group1/M00/00/41/xxx.png","pictureId":"94920b04-2fb3-4e68-bbcd-f987fe8020d7","sort":5,"type":"2","cardType":"1","status":"1"}]}
```

| 字段 | 含义 |
| --- | --- |
| title / url / contentUrl | 横幅标题 / 跳转路由 |
| imageUrl / pictureId | 图片相对路径 / 图片 ID |
| sort / status | 排序 / 是否启用 |

### 5.3 用户卡片模块

- 方法：`GET`
- 路径：`api/global/cardTheme/selectUserCardModule`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| templateType | 模板类型，首页固定 `newHome` | `newHome` | 否 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"cardList":[{"id":"fd1e90f5-aa1f-c3ab-6b70-090550c709e1","name":"我的课表（本科生）","cardTypeId":"062284d70ca2454586b821a561eb29b1","extra":"{\"dataUrl\":\"undergraduateCurriculum\"}","prewImg":"11982f2d-xxxx","status":"1","isInTemplate":0,"isRecommend":0,"isDeactivate":"1","isSwitch":"0"}],"isCustom":"0","isHaveCustom":"0"}}
```

| 字段 | 含义 |
| --- | --- |
| cardList[].name / cardTypeId | 卡片名称 / 卡片类型 ID |
| extra | JSON 字符串，含 dataUrl 数据来源标识 |
| prewImg | 预览图 ID |
| isInTemplate / isRecommend | 是否已在模板中 / 是否推荐 |
| isCustom / isHaveCustom | 是否自定义过卡片布局 |

5 张卡片与数据接口的映射：

| 卡片 | dataUrl | 数据接口 |
| --- | --- | --- |
| 我的课表 | undergraduateCurriculum | `api/extraCard/recentTimeTable` |
| 校车 | schoolBus | `api/extraCard/schoolBusShuttleInfo/selectSchoolBusMap` |
| 图书馆 | library | `api/extraCard/library` |
| 校历 | schoolCalendar | `api/schedule/event/getCalendarEventAndTilte` |
| 消费 | myConsumption | `api/statistics/payData/getUserConsumeSituation` |

### 5.4 按名称搜索卡片

- 方法：`GET`
- 路径：`api/global/cardType/searchCardByName`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| templateType | 模板类型 | `newHome` | 否 |
| name | 卡片名称关键字；空表示全部 | `""` | 是 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"warnList":[],"list":[{"id":"64b69c260c274645acadc9bee16ec9df","name":"综合服务","index":"183","cards":[],"editImageUrl":"group1/M00/00/3D/xxx.png","childImageUrl":"group1/M00/00/3D/xxx.png","isOrHaveWarnData":"0"}]}}
```

| 字段 | 含义 |
| --- | --- |
| warnList / list | 有告警数据的分组 / 全部分组 |
| cards | 分组内卡片数组，字段同 5.3 cardList |
| editImageUrl / childImageUrl | 编辑态 / 子卡片图标 |
| isOrHaveWarnData | 分组是否含告警数据 |

### 5.5 主题卡片搜索

- 方法：`GET`
- 路径：`api/global/cardTheme/searchThemeCardByName`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| moduleType | 模块类型 | `newHome` | 否 |

学生账号返回 `data:[]`；有数据时元素含 `id`、`name`、`cardTypeId`、`imgUrl`、`prewImgUrl`。

### 5.6 帮助配置

- 方法：`GET`
- 路径：`api/global/helpConfig/get`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 配置项 ID | `errorFeedbackTip` | 否 |

缺 `id` 返回 500。

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"themeNameId":"adfe532b-fad2-4897-ba34-611a6685eae5","isShowOnApplication":"1","isShowOnSpirit":"0"}}
```

| 字段 | 含义 |
| --- | --- |
| themeNameId | 关联主题 ID |
| isShowOnApplication / isShowOnSpirit | 是否在应用端 / 精灵端显示 |

### 5.7 任务发送人名称

- 方法：`GET`
- 路径：`api/global/task/getUserSendTaskNames`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| userId | 用户学号；不传取当前登录用户 | `24308152` | 是 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"OTHER":"其他","电子与信息工程学院（微电子学院）":"电子与信息工程学院（微电子学院）","唐贤标":"唐贤标"}}
```

`data` 是对象而非数组：键为来源类别（`OTHER`、部门名、用户名），值为显示名称。

### 5.8 增量提醒列表

- 方法：`GET`
- 路径：`api/global/getIncrementRemindList`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| type | 提醒类型 | `1` | 是 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"allCountMap":{"todoNow":{"number":0,"addNumber":0,"time":null},"scheduleNow":{"number":0,"addNumber":0,"time":null},"history":{"number":0,"addNumber":0,"time":null}},"newAddCountMap":{"newScheduleCount":0,"newDoneCount":0,"newOldTaskCount":0,"newTaskCount":0,"newTodoCount":0},"newAddTaskIds":[],"list":[],"needFollowCount":{"soonFeedBackCount":0,"timeHalfCount":0,"completeCount":0,"planChangeCount":0}}}
```

| 字段 | 含义 |
| --- | --- |
| allCountMap.todoNow / scheduleNow / history | 当前待办 / 当前日程 / 历史的数量统计 |
| number / addNumber / time | 总数 / 新增数 / 统计时间 |
| newAddCountMap | 各类新增计数（新日程、已完成、旧任务、新任务、新待办） |
| newAddTaskIds / list | 新增任务 ID / 提醒明细 |
| needFollowCount | 需跟进计数：即将到期反馈 / 时间过半 / 已完成 / 计划变更 |

### 5.9 待办统计

- 方法：`GET`
- 路径：`api/global/taskStatistic`
- 参数：无

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"number":0,"addNumber":0,"time":null}}
```

| 字段 | 含义 |
| --- | --- |
| number | 当前待办总数 |
| addNumber | 新增待办数 |
| time | 统计时间 |

### 5.10 首次引导屏

- 方法：`GET`
- 路径：`api/global/firstBootScreen/selfList`
- 参数：无

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"id":"8c72fcc8-4763-4a25-a008-78c113b79ea7","userType":"0","url":"group1/M00/00/3D/xxx.png","sort":1,"intro":"任务管家功能介绍","guideUrl":"#/newPortal/help?id=xxx"}]}
```

| 字段 | 含义 |
| --- | --- |
| userType | 适用用户类型，`0` 全部 |
| url / intro | 引导图片 / 介绍文案 |
| sort / guideUrl | 展示顺序 / 帮助页链接 |

实测返回 3 条，按 `sort` 顺序展示；用户关闭后由前端记录不再弹出。

## 6. 扩展卡片 extraCard

### 6.1 校车班次

- 方法：`GET`
- 路径：`api/extraCard/schoolBusShuttleInfo/selectSchoolBusMap`
- 参数：无
- Android 端 SchoolBusViewModel 使用此接口。

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"workDay":[{"id":"95B4536690D42A9CE0537B2B16AC5971","drivingDirectionId":"95B4536690CE2A9CE0537B2B16AC5971","drivingDirectionName":"东校园-北校园","dateType":"1","startStation":"东校园关园3号（原科院大楼）","endStation":"北校园南门车房楼下","note":"备注：如遇国家法定节假日，班车将相应调整。","schoolBusShuttleMomentList":[{"time":"7:00","drivingRoute":"途经黄埔大道","passenger":"教职工","vehiclesType":"大巴1台"},{"time":"7:30","drivingRoute":"途经黄埔大道","passenger":"教职工、学生","vehiclesType":"大巴1台"}],"specialShuttleThemeTitle":null,"specialDateListText":null}],"holiday":[]}}
```

| 字段 | 含义 |
| --- | --- |
| workDay / holiday | 工作日线路（6 条）/ 节假日线路（4 条） |
| drivingDirectionName | 行驶方向名称 |
| dateType | `1` 工作日、`2` 节假日 |
| startStation / endStation | 起点站 / 终点站 |
| note | 线路备注 |
| schoolBusShuttleMomentList | 班次数组 |
| time / drivingRoute | 发车时间 / 途经路线 |
| passenger / vehiclesType | 乘车对象 / 车型数量 |
| specialShuttleThemeTitle / specialDateListText | 特殊班次主题 / 特殊日期说明 |

### 6.2 天气卡片

- 方法：`GET`
- 路径：`api/extraCard/weatherData`
- 参数：无

```json
{"data":{"list":[]}}
```

此接口无 `meta` 外层；学生账号实测 `list` 为空。前端渲染逻辑使用的字段：`cityName`（城市）、`weather`（天气）、`temperature`（当前温度）、`temperatureMax` / `temperatureMin`（最高/最低温）、`humidity`（湿度）。

### 6.3 图书馆借阅概况

- 方法：`GET`
- 路径：`api/extraCard/library`
- 参数：无

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"borrowedNums":0,"overdueNums":0,"overduedNums":0,"status":"正常"}}
```

| 字段 | 含义 |
| --- | --- |
| borrowedNums | 当前借阅数 |
| overdueNums | 当前逾期数 |
| overduedNums | 历史逾期数 |
| status | 借阅证状态 |

### 6.4 今日课表卡片

- 方法：`GET`
- 路径：`api/extraCard/recentTimeTable`
- 参数：无

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"date":"周五","name":"数字信号处理","place":"公共教学楼C栋东C105","startSection":4,"endSection":4,"dateMonth":"11月27日"},{"date":"周五","name":"美国情报组织","place":"公共教学","startSection":9,"endSection":11,"dateMonth":"11月27日"}]}
```

| 字段 | 含义 |
| --- | --- |
| date / dateMonth | 星期几 / 月日 |
| name / place | 课程名 / 上课地点 |
| startSection / endSection | 起止节次，1~11；相同表示单节 |

跨天课表用 6.6 的 studentNoSchedule。

### 6.5 教学周列表

- 方法：`GET`
- 路径：`api/extraCard/studentInfo/weekly`
- 参数：无

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"weekly":12,"weeklyName":"第12周","isCurrent":1}]}
```

| 字段 | 含义 |
| --- | --- |
| weekly / weeklyName | 周次 / 周次名称，实测 24 周 |
| isCurrent | 是否当前周，仅一周为 `1` |

### 6.6 指定周课表网格

- 方法：`GET`
- 路径：`api/extraCard/studentInfo/studentNoSchedule`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| weekly | 教学周次 | `12` | 否 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"weekly":12,"section":3,"monday":null,"wednesday":"数字信号处理,黎芳,C栋东C105","sunday":null}]}
```

| 字段 | 含义 |
| --- | --- |
| weekly / section | 周次 / 节次（1~11） |
| monday ... sunday | 各星期课程串，格式 `课程,教师,地点`；空课为 null |

一个元素是课表的一行，前端按 `section` 排序渲染网格。

## 7. 服务大厅 service

本模块全部为 GET，参数放 query string，响应外层是 `{"code":200,"message":"...","data":...}`。

### 7.1 系统与 services 列表

- 方法：`GET`
- 路径：`api/service/servicesV2/collection/querySysService`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| keyword | 名称关键字；空表示全部，联想搜索也用它 | `""` 或 `教务` | 是 |
| source | 来源端，`1` PC | `1` | 否 |

响应实测约 140 KB：

```json
{"code":200,"data":{"systemList":[{"id":"xxx","name":"教务系统","logoUrl":"group1/M00/xx.png","activeUrl":"https://jwxt.sysu.edu.cn","sort":1,"infoVos":[{"id":"xxx","name":"成绩查询","url":"https://...","logo":"group1/M00/xx.png","iconBackground":"#93bbf6","type":1,"isCollected":"0","customize":"0","todoCount":0,"isShowOnPC":"1","isShowOnMobile":"1","sort":1}]}],"serviceList":[{"classificationVOList":[{"name":"校园生活","serviceInfoVos":[]}]}],"isShow":"1"}}
```

| 字段 | 含义 |
| --- | --- |
| systemList | 接入系统数组（实测 5 个），`infoVos` 是系统内服务入口 |
| serviceList | 服务分组数组（实测 5 组） |
| classificationVOList[].name | 分组名：校园生活 14 / 行政办公 9 / 教务教学 11 / 科学研究 40 / 综合服务 7 |
| infoVos[].name / url | 服务名称 / 跳转地址 |
| logo / iconBackground | 图标路径 / 图标底色 |
| isCollected / customize | 是否收藏 / 是否自定义 |
| todoCount | 该系统待办数 |
| isShowOnPC / isShowOnMobile | 是否在 PC / 移动端显示 |

### 7.2 置顶系统入口

- 方法：`GET`
- 路径：`api/service/servicesV2/topSystemEntrance`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| source | 来源端 | `1` | 否 |

```json
{"code":200,"data":[{"id":"xxx","name":"学术资源访问","abbreviation":"数据库","url":"https://portal.sysu.edu.cn/#/dataBaseServices","logo":"group1/M00/00/3A/xxx.png","logoUrl":"group1/M00/00/3A/xxx.png","iconBackground":"#93bbf6","isTopping":"1","classificationNum":"36xxxxxx-uuid","status":"1","type":1}]}
```

| 字段 | 含义 |
| --- | --- |
| name / abbreviation | 入口名称 / 简称 |
| url | 跳转地址 |
| isTopping | 是否置顶 |
| classificationNum | 所属分组 ID |

### 7.3 常用服务（前十四）

- 方法：`GET`
- 路径：`api/service/servicesV2/collection/service`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| count | 分界条数 | `14` | 否 |

```json
{"code":200,"data":{"serviceCount":0,"beforeFourteen":[],"afterFourteen":[]}}
```

| 字段 | 含义 |
| --- | --- |
| serviceCount | 常用服务总数 |
| beforeFourteen / afterFourteen | 前 14 个 / 其余服务，元素结构同 7.1 serviceList |

### 7.4 新版服务与入口列表

- 方法：`GET`
- 路径：`api/service/servicesV2/collection/newService`、`api/service/servicesV2/collection/newEntrance`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| source | 来源端 | `1` | 否 |

两接口响应结构相同：`data.allList`（全部条目）与 `data.typeList`（按类型分组）。

### 7.5 自定义服务

- 方法：`GET`
- 路径：`api/service/servicesV2/customize`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| source | 来源端 | `1` | 否 |
| keyWord | 名称关键字 | `""` | 是 |

未自定义时 `data:[]`；元素含 `id`、`name`、`url`、`icon`、`sort`。

### 7.6 新服务推送

- 方法：`GET`
- 路径：`api/service/servicesV2/pushNewList`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| type | 推送类型；空表示全部 | `""` | 是 |
| source | 来源端 | `1` | 否 |

`data` 是推荐服务数组；元素含 `id`、`name`、`url`、`icon`、`iconBackground`、`sort`、`pushNewStartTime`、`pushNewEndTime`（推送窗口）、`isNew`、`serviceList`、`serviceCount`。

### 7.7 推荐收藏数据

- 方法：`GET`
- 路径：`api/service/collect/queryRecommendData`
- 参数：无

```json
{"code":200,"data":{"result":[]}}
```

`result` 是推荐收藏的服务数组，学生账号为空。

### 7.8 用户自定义分类

- 方法：`GET`
- 路径：`api/service/sysSerClassification/queryCustomerClassification`
- 参数：无

学生无自定义分类时返回 `data:{}`；有数据时含 `id`、`name`、`children`（子分类树）。

### 7.9 搜索记录提醒

- 方法：`GET`
- 路径：`api/service/searchRecord/queryList`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| keyword | 搜索关键词 | `教务` | 否 |

```json
{"code":200,"data":{"whetherToRemind":false}}
```

`whetherToRemind` 表示是否弹搜索历史提醒；联想词由 7.1 的 `querySysService?keyword=` 返回。

## 8. 待办与反馈

### 8.1 待审批列表

- 方法：`GET`
- 路径：`api/transactionClient/task/approval`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNum | 页码 | `1` | 否 |
| pageSize | 每页条数，首页卡片用 `3` | `3` | 否 |
| status | `0` 待处理、`1` 处理中、`2` 已完成 | `0` | 是 |
| isRead | `2` 不过滤、`1` 只看未读、`0` 只看已读 | `2` | 是 |
| isFollow | `1` 只看关注 | `0` | 是 |
| isBottom | `1` 只看置底 | `0` | 是 |
| isUrged | `1` 只看被催办 | `0` | 是 |
| isOverTime | `-1` 不过滤超时 | `-1` | 是 |
| urgency | `1` 紧急筛选 | `1` | 是 |
| source | 来源系统 ID；空表示全部 | `""` | 是 |
| sortBy | 排序方式 | `2` | 是 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"pageNum":1,"pageSize":3,"total":0,"pageCount":0,"list":[]}}
```

### 8.2 我的申请列表

- 方法：`GET`
- 路径：`api/transactionClient/task/apply`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNum / pageSize | 分页，首页卡片用 `1` / `4` | `1` / `4` | 否 |
| 其余筛选 | 同 8.1 | — | 是 |

响应结构与 8.1 相同，`list` 为本人发起的申请记录。

### 8.3 待办状态统计

- 方法：`GET`
- 路径：`api/transactionClient/task/statistics/count`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| type | `0` 待办、`1` 我的申请 | `0` | 否 |
| 其余筛选 | 同 8.1 | — | 是 |

缺 `type` 返回 500 `Required String parameter 'type' is not present`。

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"pending":0,"dealing":6,"end":2,"sourceTotal":0,"items":[]}}
```

| 字段 | 含义 |
| --- | --- |
| pending / dealing / end | 待处理 / 处理中 / 已完成数量 |
| sourceTotal / items | 来源总数 / 按来源统计明细 |

### 8.4 接入系统目录

- 方法：`GET`
- 路径：`api/transactionClient/accessTerminal`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNum | 页码 | `1` | 否 |
| pageSize | 每页条数；`0` 取全部 | `0` | 否 |
| status | `1` 只取启用系统 | `1` | 是 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":{"total":34,"list":[{"id":"contract","name":"合同管理信息系统","url":"https://cas.sysu.edu.cn/cas/login?service=...","isTransform":"0","status":"1","isSendMsg":"0","isOwnQueue":"1","isOutKafka":"0","checkUrl":null,"method":null}]}}
```

| 字段 | 含义 |
| --- | --- |
| id / name / url | 系统标识 / 名称 / CAS 登录地址 |
| status / isSendMsg | 是否启用 / 是否推送消息 |
| isOwnQueue / isOutKafka | 是否独立队列 / 是否外发 Kafka |

实测 34 个系统，可直接当门户接入系统目录使用。

### 8.5 各来源待办数

- 方法：`GET`
- 路径：`api/transactionClient/accessTerminalNum`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| ignoreList | 要忽略的来源 ID，逗号分隔 | `""` | 是 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":[{"id":"contract","num":0}]}
```

### 8.6 用户筛选来源

- 方法：`GET`
- 路径：`api/transactionClient/transaction/queryUserScreenSource`
- 参数：无

学生无多来源时 `data:[]`；元素含 `id`、`name`。

### 8.7 催办数

- 方法：`GET`
- 路径：`api/transactionClient/transaction/getUrgeCount`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| isApply | `0` 待审批、`1` 我的申请 | `0` | 否 |

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":0}
```

`data` 是整数催办数，顶栏红点用。

### 8.8 反馈未读数

- 方法：`GET`
- 路径：`api/feedback/receiveFeedback/getUnReadFeedbackCount`
- 参数：无

```json
{"meta":{"success":true,"statusCode":200,"message":"ok"},"data":0}
```

`data` 是整数未读反馈数。

## 已知限制

- 本文只收录学生账号实测可用的查询接口；日程创建/修改、卡片自定义、服务收藏、消息已读等写操作未实测，不在此列出。
- 静态 bundle 中还有约 350 个未验证端点（管理端、流程配置、数据门户等），学生账号大多返回 401/403，已从本文删除。
- news 模块的方法必须是 GET；`api/global/template/currentUser` 的 `type` 只能取 `newIndex` / `taskManager` 等真实模板名，数字值会触发 WAF。
- 天气卡片（6.2）学生账号返回空列表，字段含义取自前端渲染逻辑，未经响应体验证。
- 会话由服务端维持，失效后返回 302，重新执行 `python python/portal_session.py login` 即可。
