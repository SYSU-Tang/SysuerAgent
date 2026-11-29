# 教务系统网络请求

本文只整理中山大学教务系统 `jwxt.sysu.edu.cn` 的接口。示例均使用有效学生会话 Cookie `LYSESSIONID=<会话值>;` 于 2026-11-25 实际请求得到，并已去除姓名、学号、电话、身份证、地址等敏感值。会话由服务端维持约 2 小时，失效后返回 `53000007 用户未登录`。

## 通用约定

- 基础地址：`https://jwxt.sysu.edu.cn/`
- 请求头：`Cookie: LYSESSIONID=...;`、`Referer: https://jwxt.sysu.edu.cn/`
- 有请求体的接口使用 `Content-Type: application/json`，课表导出例外。
- 无请求体时为 GET；本文中的 POST 都是代码实际使用的方法。
- 学期编码：`2026-1` 表示 2026—2027 学年第一学期；学年编码则为 `2026-2027`。
- 星期为 `1` 到 `7`，节次为 `1` 到 `11`。
- 时间戳为毫秒级 Unix 时间。

成功响应通常是：

```json
{"code":200,"message":null,"data":{}}
```

已验证的失败码：

| code | 含义 | 示例场景 |
| --- | --- | --- |
| 53000007 | 登录失效 | 客户端据此重新登录 |
| 52021100 | 该阶段选课已经结束 | 当前学期选课课程列表 |
| 52011421 | 欠费限制 | 成绩查询可能返回 |
| 52000000 | 未查询到缴费欠费信息 | 当前学年缴费明细 |
| 51014000 | 参数不完整或不符合业务条件 | 教室占用缺少教室或时间范围 |

分页响应通常是 `data.total` 加 `data.rows`。通知列表例外，使用 `data.list`。

通用分页请求体字段：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo | 页码，从 `1` 开始 | `1` | 是 |
| pageSize | 每页条数，常用 `10` 或 `50` | `10` | 是 |
| total | 是否返回总记录数 | `true` | 是 |
| param | 业务筛选条件对象；无条件时传 `{}` | `{"yearTerm":"2025-2"}` | 是 |

教务前端由多个微应用组成，接口前缀基本按模块拆分：

| 页面 | 前端入口 | 主要接口前缀 |
| --- | --- | --- |
| 学生主应用 | `/jwxt/#/student` | `/jwxt/base-info/*`、`/jwxt/api/*`、`/jwxt/system-manage/*` |
| 成绩/学籍/辅修/交换/分流 | `/jwxt/mk/studentWeb/` | `/jwxt/achievement-manage/*`、`/jwxt/student-status*`、`/jwxt/minor-status/*`、`/jwxt/generalStreaming-management/*`、`/jwxt/alarm/*` |
| 课表/教室 | `/jwxt/mk/schedule-web/` | `/jwxt/timetable-search/*`、`/jwxt/schedule/agg/*` |
| 开课查询/成绩转换等 | `/jwxt/mk/` | `/jwxt/schedule/agg/*`、`/jwxt/achievement-manage/*` |
| 选课 | `/jwxt/mk/courseSelection/` | `/jwxt/choose-course-front-server/*` |

在浏览器中仅写入 `LYSESSIONID` 时，`jwxt` 页面还需要同名前端用户 Cookie `user`。在已打开的教务页面控制台执行以下代码可完成注入，随后用 hash 路由跳转，不要整页刷新：

```js
document.cookie = "LYSESSIONID=<会话值>; path=/jwxt";
document.cookie = "user=" + encodeURIComponent(JSON.stringify({name:"学生用户", userName:"student", loginPattern:"student-login"})) + "; path=/jwxt";
location.hash = "#/student";
```

## 1. 学期、周次与基础字典

### 1.1 当前学期

- 方法：`GET`
- 路径：`jwxt/base-info/acadyearterm/showNewAcadlist`
- 参数：无

```json
{"code":200,"data":{"acadYearSemester":"2026-1","acadYear":"2026-2027","acadSemester":1,"acadStartdate":1788192000000,"acadEnddate":1801929600000,"sequence":0}}
```

| 字段 | 含义 |
| --- | --- |
| acadYearSemester | 当前学期编码 |
| acadYear | 学年编码 |
| acadSemester | 学期序号，1 或 2 |
| acadStartdate / acadEnddate | 学期起止时间戳 |

### 1.2 学期列表

- 方法：`GET`
- 路径：`jwxt/base-info/acadyearterm/findAcadyeartermNamesBox`
- 响应：`data` 是数组。
- 参数：无。

```json
{"acadYearSemester":"2026-1","id":"1712637316000051200","acadYear":"1"}
```

这里的 `acadYear` 实际表示学期序号，不是学年。

| 响应字段 | 含义 | 示例 |
| --- | --- | --- |
| id | 学期记录 ID，部分接口可用作学期选择值 | `"1712637316000051200"` |
| acadYearSemester | 学期编码，格式 `YYYY-N` | `"2026-1"` |
| acadYear | 实际为学期序号 `1` 或 `2`，不是学年 | `"1"` |

### 1.3 周次列表

- 方法：`GET`
- 路径：`jwxt/base-info/school-calender/weekly`
- 参数：`academicYear=2026-1`，实际传学期编码。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| academicYear | 学期编码，格式 `YYYY-N` | `2026-1` | 否 |

```json
{"code":200,"data":{"weeklyList":[{"weeklyName":"第1周","weekly":1}],"nowWeekly":"12","nowTimeWeekly":3}}
```

| 字段 | 含义 |
| --- | --- |
| weekly | 周次 |
| weeklyName | 周次名称 |
| nowWeekly | 当前周 |
| nowTimeWeekly | 当前星期 |

### 1.4 周次日期范围

- 方法：`GET`
- 路径：`jwxt/base-info/school-calender`
- 参数：`academicYear=2026-1`、`weekly=1`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| academicYear | 学期编码，格式 `YYYY-N` | `2026-1` | 否 |
| weekly | 教学周次，从 `1` 开始 | `1` | 否 |

```json
{"code":200,"data":{"startTime":"2026-09-07","endTime":"2026-09-13"}}
```

### 1.5 今日对应周次

- 方法：`GET`
- 路径：`jwxt/timetable-search/classTableInfo/getDateWeekly`
- 参数：`academicYear=2026-1`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| academicYear | 学期编码 | `2026-1` | 是 |

```json
{"code":200,"data":[{"dateTime":"2026-11-24","weekTimes":"12","week":"2"}]}
```

`weekTimes` 是周次，`week` 是星期。

### 1.6 字典接口

| 接口 | 参数 | 返回字段 |
| --- | --- | --- |
| `GET jwxt/base-info/campus/findCampusNamesBox` | 无 | `campusName`、`id`、`campusNumber` |
| `GET jwxt/base-info/teaching-building/pull` | 可选 `campusId` | `code`、`name`、`floorNumber`、`id` |
| `GET jwxt/base-info/classroom/queryclassroombymulticondition` | 可选 `campusId`、`buildingId`、`classroomCode` | `number`、`code`、`id` |
| `GET jwxt/base-info/department/findCommonDepartmentPull` | `nameParm`，可为空 | `departmentName`、`departmentNumber`、`YXJ`、`id` |
| `GET jwxt/base-info/codedata/findcodedataNames` | `datableNumber` | `dataNumber`、`dataName`、`id` |

已验证的字典编号：

| datableNumber | 内容 | 示例 |
| --- | --- | --- |
| 97 | 修读类别 | 01 主修、02 辅修专业、03 双专业 |
| 127 | 年级 | 1999 级、2000 级…… |
| 135 | 学科门类 | 01 哲学、02 经济学 |
| 204 | 授课语言 | 01 中文、02 全英、03 双语 |
| 216 | 课程层次 | 1 本科、2 研究生 |
| 233 | 星期 | 1 星期一、2 星期二…… |
| 350 | 教学类型 | 0 理论、1 实验、2 理论+实验 |
| 387 | 特殊课程类型 | 01 精英课程、02 博雅课程 |
| 436 | 请假原因 | 1 事假、2 病假、3 丧假 |

课程类别字典使用 `GET jwxt/base-info/base-category/SfqyBox`：

```json
{"catCode":"10","catName":"公必","id":"3286159"}
```

节次时间使用 `GET jwxt/base-info/AcadyeartermSet/minorName?schoolYear=2025-1`：

```json
{"minorName":"第1节","startTime":"08:00","endTime":"08:45","sectionNumber":1,"bigSection":"1","bigSectionName":"第1大节"}
```

校区示例：

```json
{"campusName":"广州校区东校园","id":"5063559","campusNumber":"4"}
```

教学楼示例：

```json
{"code":"2513833","name":"公共教学楼A栋","floorNumber":"6","id":"2513833"}
```

教室示例：

```json
{"number":"东A101","code":"东A101","id":"2513901"}
```

## 2. 课程表

### 2.1 今日课程

- 方法：`GET`
- 路径：`jwxt/timetable-search/classTableInfo/queryTodayStudentClassTable`
- 参数：`academicYear=2026-1`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| academicYear | 学期编码 | `2026-1` | 是 |

```json
{"schoolSemester":"2026-1","studentNum":"24308152","courseNum":"EIT363","classesNum":"202613729","courseName":"通信原理","weekTimes":12,"week":2,"teachingDate":"2026-11-24","startClassTimes":5,"endClassTimes":6,"startTime":"14:20","endTime":"16:00","teacherName":"江明","teachingPlace":"公共教学楼B栋/东B102","useflag":"TD"}
```

| 字段 | 含义 |
| --- | --- |
| courseNum / classesNum | 课程编号 / 教学班号 |
| weekTimes / week | 周次 / 星期 |
| startClassTimes / endClassTimes | 开始节次 / 结束节次 |
| useflag | 课程状态标记，实际返回 `TD`、`RT` |

### 2.2 指定周课表

- 方法：`GET`
- 路径：`jwxt/timetable-search/classTableInfo/queryStudentClassTable`
- 参数：`academicYear=2026-1`、`weekly=1`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| academicYear | 学期编码 | `2026-1` | 否 |
| weekly | 指定教学周次 | `1` | 否 |

```json
{"weekTimes":1,"week":2,"startClassTimes":7,"endClassTimes":8,"haveStopClassFlag":"0","teachingInfoList":[{"courseName":"信息论与编码","teacherName":"陈立","startTime":"16:30","endTime":"18:10","teachingCampusName":"广州校区东校园","teachingBuildingName":"公共教学楼B栋","classroomNum":"东B402","whetherStopClass":"0","assistantInfo":"周子成","examFlag":"0","typeCode":"bks"}]}
```

`haveStopClassFlag` 与 `whetherStopClass` 为 `0` 表示未停课；`examFlag` 为 `0` 表示普通上课。

`haveStopClassFlag` 与 `whetherStopClass` 为 `0` 表示未停课；`examFlag` 为 `0` 表示普通上课。

首页课表读取的周次与节次辅助接口见 2.6。

### 2.3 导出课表 PDF

### 2.4 新课表查询（学生课表打印）

- 方法：`POST`
- 路径：`jwxt/timetable-search/stuTimeTabPrint/studentQuery`
- `stuId` 来自 `student-status/countrystu/studentRollView` 的 `data.id`。
- `week` 传单个周次；`submitFlag` 固定为 `"1"`；`nothroughCourseFlag` 为 `"1"` 表示包含未通过课程。

```json
{"acadYear":"2026-1","stuId":"1EAA9A9BEE4D62C3E0631F00110AAC1F","submitFlag":"1","week":"12","nothroughCourseFlag":"1"}
```

```json
{"code":200,"data":{"weekMax":{"1":1,"2":1,"3":1,"4":1,"5":1,"6":1,"7":1},"timetable":{"33":[{"endClassTimes":4,"startClassTimes":3,"week":"3","startWeek":6,"sumClassesID":"2074441838349488128","teachingStaffName":"李凡/","courseName":"本(专必)数字信号处理/","classPlace":"广州校区东校园-公共教学楼C栋-东C105(156座)/","chooseSumNum":"123人","classesId":"2074441838349488129","colSpan":1,"rowSpan":2,"rowNum":"2"}]}}}
```

| 字段 | 含义 |
| --- | --- |
| weekMax | 每个星期是否有课的标记 |
| timetable | 以单元格编号为键的表格结构，例如 `33` 表示星期三第 3 节 |
| startWeek / week | 开始周次 / 星期 |
| startClassTimes / endClassTimes | 起止节次 |
| rowSpan / colSpan | 前端合并单元格用 |
| chooseSumNum | 选课人数 |

学生检索接口 `POST jwxt/timetable-search/stuTimeTabPrint/query` 参数为 `{"param":{"stuNum":"","name":"","sexCode":"","collegeNum":"","gradeCode":"","majorId":""}}`，学生账号无权限。导出接口为 `GET jwxt/timetable-search/stuTimeTabPrint/output`，参数同查询条件。

### 2.5 教学班周占用

- 方法：`POST`
- 路径：`jwxt/schedule/agg/classRoomUseState/week/classTimes`
- `sumClassesID` 来自课表/选课响应；`weekTimesList` 是周次数组。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| sumClassesID | 合班或教学班 ID，来自课表/开课/选课响应 | `"2074441838349488128"` | 是 |
| weekTimesList | 需查询的周次数组 | `[1]` 或 `[1,2]` | 是 |

```json
{"sumClassesID":"2074441838349488128","weekTimesList":[1]}
```

```json
{"code":200,"data":{"<教学类型编码>":{"1":"4"}}}
```

导出课表 PDF：

- 方法：`POST`
- 路径：`jwxt/timetable-search/stuTimeTabPrint/output`
- 类型：`application/x-www-form-urlencoded`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| acadYear | 学期编码，格式 `YYYY-N` | `2026-1` | 是 |
| submitFlag | 是否提交打印查询；导出时固定为 `1` | `1` | 是 |
| containKey | 需要导出的星期编码，逗号分隔 | `1,2,3,4,5` | 是 |

- 响应：课表 PDF 二进制内容。

返回键为教学类型组合，值为周次到占用节数映射。教室管理端接口 `classroomOccupy/pageList`、`selfStudyClassRoom/selfClassRoomPageList`、`base-info/classroom/list` 学生账号返回 `当前账号 没有该接口的执行权限`。

### 2.6 首页课表与周次辅助

首页课表读取：

- 方法：`GET`
- 路径：`jwxt/timetable-search/classTableInfo/selectStudentClassTable?academicYear=2026-1&weekly=12`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| academicYear | 学期编码，格式 `YYYY-N` | `2026-1` | 否 |
| weekly | 当前教学周次 | `12` | 否 |

响应是当前周课程对象数组；星期字段为 `monday` 到 `sunday`，值是课程明细编码串，编码格式为：

