# 在线教学平台（LMS）业务参考

## 适用范围

查询中山大学在线教学平台（`lms.sysu.edu.cn`，Moodle 架构）的课程概览与内容、日历日程、作业、消息通知、网络课堂、草稿文件、模板语言，以及独立的数据统计系统（`/sjtj/`）的平台、学期、课程、督导统计。接口知识目录不代表当前 Agent 能调用；使用前需确认存在实际执行工具和适用权限。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| Cookie `MoodleSession` | 必需 | Moodle 会话唯一依据 |
| 登录附带的其它 Cookie | 可省 | 缺失仍成功 |
| 查询串 `sesskey` | 必需 | AJAX 防 CSRF 密钥，取自 `/my/` 页面；缺失/过期报 error |
| 头 `User-Agent` | 必需 | 缺失失败 |
| 头 `Referer` | 可省 | 缺失仍成功 |
| 头 `Content-Type` | 可省 | JSON body 仍被解析；建议保留 `application/json` |

最简请求：`Cookie: MoodleSession=<值>` + 查询串 `sesskey` + `User-Agent` + JSON 数组 body。成功判据返回数组首元素 `error==false`。

## 接口调用机制

平台接口分两套传输体系，下表「路径」列对 Moodle AJAX 仅标注方法名，完整路径按本节拼装：

- **Moodle AJAX（需登录）**：`POST /lib/ajax/service.php?sesskey=<会话密钥>&info=<方法名>`，请求体为 JSON 数组 `[{"index":0,"methodname":"<方法名>","args":{...}}]`，可在一次请求里用多个 `index` 批量调用多个方法。`sesskey` 取自当前页面会话，`args` 即下表「请求参数」列给出的对象。
- **Moodle 免登录 AJAX**：`GET /lib/ajax/service-nologin.php?info=<方法名>&args=<JSON数组的URL编码>`，参数放在查询串 `args` 中，骨架同上。
- **数据统计系统**：`POST /sjtj/backend/public/api/stats/<模块>/<动作>`，请求体为单行 JSON 对象（即下表参数列），依赖登录 Cookie 与角色权限；前端为 Vue 单页应用，路由形如 `/sjtj/#/course`。

## 查询接口

第 4 列按请求格式给出参数：Moodle AJAX 为 `args` 对象骨架，数据统计为 JSON 请求体骨架，表单请求为 form-urlencoded 串；括号内标注含义与必填性，未确认状态照实保留。Moodle 方法名前的 `service.php` / `service-nologin.php` 表示传输入口，完整路径见「接口调用机制」。

### 一、课程与仪表盘

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询最近访问课程 | POST | `service.php` · `theme_lambda_get_recent_courses` | `{"userid":"用户ID（必填，当前登录用户ID）","limit":"返回条数（必填，整数，示例 10）"}` | 只读 |
| 查询按时间分类的已修课程 | POST | `service.php` · `theme_lambda_get_enrolled_courses_by_timeline_classification` | `{"offset":"偏移量（必填，整数）","limit":"返回条数（必填，0 为不限）","classification":"时间分类（必填，inprogress 进行中/past 已结束/future 未开始/favourites 收藏/hidden 已归档，均实测）","sort":"排序字段（必填，实测 fullname 按全名、ul.timeaccess desc 按最近访问降序）","customfieldname":"自定义字段名（可选，空为不限）","customfieldvalue":"自定义字段值（可选，空为不限）"}` | 只读 |
| 查询课程格式状态 | POST | `service.php` · `core_courseformat_get_state` | `{"courseid":"课程ID（必填，来自课程列表或课程页）"}` | 只读 |

> 课程内容（章节、活动、资源）的 JSON 接口 `core_course_get_contents` 在本部署被禁用（servicenotavailable）；课程格式状态经 `core_courseformat_get_state` 获取，活动/资源详情为服务端渲染页面，见「服务端渲染内容页面」。

