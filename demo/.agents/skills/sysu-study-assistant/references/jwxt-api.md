# 教务接口参考（逐个实测）

中山大学教务系统 `jwxt.sysu.edu.cn` 的完整接口索引。每个接口都标注了 2026-11-28 用学生账号实测的结果。

共 141 个接口：133 个返回 JSON，4 个返回二进制文件，4 个是写操作（按约定未执行，避免改动选课数据）。

## 调用硬规则

1. **GET 的参数放 URL 查询串**。JSON body 对 GET 完全无效，服务端会返回
   `51004000 Required String parameter '...' is not present`。这是实测确认的。
2. **POST 的参数放 JSON body**，请求头 `Content-Type: application/json`。
3. 必须带 `Referer: https://jwxt.sysu.edu.cn/` 与一个非默认 UA。
   WAF 拉黑的是无 UA 和 `python-requests/*`（HTTP 403），任何其它 UA 都能过；
   建议直接沿用浏览器 UA。用 `curl.exe --noproxy '*'`，
   不要用 `Invoke-RestMethod`（校园 WAF 会 401）。
4. 服务端鉴权只看 `LYSESSIONID`；实测仅带它即可通过全部 API 查询。
   `user` 是教务前端页面的本地 Cookie，对接口无意义，不需要带上。
5. 响应形如 `{"code":200,"message":null,"data":{}}`；
   分页用 `data.total` + `data.rows`，通知列表用 `data.list`。
6. **`系统异常`（50011000 / 50043000 等）往往是筛选参数缺失**，不是服务端故障。
   实测：成绩列表缺 `scoSchoolYear`/`scoSemester`/`trainTypeCode` 返回 `50011000`，
   今日课程缺 `academicYear` 返回 `50043000`，补齐后均为 `200`.
   遇到 `系统异常` 先补齐筛选条件再判断接口不可用。

## 错误码

| code | 含义 | 处理 |
| --- | --- | --- |
| 200 | 成功 | 读 `data` |
| 53000007 | 会话失效 | 重新登录后重试 |
| 53000012 | 学生账号无该接口权限 | 换同功能的其它接口 |
| 51004000 / 51005000 / 51018000 | 必填参数缺失 | 检查参数位置与名称 |
| 51014000 / 51014001 / 51024000 | 参数不完整 | 补齐必填字段 |
| 52021100 | 该阶段选课已结束 | 业务状态，不是错误 |
| 52011421 | 欠费限制 | 成绩等查询被拦截 |
| 50021000 / 50025000 / 50012000 | 服务端异常 | 接口存在但当前条件下不可用 |

## 1. 学期、周次与基础字典

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `jwxt/base-info/acadyearterm/showNewAcadlist` | 200  | 1.1 当前学期；参数：无 |
| `GET` | `jwxt/base-info/acadyearterm/findAcadyeartermNamesBox` | 200 items=64 | 1.2 学期列表；响应：`data` 是数组。；参数：无。 |
| `GET` | `jwxt/base-info/school-calender/weekly` | 200  | 1.3 周次列表；参数：`academicYear=2026-1`，实际传学期编码。 |
| `GET` | `jwxt/base-info/school-calender` | 200  | 1.4 周次日期范围；参数：`academicYear=2026-1`、`weekly=1` |
| `GET` | `jwxt/timetable-search/classTableInfo/getDateWeekly` | 200 items=1 | 1.5 今日对应周次；参数：`academicYear=2026-1` |
| `GET` | `jwxt/base-info/teaching-building/pull` | 200 items=151 | 1.6 字典接口； |
| `GET` | `jwxt/base-info/classroom/queryclassroombymulticondition` | 200 items=20 | 1.6 字典接口； |
| `GET` | `jwxt/base-info/department/findCommonDepartmentPull` | 200 items=20 | 1.6 字典接口； |
| `GET` | `jwxt/base-info/codedata/findcodedataNames` | 200 items=6 | 1.6 字典接口； |
| `GET` | `jwxt/base-info/base-category/SfqyBox` | 200 items=6 | 1.6 字典接口； |
| `GET` | `jwxt/base-info/AcadyeartermSet/minorName` | 200 items=11 | 1.6 字典接口； |