```text
xslx:bk;;kcmc:课程名;;rkjs:教师;;skdd:地点;;jxb:教学班号;;xkzrs:选课人数;;skrq:第12周/2026-11-25/星期三/;;zjxx:助教
```

```json
{"wednesday":"xslx:bk;;kcmc:数字信号处理;;rkjs:李凡;;skdd:公共教学楼C栋东C105;;0;;jxb:202613712;;xkzrs:123;;skrq:第12周/2026-11-25/星期三/;;zjxx:甘弘毅","friday":"xslx:bk;;kcmc:数字信号处理;;rkjs:李凡;;skdd:公共教学楼C栋东C105;;0;;jxb:202613712;;xkzrs:123;;skrq:第12周/2026-11-27/星期五/;;zjxx:甘弘毅","section":3,"weekly":12}
```

| 响应字段 | 含义 |
| --- | --- |
| monday ... sunday | 星期一到星期日的课程明细编码串 |
| xslx | 学生类型，`bk` 为本科生 |
| kcmc / rkjs / skdd | 课程名称 / 任课教师 / 上课地点 |
| jxb / xkzrs | 教学班号 / 选课人数 |
| skrq | 上课日期与星期 |
| zjxx | 助教信息 |
| section / weekly | 节次 / 周次 |

周次列表：

- 方法：`GET`
- 路径：`jwxt/base-info/school-calender/weekly`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| academicYear | 学期编码，格式 `YYYY-N` | `2026-1` | 否 |

响应结构同 1.3；首页用它取 `data.weeklyList`、`data.nowWeekly` 和 `data.nowTimeWeekly`。

周次日期范围：

- 方法：`GET`
- 路径：`jwxt/base-info/school-calender`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| academicYear | 学期编码，格式 `YYYY-N` | `2026-1` | 否 |
| weekly | 当前教学周次 | `12` | 否 |

响应结构同 1.4；`data.startTime` 和 `data.endTime` 是当前周日期范围。

节次字典：

- 方法：`GET`
- 路径：`jwxt/base-info/AcadyeartermSet/minorName?schoolYear=2026-1`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| schoolYear | 学期编码，格式 `YYYY-N` | `2026-1` | 否 |

```json
{"code":200,"data":[{"minorName":"第1节","startTime":"08:00","endTime":"08:45","sortNumber":1,"sectionNumber":1,"minorNumber":1,"bigSection":1,"bigSectionName":"第一大节"}]}
```

| 响应字段 | 含义 |
| --- | --- |
| minorName / minorNumber | 节次名称 / 节次编码 |
| startTime / endTime | 上课开始时间 / 下课时间 |
| sortNumber / sectionNumber | 排序号 / 节次序号 |
| bigSection / bigSectionName | 大节序号 / 大节名称 |

## 3. 选课

### 3.1 选课阶段信息

- 方法：`GET`
- 路径：`jwxt/choose-course-front-server/classCourseInfo/selectCourseInfo`
- 参数：无。

```json
{"code":200,"message":null,"data":{"code":100,"enrolmentCode":"01"}}
```

| 响应字段 | 含义 |
| --- | --- |
| data.code | 选课业务状态，`100` 表示正常 |
| data.enrolmentCode | 选课模式代码，`01` 为主修选课 |

### 3.2 选课课程列表

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/classCourseInfo/course/list`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"semesterYear":"2026-1","selectedType":"1","selectedCate":"1","hiddenConflictStatus":"0","hiddenSelectedStatus":"0","hiddenEmptyStatus":"0","vacancySortStatus":"0","collectionStatus":"0"}}
```

| 参数 | 含义 |
| --- | --- |
| semesterYear | 学期编码 |
| selectedType | 选课类型 |
| selectedCate | 选课分类 |
| hiddenConflictStatus | `1` 隐藏冲突课程 |
| hiddenSelectedStatus | `1` 隐藏已选课程 |
| hiddenEmptyStatus | `1` 隐藏无余量课程 |
| vacancySortStatus | `1` 按余量排序 |
| collectionStatus | `1` 只看收藏 |

响应字段：

| 响应字段 | 含义 |
| --- | --- |
| data.total | 满足条件的课程总数 |
| data.rows[].teachingClassId / mainClassesID | 教学班 ID，选课操作使用 |
| data.rows[].courseNum / courseName | 课程编号 / 课程名称 |
| data.rows[].credit | 学分 |
| data.rows[].remainNum | 剩余名额 |
| data.rows[].teachingTimePlace | 教师、时间地点信息，多段用逗号分隔 |

当前阶段实际返回：

```json
{"code":52021100,"message":"该阶段选课已经结束","data":null}
```

正常时 `data.rows` 为课程数组。

### 3.3 选课与退课

选课：

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/classCourseInfo/course/choose`

```json
{"clazzId":"教学班ID","selectedType":"1","selectedCate":"1","check":true}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| clazzId | 教学班 ID，来自课程列表 | `"2074437648052391937"` | 是 |
| selectedType | 选课类型，与课程列表筛选一致 | `"1"` | 是 |
| selectedCate | 选课分类，与课程列表筛选一致 | `"1"` | 是 |
| check | 是否执行前端业务校验 | `true` | 是 |

退课：

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/classCourseInfo/course/back`

```json
{"courseId":"课程ID","clazzId":"教学班ID","selectedType":"1"}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| courseId | 课程 ID | `"205087006"` | 是 |
| clazzId | 教学班 ID | `"2074437648052391937"` | 是 |
| selectedType | 选课类型 | `"1"` | 是 |

收藏：

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/stuCollectedCourse/create`

```json
{"classesID":"教学班ID","selectedType":"1"}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| classesID | 教学班 ID | `"2074437648052391937"` | 是 |
| selectedType | 选课类型 | `"1"` | 是 |

体育志愿排序：

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/selectedCourse/updateSportsSelectedlist`

```json
[{"studentFilterID":"志愿记录ID","volunteerNum":1}]
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| studentFilterID | 体育志愿记录 ID，来自体育已选列表 | `"2072223636512141313"` | 是 |
| volunteerNum | 志愿顺序，从 `1` 开始 | `1` | 是 |

二级专业设置：

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/selectedCourse/setTwoTier?type=类型`
- 请求体：`{"clazzId":"教学班ID"}`

这些写操作会改变选课数据，本次没有实际执行。
- `type` 是二级专业类型代码，由页面下拉传入；`clazzId` 是教学班 ID。

### 3.4 选课结果

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/electiveCourseResult/queryHistory`

```json
{"pageNo":1,"pageSize":100,"total":true,"param":{"yearTerm":"2026-1","successStatus":"1","failureStatus":"0","retiredClass":"0","waitingScreen":"0"}}
```

四个状态参数分别控制成功、失败、退课、候补，`1` 为包含，`0` 为排除。

```json
{"yearTerm":"2026-1","mainClassesID":"2072223636512141312","classesNum":"202611766","classesName":"游泳+何江海","cultureCategory":"主修","courseNum":"PE305","courseName":"体育-游泳","courseCategory":"公必","courseCategoryCode":"10","courseUnitName":"体育部","credit":0.5,"classMessage":"何江海;1-8每周星期二第3节-第4节;广州校区东校园 ","reworkFlag":"0","successFlag":"1","crossCampus":"0","crossMajor":"0","sumDoor":73,"sumCredit":"155.5"}
```

`sumDoor`、`sumCredit` 以及 `gb/gx/zb/zx/rykc/kzy` 前缀字段是整份结果的汇总，会在每条记录中重复出现。

| 响应字段 | 含义 |
| --- | --- |
| yearTerm | 选课学年学期 |
| mainClassesID / classesNum | 合班 ID / 教学班号 |
| successFlag / reworkFlag | 是否选课成功 / 是否重修 |
| crossCampus / crossMajor | 是否跨校区 / 跨专业 |
| sumDoor / sumCredit | 已选门数 / 已选学分 |

### 3.5 已选课程

### 3.6 新选课系统阶段与学期

选课阶段：

- 方法：`GET`
- 路径：`jwxt/choose-course-front-server/classCourseInfo/selectCourseInfo`
- 参数：无

```json
{"code":200,"message":null,"data":{"code":100,"enrolmentCode":"01"}}
```

| 字段 | 含义 |
| --- | --- |
| code | 100 表示正常，52021100 表示当前阶段选课已结束 |
| enrolmentCode | 选课模式代码，01 为主修选课 |

收藏学期：

- 方法：`GET`
- 路径：`jwxt/choose-course-front-server/stuCollectedCourse/getYearTerm`

```json
{"code":200,"message":null,"data":"2026-1"}
```

响应的 `data` 是可选学期编码，如 `"2026-1"`。

研究生补充选课设置：

- 方法：`GET`
- 路径：`jwxt/choose-course-front-server/postGraduateCoursesElective/additionalCourseElectiveSetting`

```json
{"code":200,"message":null,"data":{"userCity":"广州","code":100}}
```

`userCity` 是当前用户所在城市，`code` 为业务状态。

### 3.7 新选课系统课程列表

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/schoolCourse/pageList`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `false` | 否 |
| param.courseName | 课程名称关键字；可空 | `""` 或 `"电磁场"` | 是 |
| param.studyCampusId | 修读校区 ID；可空 | `"5063559"` | 是 |
| param.week / classTimes | 上课星期 / 节次；可空 | `"3"` / `"5"` | 是 |
| param.courseUnitNum / teachingTeacherNum | 开课单位编号 / 教师编号；可空 | `"76120"` / `""` | 是 |
| param.hiddenSelectedStatus | 是否隐藏已选课程，`1` 隐藏、`0` 显示 | `"0"` | 否 |
| param.teachingLanguageCode | 授课语言编码；可空表示全部 | `""` | 是 |
| param.type | 课程模式或入口类型，由页面传入 | `"1"` | 是 |

```json
{"pageNo":1,"pageSize":10,"total":false,"param":{"courseName":"","studyCampusId":"","week":"","classTimes":"","courseUnitNum":"","teachingTeacherNum":"","hiddenSelectedStatus":"0","teachingLanguageCode":"","type":"1"}}
```

```json
{"code":200,"data":{"total":22,"rows":[{"mainClassesID":"2074437648052391936","teachingClassId":"2074437648052391937","teachingClassNum":"202613608","courseNum":"EIT317","courseName":"电磁场与电磁波","courseNameEng":"Electromagnetic Fields and Waves","credit":3.0,"examFormName":"考试","courseUnitNum":"76120","courseUnitName":"电子与信息工程学院（微电子学院）","baseReceiveNum":67,"addReceiveNum":10,"minorReceiveNum":2,"remainNum":0,"teachingTimePlace":"刘菊华;1-9每周星期三第5节-第6节;广州校区东校园 公共教学楼C栋东C301","studyCampusId":"5063559","courseCateCode":"11","scheduleExamTime":"结课考试,考试,2027-01-12第2-4节;"}]}}
```

| 字段 | 含义 |
| --- | --- |
| teachingClassId / mainClassesID | 教学班 ID，选课操作使用 |
| courseCateCode / courseCate | 10 公必、11 专必、21 专选、30 公选等 |
| baseReceiveNum / addReceiveNum / minorReceiveNum | 基础、追加、辅修容量 |
| remainNum | 剩余名额 |
| teachingTimePlace | 教师;周次节次;地点，多段逗号分隔 |
| scheduleExamTime | 考试安排摘要 |

阶段内课程列表 `POST classCourseInfo/course/list` 使用相同分页结构，但当前返回 `52021100 该阶段选课已经结束`。热门课程 `POST hotCourse/list` 参数 `{"pageNo":1,"pageSize":5,"param":{"type":"1"}}`，行字段另含 `heatNumber`、`alreadySelectCount`、`receiveTotalNum`。

热门课程学期：

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/hotCourse/selectSemester`
- 请求体可为空。

```json
{"code":200,"data":"2026-1"}
```

`data` 是热门课程页默认查询的学期编码，页面拿到后会作为 `param.semesterYear` 传给热门课程列表。

选课校验：

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/electiveCourseJudge/judge/student`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"stuNum":"24308152","courseNum":"","selectedType":""}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param.stuNum | 学生学号 | `"24308152"` | 否 |
| param.courseNum | 课程编号关键字 | `"EIT363"` | 是 |
| param.selectedType | 选课类型：`1` 本专业、`2` 本专业公必体育、`3` 本专业公必大英、`4` 校级公选、`5` 跨专业 | `"4"` | 是 |

响应 `data` 是学生资格信息；页面还会读取 `data.stageInfo` 判断所在选课阶段。

教学班校验：

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/electiveCourseJudge/teachingClass/judge`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"stuNum":"24308152","courseNum":"EIT363","selectedType":"1"}}
```

参数同上；响应 `data` 返回符合条件的教学班与校验提示。

交换生选课时间：

- 方法：`GET`
- 路径：`jwxt/choose-course-front-server/exChangeStuElective/info`
- 参数：无

```json
{"code":200,"data":{"startTime":"2026-01-01 00:00:00","endTime":"2026-01-10 23:59:59"}}
```

| 响应字段 | 含义 |
| --- | --- |
| startTime / endTime | 交换生选课开始时间 / 结束时间 |

交换生信息与打印列表：

- 方法：`GET`
- 路径：`jwxt/choose-course-front-server/exChangeStuElective/exchangeStuInfo`
- 参数：无

- 方法：`GET`
- 路径：`jwxt/choose-course-front-server/exChangeStuElective/printList`
- 参数：无

`exchangeStuInfo` 返回交换生登记表信息，字段包括 `startTime`、`endTime`、`stuNum`、`stuName`、`sexName`、`collegeName`、`majorName`。`printList` 返回已申请课程数组，字段结构同选课课程列表。

交换生申请列表：

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/exChangeStuElective/list`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"hiddenSelectedStatus":"0","applyStatus":"1","semesterYear":"2026-1"}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param.hiddenSelectedStatus | 是否隐藏已选课程，`1` 隐藏、`0` 显示 | `"0"` | 否 |
| param.applyStatus | 申请状态，`1` 表示可申请课程 | `"1"` | 否 |
| param.semesterYear | 学期编码；辅修页可传空表示不限 | `""` 或 `"2026-1"` | 是 |

非交换生调用交换生接口可能返回 `52021151 你不是交流生，不允许操作！`。

### 3.8 新选课系统已选与历史

- 已选：`POST jwxt/choose-course-front-server/selectedCourse/list`
- 两阶段配置：`GET jwxt/choose-course-front-server/selectedCourse/getTwoTier`
- 历史：`POST jwxt/choose-course-front-server/electiveCourseResult/queryHistory`

历史接口参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize | 通用分页字段 | `1` / `5` | 否 |
| param.successFlag / failureFlag / retiredFlag | 是否包含成功 / 失败 / 退课记录，`1` 包含、`0` 排除 | `"1"` / `""` / `""` | 是 |

已选接口请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `20` / `false` | 否 |

```json
{"pageNo":1,"pageSize":20}
```

