# 课程考核管理系统接口参考（首页抓包）

抓取目标：`https://khxt.sysu.edu.cn/iplat/html/home/home.html`  
抓取日期：2026-11-29  
范围：EGO 浏览器中已登录会话加载首页时产生的只读网络请求。下列方法、路径、参数与响应外层结构来自实际网络记录；示例中的会话信息与个人标识均已省略或脱敏。

## 通用约定

- 基础地址：`https://khxt.sysu.edu.cn`
- API 前缀：`/iplat/bp`
- 需要已登录的浏览器会话 Cookie；不要把 Cookie 写入共享文档或提交到版本库。
- GET 参数位于 URL 查询串。
- 本次抓到的 POST 表单字段按 `application/x-www-form-urlencoded` 发送；字段和值以各接口请求示例为准。
- 已观察到的成功响应通常为 `{"status":"SUCCESS","message":"ok","data":...}`。指南接口使用 `status: 1`。
- 这里只记录实际发出的只读请求。添加或删除常用应用的写接口虽在前端脚本中出现，但本次没有执行或纳入实测接口。

## 1. 应用与权限

### 1.1 全部应用分类

| 项目 | 内容 |
| --- | --- |
| 方法 | `POST` |
| 接口 | `/iplat/bp/application/getAllApplications/v2` |
| 请求类型 | 表单参数 |
| 实测结果 | HTTP 200；`status=SUCCESS`；返回 2 个分类 |

请求示例（首页实测 `categoryId` 为空）：

```http
POST /iplat/bp/application/getAllApplications/v2
Content-Type: application/x-www-form-urlencoded

categoryId=
```

| 请求参数 | 含义 | 实测值 |
| --- | --- | --- |
| `categoryId` | 分类筛选字段；空值请求返回全部分类。非空值的筛选行为未单独验证 | 空字符串 |

响应示例（字段值已脱敏）：

```json
{
  "status": "SUCCESS",
  "message": "OK",
  "data": [
    {
      "classificationName": "<分类名称>",
      "sortNo": 1,
      "applications": [
        {
          "id": null,
          "code": "<应用编码>",
          "name": "<应用名称>",
          "link": "<应用地址>",
          "buy": false,
          "auth": false,
          "openType": 2,
          "classificationId": "<分类ID>",
          "classificationName": "<分类名称>",
          "appIconUrl": "<图标地址>",
          "appUserStatus": "<状态，已脱敏>",
          "appUserId": "<用户关联ID，已脱敏>",
          "default": false
        }
      ]
    }
  ]
}
```

| 响应参数 | 含义 |
| --- | --- |
| `status` | 业务处理状态；本次为 `SUCCESS` |
| `message` | 状态说明；本次为 `OK` |
| `data` | 应用分类数组 |
| `data[].classificationName` | 分类名称 |
| `data[].sortNo` | 分类排序值 |
| `data[].applications` | 该分类下的应用数组 |
| `applications[].id` | 应用记录 ID；本次样例为 `null` |
| `applications[].code` | 应用编码 |
| `applications[].name` | 应用显示名称 |
| `applications[].link` | 应用跳转地址 |
| `applications[].buy` | 购买状态标记 |
| `applications[].auth` | 授权状态标记 |
| `applications[].openType` | 打开方式代码；本次样例为 `2`，代码含义未从抓包确认 |
| `applications[].classificationId` | 所属分类 ID |
| `applications[].classificationName` | 所属分类名称 |
| `applications[].appIconUrl` | 应用图标地址 |
| `applications[].appUserStatus` | 当前用户的应用状态；具体枚举未确认 |
| `applications[].appUserId` | 用户与应用关联记录标识；示例已脱敏 |
| `applications[].default` | 默认应用标记 |

### 1.2 首页权限列表

| 项目 | 内容 |
| --- | --- |
| 方法 | `GET` |
| 接口 | `/iplat/bp/application/rightList` |
| 请求 | 无查询参数、无请求体 |
| 实测结果 | HTTP 200；`status=SUCCESS`；`data.rightlist` 有 4 项 |

请求示例：

```http
GET /iplat/bp/application/rightList
```

响应示例：

