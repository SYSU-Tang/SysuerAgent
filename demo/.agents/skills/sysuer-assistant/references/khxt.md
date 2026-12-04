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
| 查询查分筛选条件 | GET | `/archive/archiving/getFilterList` | 无参数（返回可选学期列表） | 只读 |
| 查询本人考试成绩 | GET | `/archive/archiving/getScoreForSelf` | `itemId=学期筛选值（可选，来自筛选接口 termList[].id，空字符串表示全部）&examType=考试类型筛选值（可选，取值见「考试类型取值」）&searchParam=搜索关键词（可选）&pageSize=每页条数（必填，整数）&currentPage=当前页码（必填，从 1 开始）` | 只读 |

### 考试类型取值

来源为页面配置 `examTypeList`。

| examTypeCode | 含义 |
|---|---|
| 空字符串 | 全部 |
| `terminalExam` | 期末考试 |
| `midtermExam` | 期中考试 |
| `makeupExam` | 补考 |
| `stageExam` | 阶段考试 |
| `otherExam` | 其他 |
| `normalExam` | 平时测验 |
| `postgraduateExam` | 研究生入学考试（初试） |

## 结果解释

查分筛选接口提供可选学期，成绩接口返回分页成绩记录。当前结果为空时，应如实说明未返回记录。