```json
{"code":200,"data":{"total":16,"rows":[{"status":"4","volunteerNum":"1","selectCount":"30","teachingClassId":"2072223636512141313","teachingClassNum":"202611766","courseNum":"PE305","courseName":"体育","courseCategoryName":"公必","credit":0.5,"examFormName":"考查","courseUnitName":"体育部","teachingTimePlace":"{{PERSON_1f5aa582}};1-8每周星期二第3节-第4节;广州校区东校园 ","sumCourse":11,"sumCredit":24.5,"gbCount":4,"gxCount":1,"zbCount":4,"zxCount":2,"gbCredit":5.5,"gxCredit":2.0,"zbCredit":12.0,"zxCredit":5.0}]}}
```

| 字段 | 含义 |
| --- | --- |
| status | 选课状态，4 为已确认 |
| selectCount | 教学班选课人数 |
| gb/gx/zb/zx | 公必、公选、专必、专选数量与学分 |
| sumCourse / sumCredit | 当前已选课程数和学分 |

```json
{"pageNo":1,"pageSize":5,"param":{"successFlag":"","failureFlag":"","retiredFlag":""}}
```

```json
{"code":200,"data":{"total":89,"rows":[{"yearTerm":"2026-1","mainClassesID":"2074482291522375680","classesNum":"202613825","cultureCategory":"主修","courseNum":"PUB199","courseName":"国家安全教育","courseCategory":"公必","credit":1.0,"successFlag":"1","reworkFlag":"0","crossCampus":"0","crossMajor":"0","classMessage":"{{PERSON_2k1fhjwg}};2-2每周星期一第3节-第4节;{{ADDRESS_t9bcuj4z}}"}]}}
```

收藏列表 `POST stuCollectedCourse/list` 参数需包含 `param.yearTerm`，例如 `{"pageNo":1,"pageSize":10,"total":true,"param":{"yearTerm":"2026-1"}}`；当前账号返回 `{"code":200,"data":null}`。体育已选 `GET selectedCourse/sportsSelectedlist` 当前返回 `50021000 系统异常`。研究生课程 `POST postGraduateCoursesElective/course/list` 的 `param.type` 是研究生课程入口类型，示例 `"1"`；行字段含 `teachCourseId`、`maximumNumber`、`classHours`、`teachingTeacherName`、`selectedNum`、`remainNum`。

- 方法：`POST`
- 路径：`jwxt/choose-course-front-server/selectedCourse/list`

已选列表参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param.successStatus / failureStatus | 是否包含成功 / 失败记录，`1` 包含、`0` 排除 | `"1"` / `"0"` | 否 |
| param.retiredClass / waitingScreen | 是否包含退课 / 候补记录，`1` 包含、`0` 排除 | `"0"` / `"0"` | 否 |
| param.courseCateCode | 课程类别编码 | `"10"` | 是 |

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"successStatus":"1","failureStatus":"0","retiredClass":"0","waitingScreen":"0","courseCateCode":"10"}}
```

```json
{"cultureCategoryCode":"01","teachingClassId":"2072223636512141313","teachingClassNum":"202611766","teachingClassName":"游泳+何江海","courseNum":"PE305","courseName":"体育","courseCateCode":"10","courseCategoryName":"公必","credit":0.5,"examFormName":"考查","courseUnitName":"体育部","baseReceiveNum":30,"addReceiveNum":0,"teachingTimePlace":"何江海;1-8每周星期二第3节-第4节;广州校区东校园 ","status":"4","sportVolunteer":"1","sumCourse":11,"sumCredit":24.5}
```

体育已选列表为 `GET jwxt/choose-course-front-server/selectedCourse/sportsSelectedlist`。当前阶段返回 `52021100`，正常响应是 `data` 数组，元素包含 `studentFilterID` 与 `volunteerNum`。

体育已选响应字段：`studentFilterID` 是体育志愿记录 ID；`volunteerNum` 是志愿顺序，从 `1` 开始。

## 4. 考试

### 4.1 考试周

- 方法：`GET`
- 路径：`jwxt/schedule/agg/commonScheduleExamTime/queryExamWeekName`
- 参数：`yearTerm=2025-2`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| yearTerm | 学年学期编码，格式 `YYYY-N` | `2025-2` | 是 |

```json
{"examWeekId":"1993161184323653634","examWeekName":"18-19周期末考","startDate":"2026-06-29","endDate":"2026-07-12"}
```

### 4.2 学生考试安排

- 方法：`POST`
- 路径：`jwxt/examination-manage/classroomResource/queryStuEaxmInfo?code=jwxsd_ksxxck`
- `code` 是学生端考试查询菜单编码，固定为 `jwxsd_ksxxck`；请求体结构见 4.4。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| code | 学生端考试查询菜单编码，通过 URL 查询串传回 | `jwxsd_ksxxck` | 是 |

### 4.3 考试周列表（新系统）

- 方法：`GET`
- 路径：`jwxt/schedule/agg/commonScheduleExamTime/queryExamWeekName`
- 参数：`yearTerm=2026-1`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| yearTerm | 学年学期编码 | `2026-1` | 是 |

```json
{"code":200,"data":[{"examWeekId":"2067400831807963137","examWeekName":"10-17周结课考试","startDate":"2026-11-09","endDate":"2027-01-03","applyRange":"0"}]}
```

可选学年学期来自 `jwxt/base-info/acadyearterm/findAcadyeartermNamesBox`。

| 响应字段 | 含义 |
| --- | --- |
| examWeekId | 考试周 ID，学生考试查询使用 |
| examWeekName | 考试周名称 |
| startDate / endDate | 考试周起止日期 |
| applyRange | 适用范围或年级范围代码 |

### 4.4 新系统学生考试安排

- 方法：`POST`
- 路径：`jwxt/examination-manage/classroomResource/queryStuEaxmInfo`
- `examWeekId` 来自考试周列表；`examDate` 可选。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| acadYear | 实际传学期编码，格式 `YYYY-N` | `"2026-1"` | 否 |
| examWeekId | 考试周 ID，来自考试周列表 | `"2067400831807963137"` | 否 |
| examWeekName | 考试周名称，来自考试周列表 | `"10-17周结课考试"` | 否 |
| examDate | 指定考试日期；空字符串表示不限 | `""` 或 `"2026-11-12"` | 是 |

```json
{"acadYear":"2026-1","examWeekId":"2067400831807963137","examWeekName":"10-17周结课考试","examDate":""}
```

响应 `data` 是考试周分页数组，每页元素包含 `timetable`（表格单元格结构）和 `weekMax`。当前账号该周无考试，返回 `{"code":200,"data":[]}`。导出使用 `GET jwxt/examination-manage/classroomResource/output`，参数同查询条件。

```json
{"acadYear":"2025-2","examWeekId":"1993161184323653634","examWeekName":"18-19周期末考","examDate":""}
```

`data` 按教学周分组；`timetable` 的键由星期和节次组合而成。

```json
{"acadYear":"2025-2","examDate":"2026-07-01","examWeekName":"18-19周期末考","startTime":"09:30","endTime":"11:30","duration":"120","durationTime":"09:30-11:30","classroomNumber":"考场","state":"1","examMode":"考试","examStage":"结课考试","weekly":18,"week":"3","startClassTimes":2,"endClassTimes":4,"examSubjectName":"高频电路"}
```

考试周名称：

- 方法：`GET`
- 路径：`jwxt/schedule/agg/commonScheduleExamTime/queryExamWeekName`

前端在考试安排导出前调用它获取考试周名称；参数以页面实际菜单配置为准。

## 5. 成绩与毕业进度

### 5.1 成绩筛选条件

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/getPull`
- 参数：无。

```json
{"selectTrainType":[{"dataNumber":"01","dataName":"主修"}],"selectYearPull":[{"dataNumber":"2025-2026","dataName":"2025-2026"}],"selectTermPull":[{"termNumber":"2"}]}
```

| 响应字段 | 含义 |
| --- | --- |
| selectTrainType[].dataNumber / dataName | 修读类别编码 / 名称，成绩查询传 `dataNumber` |
| selectYearPull[].dataNumber / dataName | 学年编码 / 名称，成绩查询传 `dataNumber` |
| selectTermPull[].termNumber | 学期序号 |

### 5.2 成绩列表

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/list`
- 参数：`scoSchoolYear=2025-2026`、`scoSemester=1`、`trainTypeCode=01`、`addScoreFlag=true`
- 省略学年和学期时查询全部。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| scoSchoolYear | 学年编码 | `2025-2026` | 是 |
| scoSemester | 学期序号 | `1` | 是 |
| trainTypeCode | 修读类别编码，`01` 为主修 | `01` | 是 |
| addScoreFlag | 是否包含附加分，来自前置状态接口 | `true` | 是 |

```json
{"scoSchoolYear":"2025-2026","scoSemester":"1","scoCourseNumber":"FL2103","scoCourseName":"学术交流英语","scoCourseCategory":"10","scoCourseCategoryName":"公必","scoCredit":2.0,"teachClassNumber":"202510570","scoFinalScore":"B+","scoPoint":3.8,"scoTeacherName":"黎芳","accessFlag":"是","examCharacter":"期末成绩","teachClassRank":"4/46","gradeMajorRank":"7/64","isHonorCourse":"0"}
```

| 字段 | 含义 |
| --- | --- |
| scoFinalScore | 等级成绩 |
| scoPoint | 绩点 |
| accessFlag | 是否计入 |
| teachClassRank | 教学班排名 |
| gradeMajorRank | 年级专业排名 |
| isHonorCourse | `1` 为荣誉课程 |

### 5.3 排名与学分统计

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/getSortByYear`
- 参数与成绩列表相同。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| scoSchoolYear / scoSemester | 学年 / 学期筛选 | `2025-2026` / `1` | 是 |
| trainTypeCode | 修读类别编码 | `01` | 是 |
| addScoreFlag | 是否包含附加分 | `true` | 是 |

```json
{"compulsorySelectTotal":[{"totalPoint":368.7,"totalCredit":101,"vegPoint":3.6505,"scoStudentNumber":"24308152","rank":"15"}],"stuTotal":63,"stuCredit":{"allGetCredit":"109.0","publicGetCredit":"30.0","majorGetCredit":"64.0","majorSelectGetCredit":"9.0","publicSelectGetCredit":"6.0","honorCourseGetCredit":"0.0","totalPoint":"3.6638"},"compulsorySelectList":[{"rank":"15","vegPoint":3.6505}]}
```

| 字段 | 含义 |
| --- | --- |
| vegPoint | 加权绩点 |
| rank / stuTotal | 排名 / 参与排名人数 |
| allGetCredit | 已获总学分 |
| publicGetCredit | 公必学分 |
| majorGetCredit | 专必学分 |
| majorSelectGetCredit | 专选学分 |
| publicSelectGetCredit | 公选学分 |

### 5.4 等级制成绩明细

- 方法：`POST`
- 路径：`jwxt/achievement-manage/achievement/selfPageList`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"categoryCode":"01","schoolSemester":"2024-1","courseTypeCode":"11","courseName":"工程","courseNum":"EIT","finalAchievement":80}}
```

所有 `param` 字段都可选。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.categoryCode | 成绩类别或修读类别代码 | `"01"` | 是 |
| param.schoolSemester | 学期编码，格式 `YYYY-N` | `"2024-1"` | 是 |
| param.courseTypeCode | 课程类别编码 | `"11"` | 是 |
| param.courseName / courseNum | 课程名称关键字 / 课程编号 | `"工程"` / `"EIT"` | 是 |
| param.finalAchievement | 按最终成绩过滤 | `80` | 是 |

```json
{"courseNum":"EIT113","courseName":"工程制图与CAD（二）","schoolSemester":"2024-1","courseCategoryName":"专必","credit":2,"totalAchievement":"84.5","gradeAchievementName":"B","achievementPoint":3.3,"examNatureName":"期末成绩","whetherPass":"1","reTakeCourseTimes":0,"reTakeExamTimes":0}
```

| 响应字段 | 含义 |
| --- | --- |
| totalAchievement / gradeAchievementName | 总评成绩 / 等级成绩 |
| achievementPoint | 绩点 |
| examNatureName | 成绩性质，如期末成绩 |
| whetherPass | 是否通过，`1` 为通过 |
| reTakeCourseTimes / reTakeExamTimes | 重修课程次数 / 重考次数 |

### 5.5 四六级成绩

- 方法：`POST`
- 路径：`jwxt/achievement-manage/englishGradeAchievement/stuPageList`
- 请求体：`{"pageNo":1,"pageSize":10,"total":true,"param":{}}`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param | 成绩筛选条件；默认可空 | `{}` | 是 |

```json
{"languageLevel":"CET4","writtenExaminationTotalScore":"575","hearingScore":"164","readingScore":"220","writingScore":"191","comprehensiveScore":"0","examYear":"2025","thePastOrNextHalfYearName":"上半年","whetherMissingTest":"否","whetherViolation":"否","oralExamAchievement":"--"}
```

### 5.6 毕业学分完成情况

- 方法：`POST`
- 路径：`jwxt/gradua-degree/graduatemsg/studentsGraduationExamination/creditHoursStu?cultureTypeCode=01`
- 请求体：空字符串。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| cultureTypeCode | 修读类别，`01` 为主修 | `01` | 是 |

```json
{"courseCategoryNumber":"10","courseCategoryName":"公必","trainingCredit":39.0,"exemptCredit":0.0,"actualCredit":39.0,"earnedCredit":30.0,"earnedPoint":105.2,"allPoint":3.6638,"avgOblAndSpeSelPoint":3.7,"pretrialCredit":0.0}
```

`trainingCredit` 是方案要求，`earnedCredit` 是已获学分。

### 5.7 毕业课程清单

### 5.8 新成绩模块前置状态

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/checkStuStatus`
- 参数：无

```json
{"code":200,"data":{"addScoreFlag":true}}
```

`addScoreFlag` 表示是否包含附加分，查询成绩列表时原样传回。

| 响应字段 | 含义 |
| --- | --- |
| data.addScoreFlag | 是否包含附加分，`true` 表示成绩查询需传 `addScoreFlag=true` |

### 5.9 新成绩模块筛选条件

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/getPull`
- 参数：无

筛选字段含义见 5.1；学生端用 `dataNumber` 与 `termNumber` 拼接成绩查询参数。

```json
{"code":200,"data":{"selectTermPull":[{"termNumber":"2"}],"selectTrainType":[{"dataNumber":"01","dataName":"主修"}],"selectYearPull":[{"dataNumber":"2025-2026","dataName":"2025-2026"},{"dataNumber":"2024-2025","dataName":"2024-2025"}]}}
```

| 响应字段 | 含义 |
| --- | --- |
| selectTermPull[].termNumber | 学期序号 |
| selectTrainType[].dataNumber / dataName | 修读类别编码 / 名称 |
| selectYearPull[].dataNumber / dataName | 学年编码 / 名称 |

### 5.10 新成绩列表与排名

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/list`
- 同参数：`jwxt/achievement-manage/score-check/getSortByYear`
- 参数：`scoSchoolYear`、`trainTypeCode`、`addScoreFlag`、`scoSemester`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| scoSchoolYear | 学年编码 | `2025-2026` | 是 |
| trainTypeCode | 修读类别编码，`01` 为主修 | `01` | 是 |
| addScoreFlag | 是否包含附加分 | `true` | 是 |
| scoSemester | 学期序号 | `2` | 是 |