```json
{
  "status": "SUCCESS",
  "message": "OK",
  "data": {
    "leftlist": [],
    "toplist": [],
    "rightlist": [
      {
        "id": "<权限ID>",
        "splitKey": "<分组键>",
        "rightName": "<权限名称>",
        "rightUrl": "<权限对应地址>",
        "roleId": "<角色ID>",
        "parentId": null,
        "level": "<层级>",
        "direction": "<方向标记>",
        "imgUrl": "<图标地址>",
        "orderBy": "<排序值>",
        "createTime": 1705561555000,
        "openType": 1,
        "children": null
      }
    ]
  }
}
```

| 响应参数 | 含义 |
| --- | --- |
| `data.leftlist` | 左侧权限列表；本次为空数组 |
| `data.toplist` | 顶部权限列表；本次为空数组 |
| `data.rightlist` | 权限项数组 |
| `rightlist[].id` | 权限项 ID |
| `rightlist[].splitKey` | 分组键 |
| `rightlist[].rightName` | 权限名称 |
| `rightlist[].rightUrl` | 权限对应地址 |
| `rightlist[].roleId` | 角色 ID |
| `rightlist[].parentId` | 父权限 ID；可为 `null` |
| `rightlist[].level` | 权限层级 |
| `rightlist[].direction` | 方向标记 |
| `rightlist[].imgUrl` | 图标地址 |
| `rightlist[].orderBy` | 排序值 |
| `rightlist[].createTime` | 创建时间，毫秒时间戳 |
| `rightlist[].openType` | 打开方式代码；枚举含义未确认 |
| `rightlist[].children` | 子权限列表；本次样例为 `null` |

### 1.3 常用应用

| 项目 | 内容 |
| --- | --- |
| 方法 | `GET` |
| 接口 | `/iplat/bp/eduadmin/home/getUserAppList` |
| 请求参数 | `appUserStatus`；首页请求中观察到该查询参数 |
| 实测结果 | HTTP 200；`status=SUCCESS`；`data=[]` |

请求示例：

```http
GET /iplat/bp/eduadmin/home/getUserAppList?appUserStatus=0
```

响应示例：

```json
{"status":"SUCCESS","message":"ok","data":[]}
```

| 响应参数 | 含义 |
| --- | --- |
| `status` | 业务处理状态 |
| `message` | 状态说明 |
| `data` | 当前用户的常用应用数组；本次返回空数组，因此未能确认数组元素字段 |

## 2. 首页通知与新闻

### 2.1 通知列表 / 新闻列表

同一路径由 `status` 区分内容类型：首页实际分别以 `status=3` 请求通知、以 `status=4` 请求新闻。两次请求均为 GET，`curPage=1`、`pageSize=5`。

| 项目 | 内容 |
| --- | --- |
| 方法 | `GET` |
| 接口 | `/iplat/bp/administration/getContentList` |
| 查询参数 | `status`、`curPage`、`pageSize` |
| 实测结果 | 两次均 HTTP 200；列表均为空 |

请求示例（通知）：

```http
GET /iplat/bp/administration/getContentList?status=3&curPage=1&pageSize=5
```

请求示例（新闻）：

```http
GET /iplat/bp/administration/getContentList?status=4&curPage=1&pageSize=5
```

| 请求参数 | 含义 | 首页实测值 |
| --- | --- | --- |
| `status` | 内容类型；`3` 为通知公告，`4` 为新闻 | `3` / `4` |
| `curPage` | 当前页码 | `1` |
| `pageSize` | 每页条数 | `5` |

响应示例：

```json
{
  "status": "SUCCESS",
  "message": "ok",
  "data": {
    "contentList": [],
    "pageBean": {
      "pageSize": 5,
      "curPage": 1,
      "totalPage": 0,
      "totalCount": 0
    }
  }
}
```

| 响应参数 | 含义 |
| --- | --- |
| `data.contentList` | 通知或新闻内容列表；本次均为空，内容项字段未能确认 |
| `data.pageBean.pageSize` | 每页条数 |
| `data.pageBean.curPage` | 当前页码 |
| `data.pageBean.totalPage` | 总页数 |
| `data.pageBean.totalCount` | 总记录数 |

## 3. 操作指南与常见问题

### 3.1 指南 / 常见问题列表

| 项目 | 内容 |
| --- | --- |
| 方法 | `GET` |
| 接口 | `/iplat/bp/guide/problem/queryGuideProblemList` |
| 查询参数 | `type` |
| 实测结果 | `type=1`、`type=2` 均 HTTP 200，`status=1`，`data=[]` |