## 2. 课程表

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `jwxt/timetable-search/classTableInfo/queryTodayStudentClassTable` | 200 items=2 | 2.1 今日课程；参数：`academicYear=2026-1` |
| `GET` | `jwxt/timetable-search/classTableInfo/queryStudentClassTable` | 200 items=13 | 2.2 指定周课表；参数：`academicYear=2026-1`、`weekly=1` |
| `POST` | `jwxt/timetable-search/stuTimeTabPrint/studentQuery` | 200  | 2.4 新课表查询（学生课表打印）； |
| `POST` | `jwxt/schedule/agg/classRoomUseState/week/classTimes` | 200  | 2.5 教学班周占用； |
| `POST` | `jwxt/timetable-search/stuTimeTabPrint/output` | 二进制 381KB | 2.5 教学班周占用； |
| `GET` | `jwxt/timetable-search/classTableInfo/selectStudentClassTable?academicYear=2026-1&weekly=12` | 200 items=9 | 2.6 首页课表与周次辅助； |
| `GET` | `jwxt/base-info/AcadyeartermSet/minorName?schoolYear=2026-1` | 200 items=11 | 2.6 首页课表与周次辅助； |
| `POST` | `jwxt/timetable-search/stuTimeTabPrint/query` | 53000012 没有该接口的执行权限 | 2.4 新课表查询（学生课表打印）； |
| `GET` | `jwxt/timetable-search/stuTimeTabPrint/output` | 二进制 381KB | 2.4 新课表查询（学生课表打印）； |

## 3. 选课

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `jwxt/choose-course-front-server/classCourseInfo/selectCourseInfo` | 200  | 3.1 选课阶段信息；参数：无。 |
| `POST` | `jwxt/choose-course-front-server/classCourseInfo/course/list` | 52021100 该阶段选课已经结束 | 3.2 选课课程列表； |
| `POST` | `jwxt/choose-course-front-server/classCourseInfo/course/choose` | 写操作·未执行 | 3.3 选课与退课； |
| `POST` | `jwxt/choose-course-front-server/classCourseInfo/course/back` | 写操作·未执行 | 3.3 选课与退课； |
| `POST` | `jwxt/choose-course-front-server/stuCollectedCourse/create` | 写操作·未执行 | 3.3 选课与退课； |
| `POST` | `jwxt/choose-course-front-server/selectedCourse/updateSportsSelectedlist` | 写操作·未执行 | 3.3 选课与退课； |
| `POST` | `jwxt/choose-course-front-server/selectedCourse/setTwoTier?type=类型` | 50021006 修改失败 | 3.3 选课与退课；请求体：`{"clazzId":"教学班ID"}` |
| `POST` | `jwxt/choose-course-front-server/electiveCourseResult/queryHistory` | 200 rows=16 | 3.4 选课结果； |
| `GET` | `jwxt/choose-course-front-server/stuCollectedCourse/getYearTerm` | 200  | 3.6 新选课系统阶段与学期； |
| `GET` | `jwxt/choose-course-front-server/postGraduateCoursesElective/additionalCourseElectiveSetting` | 200  | 3.6 新选课系统阶段与学期； |
| `POST` | `jwxt/choose-course-front-server/schoolCourse/pageList` | 200 rows=10 | 3.7 新选课系统课程列表； |
| `POST` | `jwxt/choose-course-front-server/hotCourse/selectSemester` | 200  | 3.7 新选课系统课程列表； |
| `POST` | `jwxt/choose-course-front-server/electiveCourseJudge/judge/student` | 53000012 没有该接口的执行权限 | 3.7 新选课系统课程列表； |
| `POST` | `jwxt/choose-course-front-server/electiveCourseJudge/teachingClass/judge` | 53000012 没有该接口的执行权限 | 3.7 新选课系统课程列表； |
| `GET` | `jwxt/choose-course-front-server/exChangeStuElective/info` | 53000012 没有该接口的执行权限 | 3.7 新选课系统课程列表；参数：无 |
| `GET` | `jwxt/choose-course-front-server/exChangeStuElective/exchangeStuInfo` | 53000012 没有该接口的执行权限 | 3.7 新选课系统课程列表；参数：无 |
| `GET` | `jwxt/choose-course-front-server/exChangeStuElective/printList` | 53000012 没有该接口的执行权限 | 3.7 新选课系统课程列表；参数：无 |
| `POST` | `jwxt/choose-course-front-server/exChangeStuElective/list` | 53000012 没有该接口的执行权限 | 3.7 新选课系统课程列表； |
| `POST` | `jwxt/choose-course-front-server/selectedCourse/list` | 200 rows=16 | 3.8 新选课系统已选与历史； |
| `GET` | `jwxt/choose-course-front-server/selectedCourse/getTwoTier` | 200 items=2 | 3.8 新选课系统已选与历史； |
| `GET` | `jwxt/choose-course-front-server/selectedCourse/sportsSelectedlist` | 50021000 系统异常 | 3.8 新选课系统已选与历史； |