```text
scoSchoolYear=2025-2026&trainTypeCode=01&addScoreFlag=true&scoSemester=2
```

```json
{"code":200,"data":[{"id":"2028844377668505618","scoSchoolYear":"2025-2026","scoSemester":"2","scoCourseNumber":"FL2440","scoCourseName":"跨文化交际","scoCourseCategory":"10","scoCourseCategoryName":"公必","scoCredit":2.0,"scoStudentNumber":"24308152","teachClassNumber":"202523285","scoFinalScore":"A","scoPoint":4.0,"scoTeacherName":"周亭","accessFlag":"是","recordStyle":"03","examCharacter":"期末成绩","teachNumber":"37","teachClassRank":"1/37","gradeMajorNumber":"64","gradeMajorRank":"1/64","jdjs":"1","tjjs":"1","isInLetterRange":"1","isHonorCourse":"0"}]}
```

| 字段 | 含义 |
| --- | --- |
| scoCourseCategory | 10 公必、11 专必、21 专选、30 公选 |
| scoFinalScore / scoPoint | 最终等级或分数、绩点 |
| accessFlag | 是否可访问成绩明细 |
| teachClassRank / gradeMajorRank | 教学班/年级专业排名 |
| jdjs / tjjs | 建档/提交标记 |
| isInLetterRange | 是否属于字母等级范围 |

排名响应：

```json
{"code":200,"data":{"compulsorySelectTotal":[{"1":1,"totalPoint":368.7,"totalCredit":101,"vegPoint":3.6505,"scoStudentNumber":"24308152","rank":"15"}],"stuTotal":63,"stuCredit":{"allGetCredit":"109.0","finishCredit":"109.0","totalPoint":"3.6638"},"check":false}}
```

### 5.11 学分统计与成绩分布

学分统计：

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/stuCreditSitlist`
- 参数：无

响应返回学分与绩点汇总数组；`*GetCredit` 为已获学分，`*Point` 为加权绩点，`finishCredit` 为已完成学分。

```json
{"code":200,"data":[{"publicGetCredit":"30.0","majorGetCredit":"64.0","majorSelectGetCredit":"9.0","publicSelectGetCredit":"6.0","honorCourseGetCredit":"0.0","allGetCredit":"109.0","finishCredit":"109.0","minGraduationCredit":"170.0","publicPoint":"3.7571","majorPoint":"3.5797","majorSelectPoint":"3.8222","publicSelectPoint":"4.0000","totalPoint":"3.6638"}]}
```

成绩分布：

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/getPicPie`
- 参数：无

`selectBar.year` 是学年列表；按学年键取柱状数据。`ITEM` 是分数区间，`COU` 是课程数；`selectPie` 是全部学期汇总。

```json
{"code":200,"data":{"selectBar":{"year":["2024-2025","2025-2026"],"2024-2025":[{"ITEM":"80-90","COU":17}],"2025-2026":[{"ITEM":"80-90","COU":16}]},"selectPie":[{"ITEM":"80-90","COU":33},{"ITEM":"90-100","COU":12}]}}
```

首页学分进度：

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/credit-situation`
- 参数：无

```json
{"code":200,"data":[{"studentNo":"24308152","professionNumber":"n08070300","gradeProfessionCode":"24n08070300","grade":"2024","trainCateCode":"01","teachPlanNumber":"1812663571570143290","minGraduationCredit":170.0,"finishCredit":109.0,"publicMinGraduationCredit":39.0,"publicFinishCredit":30.0,"majorMinCredit":97.0,"majorFinishCredit":64.0,"majorSelectMinCredit":26.0,"majorSelectFinishCredit":9.0,"publicSelectMinCredit":8.0,"publicSelectFinishCredit":6.0,"honorCourseMinCredit":0.0,"honorCourseFinishCredit":0.0,"finishCreditRate":64.12}]}
```

| 响应字段 | 含义 |
| --- | --- |
| studentNo / grade / trainCateCode | 学号 / 年级 / 修读类别编码 |
| professionNumber / gradeProfessionCode | 专业编码 / 年级专业编码 |
| teachPlanNumber | 培养方案 ID |
| minGraduationCredit / finishCredit | 毕业最低学分 / 已完成学分 |
| publicMinGraduationCredit / publicFinishCredit | 公共必修要求 / 已获学分 |
| majorMinCredit / majorFinishCredit | 专业必修要求 / 已获学分 |
| majorSelectMinCredit / majorSelectFinishCredit | 专业选修要求 / 已获学分 |
| publicSelectMinCredit / publicSelectFinishCredit | 公共选修要求 / 已获学分 |
| honorCourseMinCredit / honorCourseFinishCredit | 荣誉课程要求 / 已获学分 |
| finishCreditRate | 学分完成率，单位 `%` |

首页成绩分布使用上方 `getPicPie`；当前学年成绩列表使用 `listV2`。

首页学年成绩列表：

- 方法：`GET`
- 路径：`jwxt/achievement-manage/score-check/listV2`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| semester | 学期编码，格式 `YYYY-N` | `2026-1` | 否 |

```text
semester=2026-1
```

```json
{"code":200,"data":[]}
```

正常响应中 `data` 是成绩对象数组，字段结构同 5.10 新成绩列表。

绩点换算规则：

- 方法：`POST`
- 路径：`jwxt/achievement-manage/scorePointSetting/query`

```json
{"param":{"recordTypeCodeList":[]},"pageNo":1,"pageSize":10000}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize | 通用分页字段，此接口常用大页长取全量 | `1` / `10000` | 是 |
| param.recordTypeCodeList | 成绩记录类型数组；空数组表示全部 | `["01","03"]` | 是 |

```json
{"code":200,"data":{"total":117,"rows":[{"id":"1852274940286242816","recordTypeCode":"03","levelScore":"3","levelScoreName":"B+","startScore":"85","endScore":"89","converScore":"87","endPoint":" 3.8","reExamPoint":" 2.0","rebuildPoint":" 2.0","manageCategoryName":"全部"}]}}
```

`recordTypeCode`：01 百分制、02 五级制、03 字母等级、04 通过制。四六级学生端接口 `englishGradeAchievement/selectHighestAchievement` 当前返回 `当前账号 没有该接口的执行权限`。

换算结果字段：`levelScoreName` 是等级名称；`startScore`、`endScore`、`converScore` 是分数区间与折算分；`endPoint`、`reExamPoint`、`rebuildPoint` 分别是正常、重考、重修绩点。

### 5.12 学生四六级成绩

- 方法：`POST`
- 路径：`jwxt/achievement-manage/englishGradeAchievement/stuPageList`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param | 成绩筛选条件；默认可空 | `{}` | 是 |

```json
{"code":200,"data":{"total":3,"rows":[{"id":"1957616286761267215","languageLevel":"CET4","examYear":"2025","thePastOrNextHalfYearName":"上半年","writtenExaminationTotalScore":"575","hearingScore":"164","readingScore":"220","writingScore":"191","comprehensiveScore":"0","writtenExaminationNumber":"440010251101330","writtenExaminationSubject":"（1）英语四级笔试","achievementListNumber":"251144001000684","whetherMissingTest":"否","whetherViolation":"否"}]}}
```

| 字段 | 含义 |
| --- | --- |
| languageLevel | CET4 或 CET6 |
| thePastOrNextHalfYearName | 上半年或下半年 |
| writtenExaminationTotalScore | 笔试总分 |
| hearingScore / readingScore / writingScore | 听力、阅读、写作与翻译分 |
| writtenExaminationNumber / achievementListNumber | 准考证号、成绩单号 |

- 方法：`POST`
- 路径：`jwxt/gradua-degree/graduatemsg/studentsGraduationExamination/studentCourse`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param.cultureTypeCode | 修读类别，`01` 为主修 | `"01"` | 否 |
| param.courseName | 课程名称关键字；可空表示全部 | `""` | 是 |
| param.achievementCourseNumber | 精确课程编号 | `"EIT113"` | 是 |
| param.beforeAchievementPoint / afterAchievementPoint | 百分制成绩上限 / 下限 | `"100"` / `"100"` | 是 |

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"cultureTypeCode":"01","courseName":"","achievementCourseNumber":"EIT113","beforeAchievementPoint":"100","afterAchievementPoint":"100"}}
```

| 响应字段 | 含义 |
| --- | --- |
| acadYearSemester | 课程适用的学期列表 |
| courseNumber / courseName | 课程编号 / 课程名称 |
| courseCategoryNumber / courseCategoryName | 课程类别编码 / 名称 |
| credit | 学分 |
| isExemptCourses | 是否免修课程 |
| sortType | 课程清单排序类型 |

```json
{"acadYearSemester":"2024-1,2024-2,2025-1,2025-2,2026-1,2026-2,2027-1,2027-2","courseNumber":"MAR114","courseName":"形势与政策","courseCategoryNumber":"10","courseCategoryName":"公必","credit":"3","isExemptCourses":"0","sortType":4}
```

## 6. 课程、教室与开课查询

### 6.1 全校开课查询

- 方法：`POST`
- 路径：`jwxt/schedule/agg/schoolOpeningCoursesSchedule/querySchoolOpeningCourses`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"yearTerm":"2026-1","endYearTerm":"2026-1","weekDay":"2","beginWeek":"1","endWeek":"16","beginLesson":"1","endLesson":"2","classLevelNumber":"1","openingSchoolNumber":"5063559","courseCategoryNumber":"10","teachingBuildingID":"2513833","teachingTypeNumber":"0","classRoomID":"2513901","openingUnitNumber":"76120","courseName":"通信","teachingNum":"教师编号","classNumber":"202613729","className":"教学班名称","courseNumber":"EIT363"}}
```

所有筛选字段均可省略。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.yearTerm / endYearTerm | 开始学期 / 结束学期筛选 | `"2026-1"` / `"2026-1"` | 是 |
| param.weekDay | 上课星期，`1` 为星期一 | `"2"` | 是 |
| param.beginWeek / endWeek | 起始周 / 结束周 | `"1"` / `"16"` | 是 |
| param.beginLesson / endLesson | 起始节次 / 结束节次 | `"1"` / `"2"` | 是 |
| param.classLevelNumber | 年级或层次编号 | `"1"` | 是 |
| param.openingSchoolNumber | 开课校区 ID | `"5063559"` | 是 |
| param.courseCategoryNumber | 课程类别编码，`10` 为公必 | `"10"` | 是 |
| param.teachingBuildingID / classRoomID | 教学楼 ID / 教室 ID | `"2513833"` / `"2513901"` | 是 |
| param.teachingTypeNumber | 教学类型编码，`0` 为理论 | `"0"` | 是 |
| param.openingUnitNumber | 开课单位编号 | `"76120"` | 是 |
| param.courseName / courseNumber | 课程名称关键字 / 课程编号 | `"通信"` / `"EIT363"` | 是 |
| param.teachingNum / classNumber / className | 教师编号 / 教学班号 / 教学班名称 | `""` / `"202613729"` / `""` | 是 |

```json
{"yearTerm":"2026-1","courseName":"专业主课（手风琴）Ⅲ","courseNum":"AR2051","openingUnitName":"艺术学院","courseCategoryName":"专必","score":"1.0","teachingName":"张鹤馨,阮明园","limitNumber":2,"selectedNumber":1,"examMode":"考查","teachingTimePlaceStr":"7-8周/星期三/第4-4节/广州校区南校园-艺术学院楼-104栋308/阮明园/理论环节","openingSchoolName":"广州校区南校园","readObj":"广州校区南校园 艺术学院 2025级 25级音乐表演 ","classNumber":"202618575"}
```

### 6.2 课程大纲

- 方法：`GET`
- 路径：`jwxt/training-programe/courseoutline/getalloutlineinfo`
- 参数：`courseNum=EIT363`、`auditStatus=99`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| courseNum | 课程编号 | `EIT363` | 是 |
| auditStatus | 审核状态，`99` 表示通过 | `99` | 是 |

`data` 包含 `outlineInfo`、`scheduleList`、`teacherList`、`principalList`。

```json
{"outlineCourseInfoId":"1072333087070810112","courseId":"205087006","courseNum":"EIT363","courseTypeName":"专必","languageName":"中文","planClassSize":"80","courseTextBook":"通信原理，樊昌信、曹丽娜","courseObjectiveAndRequirement":"课程目标与要求","teachMethod":"教学方法"}
```

`outlineCourseInfoId` 是大纲信息 ID，用于查询版本列表；`courseId` 是课程库 ID，用于查询课程详情。

教学安排示例：

```json
{"weekNum":"1","sectionDesignation":"第1章_绪论（所有节）","teachingHours":"4","teachingMainContent":"教学内容","courseElements":"育人元素"}
```

大纲版本列表：

- 方法：`POST`
- 路径：`jwxt/training-programe/courseoutline/showOutlineUpdataCourse`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"outlineCourseInfoId":"1072333087070810112"}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.outlineCourseInfoId | 课程大纲信息 ID | `"1072333087070810112"` | 是 |

响应 `data.rows[].id` 是大纲更新 ID，下载接口用 `outlineUpdateId` 传回。

`data.rows[].id` 是下载所需的大纲更新 ID。

课程库详情：

- 方法：`GET`
- 路径：`jwxt/base-info/courseLibrary/findById?id=205087006`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 课程库 ID，来自大纲响应 `courseId` | `205087006` | 是 |

```json
{"courseNumber":"EIT363","courseName":"通信原理","courseEngName":"Principles of Communication","establishUnitNumberName":"电子与信息工程学院（微电子学院）","courseCategoryNumberName":"专选","credit":3.0,"totalHours":54.0,"weekHours":3.0,"coursePrincipal":"江明、刘星成"}
```

大纲下载：

- 方法：`GET`
- 路径：`jwxt/training-programe/courseoutline/outlineupdateworddownload?outlineUpdateId=大纲更新ID`
- 响应：Word 压缩包文件。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| outlineUpdateId | 大纲更新 ID，来自版本列表 `id` | `2097162522106798080` | 是 |

### 6.3 自习教室

教学楼：

- 方法：`POST`
- 路径：`jwxt/schedule/agg/selfStudyClassRoom/buildingConditionPull`