请求示例（操作指南）：

```http
GET /iplat/bp/guide/problem/queryGuideProblemList?type=1
```

请求示例（常见问题）：

```http
GET /iplat/bp/guide/problem/queryGuideProblemList?type=2
```

| 请求参数 | 含义 | 值 |
| --- | --- | --- |
| `type` | 列表类型；前端代码将 `1` 注释为操作指南、`2` 注释为常见问题 | `1` / `2` |

响应示例：

```json
{"data":[],"status":1,"message":"OK","location":null,"code":null}
```

| 响应参数 | 含义 |
| --- | --- |
| `data` | 指南或问题数组；本次为空，因此未能确认数组元素字段 |
| `status` | 业务状态；本次为数值 `1` |
| `message` | 状态说明 |
| `location` | 附加位置字段；本次为 `null` |
| `code` | 附加代码字段；本次为 `null` |

## 4. 查分中心（电子阅卷应用）

首页“电子阅卷”应用实际跳转至查分中心。该页加载以下接口；个人、考试和成绩的字段值不写入本参考文档。

### 4.1 查分页面环境信息

| 项目 | 内容 |
| --- | --- |
| 方法 | `GET` |
| 接口 | `/archive/archiving/getBaseEnvInfo` |
| 请求 | 无查询参数、无请求体 |
| 实测结果 | HTTP 200；返回环境路径和当前用户对象 |

请求示例：

```http
GET /archive/archiving/getBaseEnvInfo
```

响应字段：

| 参数 | 含义 |
| --- | --- |
| `crossAjaxBasePath` | 跨服务请求基础路径 |
| `currentUser` | 当前登录用户信息对象；其中包含 `id`、`loginName`、`name`、`role`、`isAdmin`、`mobile`、`schoolId`、`schoolName`、`roles`、`isSubAdmin`。实际值属于个人信息，已省略 |
| `platBasePath` | 平台基础路径 |
| `markingBasePath` | 阅卷服务基础路径 |
| `examBasePath` | 考试服务基础路径 |
| `isCollegeAdmin` | 是否为院级管理员标记 |
| `archiveBasePath` | 考试存档服务基础路径 |
| `ossDownloadPath` | 对象存储下载基础路径 |
| `answersheetBasePath` | 答题卡服务基础路径 |

### 4.2 当前用户角色列表

| 项目 | 内容 |
| --- | --- |
| 方法 | `GET` |
| 接口 | `/exam/user/roleList` |
| 请求 | 无查询参数、无请求体 |
| 实测结果 | HTTP 200；返回 1 个角色项 |

请求示例：

```http
GET /exam/user/roleList
```

响应示例（值已省略）：

```json
[{"isCurrent":"<是否当前角色>","roleCode":"<角色编码>","roleName":"<角色名称>"}]
```

| 响应参数 | 含义 |
| --- | --- |
| `isCurrent` | 是否为当前使用角色 |
| `roleCode` | 角色编码 |
| `roleName` | 角色名称 |

### 4.3 查分筛选条件

| 项目 | 内容 |
| --- | --- |
| 方法 | `GET` |
| 接口 | `/archive/archiving/getFilterList` |
| 请求 | 无查询参数、无请求体 |
| 实测结果 | HTTP 200；`status="1"`；学期列表返回 5 项 |

请求示例：

```http
GET /archive/archiving/getFilterList
```

响应示例（仅列字段结构）：

```json
{
  "termList": [
    {"id":"<学期ID>","schoolid":null,"splitKey":null,"year":"<学年>","name":"<学期>","startDate":<毫秒时间戳>,"endDate":<毫秒时间戳>,"num":null}
  ],
  "teachUnitList": null,
  "subjectList": null,
  "courseList": null,
  "status": "1"
}
```

| 响应参数 | 含义 |
| --- | --- |
| `termList` | 可用于查分筛选的学期列表 |
| `termList[].id` | 学期标识；查分请求的 `itemId` 使用该标识 |
| `termList[].schoolid` | 学校标识；本次样例为 `null` |
| `termList[].splitKey` | 学期拆分键；本次样例为 `null` |
| `termList[].year` | 学年 |
| `termList[].name` | 学期名称 |
| `termList[].startDate` / `endDate` | 学期起止时间，毫秒时间戳 |
| `termList[].num` | 附加序号；本次样例为 `null` |
| `teachUnitList` | 教学单位筛选项；本次为 `null` |
| `subjectList` | 科目筛选项；本次为 `null` |
| `courseList` | 课程筛选项；本次为 `null` |
| `status` | 业务状态；本次为字符串 `"1"` |

