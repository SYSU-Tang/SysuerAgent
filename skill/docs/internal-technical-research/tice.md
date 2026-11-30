# 体测平台移动端接口参考（浏览器实测）

目标站点：`https://tice.sysu.edu.cn/m`。采集日期：2026-11-29。使用已登录浏览器，只查看页面和客户端脚本；没有提交免测申请、上传/删除附件或调用其他写接口。

## 证据范围

- 页面导航入口和详情页共观察到 7 条 GET 路由，响应均为 `200 text/html`。这是服务端渲染页面，不是带 `code/message/data` 包装的 JSON API。
- 已查看的首页、体测、游泳、免测、课外积分页面加载期间未观察到 XHR/Fetch JSON 请求。页面数据由 HTML 响应直接呈现。
- 免测页面脚本还定义了申请保存、附件查询、附件上传/删除和附件下载接口。它们没有在本次会话中执行；下文根据页面脚本记录字段和回调约定，不能视为已实测的服务端响应。
- 为保护个人信息，示例不包含真实姓名、学号、成绩、UUID、Cookie 或认证头。

## 登录与认证

体测目标的登录配置位于 `sysu_assistant/targets/tice.py`，由 `get_target("tice")` 构造 `TiceAdapter`。

| 模式 | CAS 服务入口 |
| --- | --- |
| 校园网直连 | `https://tice.sysu.edu.cn/caslogin` |
| WebVPN | `https://tice-443.webvpn.sysu.edu.cn/caslogin` |

`TiceAdapter` 继承通用 `CampusAdapter`：登录由中大 CAS 完成，认证器将 `service_url` 交给 CAS 后跟随回跳。体测目标没有独立 Token 交换；`collect_token()` 返回 `None`，后续使用目标站与 CAS 会话 Cookie。移动端未登录访问 `/m` 会先到站点 `/login`，页面再跳转 `/caslogin`。学生与教师使用 NetID 登录；此适配器不处理社团或学院的本地账号密码登录。

文档不保存认证 Cookie、令牌或个人信息。已观察页面路由返回 HTML，不应假设它们返回 JSON 或套用教务系统的统一 JSON 错误码。写接口的参数仅从客户端代码提取，未实际提交；真实服务端状态码和响应样例尚未验证。

## 1. 首页与导航

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/m` | `200 text/html` | 无。页面列出体测查询、游泳项目、游泳免测、课外积分入口。 |

示例：`GET https://tice.sysu.edu.cn/m`，浏览器收到 HTML 页面。

## 2. 体测成绩

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/m/tice` | `200 text/html` | 无。返回学生体测结果概览和学年链接。 |
| `GET` | `/m/tice/xueqi` | `200 text/html` | 查询参数 `years`：学年，格式如 `2024-2025`。页面字段标签包括学年、身高、BMI、肺活量、50米跑、立定跳远、引体向上、坐位体前屈、总分。 |

示例：`GET https://tice.sysu.edu.cn/m/tice/xueqi?years=2024-2025`

响应为 HTML，不存在已观察到的 JSON 字段键。页面展示的上述字段是可见标签，不应当作 JSON schema。

| 页面字段 | 含义 |
| --- | --- |
| `学年` | 本次体测成绩所属学年 |
| `身高` | 学生身高测量结果；单位未从页面定义确认 |
| `BMI` | 体重指数 |
| `肺活量` | 肺活量测试结果 |
| `50米跑` | 50 米跑测试结果 |
| `立定跳远` | 立定跳远测试结果 |
| `引体向上` | 引体向上测试结果 |
| `坐位体前屈` | 坐位体前屈测试结果 |
| `总分` | 该学年的体测综合成绩

## 3. 游泳项目

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/m/tice/studentSwim` | `200 text/html` | 无。页面展示学生游泳项目及是否达标状态。 |

示例：`GET https://tice.sysu.edu.cn/m/tice/studentSwim`

响应为 HTML；本次没有观察到独立 JSON 响应。

## 4. 游泳免测与附件

