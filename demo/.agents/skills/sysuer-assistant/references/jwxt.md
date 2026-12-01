# 教务业务参考

## 适用范围

查询学生教务信息：学期与校历、课表、选课目录与历史、考试、成绩与排名、课程库与课程大纲、教室与空闲教室、学籍注册与学籍表、培养方案、学业预警、四六级成绩、通知公告。接口目录来自学生端各授权服务模块的实际请求记录，只读查询接口均经调用复核；标注"实测"的行表示调用成功。接口知识目录不代表当前 Agent 能调用；使用前需确认存在实际执行工具和适用权限。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| Cookie `LYSESSIONID` | 必需 | 服务端鉴权唯一依据 |
| Cookie `user` | 可省 | 前端页面用，接口不校验 |
| 头 `Referer` | 必需 | 缺失返回 403（WAF） |
| 头 `User-Agent` | 建议保留 | WAF 存在 UA 黑名单策略，保留浏览器 UA 更稳妥 |
| 头 `Content-Type: application/json` | 仅 POST JSON 需要 | GET 不需要 |

最简请求：`Cookie: LYSESSIONID=<值>` + `Referer: https://jwxt.sysu.edu.cn/`；GET 参数放查询串。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架，表单请求为 form-urlencoded 串；括号内标注含义与必填性，未确认状态照实保留。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询当前学期 | GET | `/jwxt/base-info/acadyearterm/showNewAcadlist` | 无参数（实测返回 200） | 只读 |
| 查询学期名称列表 | GET | `/jwxt/base-info/acadyearterm/findAcadyeartermNamesBox` | 无参数（实测返回 200） | 只读 |
| 查询当前学期周次列表 | GET | `/jwxt/base-info/teaCalendar/nowSemester/weeks` | 无参数（实测返回第 1 周起的周次列表） | 只读 |
| 查询指定学期周次 | GET | `/jwxt/base-info/school-calender/weekly` | `academicYear=学期编码（必填，格式 YYYY-N）` | 只读 |
| 查询周次日期范围 | GET | `/jwxt/base-info/school-calender` | `academicYear=学期编码（必填，YYYY-N）&weekly=教学周次（必填，从 1 开始的整数）` | 只读 |
| 查询当前日期对应教学周 | GET | `/jwxt/timetable-search/classTableInfo/getDateWeekly` | `academicYear=学期编码（必填，YYYY-N；实测省略返回系统异常）` | 只读 |
| 查询辅修学期名称 | GET | `/jwxt/base-info/AcadyeartermSet/minorName` | `schoolYear=学期编码（必填，YYYY-N）` | 只读辅助查询 |
| 查询校区列表 | GET | `/jwxt/base-info/campus/findCampusNamesBox` | 无参数 | 只读辅助查询 |
| 查询教学楼列表 | GET | `/jwxt/base-info/teaching-building/pull` | `campusId=校区标识（可选，来自校区列表；实测空值可传，省略返回全部）` | 只读辅助查询 |
| 查询教室字典 | GET | `/jwxt/base-info/classroom/queryclassroombymulticondition` | `campusId=校区标识（可选，实测空值可传）&buildingId=教学楼标识（可选，来自教学楼列表）&classroomCode=教室编号或名称关键字（可选）` | 只读辅助查询 |
| 查询全部教室 | POST | `/jwxt/base-info/classroom/getClassRoomAllPull` | `{"queryParam":"过滤参数（可选，页面传 null）"}`（实测返回 200） | 只读辅助查询 |
| 查询通用码表 | GET | `/jwxt/base-info/codedata/findcodedataNames` | `datableNumber=码表编号（必填，取值来自页面配置；实测出现 97 培养类别、127 培养层次、135 学科门类、233 考试周关联、352 课程性质）` | 只读辅助查询 |
| 查询课程类别下拉 | GET | `/jwxt/base-info/base-category/box` | 无参数（课程库页面实测） | 只读辅助查询 |
| 查询培养类别下拉 | GET | `/jwxt/base-info/base-category/SfqyBox` | 无参数（课程完成统计页面实测） | 只读辅助查询 |
| 查询招生单位下拉 | POST | `/jwxt/base-info/department/recruitUnitPull` | `{"departmentName":"单位名称（可选，null）","subordinateDepartmentNumber":"上级单位编号（可选，null）","id":"单位标识（可选，null）"}` | 只读辅助查询 |
| 查询今日课程 | GET | `/jwxt/timetable-search/classTableInfo/queryTodayStudentClassTable` | `academicYear=学期编码（必填，YYYY-N；实测省略返回系统异常）` | 只读 |
| 查询指定周课表 | GET | `/jwxt/timetable-search/classTableInfo/queryStudentClassTable` | `academicYear=学期编码（必填，YYYY-N）&weekly=指定教学周次（必填，整数）` | 只读 |
| 查询课表辅助视图 | GET | `/jwxt/timetable-search/classTableInfo/selectStudentClassTable` | `academicYear=学期编码（必填，YYYY-N）&weekly=教学周次（实测页面按学期与当前周传参）` | 只读辅助查询 |
| 查询学生课表打印数据 | POST | `/jwxt/timetable-search/stuTimeTabPrint/studentQuery` | `{"acadYear":"学期编码（必填，YYYY-N）","submitFlag":"查询提交标记（实测取 1）","nothroughCourseFlag":"是否包含未通过课程（实测取 1）"}`（页面实测仅传这三个字段，未传 stuId 与 week） | 只读辅助查询 |
| 查询调停课申请列表 | POST | `/jwxt/schedule/agg/mediationApply/timetable/list` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选）","param":{"yearTerm":"学期编码（可选，YYYY-N）"}}`（课表查询页面实测） | 只读辅助查询 |
| 查询全校开课信息 | POST | `/jwxt/schedule/agg/schoolOpeningCoursesSchedule/querySchoolOpeningCourses` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选）","param":{"yearTerm":"起始学期编码（可选，YYYY-N）","endYearTerm":"结束学期编码（可选，YYYY-N）","courseName":"课程名称关键字（可选）","courseNumber":"课程编号（可选）","classNumber":"教学班号（可选）","className":"教学班名称（可选）","teachingNum":"教师编号（可选）","openingUnitNumber":"开课单位编号（可选，来自单位列表）","openingSchoolNumber":"开课校区标识（可选，来自校区列表）","courseCategoryNumber":"课程类别编码（可选，取值来自页面配置）","classLevelNumber":"年级或层次编号（可选，取值来自页面配置）","classRoomID":"教室标识（可选，来自教室字典）","teachingBuildingID":"教学楼标识（可选，来自教学楼列表）","teachingTypeNumber":"教学类型编码（可选，取值来自页面配置）","weekDay":"上课星期（可选，1–7）","beginWeek":"起始周（可选，整数）","endWeek":"结束周（可选，整数）","beginLesson":"起始节次（可选，整数）","endLesson":"结束节次（可选，整数）"}}`（页面实测最小请求 param 仅含 yearTerm） | 只读 |
| 查询教室上课与空闲占用 | POST | `/jwxt/schedule/agg/classroomOccupy/pageCheckList?code=jwxsd_jsskqkjkxjscx` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选）","param":{"campusId":"校区标识（页面必选，来自校区列表）","teachingBuildID":"教学楼标识（页面必选，来自教学楼列表）","classroomID":"教室标识（页面必选，来自教室字典）","dates":["起止日期数组（可选）"],"dateA":"查询起始日期（可选，YYYY-MM-DD）","dateB":"查询结束日期（可选，YYYY-MM-DD）","weekOrTime":"查询类别（可选，time 按日期/week 按周次）"}}`（教室占用页面点击查询实测） | 只读 |
| 查询自习室教学楼 | POST | `/jwxt/schedule/agg/selfStudyClassRoom/buildingConditionPull` | `{"campusIdList":["校区标识（可选，数组可空表示全部）"]}` | 只读辅助查询 |
| 查询自习室分页 | POST | `/jwxt/schedule/agg/selfStudyClassRoom/pageListStudyClassroom` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","param":{"dateStr":"查询日期（可选，YYYY-MM-DD）","teachingBuildIDs":["教学楼标识（可选，来自教学楼列表）"],"startClassTimes":"起始节次（可选，整数）","endClassTimes":"结束节次（可选，整数）","classRoomTagList":["教室标签（可选，003 自习室/002 研讨室）"]}}` | 只读 |
| 查询教室周占用 | POST | `/jwxt/schedule/agg/classRoomUseState/week/classTimes` | `{"sumClassesID":"合班或教学班标识（可选，来自课表/开课/选课响应）","weekTimesList":["周次（可选，整数数组）"]}` | 只读辅助查询 |
| 查询选课阶段 | GET | `/jwxt/choose-course-front-server/classCourseInfo/selectCourseInfo` | 无参数（实测返回 200） | 只读 |
| 查询新选课系统学期 | GET | `/jwxt/choose-course-front-server/stuCollectedCourse/getYearTerm` | 无参数（实测返回 200） | 只读辅助查询 |
| 查询选课课程分页 | POST | `/jwxt/choose-course-front-server/schoolCourse/pageList` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选，实测页面传 false）","param":{"courseName":"课程名称关键字（可选）","studyCampusId":"修读校区标识（可选）","week":"上课星期（可选，1–7）","classTimes":"节次（可选）","courseUnitNum":"开课单位编号（可选）","teachingTeacherNum":"教师编号（可选）","hiddenSelectedStatus":"是否隐藏已选课程（实测页面传 0）","teachingLanguageCode":"授课语言编码（可选，空为全部）","type":"课程模式或入口类型（实测页面传 1）"}}` | 只读；阶段状态会影响结果 |
| 查询本人已选课程 | POST | `/jwxt/choose-course-front-server/selectedCourse/list` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（可选，实测页面传 true）"}`（实测返回当前学期已选课程与学分合计） | 只读 |
| 查询选课两阶段配置 | GET | `/jwxt/choose-course-front-server/selectedCourse/getTwoTier` | 无参数（实测返回 200） | 只读辅助查询 |
| 查询选课历史结果 | POST | `/jwxt/choose-course-front-server/electiveCourseResult/queryHistory` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","param":{"successFlag":"是否包含成功记录（可选，1 包含）","failureFlag":"是否包含失败记录（可选，1 包含）","retiredFlag":"是否包含退课记录（可选，1 包含）"}}`（实测带三开关返回 200） | 只读 |
| 查询热门课程适用学期 | POST | `/jwxt/choose-course-front-server/hotCourse/selectSemester` | `{}`（请求体可空，返回默认学期编码） | 只读辅助查询 |
| 查询热门课程分页 | POST | `/jwxt/choose-course-front-server/hotCourse/list` | `{"pageNo":"页码（必填性未确认，示例必传）","pageSize":"每页条数（必填性未确认，示例必传）","param":{"type":"热门课程类别（必填性未确认，实测取 1）"}}` | 只读 |
| 查询辅修选课阶段 | GET | `/jwxt/choose-course-front-server/minor/classCourseInfo/selectCourseInfo` | 无参数（需辅修学籍；实测无辅修学籍返回 52021165 用户不存在辅修学籍） | 只读；需辅修学籍 |
| 查询辅修微专业 | GET | `/jwxt/choose-course-front-server/minor/classCourseInfo/selectMicroMajor` | 无参数（需辅修学籍；实测返回同上） | 只读；需辅修学籍 |
| 查询辅修课程分页 | POST | `/jwxt/choose-course-front-server/minor/classCourseInfo/course/list` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选，页面传 false）","param":{"courseName":"课程名称关键字（可选）","studyCampusId":"修读校区标识（可选）","week":"上课星期（可选）","classTimes":"节次（可选）","courseUnitNum":"开课单位编号（可选）","teachingTeacherNum":"教师编号（可选）","hiddenSelectedStatus":"是否隐藏已选课程（页面传 0）","vacancySortStatus":"是否按余量排序（页面传 0）","hiddenEmptyStatus":"是否隐藏无余量课程（页面传 0）","teachingLanguageCode":"授课语言编码（可选）","cultivateTypeCode":"培养类型编码（页面传 02）","microMajorNum":"微专业编号（页面传 null）"}}` | 只读；需辅修学籍 |
| 查询考试周名称 | GET | `/jwxt/schedule/agg/commonScheduleExamTime/queryExamWeekName` | `yearTerm=学年学期编码（必填，YYYY-N）`（考试信息页面实测） | 只读 |
| 查询学生考试安排 | POST | `/jwxt/examination-manage/classroomResource/queryStuEaxmInfo?code=jwxsd_ksxxck` | 查询串 `code=学生端考试查询菜单编码（页面固定 jwxsd_ksxxck）`；请求体 `{"acadYear":"学期编码（必填，YYYY-N）","examWeekId":"考试周标识（必填，来自考试周列表）","examWeekName":"考试周名称（必填，来自考试周列表）","examDate":"指定考试日期（可选，页面传空）"}`（考试信息页面点击查询实测） | 只读 |
| 查询成绩筛选项 | GET | `/jwxt/achievement-manage/score-check/getPull` | 无参数（实测返回学期、学年、修读类别下拉） | 只读辅助查询 |
| 查询附加分状态 | GET | `/jwxt/achievement-manage/score-check/checkStuStatus` | 无参数（实测返回 `{"addScoreFlag":true}`） | 只读辅助查询 |
| 查询成绩列表（V2） | GET | `/jwxt/achievement-manage/score-check/listV2` | `semester=学期编码（必填，YYYY-N）`（首页与成绩页面实测） | 只读 |
| 查询成绩列表 | GET | `/jwxt/achievement-manage/score-check/list` | `scoSchoolYear=学年编码（可选，YYYY-YYYY，省略查全部）&scoSemester=学期序号（可选，1 或 2，省略查全部）&trainTypeCode=修读类别编码（可选，来自成绩筛选条件）&addScoreFlag=是否包含附加分（可选，布尔语义，来自 checkStuStatus）`（实测以 semester 传参返回系统异常，参数名以本行为准） | 只读 |
| 查询成绩饼图数据 | GET | `/jwxt/achievement-manage/score-check/getPicPie` | 无参数（首页实测） | 只读辅助查询 |
| 查询学分情况 | GET | `/jwxt/achievement-manage/score-check/credit-situation` | 无参数（首页实测返回毕业要求与已得学分明细） | 只读 |
| 查询学分统计列表 | GET | `/jwxt/achievement-manage/score-check/stuCreditSitlist` | 无参数（成绩页面实测） | 只读 |
| 查询排名与学分统计 | GET | `/jwxt/achievement-manage/score-check/getSortByYear` | `scoSchoolYear=学年编码（可选）&scoSemester=学期序号（可选）&trainTypeCode=修读类别编码（可选，来自成绩筛选条件）&addScoreFlag=是否包含附加分（可选，布尔语义）` | 只读 |
| 查询等级制成绩分页 | POST | `/jwxt/achievement-manage/achievement/selfPageList` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选）","param":{"categoryCode":"成绩或修读类别代码（可选，取值来自页面配置）","schoolSemester":"学期编码（可选，YYYY-N）","courseTypeCode":"课程类别编码（可选，取值来自页面配置）","courseName":"课程名称关键字（可选）","courseNum":"课程编号（可选）","finalAchievement":"按最终成绩过滤（可选，数值）"}}` | 只读 |
| 查询四六级成绩 | POST | `/jwxt/achievement-manage/englishGradeAchievement/stuPageList` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（可选，实测传 true）","param":{}}`（四六级成绩页面实测） | 只读 |
| 查询毕业学分完成情况 | POST | `/jwxt/gradua-degree/graduatemsg/studentsGraduationExamination/creditHoursStu` | 查询串 `cultureTypeCode=修读或培养类别编码（可选，实测取 01 主修）`；请求体为空字符串（课程完成统计页面实测） | 只读 |
| 查询毕业课程明细 | POST | `/jwxt/gradua-degree/graduatemsg/studentsGraduationExamination/studentCourse` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选）","param":{"cultureTypeCode":"培养类别编码（实测取 01 主修）"}}`（课程完成统计页面实测） | 只读 |
| 查询个人培养方案 | GET | `/jwxt/training-programe/training-programe/undergradute/student/personalMainProgram` | 无参数（个人培养方案页面实测） | 只读 |
| 查询培养方案基础信息 | GET | `/jwxt/training-programe/trainingBasicInfo/getBasicInformation` | `id=培养方案标识（可选，来自个人方案响应 id）`（个人培养方案页面实测） | 只读 |
| 查询培养方案课程表 | GET | `/jwxt/training-programe/schemeSubmitAgg/getTableByProgramId` | `programId=培养方案标识（可选，来自个人方案响应 id）`（个人培养方案页面实测） | 只读 |
| 查询毕业学分要求 | GET | `/jwxt/training-programe/trainingReqGraduate/showReqGraduateCreits` | `grade=年级（可选，取值来自学籍信息）&cultivateId=培养方案标识（可选，来自个人方案）&cultivateCategoryId=课程类别编码（可选，实测取 01）`（个人培养方案页面实测） | 只读 |
| 查询毕业要求说明 | GET | `/jwxt/training-programe/requirementNotes/showRequirementNotes` | `grade=年级（可选）&cultivateId=培养方案标识（可选）&cultivateCategoryId=课程类别编码（可选）`（个人培养方案页面实测） | 只读 |
| 查询培养方案筛选下拉 | GET | `/jwxt/training-programe/training-programe/undergradute/baseinfo/left` | `grade=年级（可选）&professionCode=专业编码（可选）&professionId=专业标识（可选）&programType=方案类别（实测取 student）&stuNum=学号（可选）`（个人培养方案页面实测） | 只读辅助查询 |
| 查询全校培养方案目录 | POST | `/jwxt/training-programe/training-programe/undergradute/profession-info` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（必填）","param":{"manageUnitNum":"学院编码（可选，来自 recruitUnitPull，实测电子与通信工程学院为 76150，返回 25 条；未选传 null）","grade":"年级（可选，实测传 2024；未选传 null）","professionCode":"专业方向编码（可选，来自 profession-direction/pull，实测 n08070501 光电信息科学与工程；未选传 null）","trainTypeCode":"培养类别编码（可选，实测主修为 01）","trainingSchemeCategoryName":"培养类别名称（选择培养类别后页面额外传，实测传 主修）"}}`（全校培养方案页面实测：四个筛选均逐个填值查询核对返回条数；无任何筛选时 param 整体省略；部分筛选时未选字段传 null） | 只读 |
| 查询本科专业列表 | POST | `/jwxt/base-info/profession-direction/list` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选）","total":"是否统计总数（可选，页面传 true）","param":{"majorProfessionDircetion":"专业方向类型（实测页面传 0）"}}`（本科专业查询页面实测，学科门类下拉用码表 135） | 只读 |
| 查询专业方向下拉 | GET | `/jwxt/base-info/profession-direction/pull` | `majorProfessionDircetion=专业方向类型（可选，全校培养方案页面实测取 1）` | 只读辅助查询 |
| 查询课程库分页 | POST | `/jwxt/base-info/courseLibrary/showCourseLibrary` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（必填）","param":{"courseNumber":"课程号（可选，实测传 ECE5703 返回 1 条）","courseName":"课程名称关键字（可选，实测传 人工智能导论 返回 17 条）","courseEngName":"课程英文名称关键字（可选，实测传 Machine Learning）","establishUnitNumber":"开设单位编码（可选，来自 enrollUnitPull，实测电子与通信工程学院为 76150，返回 225 条）","courseTypeNumber":"课程类型编码（可选，来自码表 352，实测公共必修课为 1）","courseCategoryNumber":"课程类别编码（可选，来自 base-category/box，实测专必为 11）","courseTeachTypeNumber":"课程教学类型编码（可选，实测理论为 0）","credit":"学分（可选，数字类型，实测传 2）","totalHours":"总学时（可选，数字类型，实测传 36）","whether":"筛选标记（页面固定传 1，含义未确认）"}}`（课程库查询页面实测：每个字段均已填值查询并核对返回条数；未填字段页面按空字符串传递。课程类型/类别/教学类型的完整编码表可从码表 352 与 base-category/box 响应中查取） | 只读 |
| 查询课程库详情 | GET | `/jwxt/base-info/courseLibrary/findById` | `id=课程库标识（可选，来源标注为大纲响应 courseId；未复验——页面“查看详情”按钮点击未产生网络请求）` | 只读；未复验 |
| 查询课程大纲 | GET | `/jwxt/training-programe/courseoutline/getalloutlineinfo` | `courseNum=课程编号（必填，实测传 MAR103；页面只传此参数，原文档的 auditStatus 参数未在实测中出现）`（个人培养方案页面点击课程编码链接实测，返回大纲全文与 outlineCourseInfoId） | 只读 |
| 查询课程大纲版本 | POST | `/jwxt/training-programe/courseoutline/showOutlineUpdataCourse` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（必填）","param":{"outlineCourseInfoId":"课程大纲信息标识（必填，来自大纲查询响应，实测 1102883715841597440）"}}`（点击“变更历程查看”实测，返回 14 条版本记录） | 只读 |
| 下载课程大纲文件 | GET | `/jwxt/training-programe/courseoutline/outlineupdateworddownload` | `outlineUpdateId=大纲版本标识（必填，来自版本列表行 id，实测 2074326289436962816；新窗口打开并返回文件）`（点击版本行“下载”实测） | 只读文件获取 |
| 查询大纲授课安排 | GET | `/jwxt/training-programe/outlineTeachingSchedule/list` | `outlineCourseInfoId=课程大纲信息标识（必填，来自大纲查询响应，实测 1102883715841597440）`（点击课程编码后随大纲一起请求） | 只读辅助查询 |
| 查询课程详情（按课程号） | GET | `/jwxt/base-info/courseLibrary/coursedetailbycoursenumber` | `courseNum=课程编号（必填，实测传 MAR103）`（点击课程编码后随大纲一起请求） | 只读辅助查询 |
| 查询本人学籍总览 | GET | `/jwxt/student-status/countrystu/studentRollView` | 无参数（我的学籍、报到注册页面实测） | 只读 |
| 查询学籍状态（成绩转换用） | GET | `/jwxt/student-status/countrystu/querySelfStateInfoListForConvert` | 无参数（成绩转换申请页面实测，返回培养类别、年级专业、校区等） | 只读 |
| 查询学籍照片 | GET | `/jwxt/student-status/stu-photo/stuPhoto` | `photoType=照片类型（必填，取值来自页面配置；实测 1 入学照片、3 采集照片）` | 只读 |
| 查询本人注册信息 | GET | `/jwxt/reports-register/stuRegistration/getSelfRegisterInfo` | 无参数（报到注册页面实测） | 只读 |
| 查询各学期注册列表 | POST | `/jwxt/reports-register/stuRegistration/getSelfRegisterList` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（可选，页面传 true）"}`（报到注册页面实测） | 只读 |
| 查询学籍采集通知 | GET | `/jwxt/student-status/rollGatherNotice/getNoticeInTime` | `targetType=通知对象类型（必填，学生端语义，实测取 2）&code=学籍采集菜单编码（必填，取值来自页面配置）`（学籍表填报页面实测） | 只读 |
| 查询学籍采集信息 | GET | `/jwxt/student-status/schoolColl/getCollections` | 无参数（学籍表填报页面实测） | 只读 |
| 查询学籍表打印控制 | GET | `/jwxt/student-status/schoolColl/selectPrintControl` | 无参数（学籍表填报页面实测） | 只读辅助查询 |
| 查询家庭成员 | POST | `/jwxt/student-status/stuFamily/showStudentFamily` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选，页面传 6）","total":"是否统计总数（可选，页面传 true）","param":{}}`（学籍表填报页面实测） | 只读 |
| 查询学历及经历 | POST | `/jwxt/student-status/stuExperience/showStudentExperience` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选，页面传 4）","total":"是否统计总数（可选，页面传 false）","param":{}}`（学籍表填报页面实测） | 只读 |
| 查询交流经历 | POST | `/jwxt/student-status/abroadInformation/listInforStudent` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选，页面传 3）","total":"是否统计总数（可选，页面传 true）","param":{}}`（学籍表填报页面实测） | 只读 |
| 查询学籍异动情况 | POST | `/jwxt/student-status-move/moveStuAgg/showStuChangeRoll` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选，页面传 6）","total":"是否统计总数（可选，页面传 true）","param":{}}`（学籍表填报页面实测） | 只读 |
| 查询辅修双学位学籍 | POST | `/jwxt/minor-status/minDouDegMajRoll/queryMinDouDegMajRoll` | `{"pageNo":"页码（可选）","pageSize":"每页条数（可选，页面传 100）","total":"是否统计总数（可选，页面传 true）","param":{}}`（学籍表填报页面实测） | 只读 |
| 查询本人请假总天数 | GET | `/jwxt/reports-register/askLeaveAgg/selfLeaveDaysInfo` | 无参数（请假申请页面实测，返回已请假总天数） | 只读 |
| 查询本人请假记录 | POST | `/jwxt/reports-register/askLeaveAgg/selfAskLeaveInfoList` | `{"param":{},"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（可选，页面传 true）"}`（请假申请页面实测，返回请假原因、类型、起止日期、审批环节与状态） | 只读 |
| 查询异动类别实体 | POST | `/jwxt/student-status-move/moveTypeAgg/getEntity` | `{"moveCode":"异动类别编码（必填性未确认，页面传空）","loadSubjection":"加载从属关系标记（必填性未确认，实测页面传 2）"}`（异动信息申请页面实测） | 只读辅助查询 |
| 查询异动类别列表 | POST | `/jwxt/student-status-move/moveTypeAgg/list` | `{"param":{},"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（必填性未确认，页面未传）"}`（异动信息申请页面实测，页面传 pageSize=100） | 只读辅助查询 |
| 查询本人异动申请 | POST | `/jwxt/student-status-move/movementapply/moveapplypage?code=jwxsd_ydsq` | 查询串 `code=异动申请菜单编码（页面固定 jwxsd_ydsq）`；请求体 `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（必填）","param":{}}`（异动信息申请页面加载与点击查询均实测此请求体，空 param 返回 0 条记录；页面存在异动类别/异动原因/申请日期三个筛选项，但填充后的 param 字段名未确认） | 只读 |
| 查询本人成绩转换申请 | POST | `/jwxt/achievement-manage/achConvertV2/querySelf?code=jwxsd_xcjzhsq` | 查询串 `code=成绩转换菜单编码（页面固定 jwxsd_xcjzhsq）`；请求体 `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（可选，页面传 true）","param":{}}`（成绩转换申请页面实测） | 只读 |
| 查询预警数量 | GET | `/jwxt/alarm/alarm-archives/studentAlarmNumber` | 无参数（首页与学业预警页面实测） | 只读辅助查询 |
| 查询本人预警档案 | POST | `/jwxt/alarm/alarm-archives/student/archives` | `{"pageNo":"页码（必填）","pageSize":"每页条数（必填）","total":"是否统计总数（可选，页面传 true）","param":{"publicationStatus":"发布状态（页面传 1）","alarmOperationTerm":"预警操作学期（页面按当前学期传 YYYY-N）"}}`（学业预警页面实测） | 只读 |
| 查询菜单权限 | GET | `/jwxt/api/privilege` | `code=系统编码（页面固定 jwxsd）&type=权限类型（页面固定 menu）`（实测返回 35 个学生模块定义） | 只读辅助查询 |
| 查询未读消息 | GET | `/jwxt/system-manage/sysmsg/showAllmessages` | 无参数（各模块页面实测） | 只读辅助查询 |
| 查询首页聚合公告 | GET | `/jwxt/system-manage/info-delivery`（首页聚合参数） | `status=通知状态（必填，1 有效）&number=每栏目返回条数（必填，整数）&deliveryObject=通知对象类型（必填，学生端语义实测 02）&column=通知栏目（可选，省略时聚合教务与院系公告）` | 只读 |
| 查询教务通知列表 | GET | `/jwxt/system-manage/info-delivery` | `column=通知栏目（可选，01 教务/02 学院）&deliveryObject=通知对象类型（可选，学生端语义）&status=通知状态（可选，1 有效）&resourceCode=通知来源编码（可选，取值来自页面配置）&title=标题关键字（可选，可空）` | 只读 |
| 查询教务通知详情 | GET | `/jwxt/system-manage/info-delivery/noticeId` | `id=通知标识（必填，来自通知列表）` | 只读 |
| 查询用户编号 | GET | `/jwxt/system-manage/characterSet/userNumber` | 无参数（首页实测） | 只读辅助查询 |
| 会话转换检查 | POST | `/jwxt/api/convertCheck` | 请求体为空（各模块页面实测） | 只读辅助查询 |

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 选课或退选 | POST | `/jwxt/choose-course-front-server/classCourseInfo/course/choose`；`/jwxt/choose-course-front-server/classCourseInfo/course/back` | choose：`{"clazzId":"教学班标识（可选，来源标注可空；实际操作需有效标识）","selectedType":"选课类型（可选，与课程列表筛选一致）","selectedCate":"选课分类（可选，与课程列表筛选一致）","check":"是否执行前端业务校验（可选，布尔语义）"}`；back：`{"courseId":"课程标识（可选，来源标注可空；实际操作需有效标识）","clazzId":"教学班标识（可选）","selectedType":"选课类型（可选）"}` | 写入；源档案未执行验证，不可据此视为当前可用 |
| 新选课系统收藏课程 | POST | `/jwxt/choose-course-front-server/stuCollectedCourse/create` | `{"classesID":"教学班标识（可选，来源标注可空；实际操作需有效标识）","selectedType":"选课类型（可选，与课程列表筛选一致）"}` | 写入；未执行验证 |

## 结果解释

课表、考试和课程目录结果按学期、周次及分页筛选呈现；成绩、排名、学分、学籍和培养方案结果仅说明接口实际返回的本人信息。课程、教室查询提供课程安排或空间占用信息。

## 限制

查询表中的分页、选课、考试、成绩、培养方案、课程库、学籍、请假、异动与预警接口均经实际调用确认成功；未能确认的路径不收录或如实标注。实测发现 `getDateWeekly`、`queryTodayStudentClassTable` 省略 `academicYear` 返回系统异常，已按必填标注；`score-check/list` 以 `semester` 传参返回系统异常，参数名以 `getPull` 响应字段为准。辅修选课接口在无辅修学籍会话返回 52021165。教师课表、考试管理部分接口及 `scorePointSetting/query`、`englishGradeAchievement/selectHighestAchievement` 返回 403 没有该接口的执行权限，未收录。选课、请假、异动等写接口未执行验证，不可据此视为当前可用。请假与异动模块的服务前缀为 `reports-register` 与 `student-status-move`（不是 `register`/`student-status`），易拼错。涉及个人成绩、学籍、请假与异动记录时只返回用户请求所需字段。