### 二、消息与通知

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询会话数量统计 | POST | `service.php` · `core_message_get_conversation_counts` | `{"userid":"用户ID（必填，当前登录用户ID）"}` | 只读 |
| 查询未读会话数量 | POST | `service.php` · `core_message_get_unread_conversation_counts` | `{"userid":"用户ID（必填）"}` | 只读 |
| 查询会话列表 | POST | `service.php` · `core_message_get_conversations` | `{"userid":"用户ID（必填）","type":"会话类型（可选，null 为全部；1 个人/2 小组已实测，其它取值未确认）","limitnum":"返回条数（必填，示例 51）","limitfrom":"偏移量（必填，整数）","favourites":"是否仅收藏（必填，布尔）","mergeself":"是否合并与自己的会话（必填，布尔）"}` | 只读 |
| 查询会话消息 | POST | `service.php` · `core_message_get_conversation_messages` | `{"currentuserid":"当前登录用户ID（必填，整数）","convid":"会话ID（必填，整数，来自会话列表）","newest":"是否从最新消息起取（必填，布尔）","limitnum":"返回条数（必填，整数，示例 101）","limitfrom":"偏移量（必填，整数）"}` | 只读 |
| 查询联系人列表 | POST | `service.php` · `core_message_get_user_contacts` | `{"userid":"用户ID（必填，当前登录用户ID）","limitnum":"返回条数（必填，整数，示例 101）","limitfrom":"偏移量（必填，整数）"}` | 只读 |
| 查询联系人申请 | POST | `service.php` · `core_message_get_contact_requests` | `{"userid":"用户ID（必填，当前登录用户ID）"}` | 只读 |
| 查询通知弹窗列表 | POST | `service.php` · `message_popup_get_popup_notifications` | `{"limit":"返回条数（必填，整数，示例 20）","offset":"偏移量（必填，整数）","useridto":"接收者用户ID（必填，当前登录用户ID）"}` | 只读 |

> 会话数量与未读数量常在同一个 `service.php` 请求中以 `index` 0/1 批量提交。会话消息返回 `id/members/messages`；通知弹窗返回 `notifications/unreadcount`；联系人列表与联系人申请返回数组。

### 三、网络课堂（直播）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询本人会议 | POST | `service.php` · `block_livecourse_get_self_meeting` | `{"type":"会议类型（必填，1 或 2，取值来自页面配置）"}` | 只读 |
| 查询网络课堂课程列表 | POST | `service.php` · `block_livecourse_get_course_list` | `{"userid":"用户ID（必填）","status":"课程状态（必填，0 或 1）"}` | 只读 |

### 四、文件管理

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询草稿文件列表 | POST | `/repository/draftfiles_ajax.php` | 表单 `sesskey=会话密钥（必填）&client_id=草稿区客户端标识（必填）&filepath=文件路径（必填，/ 为根）&itemid=草稿项标识（必填，整数）&action=list（必填，动作类型）` | 只读 |

### 五、模板与语言（辅助）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 获取语言字符串 | GET | `service-nologin.php` · `core_get_string` | 查询串 `info=core_get_string&args=[{"index":0,"methodname":"core_get_string","args":{"stringid":"字符串标识（必填，如 changesmadereallygoaway）","component":"组件名（必填，如 moodle/core）","stringparams":"字符串占位参数（可选，数组）","lang":"语言代码（必填，zh_cn）"}}]`（可以多个 index 批量取多个字符串） | 只读辅助查询 |
| 加载模板及其依赖 | GET | `service-nologin.php` · `core_output_load_template_with_dependencies` | 查询串 `args=[{"index":0,"methodname":"core_output_load_template_with_dependencies","args":{"component":"组件名（必填，如 block_recentlyaccesseditems）","template":"模板名（必填，如 main）","contextid":"上下文ID（必填，整数，-1 为系统）","lang":"语言代码（必填）"}}]` | 只读辅助查询 |
| 加载页面片段 | POST | `service.php` · `core_get_fragment` | `{"component":"组件名（必填，实测 calendar）","callback":"片段回调名（必填，实测 event_form 新事件表单）","contextid":"上下文ID（必填，整数，站点级实测 2）","args":"片段参数数组（必填，[{name,value}]，实测传 courseid）"}` | 只读辅助查询 |

> `core_get_fragment` 返回 `html/javascript`，实测仅确认 calendar/event_form 组合（日历「新事件」弹窗表单），其它组件与回调未确认。

