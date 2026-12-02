# 评教业务参考

## 适用范围

学生教学评价（评教）：评价任务列表、任务下被评课程、课程问卷题目与已有作答；评价结果的保存与提交。使用前需确认存在实际执行工具和适用权限。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| 会话 Cookie | 必需 | 服务端会话鉴权依据，经 `/casLogin`（CAS）登录后取得；实测携带登录后全部 Cookie 请求返回 200，评教域 Cookie 为 `INCO`、`JSESSIONID`、`SESSION`，另含 CAS 域 Cookie（`TGC` 等）；单独缺失是否可用未验证 |
| 头 `Content-Type: application/json` | 仅 POST JSON 需要 | 保存与提交接口使用 JSON 请求体 |

最简请求：`https://pjxt.sysu.edu.cn/<路径>` + 登录会话 Cookie（无需 Referer，浏览器 UA）；校外走 WebVPN 主机 `https://pjxt-443.webvpn.sysu.edu.cn`。客户端将 HTTP 403 判定为需校园网或 WebVPN 模式。

## 查询接口

本表路径与参数取自客户端实现的实际请求拼装。第 1 行已实测；其余行未经服务端独立实测。第 4 列为查询串参数，括号内标注含义与来源；「来自任务对象」「来自课程对象」指取自上一级接口响应的对应字段，未确认状态照实保留。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询评价任务列表 | GET | `/personnelEvaluation/listObtainPersonnelEvaluationTasks` | `pageNum=页码（客户端每次拼入，从 1 开始）&pageSize=每页条数（客户端每次拼入，固定值）`（实测返回 200；`result` 为分页对象，含 `total` 总数与 `list` 任务数组；客户端取用任务字段 `rwid` 任务标识、`firstwjid` 首个问卷标识、`pjrdm` 评价人代码） | 只读 |
| 查询任务下被评课程 | GET | `/personnelEvaluation/listEcaluationRalationshipEnriry` | `pjrdm=评价人代码（来自任务对象）&wjid=问卷标识（来自任务对象 firstwjid）&rwid=任务标识（来自任务对象）&pageNum=页码（客户端每次拼入，从 1 开始）&pageSize=每页条数（客户端每次拼入，固定值）`（返回 `result.total` 总数与 `result.list` 课程数组；客户端取用课程字段 `wjid` 问卷标识、`sxz` 属性值、`bpdm` 被评代码、`kcdm` 课程代码、`rwh` 任务号、`lsjgzt` 流程状态、`bpmc` 被评名称） | 只读 |
| 查询问卷题目与已有作答 | GET | `/evaluationPattern/getQuestionnaireTopic` | `rwid=任务标识（来自任务对象）&wjid=问卷标识（来自课程对象）&sxz=属性值（来自课程对象）&pjrdm=评价人代码（来自任务对象）&bpdm=被评代码（来自课程对象）&kcdm=课程代码（来自课程对象）&rwh=任务号（来自课程对象；拼入时除字母数字外均按 UTF-8 百分号编码）&pjzt=评价状态（由课程对象 lsjgzt 映射：lsjgzt 为 2 时取 1，否则取空串）&bpmc=被评名称（来自课程对象）`（返回 `result.assessedObjList` 数组，每项含 `bpdxList` 被评对象数组；被评对象字段 `bprmc` 被评人名称、`wjid` 问卷标识、`wjssrwid` 问卷所属任务标识、`dtjgList` 题目结构数组；题目字段 `tmid` 题目标识、`tmlx` 题目类型、`tgmc` 题目名称、`tmxxlist` 候选项数组、`tmxxda` 已有作答数组） | 只读 |

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 保存或提交评价结果 | POST | `/evaluationPattern/submitSaveEvaluation` | `{"pjidlist":[],"pjjglist":[<被评结果对象，可多项>],"pjzt":"评价方式（2 保存，可反复修改；1 提交，不可更改）"}`；`pjjglist` 按当前问卷的全部被评对象构建，元素取问卷响应的被评对象，去掉 `dtjgList` 后追加 `pjxxlist`，其余字段原样保留；`pjxxlist` 元素：`{"sjly":"数据来源标记（固定取 1）","stlx":"题目类型（取 tmlx）","wjid":"问卷标识（取被评对象 wjid）","wjssrwid":"问卷所属任务标识（取被评对象 wjssrwid）","wjstctid":"题目内容标识（选项题与打分题为空串，文本题取候选项 tmxxid）","wjstid":"题目标识（选项题与打分题取 tmid，文本题取候选项 tmid）","xxdalist":"作答数组（单元素：选项题存候选项 tmxxid，打分题存 0–100 分值字符串，文本题存输入内容）"}`（文本题每个候选项对应一个输入框，报文的 `wjstctid` / `wjstid` / `xxdalist` 以最后一个候选项为准） | 写入；待验证 |

## 结果解释

响应为 JSON，`code` 为字符串 `"200"` 表示成功，业务数据在 `result`；`code` 非 200 视为失败。任务与课程按分页返回（含 `total`、`list`、`pageNum`、`pageSize`、`isFirstPage`、`isLastPage` 等分页字段）。

## 限制

- 三级取数有依赖：任务列表 → 课程列表 → 问卷题目，参数须取自上一级响应字段；客户端对字段缺失的课程沿用旧实现按字面量 `null` 拼接参数。
- 问卷请求的 `pjzt` 由课程对象 `lsjgzt` 映射而来。