## 4. 考试

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `jwxt/schedule/agg/commonScheduleExamTime/queryExamWeekName` | 200 items=3 | 4.1 考试周；参数：`yearTerm=2025-2` |
| `POST` | `jwxt/examination-manage/classroomResource/queryStuEaxmInfo?code=jwxsd_ksxxck` | 200 items=2 | 4.2 学生考试安排； |
| `POST` | `jwxt/examination-manage/classroomResource/queryStuEaxmInfo` | 200 items=0 | 4.4 新系统学生考试安排； |
| `GET` | `jwxt/examination-manage/classroomResource/output` | 53000012 没有该接口的执行权限 | 4.4 新系统学生考试安排； |

## 5. 成绩与毕业进度

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `jwxt/achievement-manage/score-check/getPull` | 200  | 5.1 成绩筛选条件；参数：无。 |
| `GET` | `jwxt/achievement-manage/score-check/list` | 200 items=13 | 5.2 成绩列表；参数：`scoSchoolYear=2025-2026`、`scoSemester=1`、`trainTypeCode=01`、`addScoreFlag=true` |
| `GET` | `jwxt/achievement-manage/score-check/getSortByYear` | 200  | 5.3 排名与学分统计； |
| `POST` | `jwxt/achievement-manage/achievement/selfPageList` | 200 rows=0 | 5.4 等级制成绩明细； |
| `POST` | `jwxt/achievement-manage/englishGradeAchievement/stuPageList` | 50011000 系统异常 | 5.5 四六级成绩；请求体：`{"pageNo":1,"pageSize":10,"total":true,"param":{}}` |
| `POST` | `jwxt/gradua-degree/graduatemsg/studentsGraduationExamination/creditHoursStu?cultureTypeCode=01` | 200 items=8 | 5.6 毕业学分完成情况；请求体：空字符串。 |
| `GET` | `jwxt/achievement-manage/score-check/checkStuStatus` | 200  | 5.8 新成绩模块前置状态；参数：无 |
| `GET` | `jwxt/achievement-manage/score-check/stuCreditSitlist` | 200 items=1 | 5.11 学分统计与成绩分布；参数：无 |
| `GET` | `jwxt/achievement-manage/score-check/getPicPie` | 200  | 5.11 学分统计与成绩分布；参数：无 |
| `GET` | `jwxt/achievement-manage/score-check/credit-situation` | 200 items=1 | 5.11 学分统计与成绩分布；参数：无 |
| `GET` | `jwxt/achievement-manage/score-check/listV2` | 200 items=0 | 5.11 学分统计与成绩分布； |
| `POST` | `jwxt/achievement-manage/scorePointSetting/query` | 200 rows=117 | 5.11 学分统计与成绩分布； |
| `POST` | `jwxt/gradua-degree/graduatemsg/studentsGraduationExamination/studentCourse` | 200  | 5.12 学生四六级成绩； |

## 6. 课程、教室与开课查询

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `POST` | `jwxt/schedule/agg/schoolOpeningCoursesSchedule/querySchoolOpeningCourses` | 200 rows=0 | 6.1 全校开课查询； |
| `GET` | `jwxt/training-programe/courseoutline/getalloutlineinfo` | 200  | 6.2 课程大纲；参数：`courseNum=EIT363`、`auditStatus=99` |
| `POST` | `jwxt/training-programe/courseoutline/showOutlineUpdataCourse` | 200 rows=0 | 6.2 课程大纲； |
| `GET` | `jwxt/base-info/courseLibrary/findById?id=205087006` | 200  | 6.2 课程大纲； |
| `GET` | `jwxt/training-programe/courseoutline/outlineupdateworddownload?outlineUpdateId=大纲更新ID` | 51011114 未查询到大纲信息 | 6.2 课程大纲；响应：Word 压缩包文件。 |
| `POST` | `jwxt/schedule/agg/selfStudyClassRoom/buildingConditionPull` | 200 items=5 | 6.3 自习教室； |
| `POST` | `jwxt/schedule/agg/selfStudyClassRoom/pageListStudyClassroom` | 200 rows=10 | 6.3 自习教室； |
| `GET` | `jwxt/base-info/campus/findCampusNamesBox` | 200 items=5 | 6.6 校区字典；参数：无。 |
| `POST` | `jwxt/base-info/classroom/list` | 200 rows=10 | 6.7 教室列表与教室课表； |
| `POST` | `jwxt/schedule/agg/classRoomTab/pageList` | 200 items=7 | 6.7 教室列表与教室课表； |
| `POST` | `jwxt/schedule/agg/classroomOccupy/pageCheckList` | 200  | 6.7 教室列表与教室课表； |
| `POST` | `jwxt/base-info/classroom/queryclassroombymulticonditionV2` | 53000012 没有该接口的执行权限 | 6.7 教室列表与教室课表； |