```json
{"campusIdList":["5063559"]}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| campusIdList | 校区 ID 数组；可空表示全部 | `["5063559"]` | 是 |

```json
{"id":"2513833","dataNumber":"2513833","dataName":"公共教学楼A栋","sequence":0}
```

教室分页：

- 方法：`POST`
- 路径：`jwxt/schedule/agg/selfStudyClassRoom/pageListStudyClassroom`

```json
{"pageNo":1,"pageSize":20,"param":{"dateStr":"2026-11-24","teachingBuildIDs":["2513833"],"startClassTimes":1,"endClassTimes":2,"classRoomTagList":["003"]}}
```

`003` 是自习室，`002` 是研讨室。响应为 `{total, rows}`；本次示例条件下 `total=0`。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize | 通用分页字段 | `1` / `20` | 是 |
| param.dateStr | 查询日期 | `"2026-11-24"` | 是 |
| param.teachingBuildIDs | 教学楼 ID 数组 | `["2513833"]` | 是 |
| param.startClassTimes / endClassTimes | 起始节次 / 结束节次 | `1` / `2` | 是 |
| param.classRoomTagList | 教室标签数组，`003` 自习室、`002` 研讨室 | `["003"]` | 是 |

### 6.4 教室占用

### 6.5 全校开课课程查询（新系统）

- 方法：`POST`
- 路径：`jwxt/schedule/agg/schoolOpeningCoursesSchedule/querySchoolOpeningCourses`

```json
{"pageNo":1,"pageSize":5,"total":true,"param":{"yearTerm":"2026-1","courseName":"","courseNumber":"","classNumber":"","className":"","teachingNum":"","openingUnitNumber":"","openingSchoolNumber":"","courseCategoryNumber":"","classLevelNumber":"","classRoomID":"","weekDay":"","beginWeek":"","endWeek":"","beginLesson":"","endLesson":""}}
```

所有 `param` 字段均可省略；省略时按默认排序返回历史全部教学班。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `5` / `true` | 是 |
| param.yearTerm | 学期编码，格式 `YYYY-N` | `"2026-1"` | 是 |
| param.courseName / courseNumber | 课程名称关键字 / 课程编号 | `"给排水"` / `""` | 是 |
| param.classNumber / className | 教学班号 / 教学班名称关键字 | `"ESE371181001"` / `""` | 是 |
| param.teachingNum | 教师编号 | `""` | 是 |
| param.openingUnitNumber / openingSchoolNumber | 开课单位编号 / 校区 ID | `"76120"` / `"5063559"` | 是 |
| param.courseCategoryNumber | 课程类别编码 | `"10"` | 是 |
| param.classLevelNumber | 年级或层次编号 | `"1"` | 是 |
| param.classRoomID | 教室 ID | `""` | 是 |
| param.weekDay | 上课星期，`1` 为星期一 | `"2"` | 是 |
| param.beginWeek / endWeek | 起始周 / 结束周 | `"1"` / `"16"` | 是 |
| param.beginLesson / endLesson | 起始节次 / 结束节次 | `"3"` / `"4"` | 是 |

```json
{"code":200,"data":{"total":196522,"rows":[{"class_ID":"18142214398","sumClassesID":"6DDBB5E9C7338097E053C100100A1AD4","sumClassesNum":"ZESE371181001","yearTerm":"2018-1","courseName":"给排水管网工程","courseNum":"ESE371","courseId":"207255385","openingUnitName":"环境科学与工程学院","courseCategoryName":"专选","score":"3.0","teachingName":"何超,孙连鹏","limitNumber":9999,"selectedNumber":31,"examMode":"考试","teachingTimePlaceStr":"1-5周/星期二/第3-4节/广州校区东校园-公共教学楼E栋-东E305/孙连鹏,","openingSchoolName":"广州校区东校园","readObj":"环境科学与工程学院 2016级 16级环境工程 环境工程1","classNumber":"ESE371181001","weekDay":"2,2,2,4,4","timePlaceId":"908360403984","openClass":"1"}]}}
```

| 字段 | 含义 |
| --- | --- |
| class_ID / sumClassesID | 教学班与合班 ID |
| score | 学分 |
| limitNumber / selectedNumber | 容量与已选人数 |
| teachingTimePlaceStr | 上课时间地点教师详情 |
| readObj | 开课面向对象 |
| weekDay / timePlaceId | 上课星期列表与时间地点 ID |

### 6.6 校区字典

- 方法：`GET`
- 路径：`jwxt/base-info/campus/findCampusNamesBox`
- 参数：无。

响应字段：`campusName` 是校区名称；`id` 是校区 ID；`campusNumber` 是校区编号。

```json
{"code":200,"data":[{"campusName":"广州校区东校园","id":"5063559","campusNumber":"4"},{"campusName":"广州校区北校园","id":"5062202","campusNumber":"2"},{"campusName":"广州校区南校园","id":"5062201","campusNumber":"1"},{"campusName":"深圳校区","id":"333291143","campusNumber":"5"},{"campusName":"珠海校区","id":"5062203","campusNumber":"3"}]}
```

### 6.7 教室列表与教室课表

教室列表：

- 方法：`POST`
- 路径：`jwxt/base-info/classroom/list`
- 前端教室课表先按教室 `id` 查询详情，再查课表。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `false` | 是 |
| param.id | 教室 ID；空或 `null` 表示按条件查列表 | `null` 或 `"1779720001578823680"` | 是 |

```json
{"param":{"id":null},"pageSize":10,"pageNo":1,"total":false}
```

```json
{"code":200,"data":{"total":0,"rows":[{"id":"1779720001578823680","classroomNo":"1-东311","classroomSerial":"1-东311","classroomTypeCode":"3","classroomTypeName":"实验室","teachingBuildId":"1473851318695833600","teachingBuildName":"医学园","floor":3,"standardTestDigit":0,"seatNumber":0,"testSeatNumber":0,"campusId":"333291143","campusName":"深圳校区","classroomUserCode":"1","classroomUserName":"教学","partitionStatus":"0","managementUnitCode":"75110","managementUnitName":"药学院","status":"1","whetherSetuPlan":"2","selectedTdMap":[],"useRangeStr":"1,2"}]}}
```

教室课表：

- 方法：`POST`
- 路径：`jwxt/schedule/agg/classRoomTab/pageList`
- `param` 需包含 `schoolSemester`、`classroomID`；`depName`、`teacher`、`title`、`receiveTotalNum`、`studyObj`、`nothroughCourseFlag` 控制详情列，值为 `"1"` 或 `"0"`。

```json
{"param":{"schoolSemester":"2026-1","classroomID":"1779720001578823680","depName":"1","teacher":"1","title":"0","receiveTotalNum":"1","studyObj":"1","nothroughCourseFlag":""}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| param.schoolSemester | 学期编码，格式 `YYYY-N` | `"2026-1"` | 是 |
| param.classroomID | 教室 ID，来自教室列表 | `"1779720001578823680"` | 是 |
| param.depName / teacher | 是否显示开课单位 / 教师，`1` 显示 | `"1"` / `"1"` | 是 |
| param.title | 是否显示教师职称，`1` 显示 | `"0"` | 是 |
| param.receiveTotalNum | 是否显示选课人数，`1` 显示 | `"1"` | 是 |
| param.studyObj | 是否显示修读对象，`1` 显示 | `"1"` | 是 |
| param.nothroughCourseFlag | 是否包含未通过课程，`1` 包含；可为空 | `""` | 是 |

教室搜索接口 `POST jwxt/base-info/classroom/queryclassroombymulticonditionV2` 参数为 `{"campusId":"...","teachingBuildIDs":null,"classroomCode":"C105"}`，学生账号返回没有该接口的执行权限；可用 `classroom/list` 按 `id` 补齐教室信息。

- 方法：`POST`
- 路径：`jwxt/schedule/agg/classroomOccupy/pageCheckList`

按日期查询：

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"campusId":"5063559","teachingBuildID":"2513833","classroomID":"2513901","weekOrTime":"time","dateA":"2026-11-24","dateB":"2026-11-24","sectionA":"1","sectionB":"4"}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.campusId | 校区 ID | `"5063559"` | 是 |
| param.teachingBuildID | 教学楼 ID | `"2513833"` | 是 |
| param.classroomID | 教室 ID | `"2513901"` | 是 |
| param.weekOrTime | 查询模式，`time` 按日期、`week` 按教学周 | `"time"` | 是 |
| param.dateA / dateB | 日期范围起止 | `"2026-11-24"` / `"2026-11-24"` | 是 |
| param.sectionA / sectionB | 起始节次 / 结束节次 | `"1"` / `"4"` | 是 |

按教学周查询时，`weekOrTime=week`，并提供 `yearTerm`、`weekA`、`weekB`、`dayWeeks`。`teachingBuildID` 与 `classroomID` 至少应提供有效教室条件，否则返回 `51014000`。

按周参数：`yearTerm` 为学期编码，如 `"2026-1"`；`weekA`、`weekB` 为周次范围，如 `1`、`16`；`dayWeeks` 为星期列表，如 `"1,3,5"`。

```json
{"date":"2026-11-24","week":"12","dayWeek":"2","campus":"广州校区东校园","teachingBuild":"公共教学楼A栋","classroomNum":"东A101","floor":"1","seats":"36","yearTerm":"2026-1","oneSection":{"occupyReason":"国土空间规划实践方法与技能","occupyPro":"9"},"fourSection":{"occupyReason":"环境水文学","occupyPro":"9"}}
```

`oneSection` 到 `elevenSection` 分别对应第 1 至第 11 节；`occupyReason` 是占用课程或原因。

## 7. 学籍、注册与请假

### 7.1 学籍总览

- 方法：`GET`
- 路径：`jwxt/student-status/countrystu/studentRollView`
- 参数：无。

主要分组：

| 前缀 | 内容 |
| --- | --- |
| basic | 姓名、性别、民族、政治面貌、出生日期 |
| roll | 校区、学院、年级、专业、学制、学籍状态 |
| origin | 生源地、高考类别、高考成绩 |
| conta | 联系电话、地址、紧急联系人 |

响应字段按分组命名：`basic*` 是个人基础信息，`roll*` 是学籍信息，`origin*` 是生源地与入学信息，`conta*` 是联系方式；`studentNumber` 是学号。

```json
{"studentNumber":"24308152","basicName":"唐贤标","basicSexName":"男","rollCampusNAME":"广州校区东校园","rollCollegeNumNAME":"电子与信息工程学院（微电子学院）","rollGrade":"2024","rollmajorNAME":"通信工程","rollStateNAME":"在读","rollGradationNAME":"本科生","rollEdusys":4}
```

### 7.2 分页学籍记录

这些接口都使用：

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param | 学生本人记录筛选条件；默认可空 | `{}` | 是 |

| 接口 | 示例记录 |
| --- | --- |
| `POST jwxt/student-status/stuFamily/showStudentFamily` | `familyRelationName`、`familyMemberName`、`familyBirthday`、`familyWorkUnit` |
| `POST jwxt/student-status/stuExperience/showStudentExperience` | `experBeginTime`、`experEndTime`、`experStudyUnit`、`experSite` |
| `POST jwxt/student-status/abroadInformation/myStulistInformation` | 当前账号为空 |
| `POST jwxt/student-status-move/moveStuAgg/showStuChangeRoll` | `moveStyle`、`formerGradeMajorProf`、`moveAfterGradeMajorProf` |
| `POST jwxt/minor-status/minDouDegMajRoll/queryMinDouDegMajRoll` | 当前账号为空 |
| `POST jwxt/student-status/stuRewPunish/showMyStudentRewPunish` | 当前账号为空 |

学籍变动示例：

```json
{"moveStyle":"转专业","formerGradeMajorProf":"电子与信息工程学院（微电子学院）24级电子信息类","moveAfterGradeMajorProf":"电子与信息工程学院（微电子学院）24级通信工程"}
```

### 7.3 注册

当前注册：

- 方法：`GET`
- 路径：`jwxt/reports-register/stuRegistration/getSelfRegisterInfo`
- 参数：无。

```json
{"academicYearTerm":"2026-1","checkInStatusName":"已报到","registerStatusName":"已注册","payedStatusName":"缴费已完成","checkInDate":"2026-09-05","registerDate":"2026-09-05","reportLeaveName":"否"}
```

历史注册：

- 方法：`POST`
- 路径：`jwxt/reports-register/stuRegistration/getSelfRegisterList`
- 请求体：标准分页对象。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param | 注册记录筛选条件；学生本人查询可空 | `{}` | 是 |

```json
{"academicYearTerm":"2024-2","campusName":"广州校区南校园","collegeName":"电子与信息工程学院（微电子学院）","gradeMajorName":"24级电子信息类","rollStateName":"在读","receivableCharge":"6850"}
```

缴费明细：

- 方法：`GET`
- 路径：`jwxt/reports-register/stuRegistration/getSelfPayInfoDetail?acadYear=2026-2027`
- 当前响应：`{"code":52000000,"message":"未查询到缴费欠费信息"}`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| acadYear | 缴费学年编码，格式 `YYYY-YYYY` | `2026-2027` | 否 |

### 7.4 请假

### 7.5 学籍总览（新 studentWeb）

- 方法：`GET`
- 路径：`jwxt/student-status/countrystu/studentRollView`
- 参数：无

```json
{"code":200,"data":{"id":"1EAA9A9BEE4D62C3E0631F00110AAC1F","studentNumber":"24308152","basicName":"唐贤标","basicSexName":"男","basicBirthday":"2006-08-02","rollCollegeNumNAME":"电子与信息工程学院（微电子学院）","rollGrade":"2024","rollmajorNAME":"通信工程","rollBroadNAME":"电子信息类","rollStateNAME":"在读","rollEnterSchDate":"2024-08-28","rollPredGradDate":"2028-06-30","rollStuTypeName":"普通高校本专科学生","rollStuDegcategory":"工学学士学位"}}
```

字段以 `basic*` 表示个人信息，`roll*` 表示学籍信息；`id` 用作新课表接口的 `stuId`。

| 响应字段 | 含义 |
| --- | --- |
| id | 学籍记录 ID，用作新课表 `stuId` |
| studentNumber | 学号 |
| basicName / basicSexName / basicBirthday | 姓名 / 性别 / 出生日期 |
| rollCollegeNumNAME / rollGrade / rollmajorNAME | 学院 / 年级 / 专业 |
| rollStateNAME / rollStuTypeName / rollStuDegcategory | 学籍状态 / 学生类别 / 学位类别 |
| rollEnterSchDate / rollPredGradDate | 入学日期 / 预计毕业日期 |

### 7.6 学生经历与家庭成员

学生经历：

- 方法：`POST`
- 路径：`jwxt/student-status/stuExperience/showStudentExperience`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param | 学生本人经历筛选条件；默认可空 | `{}` | 是 |

```json
{"code":200,"data":{"total":3,"rows":[{"experId":"29a0bc33-f0ce-45b4-9368-c636abd087eb","experBeginTime":"20120901","experEndTime":"20180901","experStudyUnit":"广东省汕头市澄海区溪南镇水南路塘陇学校西100米","experSite":"广东省汕头市澄海区溪南镇水南路塘陇学校西100米"}]}}
```

