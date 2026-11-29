---
name: sysu-study-assistant
description: Use when helping with Sun Yat-sen University academic tasks such as checking grades, schedules, courses, exams, notices, registration, enrollment, training plans, or student status, or when asked to log into SYSU JWXT.
---

# SYSU Study Assistant

中山大学教务系统（`jwxt.sysu.edu.cn`）的查询入口。本 skill 建立并验证会话，
再按需调用教务接口取回成绩、课表、考试、通知、学籍、培养方案等数据。

会话由 `sysu_assistant` 包统一管理：密码存 Windows 凭据管理器，Cookie 按账号与
目标服务隔离持久化。**接口全集与逐个实测结果见 `references/jwxt-api.md`。**

## 每次任务的固定流程

### 1. 取会话（不要自己写登录逻辑）

```powershell
cd E:\SysuerSkills\demo\.agents\skills\sysu-study-assistant\scripts
$s = py -3.14 -m sysu_assistant login jwxt --show-cookies | ConvertFrom-Json
```

- 退出码 0：`$s.cookies.LYSESSIONID` 就是服务端鉴权用的会话 Cookie（`$s.cookies.user`
  是前端页面用的，随登录自然获得，一起带上即可）。`$s.action` 为 `cached` 表示复用了
  已有会话，没有重新登录。
- 退出码 2：CAS 要验证码，用 `login jwxt --captcha <验证码>` 重试。
- 退出码 1：读 `$s.error.code`，按 `references/jwxt-api.md` 的错误码表处理。

不要读取任何明文密码文件（如 account.json）：本 skill 只用
Windows 凭据管理器，密码不落盘。

### 2. 请求接口

**GET 的参数必须放 URL 查询串；JSON body 对 GET 无效。** 这是实测确认的硬规则，
放错位置服务端会返回 `51004000 Required String parameter '...' is not present`。

```powershell
$cookie = "LYSESSIONID=$($s.cookies.LYSESSIONID); user=$($s.cookies.user)"
$ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36"

curl.exe -sS --noproxy '*' -H "Cookie: $cookie" -H "Referer: https://jwxt.sysu.edu.cn/" -H "User-Agent: $ua" `
  "https://jwxt.sysu.edu.cn/jwxt/base-info/acadyearterm/showNewAcadlist"
```

示例里把 `user` 一起带上是沿用浏览器行为，非必需：服务端鉴权只校验 `LYSESSIONID`。

POST 接口把参数放 JSON body。**注意：PowerShell 下 `curl.exe -d '{"a":1}'` 会把引号吃掉，
必须写成 JSON 文件再用 `--data-binary "@文件"` 传。**

```powershell
'{"pageNo":1,"pageSize":10,"total":true,"param":{}}' | Out-File -Encoding utf8 -NoNewline _body.json

curl.exe -sS --noproxy '*' -X POST -H "Cookie: $cookie" `
  -H "Referer: https://jwxt.sysu.edu.cn/" -H "User-Agent: $ua" `
  -H "Content-Type: application/json" --data-binary "@_body.json" `
  "https://jwxt.sysu.edu.cn/jwxt/student-status/stuFamily/showStudentFamily"
```

直接写 `-d '{...}'` 会得到 `51005000 Could not read document: Unexpected character`，
那是 shell 转义问题，不是接口问题。

必须用 `curl.exe`，不要用 `Invoke-RestMethod`：校园 WAF 会以 HTTP 401 拒绝它，
即使 Cookie 有效。加 `--noproxy '*'`：本机代理转发不了 `*.sysu.edu.cn`。

UA 是黑名单制：不带 UA 或用 `python-requests/*` 会被 WAF 拦（HTTP 403）；
任何其它 UA 都能过，但沿用上面的浏览器 UA 最稳。

### 3. 判读响应

成功响应形如 `{"code":200,"message":null,"data":{...}}`。

| code | 含义 | 处理 |
| --- | --- | --- |
| 200 | 成功 | 读 `data` |
| 53000007 | 会话失效 | 重新 `login jwxt` |
| 53000012 | 学生账号无该接口权限 | 换同功能的其它接口 |
| 51004000 / 51005000 / 51018000 | 必填参数缺失 | 检查参数位置与名称 |
| 51014000 / 51014001 / 51024000 | 参数不完整 | 补齐必填字段 |
| 52021100 | 该阶段选课已结束 | 业务状态，不是错误 |
| 52011421 | 欠费限制 | 成绩等查询会被拦截 |
| 50021000 / 50025000 等 | 服务端异常 | 接口存在但当前条件下不可用 |

分页响应通常是 `data.total` + `data.rows`；通知列表例外，用 `data.list`。

### 「系统异常」的真实含义