### 4.4 查询本人考试成绩

| 项目 | 内容 |
| --- | --- |
| 方法 | `GET` |
| 接口 | `/archive/archiving/getScoreForSelf` |
| 实测结果 | HTTP 200；`status="1"`；返回分页列表 |

请求示例（筛选值按需替换）：

```http
GET /archive/archiving/getScoreForSelf?itemId=<学期ID>&examType=<考试类型>&searchParam=<搜索词>&pageSize=10&currentPage=1
```

| 请求参数 | 含义 |
| --- | --- |
| `itemId` | 学期筛选值，对应筛选接口 `termList[].id`；空字符串表示全部 |
| `examType` | 考试类型筛选值；页面提供期末、期中、补考、阶段考试、其他等选项，传值枚举未从页面抓包确认 |
| `searchParam` | 页面搜索框关键词；具体匹配字段未确认 |
| `pageSize` | 每页条数 |
| `currentPage` | 当前页码 |

响应示例（结构示意；姓名、学号、课程及成绩值已省略）：

```json
{
  "status": "1",
  "statisticStudentList": {
    "totalCount": "<记录总数>",
    "list": [
      {
        "examId": "<考试ID>",
        "examName": "<已省略>",
        "examTime": "<毫秒时间戳>",
        "studentNo": "<已省略>",
        "subjectName": "<已省略>",
        "score": "<已省略>"
      }
    ]
  }
}
```

响应字段分组如下。字段含义按名称和页面用途解释；除页面显式使用的筛选/分页字段外，未逐项验证后端业务定义。

| 字段 | 含义 |
| --- | --- |
| `status` | 业务状态；页面仅在值为字符串 `"1"` 时读取成绩列表 |
| `statisticStudentList.totalCount` | 查询结果总数 |
| `statisticStudentList.list` | 分页成绩记录数组 |
| `id`、`examId`、`examItemId`、`markingPaperId` | 记录、考试、考试场次及阅卷试卷标识 |
| `examName`、`examItemName`、`examType`、`examCreator` | 考试名称、场次名称、考试类型及创建者 |
| `examTime`、`completeTime`、`createTime` | 考试、完成及记录创建时间 |
| `studentNo`、`userName` | 学号和姓名（个人信息，示例不展示值） |
| `classId`、`className`、`collegeId`、`collegeName`、`naturalClassId`、`naturalClassName`、`classList` | 班级、学院及自然班相关信息 |
| `subjectCode`、`subjectName`、`teachingClassName` | 科目编码、科目名称及教学班名称 |
| `schoolId`、`unitId`、`unitName` | 学校或教学单位信息 |
| `score`、`objTopicScore`、`subTopicScore`、`standardScore` | 总成绩、客观题分、主观题分及标准分 |
| `scoreClassified`、`classAvgScore`、`schoolAvgScore` | 成绩分档、班级平均分及学校平均分 |
| `rankingClass`、`rankingSchool`、`rankingOther` | 班级、学校及其他范围排名 |
| `eachQuestionScore` | 各题得分信息 |
| `answerSheetImgs`、`studentReport`、`studentPaper` | 答题卡图片、学生报告及试卷相关数据 |
| `status`、`isAbsent`、`scanAbsent` | 考试/记录状态及缺考相关标记 |
| `teacherId`、`gradingSettingId`、`selectPaperType`、`studentRights` | 教师、阅卷设置、选卷类型及用户权限相关字段 |

## 未覆盖范围

- 当前文档记录首页 5 个明确接口路径，以及查分中心 4 个接口路径；首页公告、新闻、指南等有重复请求。
- “作业考查”入口跳转至 404 页面，该子应用内部接口仍未知。
- 抓包还出现一条应用分类 POST 请求路径被采集输出自动脱敏，未据此编造接口地址。
- 写接口（例如新增或删除常用应用）未执行；没有实际抓包结果，不在此文档中列为已验证接口。