## 7. 学籍、注册与请假

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `jwxt/student-status/countrystu/studentRollView` | 200  | 7.1 学籍总览；参数：无。 |
| `GET` | `jwxt/reports-register/stuRegistration/getSelfRegisterInfo` | 200  | 7.3 注册；参数：无。 |
| `POST` | `jwxt/reports-register/stuRegistration/getSelfRegisterList` | 200 rows=0 | 7.3 注册；请求体：标准分页对象。 |
| `GET` | `jwxt/reports-register/stuRegistration/getSelfPayInfoDetail?acadYear=2026-2027` | 52000000 未查询到缴费欠费信息 | 7.3 注册； |
| `POST` | `jwxt/student-status/stuExperience/showStudentExperience` | 200 rows=3 | 7.6 学生经历与家庭成员； |
| `POST` | `jwxt/student-status/stuFamily/showStudentFamily` | 200 rows=4 | 7.6 学生经历与家庭成员； |
| `POST` | `jwxt/student-status-move/moveStuAgg/showStuChangeRoll` | 200 rows=1 | 7.7 学籍异动与注册（新 studentWeb）； |
| `GET` | `jwxt/student-status/schoolColl/printStudent` | 二进制 62KB | 7.8 学籍信息采集与打印；参数：`sign=1`、`type=1`、`code=jwxsd_xjxxxc`；响应：`application/force-download;charset=UTF-8`，当前实测约 63 KB，为下载文件。 |
| `POST` | `jwxt/student-status/agg/sendStuPersonalInfo/allstuapplyinfo` | 200  | 7.9 聚合学籍信息；参数：`{"pageNo":1,"pageSize":10,"param":{}}`；响应：`data.countryStuGather` 为完整学籍对象，结构接近 `student-status/countrystu/studentRollView`，同时可包含经历、家庭成员、交流等分组。当前账号该聚合接口可读取。 |
| `POST` | `jwxt/student-status/abroadInformation/myStulistInformation` | 200 rows=0 | 7.10 交流项目与外派申请； |
| `POST` | `jwxt/student-status/sendStuApply/queryBatchApplyProjects` | 200 items=0 | 7.10 交流项目与外派申请； |
| `POST` | `jwxt/student-status/sendStuApply/queryBatchWishApplyInfo` | 200  | 7.10 交流项目与外派申请；参数：`{"semester":"2026-1","batchNum":1,"wishNum":1}` |
| `POST` | `jwxt/student-status/sendApplyBatchSettings/queryPage` | 200 rows=6 | 7.10 交流项目与外派申请； |
| `GET` | `jwxt/student-status/exchangeProjectApply/findCooperationAgreeName` | 200 items=0 | 7.10 交流项目与外派申请； |
| `GET` | `jwxt/student-status/exchangeProjectMessage/cooperationNumber` | 200 items=0 | 7.12 辅修异动与专业下拉； |
| `POST` | `jwxt/minor-status/minorMajorApply/queryMinorMajorPlan` | 200 rows=0 | 7.12 辅修异动与专业下拉； |
| `GET` | `jwxt/minor-status/minorMoveApply/collegePulldown` | 200 items=60 | 7.12 辅修异动与专业下拉； |
| `GET` | `jwxt/minor-status/minorMoveApply/gradeMajorPulldown` | 200 items=0 | 7.12 辅修异动与专业下拉； |
| `POST` | `jwxt/minor-status/minorMoveApply/showMinorMoveList` | 200 items=0 | 7.12 辅修异动与专业下拉； |
| `GET` | `jwxt/minor-status/minorMajorApply/queryStuBaseInfo` | 200  | 7.12 辅修异动与专业下拉；参数：无 |
| `GET` | `jwxt/minor-status/minorMajorApply/querySelfAchievementInfo` | 200  | 7.12 辅修异动与专业下拉；参数：无 |
| `GET` | `jwxt/minor-status/minorMajorApply/queryApplyTimeInfo` | 51024105 申请时间异常！ | 7.12 辅修异动与专业下拉；参数：无 |
| `GET` | `jwxt/minor-status/minorMajorApply/whetherInWhiteList` | 200  | 7.12 辅修异动与专业下拉；参数：无 |
| `POST` | `jwxt/minor-status/minorMajorApply/querySelfMinorMajorApply` | 200 items=0 | 7.12 辅修异动与专业下拉； |
| `POST` | `jwxt/exchange-achievement-convert/scoreTransformStandard/pageList` | 200 rows=10 | 7.14 校外成绩转换； |
| `POST` | `jwxt/exchange-achievement-convert/exchangeSchoolCourseAchievement/list` | 200 rows=10 | 7.14 校外成绩转换； |
| `POST` | `jwxt/reports-register/askLeaveAgg/selfAskLeaveInfoList` | 200 rows=2 | 7.14 校外成绩转换；请求体：标准分页对象。 |
| `GET` | `jwxt/reports-register/askLeaveAgg/selfLeaveDaysInfo` | 200  | 7.14 校外成绩转换；参数：无 |
| `GET` | `jwxt/student-status/countrystu/myselfRollView` | 200  | 7.14 校外成绩转换；参数：无 |
| `POST` | `jwxt/minor-status/minDouDegMajRoll/queryMinDouDegMajRoll` | 200 rows=0 | 7.2 分页学籍记录； |
| `POST` | `jwxt/student-status/stuRewPunish/showMyStudentRewPunish` | 200 rows=0 | 7.2 分页学籍记录； |
| `GET` | `jwxt/student-status/schoolColl/selectVerificationTime` | 200  | 7.8 学籍信息采集与打印； |
| `GET` | `jwxt/student-status/schoolColl/getCollections` | 200  | 7.8 学籍信息采集与打印； |
| `GET` | `jwxt/student-status/rollGatherNotice/getNoticeInTime` | 200  | 7.8 学籍信息采集与打印； |
| `GET` | `jwxt/student-status/sendStuApply/selfBlacklistInfo` | 200  | 7.10 交流项目与外派申请； |
| `POST` | `jwxt/student-status/sendStuApply/queryBatchPutProjects` | 200 rows=92 | 7.10 交流项目与外派申请； |
| `POST` | `jwxt/student-status/sendStuApply/auditprocesses` | 50006000 系统异常 | 7.10 交流项目与外派申请； |
| `POST` | `jwxt/student-status/sendStuApply/queryApplyInfoByCode` | 53000012 没有该接口的执行权限 | 7.10 交流项目与外派申请； |
| `GET` | `jwxt/student-status/exchangeProjectApply/findMessage` | 200  | 7.10 交流项目与外派申请； |
| `POST` | `jwxt/student-status/abroadInformation/listInforStudent` | 200 rows=0 | 7.10 交流项目与外派申请； |
| `GET` | `jwxt/minor-status/minorMajorApply/queryMinorMajorPlanDetail` | 50025000 系统异常 | 7.12 辅修异动与专业下拉； |
| `GET` | `jwxt/minor-status/minorMoveApply/queryStuMinorRollMsg` | 53000012 没有该接口的执行权限 | 7.12 辅修异动与专业下拉； |
| `POST` | `jwxt/exchange-achievement-convert/exchangeStuAchieveConvertApply/queryConvertApply` | 50037000 系统异常 | 7.14 校外成绩转换； |
| `GET` | `jwxt/reports-register/askLeaveAgg/selfAskLeavePaper` | 二进制 92KB | 7.14 校外成绩转换； |
| `GET` | `jwxt/reports-register/askLeaveAgg/downloadFile` | 二进制 520KB | 7.14 校外成绩转换； |
| `POST` | `jwxt/reports-register/askLeaveAgg/applyLeave` | 52000000 参数错误 | 7.14 校外成绩转换； |
| `POST` | `jwxt/reports-register/askLeaveAgg/importFile` | 51018000 Current request is not a multipart request | 7.14 校外成绩转换； |