家庭成员：

- 方法：`POST`
- 路径：`jwxt/student-status/stuFamily/showStudentFamily`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param | 家庭成员筛选条件；默认可空 | `{}` | 是 |

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

```json
{"code":200,"data":{"total":4,"rows":[{"familyId":"c1b7f3f6-41ee-4367-b0d7-6acb262e895c","familyRelationName":"父亲","familyMemberName":"唐纯才","familyBirthday":"19720325","familyWorkUnit":"个体工商户","familyPhone":"13322724022"}]}}
```

| 字段 | 含义 |
| --- | --- |
| familyId | 家庭成员记录 ID |
| familyRelationName | 与学生关系 |
| familyMemberName | 成员姓名 |
| familyBirthday | 出生日期，格式 `YYYYMMDD` |
| familyWorkUnit / familyPhone | 工作单位 / 联系电话 |

奖惩记录 `POST student-status/stuRewPunish/showMyStudentRewPunish` 学生端当前返回 HTTP 600，未在文档中保留示例。

### 7.7 学籍异动与注册（新 studentWeb）

学籍异动：

- 方法：`POST`
- 路径：`jwxt/student-status-move/moveStuAgg/showStuChangeRoll`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param | 学籍异动筛选条件；默认可空 | `{}` | 是 |

```json
{"code":200,"data":{"total":1,"rows":[{"id":"39A3A5EA61C9282DE0632000110AE55A","moveStyle":"转专业","formerGradeMajorProf":"电子与信息工程学院（微电子学院）24级电子信息类","moveAfterGradeMajorProf":"电子与信息工程学院（微电子学院）24级通信工程"}]}}
```

注册记录：

- 方法：`POST`
- 路径：`jwxt/reports-register/stuRegistration/getSelfRegisterList`

```json
{"code":200,"data":{"total":5,"rows":[{"rn":"1","registerId":"2025012011171407_24308152","academicYearTerm":"2024-2","stuNum":"24308152","absStuStatusCode":"在籍","checkInStatusName":"已报到","registerStatusName":"已注册","payedStatusName":"缴费已完成","checkInDate":"2025-02-22","registerDate":"2025-02-22","campusName":"广州校区南校园","collegeName":"电子与信息工程学院（微电子学院）","gradeMajorName":"24级电子信息类","rollStateName":"在读","receivableCharge":6850}]}}
```

| 响应字段 | 含义 |
| --- | --- |
| registerId | 注册记录 ID |
| academicYearTerm | 注册学期编码 |
| checkInStatusName / registerStatusName | 报到状态 / 注册状态 |
| payedStatusName | 缴费状态 |
| checkInDate / registerDate | 报到日期 / 注册日期 |
| receivableCharge | 应缴金额 |

辅修/双学位学籍 `POST minor-status/minDouDegMajRoll/queryMinDouDegMajRoll` 参数同分页结构，当前返回 `{"total":0,"rows":[]}`。

### 7.8 学籍信息采集与打印

采集设置与收藏字段：

- `GET jwxt/student-status/schoolColl/selectVerificationTime` 返回 `data:0` 表示当前不在采集窗口。
- `GET jwxt/student-status/schoolColl/getCollections` 无参数；返回 `{"code":200}`，无数据时 `data` 为空。
- 采集通知 `GET jwxt/student-status/rollGatherNotice/getNoticeInTime?targetType=2&code=jwxsd_xjxxxc`；`targetType` 是通知对象类型，`code` 是学籍采集菜单编码。

学籍表打印：

- 方法：`GET`
- 路径：`jwxt/student-status/schoolColl/printStudent`
- 参数：`sign=1`、`type=1`、`code=jwxsd_xjxxxc`
- 响应：`application/force-download;charset=UTF-8`，当前实测约 63 KB，为下载文件。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| sign | 打印签名或确认标记 | `1` | 是 |
| type | 打印表单类型 | `1` | 是 |
| code | 学籍信息采集菜单编码 | `jwxsd_xjxxxc` | 是 |

缺少参数时依次提示 `Required String parameter 'sign'`、`'type'`、`'code'`，错误码 `51005000`。

### 7.9 聚合学籍信息

- 方法：`POST`
- 路径：`jwxt/student-status/agg/sendStuPersonalInfo/allstuapplyinfo`
- 参数：`{"pageNo":1,"pageSize":10,"param":{}}`
- 响应：`data.countryStuGather` 为完整学籍对象，结构接近 `student-status/countrystu/studentRollView`，同时可包含经历、家庭成员、交流等分组。当前账号该聚合接口可读取。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize | 通用分页字段 | `1` / `10` | 否 |
| param | 学生聚合信息筛选条件；默认可空 | `{}` | 是 |

### 7.10 交流项目与外派申请

我的交流记录：

- 方法：`POST`
- 路径：`jwxt/student-status/abroadInformation/myStulistInformation`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param | 交流记录筛选条件；学生本人查询可为空 | `{}` | 是 |

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

```json
{"code":200,"data":{"total":0,"rows":[]}}
```

外派申请项目：

- 方法：`POST`
- 路径：`jwxt/student-status/sendStuApply/queryBatchApplyProjects`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| semester | 项目开放学期，格式 `YYYY-N` | `"2026-1"` | 是 |
| batchNum | 外派申请批次号 | `1` | 是 |

```json
{"semester":"2026-1","batchNum":1}
```

```json
{"code":200,"data":[]}
```

外派申请详情：

- 方法：`POST`
- 路径：`jwxt/student-status/sendStuApply/queryBatchWishApplyInfo`
- 参数：`{"semester":"2026-1","batchNum":1,"wishNum":1}`
- `semester` 为申请学期；`batchNum` 为批次号；`wishNum` 为志愿序号，从 `1` 开始。
- 当前无申请，返回 `{"code":200}`。

申请列表 `POST student-status/sendStuApply/stuselfwishespage` 参数同分页结构，当前返回 `{"total":0,"rows":[]}`。注意：`save`、`submit`、`delete`、`giveupapply` 是写入接口，不要调用。

外派批次：

- 方法：`POST`
- 路径：`jwxt/student-status/sendApplyBatchSettings/queryPage`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

```json
{"code":200,"data":{"total":6,"rows":[{"id":"2029131298964017152","semester":"2025-2","batchNum":"1","wishCount":"5","batchApplyBeginTime":"2026-03-04 17:46:04","batchApplyEndTime":"2026-04-30 17:46:06","openStatus":"1","allowNoPassStuApplySign":"1","putProjectsCount":65,"collegeNum":"1","processCode":"1"}]}}
```

| 字段 | 含义 |
| --- | --- |
| semester / batchNum | 批次学期与批次号 |
| wishCount | 可填志愿数 |
| batchApplyBeginTime / batchApplyEndTime | 申请窗口 |
| openStatus | 是否开放 |
| allowNoPassStuApplySign | 不及格学生是否可申请 |
| putProjectsCount | 批次投放项目数 |

学生黑名单：`GET jwxt/student-status/sendStuApply/selfBlacklistInfo`，`data: "0"` 表示不在黑名单，`"1"` 表示被限制申请。批次投放项目 `POST jwxt/student-status/sendStuApply/queryBatchPutProjects` 与申请项目接口结构一致；审批流详情 `POST jwxt/student-status/sendStuApply/auditprocesses` 与 `POST jwxt/student-status/sendStuApply/queryApplyInfoByCode`、`queryApplyInfoStuList` 需要申请或批次 ID，学生账号在无申请记录时多为空或权限受限。

批次投放项目参数示例：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| semester | 批次学期，应来自批次列表 | `"2025-2"` | 是 |
| batchNum | 批次号，应来自批次列表 | `1` | 是 |

交流合作协议：

- 方法：`GET`
- 路径：`jwxt/student-status/exchangeProjectApply/findCooperationAgreeName`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| nameParm | 协议、学校或项目关键字；可空表示全部 | `""` 或 `"香港"` | 是 |
| campusId | 校区 ID；可空表示全部校区 | `"5063559"` | 是 |
| code | 协议或项目编号；可空表示不过滤 | `""` | 是 |

```json
{"code":200,"data":[{"name":"协议名称","id":"1087974304244363264","agreeName":"协议名称 | | IS0001 | | 2","agreeCode":"IS0001"}]}
```

`agreeCode` 是项目编号，`agreeName` 以 `| |` 分隔协议名称、编号和类型。项目详情 `GET jwxt/student-status/exchangeProjectApply/findMessage?messageApplyId=项目ID` 的 `messageApplyId` 是协议或项目记录 ID，例如 `925615993498726435`；无可展示详情时返回 `{"code":200}`，含详情时 `data` 是项目对象。学生项目列表 `POST jwxt/student-status/abroadInformation/listInforStudent` 使用标准分页对象，`param` 可按学期或项目筛选，例如 `{"yearTerm":"2025-2"}`，当前账号为空。

### 7.12 辅修异动与专业下拉

交流协议编号：

- 方法：`GET`
- 路径：`jwxt/student-status/exchangeProjectMessage/cooperationNumber`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| nameParm | 协议、学校或项目关键字；可空表示全部 | `""` 或 `"香港"` | 是 |

响应 `data` 是协议数组；元素包含 `name`、`id`、`agreeName`、`agreeCode`，结构同上方合作协议接口。

辅修计划列表：

- 方法：`POST`
- 路径：`jwxt/minor-status/minorMajorApply/queryMinorMajorPlan`

计划详情使用 `GET jwxt/minor-status/minorMajorApply/queryMinorMajorPlanDetail?minorMajorPlanId=计划ID`，返回校院、年级、专业和班级列表；无效 ID 返回 `50025000 系统异常`。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| minorMajorPlanId | 辅修培养计划 ID，来自计划列表 `id` 字段 | `"1410514967532961805"` | 否 |

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

```json
{"code":200,"data":{"total":0,"rows":[]}}
```

辅修转入学院下拉：

- 方法：`GET`
- 路径：`jwxt/minor-status/minorMoveApply/collegePulldown`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| departmentNameOrNumber | 学院名称或编号关键字；可空表示全部 | `""` 或 `"计算机"` | 是 |
| trainTypeCode | 培养类型代码，`01` 通常表示本科主修 | `"01"` | 否 |

```json
{"code":200,"data":[{"departmentName":"65000国际关系学院","departmentNumber":"65000","id":"65000"}]}
```

年级专业下拉：

- 方法：`GET`
- 路径：`jwxt/minor-status/minorMoveApply/gradeMajorPulldown`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| departmentNumber | 学院编号，来自学院下拉 `departmentNumber`；可空表示全部 | `""` 或 `"65000"` | 是 |
| gradeMajorMsg | 年级、专业名称或专业编码关键字；可空表示全部 | `""` 或 `"通信"` | 是 |
| trainTypeCode | 培养类型代码 | `"01"` | 否 |

```json
{"code":200,"data":[{"code":"24n08070300","name":"24级通信工程24n08070300","id":"1806247061026050075"}]}
```

辅修异动列表：

- 方法：`POST`
- 路径：`jwxt/minor-status/minorMoveApply/showMinorMoveList`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param | 辅修异动筛选条件；当前学生查询可为空 | `{}` | 是 |

请求示例：`{"pageNo":1,"pageSize":10,"total":true,"param":{}}`；当前账号返回 `{"code":200,"data":[]}`。

学生辅修学籍 `GET jwxt/minor-status/minorMoveApply/queryStuMinorRollMsg` 返回 `53000012`，表示学生账号无权限。

辅修申请基础信息：

- 方法：`GET`
- 路径：`jwxt/minor-status/minorMajorApply/queryStuBaseInfo`
- 参数：无

响应 `data` 常见字段包括 `stuNum`、`stuTelNum`、`stuEmail`、`majorProfessionCode` 或 `mainMajorCode`，分别表示学号、联系电话、邮箱和主修专业编码。

辅修申请成绩信息：

- 方法：`GET`
- 路径：`jwxt/minor-status/minorMajorApply/querySelfAchievementInfo`
- 参数：无

```json
{"code":200,"data":{"avgCreditPointDQ":3.66,"avgCreditPoint1":3.65,"avgCreditPoint2":3.67,"avgCreditPointAll":3.66}}
```

| 响应字段 | 含义 |
| --- | --- |
| avgCreditPointDQ | 当前阶段平均绩点 |
| avgCreditPoint1 / avgCreditPoint2 | 分段平均绩点 |
| avgCreditPointAll | 全部课程平均绩点 |

辅修申请开放时间：

- 方法：`GET`
- 路径：`jwxt/minor-status/minorMajorApply/queryApplyTimeInfo`
- 参数：无

```json
{"code":200,"data":{"startTime":"2026-01-01 00:00:00","endTime":"2026-01-10 23:59:59"}}
```

| 响应字段 | 含义 |
| --- | --- |
| startTime / endTime | 辅修申请开始时间 / 结束时间 |

辅修申请白名单：

- 方法：`GET`
- 路径：`jwxt/minor-status/minorMajorApply/whetherInWhiteList`
- 参数：无

```json
{"code":200,"data":"1"}
```

`data` 为 `"1"` 表示学生在延期待审名单内；申请结束后是否仍可填写会结合该标记判断。

本人辅修申请：

- 方法：`POST`
- 路径：`jwxt/minor-status/minorMajorApply/querySelfMinorMajorApply`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param | 申请筛选条件；当前学生查询可为空 | `{}` | 是 |

记录字段包括 `trainingCategoryName`、`minorCollegeName`、`minorDepName`、`startYear`、`minorGradeMajorName`、`minorCampusName`、`stuApplyStatus` 和 `auditStatus`。`stuApplyStatus`：`0` 未申请、`1` 已申请、`2` 已放弃；`auditStatus`：`1` 待审核，`2` 院系管理员通过，`3` 院系负责人通过，`4` 接收院系管理员通过，`5` 接收院系负责人通过，`6` 已放弃，`9` 教务部通过，`99` 已公布。

### 7.13 辅修申请信息

是否在白名单：

- 方法：`GET`
- 路径：`jwxt/minor-status/minorMajorApply/whetherInWhiteList`
- 参数：无。

```json
{"code":200,"data":"0"}
```

`data` 为 `"1"` 表示在辅修申请白名单，`"0"` 表示不在。

申请基础信息：

- 方法：`GET`
- 路径：`jwxt/minor-status/minorMajorApply/queryStuBaseInfo`
- 参数：无

```json
{"code":200,"data":{"stuNum":"24308152","stuName":"唐贤标","mainMajorGrade":"2024","mainMajorCollegeName":"电子与信息工程学院（微电子学院）","majorProfessionCode":"n08070000","mainMajorCode":"n08070300","mainMajorName":"通信工程","mainMajorCampusName":"广州校区东校园","stuTelNum":"13342709343","stuEmail":"2658481919@qq.com"}}
```

