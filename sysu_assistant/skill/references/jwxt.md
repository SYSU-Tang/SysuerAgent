# 教务业务参考

## 适用范围

查询学生教务信息：学期、课表、选课目录与历史、考试、成绩、课程、教室、学籍注册及培养方案。接口知识目录不代表当前 Agent 能调用；使用前需确认存在实际执行工具和适用权限。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架，表单请求为 form-urlencoded 串；括号内标注含义与必填性，未确认状态照实保留。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询当前学期 | GET | `/jwxt/base-info/acadyearterm/showNewAcadlist` | 无参数 | 只读 |
| 查询学期名称列表 | GET | `/jwxt/base-info/acadyearterm/findAcadyeartermNamesBox` | 无参数 | 只读 |
| 查询指定学期周次 | GET | `/jwxt/base-info/school-calender/weekly` | `academicYear=学期编码（必填，格式 YYYY-N）` | 只读 |
| 查询周次日期范围 | GET | `/jwxt/base-info/school-calender` | `academicYear=学期编码（必填，YYYY-N）&weekly=教学周次（必填，从 1 开始的整数）` | 只读 |
| 查询当前日期对应教学周 | GET | `/jwxt/timetable-search/classTableInfo/getDateWeekly` | `academicYear=学期编码（可选，YYYY-N）` | 只读 |
| 查询校区列表 | GET | `/jwxt/base-info/campus/findCampusNamesBox` | 无参数 | 只读辅助查询 |
| 查询教学楼列表 | GET | `/jwxt/base-info/teaching-building/pull` | `campusId=校区标识（可选，来自校区列表；省略返回全部）` | 只读辅助查询 |
| 查询教室字典 | GET | `/jwxt/base-info/classroom/queryclassroombymulticondition` | `campusId=校区标识（可选）&buildingId=教学楼标识（可选，来自教学楼列表）&classroomCode=教室编号或名称关键字（可选）` | 只读辅助查询 |
| 查询今日课程 | GET | `/jwxt/timetable-search/classTableInfo/queryTodayStudentClassTable` | `academicYear=学期编码（可选，YYYY-N）` | 只读 |
| 查询指定周课表 | GET | `/jwxt/timetable-search/classTableInfo/queryStudentClassTable` | `academicYear=学期编码（必填，YYYY-N）&weekly=指定教学周次（必填，整数）` | 只读 |
| 查询课表辅助视图 | GET | `/jwxt/timetable-search/classTableInfo/selectStudentClassTable` | `academicYear=学期编码（必填，YYYY-N）&weekly=教学周次（必填性未确认，整数，示例必传）` | 只读辅助查询 |
| 查询学生课表打印数据 | POST | `/jwxt/timetable-search/stuTimeTabPrint/studentQuery` | `{"acadYear":"学期编码（必填，YYYY-N）","stuId":"本人学籍记录标识（必填，来自学籍总览响应 id，仅授权上下文）","submitFlag":"查询提交标记（必填性未确认，取值来自页面配置）","week":"单个周次（必填，整数）","nothroughCourseFlag":"是否包含未通过课程（必填性未确认，1 包含，取值来自页面配置）"}` | 只读辅助查询 |
| 查询选课阶段 | GET | `/jwxt/choose-course-front-server/classCourseInfo/selectCourseInfo` | 无参数 | 只读 |
| 查询选课课程目录 | POST | `/jwxt/choose-course-front-server/classCourseInfo/course/list` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选）","param":{"semesterYear":"学期编码（必填性未确认，YYYY-N，示例必传）","selectedType":"选课类型（必填性未确认，取值来自页面配置）","selectedCate":"选课分类（必填性未确认，取值来自页面配置）","hiddenConflictStatus":"是否隐藏冲突课程（可选，1 隐藏/0 显示）","hiddenSelectedStatus":"是否隐藏已选课程（可选，1 隐藏/0 显示）","hiddenEmptyStatus":"是否隐藏无余量课程（可选，1 隐藏/0 显示）","vacancySortStatus":"是否按余量排序（可选，1 排序）","collectionStatus":"是否只看收藏（可选，1 只看收藏）"}}` | 只读；阶段状态会影响结果 |
| 查询选课历史结果 | POST | `/jwxt/choose-course-front-server/electiveCourseResult/queryHistory` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","param":{"successFlag":"是否包含成功记录（可选，1 包含/0 排除）","failureFlag":"是否包含失败记录（可选，1 包含/0 排除）","retiredFlag":"是否包含退课记录（可选，1 包含/0 排除）"}}` | 只读 |
| 查询新选课系统学期 | GET | `/jwxt/choose-course-front-server/stuCollectedCourse/getYearTerm` | 无参数 | 只读辅助查询 |
| 查询新选课课程分页 | POST | `/jwxt/choose-course-front-server/schoolCourse/pageList` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（必填）","param":{"courseName":"课程名称关键字（可选，空为全部）","studyCampusId":"修读校区标识（可选，来自校区列表）","week":"上课星期（可选，1–7）","classTimes":"节次（可选，整数）","courseUnitNum":"开课单位编号（可选，空为全部）","teachingTeacherNum":"教师编号（可选，空为全部）","hiddenSelectedStatus":"是否隐藏已选课程（必填，1 隐藏/0 显示）","teachingLanguageCode":"授课语言编码（可选，空为全部）","type":"课程模式或入口类型（可选，取值来自页面配置）"}}` | 只读 |
| 查询热门课程适用学期 | POST | `/jwxt/choose-course-front-server/hotCourse/selectSemester` | `{}`（请求体可空，返回默认学期编码） | 只读辅助查询 |
| 查询热门课程分页 | POST | `/jwxt/choose-course-front-server/hotCourse/list` | `{"pageNo":"页码（必填性未确认，示例必传）","pageSize":"每页条数（必填性未确认，示例必传）","param":{"type":"热门课程类别（必填性未确认，取值来自页面配置）"}}` | 只读 |
| 查询本人已选课程 | POST | `/jwxt/choose-course-front-server/selectedCourse/list` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（必填）"}`（当前学期已选） | 只读 |
| 查询选课两阶段配置 | GET | `/jwxt/choose-course-front-server/selectedCourse/getTwoTier` | 无参数 | 只读辅助查询 |
| 查询考试周名称 | GET | `/jwxt/schedule/agg/commonScheduleExamTime/queryExamWeekName` | `yearTerm=学年学期编码（可选，YYYY-N，可来自学期列表）` | 只读 |
| 查询学生考试安排 | POST | `/jwxt/examination-manage/classroomResource/queryStuEaxmInfo` | 查询串 `code=学生端考试查询菜单编码（可选，取值来自页面配置）`；请求体 `{"acadYear":"学期编码（必填，YYYY-N）","examWeekId":"考试周标识（必填，来自考试周列表）","examWeekName":"考试周名称（必填，来自考试周列表）","examDate":"指定考试日期（可选，空为不限）"}` | 只读 |
| 查询成绩筛选项 | GET | `/jwxt/achievement-manage/score-check/getPull` | 无参数 | 只读辅助查询 |
| 查询成绩列表 | GET | `/jwxt/achievement-manage/score-check/list` | `scoSchoolYear=学年编码（可选，YYYY-YYYY，省略查全部）&scoSemester=学期序号（可选，1 或 2，省略查全部）&trainTypeCode=修读类别编码（可选，来自成绩筛选条件）&addScoreFlag=是否包含附加分（可选，布尔语义，来自前置状态）` | 只读 |
| 查询等级制成绩分页 | POST | `/jwxt/achievement-manage/achievement/selfPageList` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选）","param":{"categoryCode":"成绩或修读类别代码（可选，取值来自页面配置）","schoolSemester":"学期编码（可选，YYYY-N）","courseTypeCode":"课程类别编码（可选，取值来自页面配置）","courseName":"课程名称关键字（可选）","courseNum":"课程编号（可选）","finalAchievement":"按最终成绩过滤（可选，数值）"}}` | 只读 |
| 查询排名与学分统计 | GET | `/jwxt/achievement-manage/score-check/getSortByYear` | `scoSchoolYear=学年编码（可选）&scoSemester=学期序号（可选）&trainTypeCode=修读类别编码（可选，来自成绩筛选条件）&addScoreFlag=是否包含附加分（可选，布尔语义）` | 只读 |
| 查询毕业学分完成情况 | POST | `/jwxt/gradua-degree/graduatemsg/studentsGraduationExamination/creditHoursStu` | 查询串 `cultureTypeCode=修读或培养类别编码（可选，取值来自页面配置）`；请求体为空字符串 | 只读 |
| 查询个人培养方案 | GET | `/jwxt/training-programe/training-programe/undergradute/student/personalMainProgram` | 无参数 | 只读 |
| 查询培养方案基础信息 | GET | `/jwxt/training-programe/trainingBasicInfo/getBasicInformation` | `id=培养方案标识（可选，来自个人方案或方案列表）` | 只读 |
| 查询培养方案课程表 | GET | `/jwxt/training-programe/schemeSubmitAgg/getTableByProgramId` | `programId=培养方案标识（可选，来自个人方案或方案列表）` | 只读 |
| 查询毕业学分要求 | GET | `/jwxt/training-programe/trainingReqGraduate/showReqGraduateCreits` | `grade=年级（可选，取值来自页面配置）&cultivateId=培养方案标识（可选，来自个人方案）&cultivateCategoryId=课程类别编码（可选，取值来自页面配置）` | 只读 |
| 查询本人学籍总览 | GET | `/jwxt/student-status/countrystu/studentRollView` | 无参数 | 只读 |
| 查询本人注册信息 | GET | `/jwxt/reports-register/stuRegistration/getSelfRegisterInfo` | 无参数 | 只读 |
| 查询学籍采集通知 | GET | `/jwxt/student-status/rollGatherNotice/getNoticeInTime` | `targetType=通知对象类型（必填，学生端语义，取值来自页面配置）&code=学籍采集菜单编码（必填，取值来自页面配置）` | 只读 |
| 查询教务通知列表 | GET | `/jwxt/system-manage/info-delivery` | `column=通知栏目（可选，01 教务/02 学院）&deliveryObject=通知对象类型（可选，学生端语义）&status=通知状态（可选，1 有效）&resourceCode=通知来源编码（可选，取值来自页面配置）&title=标题关键字（可选，可空）` | 只读 |
| 查询教务通知详情 | GET | `/jwxt/system-manage/info-delivery/noticeId` | `id=通知标识（必填，来自通知列表）` | 只读 |
| 查询首页聚合公告 | GET | `/jwxt/system-manage/info-delivery`（首页聚合参数） | `status=通知状态（必填，1 有效）&number=每栏目返回条数（必填，整数）&deliveryObject=通知对象类型（必填，学生端语义）&column=通知栏目（可选，省略时聚合教务与院系公告）` | 只读 |
| 查询全校开课信息 | POST | `/jwxt/schedule/agg/schoolOpeningCoursesSchedule/querySchoolOpeningCourses` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选）","param":{"yearTerm":"起始学期编码（可选，YYYY-N）","endYearTerm":"结束学期编码（可选，YYYY-N）","courseName":"课程名称关键字（可选）","courseNumber":"课程编号（可选）","classNumber":"教学班号（可选）","className":"教学班名称（可选）","teachingNum":"教师编号（可选）","openingUnitNumber":"开课单位编号（可选，来自单位列表）","openingSchoolNumber":"开课校区标识（可选，来自校区列表）","courseCategoryNumber":"课程类别编码（可选，取值来自页面配置）","classLevelNumber":"年级或层次编号（可选，取值来自页面配置）","classRoomID":"教室标识（可选，来自教室字典）","teachingBuildingID":"教学楼标识（可选，来自教学楼列表）","teachingTypeNumber":"教学类型编码（可选，取值来自页面配置）","weekDay":"上课星期（可选，1–7）","beginWeek":"起始周（可选，整数）","endWeek":"结束周（可选，整数）","beginLesson":"起始节次（可选，整数）","endLesson":"结束节次（可选，整数）"}}`（全部 param 字段可省略，省略时按默认排序返回） | 只读 |
| 查询课程大纲 | GET | `/jwxt/training-programe/courseoutline/getalloutlineinfo` | `courseNum=课程编号（可选，来自课程库或课表）&auditStatus=审核状态（可选，99 表示通过）` | 只读 |
| 查询课程大纲版本 | POST | `/jwxt/training-programe/courseoutline/showOutlineUpdataCourse` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选）","param":{"outlineCourseInfoId":"课程大纲信息标识（可选，来自大纲查询响应）"}}` | 只读 |
| 查询课程库详情 | GET | `/jwxt/base-info/courseLibrary/findById` | `id=课程库标识（可选，来自大纲响应 courseId）` | 只读 |
| 下载课程大纲文件 | GET | `/jwxt/training-programe/courseoutline/outlineupdateworddownload` | `outlineUpdateId=大纲版本标识（可选，来自版本列表 id；返回文件）` | 只读文件获取 |
| 查询自习室教学楼 | POST | `/jwxt/schedule/agg/selfStudyClassRoom/buildingConditionPull` | `{"campusIdList":["校区标识（可选，数组可空表示全部）"]}` | 只读辅助查询 |
| 查询自习室分页 | POST | `/jwxt/schedule/agg/selfStudyClassRoom/pageListStudyClassroom` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","param":{"dateStr":"查询日期（可选，YYYY-MM-DD）","teachingBuildIDs":["教学楼标识（可选，来自教学楼列表）"],"startClassTimes":"起始节次（可选，整数）","endClassTimes":"结束节次（可选，整数）","classRoomTagList":["教室标签（可选，003 自习室/002 研讨室）"]}}` | 只读 |
| 查询教室周占用 | POST | `/jwxt/schedule/agg/classRoomUseState/week/classTimes` | `{"sumClassesID":"合班或教学班标识（可选，来自课表/开课/选课响应）","weekTimesList":["周次（可选，整数数组）"]}` | 只读辅助查询 |

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 选课或退选 | POST | `/jwxt/choose-course-front-server/classCourseInfo/course/choose`；`/jwxt/choose-course-front-server/classCourseInfo/course/back` | choose：`{"clazzId":"教学班标识（可选，来源标注可空；实际操作需有效标识）","selectedType":"选课类型（可选，与课程列表筛选一致）","selectedCate":"选课分类（可选，与课程列表筛选一致）","check":"是否执行前端业务校验（可选，布尔语义）"}`；back：`{"courseId":"课程标识（可选，来源标注可空；实际操作需有效标识）","clazzId":"教学班标识（可选）","selectedType":"选课类型（可选）"}` | 写入；源档案未执行验证，不可据此视为当前可用 |
| 新选课系统收藏课程 | POST | `/jwxt/choose-course-front-server/stuCollectedCourse/create` | `{"classesID":"教学班标识（可选，来源标注可空；实际操作需有效标识）","selectedType":"选课类型（可选，与课程列表筛选一致）"}` | 写入；未执行验证 |

## 结果解释

课表、考试和课程目录结果按学期、周次及分页筛选呈现；成绩、排名、学分、学籍和培养方案结果仅说明接口实际返回的本人信息。课程、教室查询提供课程安排或空间占用信息。

## 限制

教务两份来源有大量重叠路径，本参考只保留能对应学生查询事项且有来源条目支撑的路径。课程大纲、开课、自习室及通知等补充路径已与来源条目核对；必填性未确认的字段已在第 4 列标注，不得当作必填或编造取值。选课类写接口未执行验证，不可据此视为当前可用。涉及个人成绩、学籍时只返回用户请求所需字段。