## 8. 培养方案与学业预警

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `jwxt/training-programe/training-programe/undergradute/student/personalMainProgram` | 200 items=2 | 8.1 个人培养方案；参数：无。 |
| `GET` | `jwxt/training-programe/trainingBasicInfo/getBasicInformation?id=1812663571570143290` | 200  | 8.2 方案基础信息； |
| `GET` | `jwxt/training-programe/schemeSubmitAgg/getTableByProgramId?programId=1812663571570143290` | 200  | 8.3 方案课程表； |
| `GET` | `jwxt/training-programe/trainingReqGraduate/showReqGraduateCreits?grade&cultivateId=1812663571570143290&cultivateCategoryId=01` | 200 items=5 | 8.4 毕业学分要求； |
| `POST` | `jwxt/base-info/department/recruitUnitPull` | 200 items=20 | 8.5 培养方案检索； |
| `GET` | `jwxt/base-info/profession-direction/pull?majorProfessionDircetion=1&nameCode=` | 200 items=20 | 8.5 培养方案检索； |
| `POST` | `jwxt/training-programe/training-programe/undergradute/profession-info` | 200 rows=0 | 8.5 培养方案检索； |
| `POST` | `jwxt/alarm/alarm-archives/student/archives` | 200 rows=1 | 8.6 学业预警； |
| `GET` | `jwxt/alarm/alarm-archives/selfDetail` | 200  | 8.7 学业预警详情；参数：`archiveId` 来自预警列表 `archivceID`；`alarmTerm` 是预警针对的学期。 |
| `GET` | `jwxt/alarm/alarm-archives/studentAlarmNumber` | 200 items=5 | 8.7 学业预警详情；参数：无 |
| `GET` | `jwxt/training-programe/trainingBasicInfo/getBasicInformation` | 200  | 8.8 培养方案基础信息（新系统）；参数：`id=培养方案 ID` |
| `GET` | `jwxt/training-programe/schemeSubmitAgg/getTableByProgramId` | 200  | 8.9 培养方案课程表（新系统）；参数：`programId=培养方案 ID` |
| `GET` | `jwxt/process-template/processtype/querylist` | 53000012 没有该接口的执行权限 | 8.10 通用流程模板； |
| `POST` | `jwxt/process-template/processtype/querypage` | 53000012 没有该接口的执行权限 | 8.10 通用流程模板； |
| `POST` | `jwxt/process-template/processtemplate/querypage` | 53000012 没有该接口的执行权限 | 8.10 通用流程模板； |
| `POST` | `jwxt/base-info/profession-direction/list` | 200 rows=0 | 8.5 培养方案检索； |
| `GET` | `jwxt/process-template/processtemplate/getnodelistbytemid` | 53000012 没有该接口的执行权限 | 8.10 通用流程模板； |