| 响应字段 | 含义 |
| --- | --- |
| stuNum / stuName | 学号 / 姓名 |
| mainMajorGrade / mainMajorCollegeName | 主修年级 / 主修学院 |
| majorProfessionCode / mainMajorCode / mainMajorName | 专业大类编码 / 主修专业编码 / 主修专业名称 |
| mainMajorCampusName | 主修校区名称 |
| stuTelNum / stuEmail | 联系电话 / 邮箱 |

学业与绩点：

- 方法：`GET`
- 路径：`jwxt/minor-status/minorMajorApply/querySelfAchievementInfo`
- 参数：无

```json
{"code":200,"data":{"publicRequiredHasCredit":"30","minorMajorGetCredit":"0.0","gradeRanking":"15/63","publicElectiveHasCredit":"6","majorRequiredHasCredit":"64","preGradeRanking2":"15/63","avgCreditPointAll":"3.6505","avgCreditPoint1":"3.5296","avgCreditPoint2":"3.6505","allCreditPoint":"3.6638","preGradeRanking1":"19/63","allGetCredit":"109","majorElectiveHasCredit":"9"}}
```

| 响应字段 | 含义 |
| --- | --- |
| publicRequiredHasCredit / publicElectiveHasCredit | 已获公必学分 / 已获公选学分 |
| majorRequiredHasCredit / majorElectiveHasCredit | 已获专必学分 / 已获专选学分 |
| allGetCredit / minorMajorGetCredit | 已获总学分 / 辅修已获学分 |
| gradeRanking / preGradeRanking1 / preGradeRanking2 | 当前排名 / 两阶段预排名 |
| avgCreditPoint1 / avgCreditPoint2 / avgCreditPointAll / allCreditPoint | 两阶段与整体平均绩点 / 全部绩点 |

申请时间窗口 `GET minor-status/minorMajorApply/queryApplyTimeInfo` 当前返回 `51002000 Required String parameter ...`，需要模块 `code`；该参数是辅修申请模块或菜单编码，由前端页面传入，例如可尝试 `jwxsd_fxsq`。辅修培养计划、已申请记录当前返回没有该接口的执行权限。`minorMoveApply/queryStuBaseInfo` 是辅修转入的另一个基础信息接口，返回字段少 `majorProfessionCode`，多了 `minorStuStatus`。

### 7.14 校外成绩转换

成绩转换标准：

- 方法：`POST`
- 路径：`jwxt/exchange-achievement-convert/scoreTransformStandard/pageList`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.messageApplyId | 按交流协议或项目 ID 过滤 | `"1134284661511872512"` | 是 |
| param.yearTerm | 按外校成绩学年学期过滤，格式 `YYYY-N` | `"2025-2"` | 是 |

```json
{"code":200,"message":null,"data":{"total":1142,"rows":[{"scoreId":"1285859907366305792","yearTerm":"2019-1","messageApplyId":"1134284661511872512","matchCode":"1","pointName":"10分制","correspondMatchCode":"01","scoreStart":"99","scoreEnd":"99","suggestScore":"99","scoreDescribe":"Excellent","exchangeStart":"9.7","exchangeEnd":"9.89","correspondMatchName":"优"}]}}
```

| 字段 | 含义 |
| --- | --- |
| messageApplyId | 交流协议或项目 ID |
| matchCode | 转换类型 |
| pointName | 外校计分制 |
| scoreStart / scoreEnd | 外校原始分数区间 |
| suggestScore | 建议转换分 |
| exchangeStart / exchangeEnd | 中大成绩区间 |
| correspondMatchName | 对应中大等级 |

外校课程成绩库：

- 方法：`POST`
- 路径：`jwxt/exchange-achievement-convert/exchangeSchoolCourseAchievement/list`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.stuNum | 按外校学生学号过滤 | `"25309144"` | 是 |
| param.yearTerm | 按转换学年学期过滤 | `"2025-2"` | 是 |
| param.courseName | 按外校课程名称关键字过滤 | `"HONG KONG CINEMA"` | 是 |

```json
{"code":200,"data":{"total":4546,"rows":[{"id":"2115714642515476480","stuNum":"25309144","exchangeProjId":"2097162522106798080","transformNum":"2117557729470595073","yearTerm":"2025-2","courseName":"HONG KONG CINEMA","courseChineseName":"香港电影","courseCategoryName":"公选","pointSystem":"2","originalAchievement":"B+","finalAchievement":"85","credit":3.0,"totalPeriod":39,"sysuPeriod":52,"changed":"1","outLineFileList":[{"outLineName":"课程大纲.pdf","outLineRoute":"exchange-achievement-convert/..."}],"materialFileList":[{"materialName":"材料.pdf","materialRoute":"exchange-achievement-convert/..."}]}]}}
```

| 字段 | 含义 |
| --- | --- |
| stuNum / exchangeProjId | 外校学生学号与交流项目 ID |
| transformNum | 已转换记录 ID |
| courseCategoryName | 拟转换课程类别 |
| pointSystem | 外校计分制代码 |
| originalAchievement / finalAchievement | 原始成绩与转换成绩 |
| totalPeriod / sysuPeriod | 外校与对应中大学时 |
| outLineFileList / materialFileList | 大纲与证明材料附件 |

学生转换申请 `POST jwxt/exchange-achievement-convert/exchangeStuAchieveConvertApply/queryConvertApply` 使用标准分页对象，`param` 可传 `{"yearTerm":"2025-2"}` 查询指定学期；当前账号无申请，后端返回 `50037000 系统异常`。年度字典 `GET scoreTransformStandard/getYearTerm` 无参数，用于返回可选 `YYYY-N` 学期；全部申请 `queryConvertApplyAll` 使用标准分页对象；本校课程信息 `GET mySchoolCourseAchievement/getMySchoolCourseInfo` 当前返回没有该接口的执行权限。

列表：

- 方法：`POST`
- 路径：`jwxt/reports-register/askLeaveAgg/selfAskLeaveInfoList`
- 请求体：标准分页对象。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param | 请假记录筛选条件；默认可空 | `{}` | 是 |

```json
{"askLeaveId":"2043290648779526144","askLeaveReasonName":"事假","askLeaveTypeName":"短假","approveStatusName":"最终通过","semester":"2025-2","askLeaveDaysCount":0.5,"askLeaveBeginDate":"2026-04-13 14:00:00","askLeaveEndDate":"2026-04-13 18:00:00","fileName":"附件.jpg","filePath":"reports-register/2026-04/12/2043290312362156032.jpg"}
```

详情与附件：

- `GET jwxt/reports-register/askLeaveAgg/selfAskLeavePaper?askLeaveId=请假ID`
- `GET jwxt/reports-register/askLeaveAgg/downloadFile?filePath=附件路径`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| askLeaveId | 请假记录 ID，来自列表 `askLeaveId` | `"2043290648779526144"` | 是 |
| filePath | 附件存储路径，来自列表 `filePath` | `"reports-register/2026-04/12/2043290312362156032.jpg"` | 是 |

提交请假是 `POST jwxt/reports-register/askLeaveAgg/applyLeave`，上传附件是 `POST jwxt/reports-register/askLeaveAgg/importFile`。二者会写入业务数据，本次未执行。

本人请假天数汇总：

- 方法：`GET`
- 路径：`jwxt/reports-register/askLeaveAgg/selfLeaveDaysInfo`
- 参数：无

前端用 `curSemesterDaysCount` 与 `curStuLeaveDaysCount` 控制本学期请假天数和已用请假天数提示。

| 响应字段 | 含义 |
| --- | --- |
| curSemesterDaysCount | 当前学期已请假天数 |
| curStuLeaveDaysCount | 学生当前累计请假天数 |

本人学籍详情：

- 方法：`GET`
- 路径：`jwxt/student-status/countrystu/myselfRollView`
- 参数：无

响应是学籍详情对象；异动申请页用它自动填充学号、姓名、学院、专业、年级、校区和培养类型等基础字段。基础字段含义同 7.1 学籍总览。

## 8. 培养方案与学业预警

### 8.1 个人培养方案

- 方法：`GET`
- 路径：`jwxt/training-programe/training-programe/undergradute/student/personalMainProgram`
- 参数：无。

```json
{"PROFESSIONNAME":"通信工程","COLLEGE":"电子与信息工程学院（微电子学院）","PROFESSIONCODE":"n08070300","GRADE":"2024","TEACHPLANNUMBER":"1812663571570143290","STUDENTNUMBER":"24308152"}
```

`TEACHPLANNUMBER` 是后续三个详情接口的方案 ID。

| 响应字段 | 含义 |
| --- | --- |
| PROFESSIONNAME / PROFESSIONCODE | 专业名称 / 专业编码 |
| COLLEGE | 开设学院 |
| GRADE | 年级 |
| TEACHPLANNUMBER | 培养方案 ID |
| STUDENTNUMBER | 学号 |

### 8.2 方案基础信息

- 方法：`GET`
- 路径：`jwxt/training-programe/trainingBasicInfo/getBasicInformation?id=1812663571570143290`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 培养方案 ID，来自个人方案 `TEACHPLANNUMBER` | `1812663571570143290` | 是 |

```json
{"programName":"电子与信息工程学院（微电子学院）24级通信工程专业培养方案","grade":"2024","collegeName":"电子与信息工程学院（微电子学院）","professionName":"通信工程","schoolLength":"4","degreeType":"工学学士学位","target":"培养目标","requirement":"毕业要求","reqPracticeCredit":43.0,"auditStatus":"99"}
```

| 响应字段 | 含义 |
| --- | --- |
| programName | 培养方案名称 |
| grade / professionName / collegeName | 年级 / 专业 / 学院 |
| schoolLength / degreeType | 学制 / 学位类型 |
| target / requirement | 培养目标 / 毕业要求 |
| reqPracticeCredit | 实践环节要求学分 |
| auditStatus | 审核状态，`99` 为最终通过 |

### 8.3 方案课程表

- 方法：`GET`
- 路径：`jwxt/training-programe/schemeSubmitAgg/getTableByProgramId?programId=1812663571570143290`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| programId | 培养方案 ID，来自个人方案或方案列表 | `1812663571570143290` | 是 |

`data` 按课程组分组，包括 `publicRequired`、`proRequired`、`proSelect`、`publicSelect`、`honorCourse`、`minorCourse` 及对应的 `Vo` 汇总。

```json
{"courseName":"大学外语（I）","courseNumber":"FL101","courseCategoryName":"公必","initiationSemesterAnnotation":"2024-1","credit":2.0,"totalPeriod":36.0,"theoreticalPeriod":36.0,"practiceTestPeriod":0.0,"weekPeriod":2.0,"teachingTypeName":"理论","courseManager":"课程组"}
```

| 响应字段 | 含义 |
| --- | --- |
| courseName / courseNumber | 课程名称 / 课程编号 |
| courseCategoryName | 课程类别 |
| initiationSemesterAnnotation | 建议修读学期 |
| credit / totalPeriod | 学分 / 总学时 |
| theoreticalPeriod / practiceTestPeriod | 理论学时 / 实践考核学时 |
| weekPeriod | 每周学时 |
| teachingTypeName / courseManager | 教学类型 / 课程管理单位 |

### 8.4 毕业学分要求

- 方法：`GET`
- 路径：`jwxt/training-programe/trainingReqGraduate/showReqGraduateCreits?grade&cultivateId=1812663571570143290&cultivateCategoryId=01`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| grade | 年级 | `2024` | 是 |
| cultivateId | 培养方案 ID | `1812663571570143290` | 是 |
| cultivateCategoryId | 课程类别编码 | `01` | 是 |

```json
{"courseCategoryCode":"10","parentCurriculumCategoryName":"公必","requiredCredit":0.0,"parentRequiredCredit":39.0,"parentRatio":22.94,"grade":"2024","whetherCalculation":"1"}
```

| 响应字段 | 含义 |
| --- | --- |
| courseCategoryCode | 子类课程类别编码 |
| parentCurriculumCategoryName | 父级课程类别名称 |
| requiredCredit / parentRequiredCredit | 子类要求学分 / 父类要求学分 |
| parentRatio | 父类要求占总学分比例 |
| whetherCalculation | 是否纳入毕业计算 |

### 8.5 培养方案检索

学院：

- 方法：`POST`
- 路径：`jwxt/base-info/department/recruitUnitPull`

```json
{"departmentName":"","subordinateDepartmentNumber":null,"id":null}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| departmentName | 招生单位名称关键字；可空 | `""` 或 `"电子"` | 是 |
| subordinateDepartmentNumber | 上级单位编号；可空 | `null` 或 `"76120"` | 是 |
| id | 单位 ID；可空 | `null` | 是 |

```json
{"departmentName":"23000社会学与人类学学院","departmentNumber":"23000","id":"23000"}
```

专业：

- 方法：`GET`
- 路径：`jwxt/base-info/profession-direction/pull?majorProfessionDircetion=1&nameCode=`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| majorProfessionDircetion | 专业方向查询类型，由页面传入 | `1` | 是 |
| nameCode | 专业名称或编码关键字；可空 | `""` 或 `"通信"` | 是 |

```json
{"code":"n08070501","name":"n08070501光电信息科学与工程（光信息科学与技术方向）","id":"95558801"}
```

方案列表：

- 方法：`POST`
- 路径：`jwxt/training-programe/training-programe/undergradute/profession-info`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"manageUnitNum":"76120","grade":"2024","professionCode":"n08070300","trainTypeCode":"01"}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.manageUnitNum | 管理单位编号 | `"76120"` | 是 |
| param.grade | 年级 | `"2024"` | 是 |
| param.professionCode | 专业编码 | `"n08070300"` | 是 |
| param.trainTypeCode | 培养类型编码，`01` 为主修 | `"01"` | 是 |

```json
{"teachPlanNumber":"1410514967532961805","name":"21级新医科实验班","professionName":"新医科实验班","grade":"2021","disciplineCateName":"医学","degreeGrantName":"医学学士学位","educationalSystem":5.0,"manageUnitName":"中山大学","trainTypeName":"主修"}
```

专业目录使用 `POST jwxt/base-info/profession-direction/list`：

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"majorProfessionDircetion":"0","disciplineCateCode":"01"}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.majorProfessionDircetion | 专业方向查询类型，`0` 常表示目录模式 | `"0"` | 是 |
| param.disciplineCateCode | 学科门类编码，`01` 为哲学 | `"01"` | 是 |

```json
{"code":"n010100","name":"哲学类","disciplineCateName":"哲学","educationalSystem":"4","degreeGrantName":"哲学学士学位","maxStudyYear":7,"status":"1"}
```

### 8.6 学业预警

- 方法：`POST`
- 路径：`jwxt/alarm/alarm-archives/student/archives`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"publicationStatus":"1","alarmOperationTerm":"2025-1","alarmTerm":"2025-1"}}
```