### 六、日历与日程

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询日历月视图 | POST | `service.php` · `core_calendar_get_calendar_monthly_view` | `{"year":"年份（必填，整数，如 2025）","month":"月份（必填，整数 1–12）","courseid":"课程ID（必填，1 为所有课程）","mini":"是否迷你日历（可选，布尔，默认 false）"}` | 只读 |
| 查询日历日视图 | POST | `service.php` · `core_calendar_get_calendar_day_view` | `{"year":"年份（必填，整数）","month":"月份（必填，整数）","day":"日（必填，整数）","courseid":"课程ID（必填，1 为所有课程）"}` | 只读 |
| 查询即将到来的事件 | POST | `service.php` · `core_calendar_get_calendar_upcoming_view` | `{"courseid":"课程ID（必填，1 为所有课程）","categoryid":"分类ID（可选，0 为全部）"}` | 只读 |
| 按时间排序查询行动事件 | POST | `service.php` · `core_calendar_get_action_events_by_timesort` | `{"timesortfrom":"起始时间戳（必填，整数，0 为不限）","timesortto":"截止时间戳（必填，整数）","limitnum":"返回条数（必填，整数）","limitfrom":"偏移量（可选，整数）","aftereventid":"起始事件ID（可选，用于翻页）"}` | 只读 |

> 日历主视图页面 `calendar/view.php` 本身为服务端渲染，月份切换为整页跳转；上述 JSON 接口供日历组件/迷你日历调用。`core_calendar_get_calendar_event_by_id`（按 eventid 取单个事件）未实际验证，参数待确认。

### 七、数据统计·通用

路径前缀均为 `/sjtj/backend/public/api/`，下表省略前缀。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询当前用户信息 | POST | `stats/common/userInfo` | 无请求体 | 只读 |
| 查询当前用户角色 | POST | `stats/common/role` | 无请求体 | 只读 |
| 查询学期列表 | POST | `stats/common/semester` | 无请求体 | 只读辅助查询 |
| 查询学院列表 | POST | `stats/common/college` | 无请求体 | 只读辅助查询 |
| 查询平台学期列表 | POST | `stats/platform/semester` | 无请求体 | 只读辅助查询 |

### 八、数据统计·平台

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询平台课程概况 | POST | `stats/platform/course` | `{"semester_id":"学期ID（必填，0 为全部，来自学期列表）","category_id":"分类ID（必填，0 为全部）"}` | 只读 |
| 查询平台访问分析 | POST | `stats/platform/access` | `{}`（请求体可空） | 只读 |
| 查询在线课程/用户数据 | POST | `stats/platform/onlineData` | `{"type":"统计对象（必填，course 课程/user 用户）","print":"是否导出（必填，0 否）","page":"页码（必填，整数）","pagesize":"每页条数（必填，整数）"}` | 只读 |
| 查询无效课程列表 | POST | `stats/platform/invalid` | `{"semester_id":"学期ID（必填）","category_id":"分类ID（必填，0 为全部）","type":"类型（必填，整数）","page":"页码（必填）","pagesize":"每页条数（必填）","print":"是否导出（必填，0 否）"}` | 只读 |
| 查询在线课程明细 | POST | `stats/platform/onlineCourseDetail` | `{"print":"是否导出（必填，0 否）","page":"页码（必填）","pagesize":"每页条数（必填）"}` | 只读 |
| 查询在线用户明细 | POST | `stats/platform/onlineUserDetail` | `{"print":"是否导出（必填，0 否）","page":"页码（必填）","pagesize":"每页条数（必填）"}` | 只读 |