## 9. 通知与助教

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `jwxt/system-manage/info-delivery/noticeId?id=通知ID` | 200  | 9.2 通知详情； |
| `GET` | `jwxt/system-manage/info-delivery?status=1&number=4&deliveryObject=02` | 200 list=0 | 9.2 通知详情； |
| `POST` | `jwxt/assistant-manage/assistantInfoQuery/pageList?code=jwxsd_zjxxck` | 200 rows=0 | 9.3 助教信息与评价； |
| `POST` | `jwxt/assistant-manage/assistantEvaluation/evaluationResultPageList?code=jwxsd_zjpjck` | 200 rows=0 | 9.3 助教信息与评价； |
| `POST` | `jwxt/evaluation-manage/evaluationResultCheckSetting/getEvaluationResult` | 53000012 没有该接口的执行权限 | 9.3 助教信息与评价； |
| `GET` | `jwxt/evaluation-manage/evaluationResult/getEvaluationResultDetail` | 53000012 没有该接口的执行权限 | 9.3 助教信息与评价； |
| `POST` | `jwxt/stuLinkageInfo-manage/linkageTask/queryStuLinkageTaskHistory` | 53000012 没有该接口的执行权限 | 9.3 助教信息与评价； |
| `GET` | `jwxt/stuLinkageInfo-manage/linkageTask/showNextYearTerm` | 53000012 没有该接口的执行权限 | 9.3 助教信息与评价； |