后两个学期参数可选。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.publicationStatus | 公开状态编码，`1` 为已公开 | `"1"` | 是 |
| param.alarmOperationTerm | 预警生成或处理学期 | `"2025-1"` | 是 |
| param.alarmTerm | 预警针对的学期 | `"2025-1"` | 是 |

```json
{"archivceID":"1968230698597380366","alarmOperationTerm":"2025-1","alarmTerm":"2025-1","alarmResult":"green","alarmResultName":"Ⅰ级","studentNo":"24308152","gradeMajorName":"24级通信工程","publicationStatus":"1","validStatus":"1","confirmStatus":"1","createTime":1758097741000}
```

| 响应字段 | 含义 |
| --- | --- |
| archivceID | 预警档案 ID，详情接口用 `archiveId` 传回 |
| alarmOperationTerm / alarmTerm | 预警处理学期 / 预警针对学期 |
| alarmResult / alarmResultName | 预警颜色 / 等级名称 |
| validStatus / confirmStatus | 有效状态 / 确认状态 |
| createTime | 档案创建时间戳 |

### 8.7 学业预警详情

- 方法：`GET`
- 路径：`jwxt/alarm/alarm-archives/selfDetail`
- 参数：`archiveId` 来自预警列表 `archivceID`；`alarmTerm` 是预警针对的学期。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| archiveId | 预警档案 ID | `2108100961379631986` | 是 |
| alarmTerm | 预警针对的学期 | `2024-1` | 是 |

```text
archiveId=2108100961379631986&alarmTerm=2024-1
```

```json
{"code":200,"data":{"studentNo":"24308152","studentName":"唐贤标","gradeMajorName":"24级通信工程","selectionCredit":"38","failCredit":"0","archiveDetail":[{"archivceDetailID":"2108100961379631987","alarmName":"Ⅰ级","alarmRule":"存在必修课程未选课门数：>=1","alarmType":"1","alarmColor":"green","alarmContent":"[{\"courseName\":\"大学英语\",\"courseTypeName\":\"公必\",\"credit\":\"2\",\"period\":\"36\",\"schoolYearSemester\":\"2024-1\"}]","confirmStatus":"1","confirmReason":"1-4级系统默认状态为确认！","confirmTime":1791445410000}]}}
```

`alarmResult` / `alarmColor`：`green` 为 Ⅰ 级，另有黄、橙、红等级。缺参数时返回 `51002000 Required String parameter ... is not present`。

首页预警统计：

- 方法：`GET`
- 路径：`jwxt/alarm/alarm-archives/studentAlarmNumber`
- 参数：无

```json
{"code":200,"data":[{"alarmType":"1","alarmShowFlag":"0","color":"green","name":"Ⅰ级","value":"0"},{"alarmType":"2","alarmShowFlag":"0","color":"blue","name":"Ⅱ级","value":"0"}]}
```

| 响应字段 | 含义 |
| --- | --- |
| alarmType | 预警类型编码 |
| alarmShowFlag | 首页是否突出显示，`1` 为显示 |
| color / name | 预警颜色 / 等级名称 |
| value | 该等级当前数量 |

### 8.8 培养方案基础信息（新系统）

- 方法：`GET`
- 路径：`jwxt/training-programe/trainingBasicInfo/getBasicInformation`
- 参数：`id=培养方案 ID`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 培养方案 ID，来自方案列表 `teachPlanNumber` | `1410514967532961805` | 否 |

```json
{"code":200,"data":{"id":"1410514967532961805","grade":"2021","collegeCode":"1","collegeName":"中山大学","professionId":"1410420142704574464","professionCode":"n10020004","professionName":"新医科实验班","gradeMajorId":"1410443036683812864","splitTerm":"2022-1","splitWay":"专业分流条件","professionLevel":"1","schoolLength":"5","degreeType":"医学学士学位","degreeTypeCode":["410"],"turnTo":"大类培养面向","target":"大类培养目标和特色","requirement":"培养规格与路径","categoryCode":"01","auditStatus":"99","programName":"中山大学21级新医科实验班大类培养方案","currentProcess":"PYFA-301","rejected":false}}
```

`auditStatus`：99 表示教务部最终通过。`degreeTypeCode` 是学位类型代码数组。

### 8.9 培养方案课程表（新系统）

- 方法：`GET`
- 路径：`jwxt/training-programe/schemeSubmitAgg/getTableByProgramId`
- 参数：`programId=培养方案 ID`
- 响应按课程分组：`publicRequired`、`publicSelect`、`proRequired`、`proSelect`、`honorCourse`、`minorCourse`、`practiceList` 等字段。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| programId | 培养方案 ID | `1410514967532961805` | 否 |

响应分组字段：`publicRequired` 公必、`publicSelect` 公选、`proRequired` 专必、`proSelect` 专选、`honorCourse` 荣誉课程、`minorCourse` 辅修课程、`practiceList` 实践环节。

```json
{"code":200,"data":{"publicRequired":[{"courseName":"大学英语I","courseId":"203906611","courseEN":"College English I","courseNumber":"FL1201","courseCategoryCode":"10","courseCategoryName":"公必","courseSubClassId":"1136551022114754560","courseSubClassName":"公共必修课","initiationSemesterAnnotation":"2021-1","weekPeriod":2.0,"credit":2.0,"totalPeriod":36.0,"theoreticalPeriod":36.0,"practiceTestPeriod":0.0,"teachingTypeName":"理论","isWeightedCourse":"0"}]}}
```

| 字段 | 含义 |
| --- | --- |
| courseCategoryId / courseSubClassId | 课程与课程子类 ID |
| initiationSemesterAnnotation | 建议修读学期 |
| weekPeriod / totalPeriod | 每周学时、总学时 |
| theoreticalPeriod / practiceTestPeriod | 理论学时、实践考核学时 |
| isWeightedCourse | 是否加权课程 |

新培养方案管理列表 `POST training-programe/trainingBasicInfo/showTrainingSchemeVo` 参数为 `{"param":{"processFlag":"1"}}`，但学生账号返回没有该接口的执行权限。新方案模块树 `POST curriculum-module-agg/list` 同样受限。

受限列表参数：`param.processFlag` 是流程状态标记，`1` 表示进行中。

### 8.10 通用流程模板

流程类型列表：

- 方法：`GET`
- 路径：`jwxt/process-template/processtype/querylist`

```json
{"code":200,"data":[{"id":"流程类型ID","typeName":"流程类型名称","typeCode":"类型编码"}]}
```

| 响应字段 | 含义 |
| --- | --- |
| id | 流程类型 ID |
| typeName / typeCode | 流程类型名称与编码 |

流程类型分页：

- 方法：`POST`
- 路径：`jwxt/process-template/processtype/querypage`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.typeName / param.typeCode | 按流程类型名称或编码过滤；可为空 | `""` / `"PYFA"` | 是 |

流程模板分页：

- 方法：`POST`
- 路径：`jwxt/process-template/processtemplate/querypage`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.templateName | 按流程模板名称关键字过滤；可为空 | `""` | 是 |
| param.typeCode | 按流程类型编码过滤；可为空 | `""` | 是 |

模板节点参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| temId | 流程模板 ID，来自模板分页结果 `id` 字段 | `"1410514967532961805"` | 否 |

模板节点使用 `GET jwxt/process-template/processtemplate/getnodelistbytemid?temId=模板ID`；响应返回节点顺序、名称、审批角色和状态。当前学生账号访问列表节点返回 `53000012`，说明该组接口主要面向有流程管理权限的账号。

## 9. 通知与助教

### 9.1 通知列表

- 方法：`GET`
- 教务通知：`jwxt/system-manage/info-delivery?column=01&deliveryObject=02&status=1&resourceCode=jwgld&title=`
- 学院通知：同一路径，`column=02`
- `title` 是标题关键字，可为空。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| column | 通知栏目，`01` 教务通知、`02` 学院通知 | `01` | 是 |
| deliveryObject | 通知对象类型，学生端常为 `02` | `02` | 是 |
| status | 通知状态，`1` 为有效 | `1` | 是 |
| resourceCode | 通知来源编码，教务端常用 `jwgld` | `jwgld` | 是 |
| title | 标题关键字；可空 | `""` 或 `"注册"` | 是 |

```json
{"id":"2120699501145227264","title":"教务部关于组织开展2027届毕业班学生学籍信息核查工作的通知","deliveryDate":"2026-11-12","status":"1","topMark":"0","newDeliveryMark":"0","invalid":"1"}
```

| 响应字段 | 含义 |
| --- | --- |
| id | 通知 ID，详情接口用 |
| title / deliveryDate | 通知标题 / 发布日期 |
| status / invalid | 有效状态 / 失效标记 |
| topMark / newDeliveryMark | 是否置顶 / 是否新发布 |

### 9.2 通知详情

- 方法：`GET`
- 路径：`jwxt/system-manage/info-delivery/noticeId?id=通知ID`
- `data` 是通知正文 HTML 字符串。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 通知 ID，来自通知列表 | `"2120699501145227264"` | 是 |

首页聚合公告：

- 方法：`GET`
- 路径：`jwxt/system-manage/info-delivery?status=1&number=4&deliveryObject=02`

首页不传 `column` 时，`data.education` 返回教务部公告，`data.college` 返回院系公告；每类默认最多 `number` 条。

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| status | 通知状态，`1` 为有效 | `1` | 否 |
| number | 每个栏目返回条数 | `4` | 否 |
| deliveryObject | 通知对象类型，学生端为 `02` | `02` | 否 |
| column | 通知栏目；首页不传时聚合两类 | 不传 | 是 |

```json
{"code":200,"data":{"college":[{"rn":1,"id":"2125418561657372672","title":"管理学院（创业学院）关于公示2026年12月拟授予学士学位学生名单的通知","deliveryDate":"2026-11-25","status":"1","topMark":"0","newDeliveryMark":"1","invalid":"1"}],"education":[{"rn":1,"id":"2120699501145227264","title":"教务部关于组织开展2027届毕业班学生学籍信息核查工作的通知","deliveryDate":"2026-11-12","status":"1","topMark":"0","newDeliveryMark":"0","invalid":"1"}]}}
```

| 响应字段 | 含义 |
| --- | --- |
| data.education | 教务部公告数组 |
| data.college | 院系公告数组 |
| rn | 数组内序号 |
| id / title / deliveryDate | 通知 ID / 标题 / 发布日期 |
| status / invalid / topMark / newDeliveryMark | 有效状态 / 失效标记 / 置顶标记 / 新发布标记 |

### 9.3 助教信息与评价

助教信息：

- 方法：`POST`
- 路径：`jwxt/assistant-manage/assistantInfoQuery/pageList?code=jwxsd_zjxxck`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"semester":"2026-1","studyCampusCode":"5063559","courseNum":"EIT363","courseName":"通信","teacherName":"江明"}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| code | 助教信息查询菜单编码，固定为 `jwxsd_zjxxck` | `jwxsd_zjxxck` | 是 |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.semester | 学期编码，格式 `YYYY-N` | `"2026-1"` | 是 |
| param.studyCampusCode | 修读校区 ID | `"5063559"` | 是 |
| param.courseNum / courseName | 课程编号 / 课程名称关键字 | `"EIT363"` / `"通信"` | 是 |
| param.teacherName | 教师姓名关键字 | `"江明"` | 是 |

记录字段包括 `semester`、`studyCampus`、`openUnitName`、`courseName`、`courseNum`、`courseHour`、`classNumber`、`teacherName`、`teachingTimePlace`、`assistantInfo`、`jobDuty`。

响应字段含义：`courseHour` 是课程学时；`assistantInfo` 是助教信息；`jobDuty` 是助教岗位职责。

助教评价：

- 方法：`POST`
- 路径：`jwxt/assistant-manage/assistantEvaluation/evaluationResultPageList?code=jwxsd_zjpjck`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{"yearTerm":"2026-1","openUnitNum":"76120","courseName":"通信","teacherName":"江明"}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| code | 助教评价查询菜单编码，固定为 `jwxsd_zjpjck` | `jwxsd_zjpjck` | 是 |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 是 |
| param.yearTerm | 学期编码 | `"2026-1"` | 是 |
| param.openUnitNum | 开课单位编号 | `"76120"` | 是 |
| param.courseName / teacherName | 课程名称 / 教师姓名关键字 | `"通信"` / `"江明"` | 是 |

记录字段包括 `yearTerm`、`assistantName`、`assistantCollege`、`classNum`、`courseName`、`courseNum`、`courseHours`、`assistantHours`、`teachingTimePlace`、`conclusion`。

响应字段含义：`assistantHours` 是助教工作学时；`conclusion` 是评价结论。

当前账号两个接口都返回 `{"total":0,"rows":[]}`。

评教结果：

- 方法：`POST`
- 路径：`jwxt/evaluation-manage/evaluationResultCheckSetting/getEvaluationResult`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param | 评教结果筛选条件，可按学年学期与课程过滤 | `{}` | 是 |

记录字段包括 `acadYear`、`courseUnit`、`courseCode`、`courseName`、`courseType`、`evaluationScore`、`schoolCoursePCT`、`depaCoursePCT`、`originalNumber`、`realityNumber`、`evalNumberProp`、`classNumber`、`evalIndexType`、`courseCampus`、`readObj`。

| 响应字段 | 含义 |
| --- | --- |
| schoolCoursePCT / depaCoursePCT | 全校 / 院内排名百分比 |
| originalNumber / realityNumber | 应评人数 / 实评人数 |
| evalNumberProp | 评教人数比例，单位 `%` |
| evalIndexType | 评教指标类型 |
| readObj | 可见对象 |

评教详情：

- 方法：`GET`
- 路径：`jwxt/evaluation-manage/evaluationResult/getEvaluationResultDetail`

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 教学任务 ID，来自评教结果 `missionId` | `"2118253648583065600"` | 否 |
| acadYear | 学年学期编码 | `"2026-1"` | 否 |
| code | 评教方式编码，来自评教结果 `evaluationWayCode` | `"01"` | 否 |

联动任务：

- 方法：`POST`
- 路径：`jwxt/stuLinkageInfo-manage/linkageTask/queryStuLinkageTaskHistory`

```json
{"pageNo":1,"pageSize":10,"total":true,"param":{}}
```

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| pageNo / pageSize / total | 通用分页字段 | `1` / `10` / `true` | 否 |
| param | 任务筛选条件；可按任务 ID、学年学期等过滤 | `{}` | 是 |

历史任务按成绩、选课、评教三类联动记录查询：`queryStuLinkageTaskOfAchievement`、`queryStuLinkageTaskOfChoCourse`、`queryStuLinkageTaskOfEvaluation`，参数均为标准分页对象。下一学年学期用 `GET jwxt/stuLinkageInfo-manage/linkageTask/showNextYearTerm?yearTerm=2026-1`，`yearTerm` 是当前学期编码，`data` 返回下一学年学期编码。
