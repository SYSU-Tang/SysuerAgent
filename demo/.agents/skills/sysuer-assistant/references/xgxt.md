# 学工业务参考

## 适用范围

查询学生本人学工门户待办、申请、消息，以及各服务子系统（奖学金、助学金、勤工助学、宿舍、减免学费、困难认定、贷款、绿色通道、第二课堂、假期管理、谈心谈话预约等）中经实测确认的本人查询接口。学工来源包含大量不同角色路由，本参考只列出能够对应学生本人查询的部分；目录不能替代当前 Agent 的实际工具与授权。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| Cookie `access_token` | 必需 | 学工鉴权唯一依据 |
| Cookie `access_token_Refresh` | 可省 | 缺失仍 200 |
| 头 `User-Agent` / `Referer` | 可省 | 缺失仍 200 |

最简请求：仅 `Cookie: access_token=<值>`。成功判据 `code==200`。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串；括号内标注含义与必填性。以下参数均经实际调用验证；未验证的筛选参数不得编造。分页接口统一使用 `pageNum`（从 1 起）与 `pageSize`，不是 `page`/`size`。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询本人申请记录分页（我的办理） | GET | `/api/sm-sy/business/apply-page` | `pageNum=页码（必填，从1起）&pageSize=每页数量（必填）` | 只读；本人门户范围 |
| 查询本人申请记录列表 | GET | `/api/sm-sy/business/apply` | `size=返回条数（必填）` | 只读；本人门户范围 |
| 查询审核事项分页 | GET | `/api/sm-sy/business/audit-page` | `pageNum=页码（必填）&pageSize=每页数量（必填）` | 只读；学生账号实测返回 401 未授权，仅审核角色可用 |
| 查询待办分页（可办理） | GET | `/api/sm-sy/business/todo-page` | `pageNum=页码（必填，从1起）&pageSize=每页数量（必填）` | 只读；本人门户范围 |
| 查询待办列表 | GET | `/api/sm-sy/business/todo` | `size=返回条数（必填）` | 只读；本人门户范围 |
| 查询学工门户消息分页 | GET | `/api/sm-sy/syxx` | `pageNum=页码（必填）&pageSize=每页数量（必填）&xxlx=消息类型（可选：1=系统通知，2=工作消息；缺省返回混合）` | 只读；本人门户范围 |
| 查询可见业务模块入口 | GET | `/api/sm-sy/ywmk/show` | `ywmkmc=模块名称搜索词（可空）&type=3（门户首页实测固定值）&bqIds=标签ID筛选（可空）&zcsb=pc（设备类型）` | 只读 |
| 查询业务模块标签分组 | GET | `/api/sm-sy/ywmk/show/ywbq` | `type=all（实测固定值）&zcsb=pc（设备类型）` | 只读 |
| 查询当前登录用户信息 | GET | `/api/sm-sso/authority/users/current` | 无参数 | 只读；含个人资料，仅在必要时最小化使用 |
| 下载门户附件/图标 | GET | `/api/docrepo/download` | `attachmentId=附件ID（必填；来自列表项 iconId 或消息附件字段）` | 只读；返回文件流 |
| 查询本人奖学金申请进度 | GET | `/api/sm-jxj/apply/progress` | `sqid=申请ID（必填，服务端校验；取自本人申请记录，不得使用他人 ID）` | 只读；本人业务 |
| 查询本人奖学金申请详情 | GET | `/api/sm-jxj/apply/student/details` | `sqid=申请ID（必填，服务端校验；取自本人申请记录）` | 只读；本人业务 |

## 各服务子系统查询接口

以下接口均来自对应服务页的实际请求记录，关键接口经调用验证。路径为完整路径：多数子系统带服务前缀（如 `/jxj/api/...`），请求发往对应域名；`freshman.sysu.edu.cn` 下的服务需先经其 SSO 登录。未标域名的默认 `xgxt.sysu.edu.cn`。各子系统均有自己的 `/〈前缀〉/api/sm-sso/authority/users/current` 会话接口，不重复列出。通用下拉选项接口返回 `data:[{value,label}]`。

### 奖学金（/jxj，一年级奖学金 /ynjjxj 同构）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询可申请学年列表 | GET | `/jxj/api/sm-jxj/apply/hjxn/drop` | 无参数 | 只读 |
| 查询评定条件（奖学金类别）列表 | GET | `/jxj/api/sm-jxj/apply/pdtj/drop` | `xn=学年（必填，如 2025-2026，取自 hjxn/drop）` | 只读；返回国家/学校/捐赠奖学金类别 |
| 查询学年奖学金办理卡片列表 | GET | `/jxj/api/sm-jxj/apply/view/work` | `xn=学年（必填）&jxlxm=奖学金类别码（可空；1=国家，2=学校，3=捐赠）` | 只读；含 jxmc、kssj/jssj、sqid（已申请时非空） |
| 查询本人申请进度 | GET | `/jxj/api/sm-jxj/apply/progress` | `sqid=申请ID（必填）` | 只读；本人业务 |
| 查询本人申请详情 | GET | `/jxj/api/sm-jxj/apply/student/details` | `sqid=申请ID（必填）` | 只读；本人业务 |