`50011000` / `50043000` 这类 `系统异常` 往往是**筛选参数缺失**，不是服务端故障。
实测：成绩列表不给 `scoSchoolYear`/`scoSemester`/`trainTypeCode`、今日课程不给
`academicYear`，都会返回 `系统异常` 而不是明确的参数错误。看到这个码，先补齐
筛选条件再判断接口不可用。

## 常用任务入口

| 用户想要 | 接口 | 备注 |
| --- | --- | --- |
| 当前学期 | `GET jwxt/base-info/acadyearterm/showNewAcadlist` | 多数查询都要先拿学期编码 |
| 学期列表 | `GET jwxt/base-info/acadyearterm/findAcadyeartermNamesBox` | |
| 今日课程 | `GET jwxt/timetable-search/classTableInfo/queryTodayStudentClassTable?academicYear=2026-1` | `academicYear` 必填，否则系统异常 |
| 某周课表 | `GET jwxt/timetable-search/classTableInfo/queryStudentClassTable` | `academicYear` + `weekly` 必填 |
| 课表表格视图 | `GET jwxt/timetable-search/classTableInfo/selectStudentClassTable` | 按单元格编号组织的结构 |
| 成绩列表 | `GET jwxt/achievement-manage/score-check/list?scoSchoolYear=2025-2026&scoSemester=1&trainTypeCode=01&addScoreFlag=true` | 四项筛选都必填，缺一即系统异常 |
| 成绩筛选项 | `GET jwxt/achievement-manage/score-check/getPull` | 先取这里的编码再查成绩 |
| 排名与学分 | `GET jwxt/achievement-manage/score-check/getSortByYear` | 参数同成绩列表 |
| 四六级 | `POST jwxt/achievement-manage/englishGradeAchievement/stuPageList` | |
| 考试周 | `GET jwxt/schedule/agg/commonScheduleExamTime/queryExamWeekName` | `yearTerm` |
| 考试安排 | `POST jwxt/examination-manage/classroomResource/queryStuEaxmInfo` | 需 `examWeekId`，取自考试周列表 |
| 学籍总览 | `GET jwxt/student-status/countrystu/studentRollView` | `data.id` 是新课表接口的 `stuId` |
| 家庭成员 | `POST jwxt/student-status/stuFamily/showStudentFamily` | |
| 学生经历 | `POST jwxt/student-status/stuExperience/showStudentExperience` | |
| 培养方案 | `GET jwxt/training-programe/training-programe/undergradute/student/personalMainProgram` | `TEACHPLANNUMBER` 是方案 ID |
| 方案课程表 | `GET jwxt/training-programe/schemeSubmitAgg/getTableByProgramId` | 传 `programId` |
| 毕业学分要求 | `GET jwxt/training-programe/trainingReqGraduate/showReqGraduateCreits` | |
| 通知列表 | `GET jwxt/system-manage/info-delivery?column=01&deliveryObject=02&status=1&resourceCode=jwgld&title=` | `column=02` 为学院通知 |
| 首页通知 | `GET jwxt/system-manage/info-delivery?status=1&number=4&deliveryObject=02` | 返回 `data.education` 与 `data.college` |
| 全校开课查询 | `POST jwxt/schedule/agg/schoolOpeningCoursesSchedule/querySchoolOpeningCourses` | |
| 自习教室 | `POST jwxt/schedule/agg/selfStudyClassRoom/pageListStudyClassroom` | 需 `dateStr` 等 |
| 教室占用 | `POST jwxt/schedule/agg/classroomOccupy/pageCheckList` | `teachingBuildID`+`classroomID` 至少给一个 |

## 约束

- **只读任务优先。** 选课、退课、收藏、修改专业等写接口会真实改动数据，未经用户
  明确要求不要调用；参考文档里标了「写操作·未执行」。
- 不要把 Cookie、姓名、学号、身份证、电话写入任何持久化文件或日志。
- 不要把 Cookie 拼进命令行参数（会进进程列表）；用 `--show-cookies` 让程序输出。
- 会话有效期约 2 小时；遇到 `53000007` 就重新登录，不要反复重试旧 Cookie。
- 接口路径、参数与实测状态以 `references/jwxt-api.md` 为准。

## 参考文件

- `references/jwxt-api.md` — 142 个教务接口的方法、路径、参数与实测结果，按功能分组。
- `references/jwxt-verification.json` — 教务接口的机器可读验证矩阵。
- `references/netpay.md` — 网费在线系统 23 个接口（全 POST + 表单编码，鉴权 JSESSIONID）。
- `references/netpay-verification.json` — 网费接口验证矩阵。
- `references/news.md` — iportal 逸讯搜索 50 组接口（需 Owner/AISERVICE 等固定头）。
- `references/news-verification.json` — 逸讯接口验证矩阵。
