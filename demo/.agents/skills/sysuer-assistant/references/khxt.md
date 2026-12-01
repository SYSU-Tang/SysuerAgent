# 课程考核业务参考

## 适用范围

查询课程考核平台应用入口、通知与新闻、操作指南及查分中心的考试成绩。仅在当前 Agent 有对应实际调用能力时使用。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| Cookie `tlsysSessionId` | 必需（单个即可） | 业务会话直接凭据 |
| Cookie `CASTGC` | 可替代 | 单独携带可经静默 SSO 通过；与上一个二选一 |
| Cookie `JSESSIONID` / `SESSION` | 可省 | 单独携带不足以鉴权 |
| 头 `User-Agent` / `Referer` | 可省 | 缺失仍返回 JSON |

最简请求：仅 `Cookie: tlsysSessionId=<值>`（或仅 `CASTGC`）。未登录时返回 200 的 CAS Loading HTML，判活须看 Content-Type 是否 JSON。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串，表单请求为 form-urlencoded 串；括号内标注含义与必填性，未确认状态照实保留。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询应用分类与应用列表 | POST | `/iplat/bp/application/getAllApplications/v2` | 表单串 `categoryId=应用分类筛选（可选，空值返回全部分类；非空值筛选行为未单独验证）` | 只读 |
| 查询首页权限入口 | GET | `/iplat/bp/application/rightList` | 无参数 | 只读 |
| 查询当前用户应用 | GET | `/iplat/bp/eduadmin/home/getUserAppList` | `appUserStatus=应用状态筛选（必填，具体可选值未确认，取值来自页面配置）` | 只读；筛选值未确认 |
| 查询首页通知或新闻 | GET | `/iplat/bp/administration/getContentList` | `status=内容类型（必填，3 通知公告/4 新闻）&curPage=当前页码（必填，从 1 开始）&pageSize=每页条数（必填，整数）` | 只读 |
| 查询操作指南或常见问题 | GET | `/iplat/bp/guide/problem/queryGuideProblemList` | `type=列表类型（必填，1 操作指南/2 常见问题）` | 只读 |
| 查询查分筛选条件 | GET | `/archive/archiving/getFilterList` | 无参数（返回可选学期列表） | 只读 |
| 查询本人考试成绩 | GET | `/archive/archiving/getScoreForSelf` | `itemId=学期筛选值（可选，来自筛选接口 termList[].id，空字符串表示全部）&examType=考试类型筛选值（可选，页面提供期末/期中/补考/阶段考试/其他，传值枚举未确认）&searchParam=搜索关键词（可选，具体匹配字段未确认）&pageSize=每页条数（必填，整数）&currentPage=当前页码（必填，从 1 开始）` | 只读 |

## 操作接口

未收录已确认可执行的课程考核提交或修改接口。源档案中未执行验证的写接口不能视为可用能力。

## 结果解释

应用接口返回应用分类、入口或当前用户关联应用；首页内容接口按通知或新闻类型返回分页列表；查分筛选接口提供可选学期，成绩接口返回分页成绩记录。当前结果为空时，应如实说明未返回记录。

## 限制

成绩接口中的考试类型枚举及关键词匹配字段未确认。应用目录不等同课程考核详情。只使用实际可调用且有权限的接口，不推断缺失参数或无记录的办理能力。