一年级奖学金将路径中 `jxj` 换为 `ynjjxj`、`sm-jxj` 换为 `sm-ynjjxj`，其余同构（hjxn/drop、pdtj/drop、view/work 均实测）。

### 助学金（/zxj）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询评定学年列表 | GET | `/zxj/api/sm-zxj/national/apply/gjzxjpdxn/drop` | 无参数 | 只读 |
| 查询学年助学金办理卡片 | GET | `/zxj/api/sm-zxj/national/apply/work/card` | `gjzxjpdxn=评定学年（必填，如 2026-2027）` | 只读；含 gjzxjsqId（本人申请ID）、gjzxjspzt（审批状态码）、办理窗口 |

### 勤工助学（/qgzx）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询岗位招聘分页 | GET | `/qgzx/api/sm-qgzx/gwsq` | `pageNum=页码（必填）&pageSize=每页数量（必填）&qgzxnd=年度（实测页面携带，如 2026）` | 只读；含岗位名、类型、校区、招聘窗口、state |
| 查询岗位详情 | GET | `/qgzx/api/sm-qgzx/qgzxgw/get` | `qgzxgwId=岗位ID（必填，取自列表或待办 pcUrl）` | 只读；含职责、要求、薪酬、联系人 |
| 查询校区选项 | GET | `/qgzx/api/sm-qgzx/gwsq/xylist/get` | 无参数 | 只读 |
| 查询岗位类型选项 | GET | `/qgzx/api/sm-qgzx/gwsq/gwlxlist/get` | 无参数 | 只读 |
| 查询年度选项 | GET | `/qgzx/api/sm-qgzx/gwsq/ndlist/get` | 无参数 | 只读 |
| 查询本人学生简历 | GET | `/qgzx/api/sm-qgzx/xsjl/get` | 无参数 | 只读；含个人资料，最小化使用 |

注意：`/qgzx/api/sm-qgzx/gwsq/page/get` 与 `xsgw/page/get` 学生账号实测 401，属管理端路由，不得使用。

### 宿舍管理（/ssgl）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询本人住宿信息与缴费记录 | GET | `/ssgl/api/sm-ssgl/stu-info` | 无参数 | 只读；含 stayRecordList（学年/校区/楼栋/房间/床位）与 stayChargeRecordList（应缴/实缴/欠费），含个人资料 |

### 减免学费（/xfjm）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询可选学年 | GET | `/xfjm/api/sm-xfjm/report/work/xn` | 无参数 | 只读 |
| 查询学年减免学费办理列表 | GET | `/xfjm/api/sm-xfjm/report/work` | `xn=学年（必填）` | 只读；含规则名、开放窗口、kfzt、本人认定等级、xfjmsqId |

### 家庭经济困难学生认定（freshman.sysu.edu.cn/jkxs）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询本人认定办理状态 | GET | `/jkxs/api/sm-jkxs/rdsh/student/work` | 无参数 | 只读；data 可为 null（无进行中批次），非空时含 shzt/rdsj/kssj/jssj |

### 国家助学贷款（/zxdk）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询贷款规则卡片（含本人申请状态） | GET | `/zxdk/api/sm-zxdk/sq/gzkp` | 无参数 | 只读；含 zxdksqId、lcspzt、办理窗口、stage |

### 绿色通道（freshman.sysu.edu.cn/lstd）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询本人缓交办理列表 | GET | `/lstd/api/sm-lstd/student/view/work` | 无参数 | 只读；实测当前账号 data=[] |

### 临时困难补助（freshman.sysu.edu.cn/knbz）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询临困补助办理信息 | GET | `/knbz/api/sm-knbz/student/lsknbz/handle-information` | 无参数 | 只读；含 knbzspzt、knbzsqId、knbzgzId |
| 查询本人家庭信息 | GET | `/knbz/api/sm-knbz/student/family/information` | 无参数 | 只读；含家庭隐私，最小化使用 |
| 查询本人补助申请信息 | GET | `/knbz/api/sm-knbz/student/information` | `knbzgzId=规则ID（必填，取自 handle-information）` | 只读；含个人资料 |

