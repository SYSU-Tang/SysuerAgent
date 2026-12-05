# 校园门户业务参考

## 适用范围

查询校园门户日程、校历、新闻、消息、扩展卡片、可见服务及个人待办/申请。此文档是业务路径索引；只有当前 Agent 存在实际调用工具且授权可访问时才能调用。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| Cookie `sid` | 必需 | 门户会话唯一依据 |
| 头 `User-Agent` / `Referer` | 可省 | 缺失仍 200 |
| 头 `Content-Type: application/json` | 仅 POST JSON 需要 | GET 不需要 |

最简请求：仅 `Cookie: sid=<值>`。成功判据 `meta.statusCode==200`。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架；括号内标注含义与必填性。用户标识类参数只能从当前授权上下文取得，不写具体值。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询本人指定时间范围日程 | POST | `/api/schedule/newSchedule/getScheduleByTimeZone` | `{"startTime":"起始时间（必填，YYYY-MM-DD HH:mm:ss）","endTime":"结束时间（必填，同格式）","uid":"用户标识（必填，仅从授权上下文取得）","types":["日程类型标识（可选，空数组表示全部，来自日程类型列表）"],"isMine":"是否仅本人日程（必填，1 本人/0 他人）","teamWorkDeptId":"协作部门标识（可选，仅查他人时使用）"}` | 只读 |
| 查询下一时段日程 | POST | `/api/schedule/newSchedule/getNextDaySchedule` | `{"startTime":"起始日期（必填，YYYY-MM-DD）","endTime":"结束日期（必填，YYYY-MM-DD）","types":["日程类型标识（可选，空数组表示全部）"]}` | 只读 |
| 查询首页聚合日程 | GET | `/api/schedule/newSchedule/newGetAllSchedule` | `isHideCalendar=是否隐藏校历事件（可选，1 隐藏）&types=日程类型标识串（可选，逗号分隔）` | 只读 |
| 查询指定日期范围的日程冲突 | POST | `/api/schedule/newSchedule/getScheduleConflictDaily` | `{"startTime":"当日起始时间（必填，YYYY-MM-DD HH:mm:ss）","endTime":"当日结束时间（必填，同格式）"}` | 只读辅助查询 |
| 查询单条日程的冲突 | POST | `/api/schedule/newSchedule/getScheduleConflictById` | `{"id":"日程标识（必填，来自日程列表）","userId":"用户标识（必填，仅从授权上下文取得）","startDate":"日程所在日期（必填，YYYY-MM-DD）","isMine":"是否本人（可选，1 表示是）","isDetail":"是否返回明细（可选，1 表示是）"}` | 只读辅助查询 |
| 查询校历和学期日期 | GET | `/api/schedule/event/getCalendarEventAndTilte` | `attachmentId=校历附件类别（必填，固定校历附件语义，取值来自页面配置）` | 只读 |
| 查询节日图片信息 | GET | `/api/schedule/schedule/newGetHolidayPictureByDateId` | `dateId=目标日期（必填，YYYY-MM-DD；非节日返回空）` | 只读 |
| 查询假期与工作日日历 | GET | `/api/schedule/schedule/systemManageUser/getVacationData` | `startDate=起始日期（必填，YYYY-MM-DD）&endDate=结束日期（必填，YYYY-MM-DD；缺任一参数报错）` | 只读 |
| 查询新闻推荐分页 | GET | `/api/news/news/query/getPhoneRecommendNews` | `pageNum=页码（必填，从 1 开始）&pageSize=每页条数（必填）` | 只读 |
| 搜索新闻关键词 | GET | `/api/news/news/query/keywordSearch` | `keyword=搜索关键词（必填，文本）` | 只读 |
| 查询新闻推荐栏目 | GET | `/api/news/news/query/newsRecommend` | `param=URL 编码的板块查询 JSON（必填）：{"type":"内容整合实现标识（必填，取值来自页面配置）","operationType":"板块范围（必填，all 取全部板块）","childrenQueryType":"子查询类型（可选，可空）"}` | 只读 |
| 查询新闻头条 | GET | `/api/news/news/query/headlines` | `pageNum=页码（必填，从 1 开始）&pageSize=每页条数（必填）` | 只读 |
| 查询新闻未读数量 | GET | `/api/news/news/unReadCount` | 无参数 | 只读 |
| 查询系统维护和升级通知 | GET | `/api/message/getNotice` | 无参数 | 只读 |
| 查询分类未读消息摘要 | GET | `/api/message/message/classification/brief/unread` | 无参数 | 只读 |
| 查询校车线路与班次 | GET | `/api/extraCard/schoolBusShuttleInfo/selectSchoolBusMap` | 无参数 | 只读 |
| 查询天气卡片 | GET | `/api/extraCard/weatherData` | 无参数 | 只读 |
| 查询图书馆借阅概况 | GET | `/api/extraCard/library` | 无参数 | 只读；仅展示用户请求所需汇总 |
| 查询今日课程卡片 | GET | `/api/extraCard/recentTimeTable` | 无参数 | 只读 |
| 查询教学周列表 | GET | `/api/extraCard/studentInfo/weekly` | 无参数 | 只读辅助查询 |
| 查询指定周课表网格 | GET | `/api/extraCard/studentInfo/studentNoSchedule` | `weekly=教学周次（必填，整数）` | 只读 |
| 查询服务大厅系统服务 | GET | `/api/service/servicesV2/collection/querySysService` | `keyword=服务名称关键词（可选，空表示全部，联想搜索同参数）&source=来源端（必填，PC 端固定语义，取值来自页面配置）` | 只读 |
| 查询待审批事项 | GET | `/api/transactionClient/task/approval` | `pageNum=页码（必填，从 1 开始）&pageSize=每页条数（必填）&status=任务状态（可选，待处理/处理中/已完成）&isRead=已读状态（可选，不过滤/只看未读/只看已读）&isFollow=只看关注（可选，取值来自页面配置）&isBottom=只看置底（可选，取值来自页面配置）&isUrged=只看被催办（可选，取值来自页面配置）&isOverTime=超时过滤（可选，取值来自页面配置）&urgency=紧急筛选（可选，取值来自页面配置）&source=来源系统标识（可选，空表示全部，来自系统目录）&sortBy=排序方式（可选，取值来自页面配置）` | 只读 |
| 查询本人申请列表 | GET | `/api/transactionClient/task/apply` | `pageNum=页码（必填，从 1 开始）&pageSize=每页条数（必填）&status=任务状态（可选）&isRead=已读状态（可选）&isFollow=只看关注（可选）&isBottom=只看置底（可选）&isUrged=只看被催办（可选）&isOverTime=超时过滤（可选）&urgency=紧急筛选（可选）&source=来源系统标识（可选）&sortBy=排序方式（可选）`（其余筛选同待审批列表，取值来自页面配置） | 只读 |
| 查询待办/申请数量 | GET | `/api/transactionClient/task/statistics/count` | `type=统计类别（必填，待办或本人申请，缺失报错）&status=任务状态（可选）&isRead=已读状态（可选）&isFollow=只看关注（可选）&isBottom=只看置底（可选）&isUrged=只看被催办（可选）&isOverTime=超时过滤（可选）&urgency=紧急筛选（可选）&source=来源系统标识（可选）&sortBy=排序方式（可选）` | 只读 |

## 操作接口

日程新增/修改/删除、待办办理、服务收藏或消息状态变更等写操作未作为当前可用能力确认。仅凭查询路径不得执行变更。

## 结果解释

日程与冲突接口返回用户范围内的时间、标题、地点或冲突摘要；校历与假期接口返回日期安排；新闻和消息接口返回推荐内容、通知或未读摘要；扩展卡片返回校车、天气、图书馆借阅概况和课表；服务大厅接口列出当前可见服务；待办和申请接口返回分页记录或统计数量；校车的响应中周末按非工作日的节假日算。

## 限制

个人日程和申请只限当前用户授权范围。用户标识参数只能从授权上下文取得。部分筛选参数取值来自页面配置；调用前需以当前工具 schema 确认。不得查询他人日程或展示无关个人信息。