### 九、数据统计·课程

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 搜索课程 | POST | `stats/course/search` | `{"semester_id":"学期ID（必填）","category_id":"学院/分类ID（必填，0 为全部）","keyword":"课程或教师名称关键字（可选，空为全部）","page":"页码（必填）","pagesize":"每页条数（必填）"}` | 只读 |
| 查询课程排行 | POST | `stats/course/rank` | `{"type":"展示类型（必填，chart 图表，其它取值未确认）"}` | 只读 |
| 查询课程基础信息 | POST | `stats/course/base` | `{"course_id":"课程ID（必填，来自课程搜索）"}` | 只读 |
| 查询课程详情 | POST | `stats/course/detail` | `{"course_id":"课程ID（必填）"}` | 只读 |
| 查询教学活动统计 | POST | `stats/course/actStat` | `{"course_id":"课程ID（必填）","keyword":"活动关键字（可选，空为全部）","print":"是否导出（必填，0 否）"}` | 只读；支持 responseType 导出 |
| 查询活动详情 | POST | `stats/course/actDetail` | `{"course_id":"课程ID（必填）","cm_id":"课程模块ID（可选，null 为全部，来自活动统计）"}` | 只读 |
| 查询活动学生明细 | POST | `stats/course/actStudent` | `{"course_id":"课程ID（必填）","cm_id":"课程模块ID（可选，null 为全部）","group":"小组ID（必填，0 为全部）","method":"统计方式（必填，0，取值来自页面配置）","keyword":"关键字（可选）","page":"页码（必填）","pagesize":"每页条数（必填）"}` | 只读 |
| 查询学习情况排行 | POST | `stats/course/situationRank` | `{"course_id":"课程ID（必填）","group":"小组ID（必填，0 为全部）","method":"统计方式（必填，0）","time":"时间范围（必填，1，取值来自页面配置）","type":"排行类型（必填，access 访问/activity 活动）"}` | 只读 |
| 查询学习情况图表 | POST | `stats/course/situationChart` | `{"course_id":"课程ID（必填）","group":"小组ID（必填，0 为全部）","method":"统计方式（必填，0）"}` | 只读 |
| 查询课程学生列表 | POST | `stats/course/student` | `{"course_id":"课程ID（必填）","group":"小组ID（必填，0 为全部）","method":"统计方式（必填，0）","keyword":"关键字（可选）","page":"页码（必填）","pagesize":"每页条数（必填）","print":"是否导出（必填，0 否）"}` | 只读 |
| 查询学生学习详情 | POST | `stats/course/studentDetail` | `{"course_id":"课程ID（必填）","user_id":"学生用户ID（可选，null 为汇总，来自学生列表）"}` | 只读 |
| 查询课程小组 | POST | `stats/course/group` | `{"course_id":"课程ID（必填）"}` | 只读辅助查询 |
| 查询课程加入方式 | POST | `stats/course/joinType` | `{"course_id":"课程ID（必填）"}` | 只读辅助查询 |
| 查询课程建议 | POST | `stats/course/courseSuggest` | `{"course_id":"课程ID（必填）"}` | 只读 |

### 十、数据统计·督导

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询学院督导统计 | POST | `stats/supervision/college` | `{"semester_id":"学期ID（必填）","category_id":"分类ID（必填，0 为全部）","type":"类型（必填，0）","day":"日（可选，空为不限）","week":"周（可选，空为不限）","month":"月（可选，空为不限）","is_show":"是否显示（必填，1）","page":"页码（必填）","pagesize":"每页条数（必填）","print":"是否导出（必填，0 否）","keyword":"关键字（可选）"}` | 只读 |
| 查询课程督导统计 | POST | `stats/supervision/course` | `{"semester_id":"学期ID（必填）","category_id":"分类ID（必填）","type":"类型（必填，0）","day":"日（可选）","week":"周（可选）","month":"月（可选）","page":"页码（必填）","pagesize":"每页条数（必填）","print":"是否导出（必填，0 否）","keyword":"关键字（可选）"}` | 只读 |
| 查询教师督导统计 | POST | `stats/supervision/teacher` | `{"semester_id":"学期ID（必填）","category_id":"分类ID（必填）","type":"类型（必填，0）","day":"日（可选）","week":"周（可选）","month":"月（可选）","is_show":"是否显示（必填，1）","page":"页码（必填）","pagesize":"每页条数（必填）","print":"是否导出（必填，0 否）","keyword":"关键字（可选）"}` | 只读 |
| 查询学生督导统计 | POST | `stats/supervision/student` | `{"semester_id":"学期ID（必填）","category_id":"分类ID（必填）","type":"类型（必填，0）","day":"日（可选）","week":"周（可选）","month":"月（可选）","page":"页码（必填）","pagesize":"每页条数（必填）","print":"是否导出（必填，0 否）","keyword":"关键字（可选）"}` | 只读 |

## 操作接口

### Moodle AJAX 写操作

以下写操作在 `/my/` 页面交互中实际触发并捕获完整请求体，响应均为 `error==false`；调用会改变账号状态，仅在用户明确要求时执行。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 验证状态 |
|---|---|---|---|---|
| 更新课程概览视图偏好 | POST | `service.php` · `core_user_update_user_preferences` | `{"preferences":[{"type":"偏好名（必填，实测 block_myoverview_user_grouping_preference 分组、block_myoverview_user_sort_preference 排序）","value":"偏好值（必填，分组取 inprogress/future/past/favourites/hidden，排序取 fullname 或 ul.timeaccess desc）"}]}` | 已实测（切换分组/排序自动触发，成功） |
| 标记会话全部消息已读 | POST | `service.php` · `core_message_mark_all_conversation_messages_as_read` | `{"userid":"当前登录用户ID（必填，整数）","conversationid":"会话ID（必填，整数）"}` | 已实测（打开会话自动触发，成功） |