### 第二课堂（/xshdgl）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询本人成绩/学时列表 | GET | `/xshdgl/api/sm-xshdgl/grade-stu/list` | 参数未确认（实测无参可调，当前账号 data=[]） | 只读 |
| 查询本人活动报名状态列表 | GET | `/xshdgl/api/sm-xshdgl/stu/list/status` | 参数未确认（实测无参可调，data=[]） | 只读 |
| 查询本人活动列表 | GET | `/xshdgl/api/sm-xshdgl/stu/list` | 参数未确认（实测无参可调，data=[]） | 只读 |

### 假期学生管理（/jjrlfx，长假离校返校）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询可选学年 | GET | `/jjrlfx/api/sm-jjrlfx/student/school-year` | 无参数 | 只读 |
| 查询学年假期办理列表 | GET | `/jjrlfx/api/sm-jjrlfx/student/work-list` | `blxn=办理学年（必填）` | 只读；含节假日名、离校/返校登记窗口与是否已登记 |

### 辅导员谈心谈话预约（/fdytxthyy）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询校区选项 | GET | `/fdytxthyy/api/sm-fdytxthyy/student/campus` | 无参数 | 只读 |
| 查询学年选项 | GET | `/fdytxthyy/api/sm-fdytxthyy/watch-duty/school-year/option` | 无参数 | 只读 |
| 查询谈话模块选项 | GET | `/fdytxthyy/api/sm-fdytxthyy/student/communicate-module/option` | 无参数 | 只读 |
| 查询月份选项 | GET | `/fdytxthyy/api/sm-fdytxthyy/watch-duty/month/option` | `campus=校区码（必填）&date=月份（必填，YYYY-MM）&schoolYear=学年（必填）` | 只读 |
| 查询值班排班卡片 | GET | `/fdytxthyy/api/sm-fdytxthyy/student/shift-card` | `campus=校区码（必填）&date=月份（必填）&schoolYear=学年（必填）&month=月份（必填，实测与 date 同值）` | 只读 |

### 学生基本信息（/xsxx）

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询本人信息字段定义与值 | GET | `/xsxx/api/sm-xsxx/info/student/view` | 无参数 | 只读；返回字段分组定义（含姓名/学号等个人资料），最小化使用 |
| 查询码表选项 | GET | `/xsxx/api/sm-xsxx/info/option` | `sign=码表编号（必填，如 1075；含义未逐一确认）` | 只读 |

### 其他服务

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询服兵役资助办理列表（xgxw.sysu.edu.cn，无前缀） | GET | `/api/sm-dkdc/conscription/compensation/apply/works` | 无参数 | 只读；含 name/year/startTime/endTime/stage/applyList |
| 查询本人博士后进站申请（xgxw.sysu.edu.cn/bshjz） | GET | `/bshjz/api/sm-bshjz/bshjzsq/applyDetail` | 无参数 | 只读；非博士后身份时申请字段为空 |
| 查询子系统操作手册列表 | GET | `/〈前缀〉/api/sm-xtgl/manual/list` | `module=模块名（必填，模块码或中文名，如 jxj、勤工助学）` | 只读；各子系统通用 |

晚点名（/wdm）学生页重定向到教师路由模板（`:id` 未解析），未抓到可用学生接口；就业信息网（career.sysu.edu.cn）为传统服务端渲染页面，未发现 JSON 查询接口；两者不列为支持。

## 操作接口

源档案列有个人信息修改、申请提交、审批及其他子系统写入路径，但角色或必要参数不明确，未列为学生可用操作。不得将这些路径当作可调用能力。

## 结果解释

门户接口有两种响应包裹：`sm-sy`/`sm-jxj` 业务接口返回 `{code, message, data}`（成功 code=200）；`sm-sso` 鉴权接口返回 `{meta:{success, statusCode, message}, data}`。分页接口的 `data` 为 `{pageNum, pageSize, total, pageCount, list}`；`apply`/`todo` 列表接口的 `data` 直接为数组。列表项通用字段：`id`、`title`（事务名称）、`businessName`（业务模块名）、`startTime`/`endTime`（办理窗口）、`status`（事务状态，如“进行中/已结束”）、`auditStatus`（本人审核状态，如“审核中/审核通过”，待办类为 null）、`applyTime`（本人提交时间）、`pcUrl`/`mobileUrl`（子系统详情页链接）、`iconId`（图标附件 ID）。奖学金接口的 `sqid` 可从 `apply-page` 中 `businessName=奖学金` 的记录 `id` 获得。只摘要呈现用户所问的状态、事项和时间，不扩展披露个人资料。

## 限制

学工接口来源包含学生、教师、管理员及其他服务角色，不能从路径或 HTTP 方法推断学生权限；实测已发现同名相似路径存在管理端 401 的情况（如 audit-page、qgzx 的 page/get）。各服务子系统的写操作（提交申请、修改信息等）未验证角色与参数，不列为学生可用操作。第二课堂列表类接口的筛选参数、xsxx 码表 sign 含义、未拓到的详情页接口均未确认，不得编造。