### 4.1 页面和申请保存

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/m/tice/studentSwimExclude` | `200 text/html` | 无。返回免测申请表。页面字段名：`uuid`、`student.uuid`、`isSubmit`、`studentCode`、`name`、`sex`、`campus`、`college`、`contract`、`reason`、`bstatus`、`bsuggest`。 |
| `POST` | `/sports/swimexclude/saveStudent` | 客户端脚本可见；未执行 | 表单序列化数据（jQuery `.serialize()`，默认 `application/x-www-form-urlencoded`）。字段见下表。 |

申请字段含义（按页面标签和字段名）：

| 字段 | 含义 |
| --- | --- |
| `uuid` | 申请记录 UUID；新建或已有记录标识，具体是否为空取决于申请状态 |
| `student.uuid` | 学生记录 UUID |
| `isSubmit` | 页面提交标志；具体取值约定未从服务端验证 |
| `studentCode` | 学号 |
| `name` | 姓名 |
| `sex` | 性别 |
| `campus` | 所在校区 |
| `college` | 学院 |
| `contract` | 联系方式 |
| `reason` | 申请原因 |
| `bstatus` | 审批状态字段 |
| `bsuggest` | 审批意见字段 |

申请保存请求示例（字段值为占位符；本次未发送）：

```http
POST /sports/swimexclude/saveStudent
Content-Type: application/x-www-form-urlencoded

uuid=<申请UUID>&student.uuid=<学生UUID>&isSubmit=<提交标志>&studentCode=<学号>&name=<姓名>&sex=<性别>&campus=<校区>&college=<学院>&contract=<联系方式>&reason=<申请原因>&bstatus=<状态>&bsuggest=<审批意见>
```

前端成功分支读取 `success`，并使用 `records[0].uuid` 作为申请 UUID；失败分支显示 `msg`。以下仅是由客户端使用方式概括的响应结构，不是实测响应：

```json
{
  "success": true,
  "records": [{ "uuid": "<申请UUID>" }],
  "msg": null
}
```

### 4.2 附件列表

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET`（jQuery 默认） | `/frame/attachment/query` | 脚本定义可见；本次页面未触发 | 查询参数：`search_EQ_entityType=SwimExclude`、`search_EQ_entityUuid=<申请UUID>`、`orderby=createtime@desc`。页面仅在申请 UUID 存在时调用。 |

示例（UUID 脱敏占位）：`GET https://tice.sysu.edu.cn/frame/attachment/query?search_EQ_entityType=SwimExclude&search_EQ_entityUuid=<申请UUID>&orderby=createtime%40desc`

前端读取响应 `records` 数组，并用于显示附件名、文件大小、上传时间；代码访问的附件字段为 `uuid`、`fileName`、`fileSize`、`uploadDate`。以下为字段形状示例，不是实测响应：

```json
{
  "records": [
    {
      "uuid": "<附件UUID>",
      "fileName": "<文件名>",
      "fileSize": "<文件大小>",
      "uploadDate": "<上传时间>"
    }
  ]
}
```

### 4.3 附件上传和删除

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `POST` | `/frame/attachment/addAndDelFiles` | 客户端脚本可见；未执行 | `multipart/form-data`：`entityUuid`、`entityType`、`attachment[]`、`deleteFiles[]`。`entityType` 在免测页为 `SwimExclude`；`attachment[]` 是待上传文件，`deleteFiles[]` 是待删除附件 UUID。 |

前端成功分支读取 `success` 与 `msg`。字段形状示例（未实测）：

```json
{ "success": true, "msg": null }
```

### 4.4 附件下载

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `POST` | `/frame/attachment/xiazai` | 客户端脚本可见；未执行 | 表单字段 `pk=<附件UUID>`；页面通过新标签下载文件。响应内容类型、状态码和文件格式未验证。 |

## 5. 课外积分

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/m/kwjfList` | `200 text/html` | 无。页面提供学年、学期积分链接。 |
| `GET` | `/m/kwjfDetail` | `200 text/html` | `years`：学年；`semester`：学期，页面链接使用 `1` 或 `2`。详情页可见字段标签包括学年、活动名称、参加活动、获奖途径。 |

示例：`GET https://tice.sysu.edu.cn/m/kwjfDetail?years=2024-2025&semester=1`

响应为 HTML 页面。浏览器没有观察到该页面在加载时另发 JSON XHR/Fetch 请求。

| 页面字段 | 含义 |
| --- | --- |
| `学年` | 积分记录所属学年 |
| `活动名称` | 课外活动名称 |
| `参加活动` | 参加活动信息 |
| `获奖途径` | 获奖或积分认定途径 |

## 6. 错误码与未验证项

- 本次观察到的页面 GET 均返回 HTTP 200；没有采集到可供归纳的业务错误码。
- 申请保存、附件上传/删除、附件查询和附件下载均依据客户端页面脚本记录；写操作和带附件请求未执行，因此服务端状态码、错误响应、完整响应 schema 与下载内容仍待验证。
- `isSubmit` 的具体值、`bstatus` 的可写性及 `contract` 的底层业务格式未能从当前可见页面确认。
- 本文覆盖当前移动端菜单及其可见详情/申请页面；不声称覆盖桌面端或未从菜单进入的管理功能。