### 数据统计系统写操作

以下接口在抓取中仅发现路径与请求方法（来自前端 bundle），请求体字段未实际捕获，照实标注未确认；调用前需先确认参数与权限。路径前缀同数据统计章节。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 更新课程信息 | POST | `stats/course/update` | 请求体字段未确认 | 写操作 |
| 更新课程状态 | POST | `stats/course/updateStatus` | 请求体字段未确认 | 写操作 |
| 保存课程设置 | POST | `stats/course/setting` | 请求体字段未确认 | 写操作 |
| 设置用户角色 | POST | `stats/common/setRole` | 请求体字段未确认 | 写操作 |
| 退出数据统计登录 | POST | `stats/common/logout` | 无请求体 | 写操作（会话） |

## 服务端渲染内容页面（返回 HTML，非 JSON）

以下内容在本部署以服务端渲染页面提供，对应 Moodle JSON Web 服务被禁用，需直接请求页面并解析 HTML：

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 日历视图页面 | GET | `/calendar/view.php` | `view=视图（必填，month 月/day 日/upcoming 即将）&time=时间戳（可选，整数，定位月份或日期）&course=课程ID（可选）` | 只读 |
| 课程内容页面 | GET | `/course/view.php` | `id=课程ID（必填）` | 只读 |
| 课程活动/资源详情 | GET | `/mod/{fsresource,resource,page,forum,assign}/view.php` | `id=课程模块ID（必填，cm_id，来自课程页活动链接）` | 只读 |
| 课程作业列表 | GET | `/mod/assign/index.php` | `id=课程ID（必填）` | 只读 |

> 已验证被禁用的 JSON Web 服务（返回 servicenotavailable）：`core_course_get_contents`（课程内容）、`mod_assign_get_assignments`（作业列表）、`mod_assign_get_submission_status`（作业提交状态）。作业正文、提交与批改均经 `mod/assign/view.php` 服务端渲染；视频资源经 `mod/fsresource/view.php` 跳转至 `lmsres.sysu.edu.cn` 的 HLS（m3u8）流。

## 未确认查询接口（仅发现路径）

以下接口在前端 bundle 中发现，但本次浏览未触发实际请求，参数待确认；按命名推断属课程异常预警与访问搜索，可能以 `course_id` 为主键。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询访问异常预警 | POST | `stats/course/accessWarn` | 未确认（推测含 course_id） | 只读 |
| 查询作业异常预警 | POST | `stats/course/assignWarn` | 未确认（推测含 course_id） | 只读 |
| 查询测验异常预警 | POST | `stats/course/quizWarn` | 未确认（推测含 course_id） | 只读 |
| 查询论坛异常预警 | POST | `stats/course/forumWarn` | 未确认（推测含 course_id） | 只读 |
| 查询成绩异常预警 | POST | `stats/course/gradeWarn` | 未确认（推测含 course_id） | 只读 |
| 查询平台访问搜索 | POST | `stats/platform/accessSearch` | 未确认 | 只读 |

## 结果解释

Moodle `service.php` 返回与请求 `index` 对应的 JSON 数组，每项含 `error`（布尔）、`data`（结果）或 `exception`（错误信息）；批量调用时按 `index` 匹配。数据统计接口返回 JSON 业务对象（具体 `code/data/msg` 字段结构未逐接口确认），分页接口含 `page/pagesize` 语义。只读查询成功不代表具备写操作权限；写操作前需重新确认权限、目标对象与业务状态。

## 限制

Moodle AJAX 依赖页面 `sesskey` 与登录 Cookie，`sesskey` 过期后需重新从页面获取；数据统计接口依赖登录态与角色，部分督导/平台接口可能需管理员权限，标注「未确认」的接口与字段未经实际请求验证，不得据此构造写操作。课程模块 ID（`cm_id`）、课程 ID（`course_id`）、学期 ID（`semester_id`）等须来自对应列表接口，不可臆造。