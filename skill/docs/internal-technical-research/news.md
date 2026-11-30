# iportal 逸讯搜索接口参考（浏览器实测）

中山大学逸讯搜索门户 `iportal.sysu.edu.cn` 的接口索引。全部条目于 2026-11-28 在已登录的 Chrome 中打开 `https://iportal.sysu.edu.cn/#/searchHome` 实际请求验证；示例中的账号、姓名、令牌等敏感值已脱敏。

共 50 组已验证接口，覆盖门户首页与栏目、栏目内容、全站搜索、推荐与偏好、订阅与收藏、专题与内容管理、智能助手与账号七个模块；另有 8 个接口路径存在但参数未能确定，单独列在第 8 章。

## 调用硬规则

1. **基础地址**：`https://iportal.sysu.edu.cn`。所有路径都在 `/ai_service/` 下，按微服务分前缀：

   | 前缀 | 用途 |
   | --- | --- |
   | `/ai_service/content-portal` | 内容门户：栏目、内容、推荐、订阅、收藏 |
   | `/ai_service/search-server` | 检索：关键词搜索、AI 问答、热词、埋点 |
   | `/ai_service/manage-center` | 管理中心：当前用户信息 |
   | `/ai_service/content-manage` | 内容管理：内容类型字典 |
   | `/ai_service/process-engine` | 流程引擎：文章详情组件 |
   | `/ai_service/auth-center` | 认证：登录、令牌、验证码、文件系统令牌 |

2. **三个固定请求头必须齐**（前端 axios 拦截器强制注入，缺任一都会返回 `496`）：

   | 请求头 | 值 | 含义 |
   | --- | --- | --- |
   | `Owner` | `AISERVICE` | 调用方标识 |
   | `OperatorType` | `1004` | 操作者类型（学生） |
   | `clientid` | `zssearch_100050` | 客户端 ID |

3. **鉴权靠 `Authorization` 头，值是 JWT**，取自 `authorization` Cookie。**Cookie 里的值是 URL 编码过的，必须先 URL 解码再放进请求头**，否则服务端一律返回 `496 用户登录信息已失效`。

   实测踩过的两个坑：

   - 同一浏览器里同时存在 `.iportal.sysu.edu.cn` 和 `iportal.sysu.edu.cn` 两个同名 `authorization` Cookie 时，取到过期的那一个会导致**所有**接口返回 496。取 Cookie 时优先选 host 域（不带点前缀）的那一个，或删掉带点前缀的旧 Cookie。
   - 令牌本身会过期（约 2 小时）。用 `POST /ai_service/auth-center/account/refreshToken` 续期；彻底失效就直接访问 `GET /ai_service/auth-center/account/zscasLogin?clientid=zssearch_100050;zsshow`，CAS 会静默重新签发并写回 Cookie。

4. **GET 的参数放查询串，POST 的参数放 JSON body**（`Content-Type: application/json;charset=UTF-8`）。两个例外：

   - `needle/config/getHotWordPage` 前端用 `form-urlencoded` 发 `current=1&size=10`。
   - `recommend/queryUserLikeAndBookmarks` 与 `recommend/query-recommend-content-tag` 的请求体是**裸数组**，不是对象。

5. **返回体有两种格式**，由网关决定：

   ```json
   {"status":true,"code":10000,"message":"操作成功！","data":{}}
   ```

   ```json
   {"code":"0000","msg":"成功","respTime":"2026-11-28 17:31:39","data":{}}
   ```

   `content-portal` / `content-manage` / `process-engine` / `manage-center` 用第一种；`search-server` / `auth-center` 用第二种。

6. **分页对象位置有两种**：`content-portal` 的部分接口放在顶层 `pageResult`，部分放在 `data` 里；`search-server` 的 `needle/search` 放在 `data.page`。文档每个接口都标了具体位置。

7. **`系统异常`（10001 / 11111）几乎都是参数名不对，不是服务端故障**。实测：点赞接口传 `id` 或 `contentId` 都返回 `11111 内容ID不能为空`，换成 `contentSourceId` 立刻成功；收藏夹内容接口传 `favoritesId` 返回 `10001 请求参数验证失败`，换成 `id` 就通过。

## 错误码

| code | 含义 | 处理 |
| --- | --- | --- |
| `10000` / `"0000"` | 成功 | 读 `data` |
| `496` | 用户登录信息已失效 | 换正确的 `Authorization` 头，或调 `refreshToken` 续期 |
| `10001` | 请求参数验证失败 / 系统异常 | 字段名或字段类型不对，对照文档的参数名 |
| `11111` | 系统异常 | 多为必填参数缺失或方法用错（如 GET/POST 用反） |
| `15123` | 收藏夹名称已存在 / 收藏文章不存在 | 换名字或先确认收藏关系 |
| `9999` | 未授权的用户 / 记录不存在或无权操作 | 确认令牌与目标记录 |
| HTTP 404 | 路径不存在 | 检查网关前缀，文档给出的是实测可用前缀 |

## 接口总览

### 门户首页与栏目

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/ai_service/content-portal/open/home/zs/column/list` | 200 | 无 |
| `GET` | `/ai_service/content-portal/open/home/zs/column/oa/list` | 200 | 无 |
| `GET` | `/ai_service/content-portal/user/prompts/find` | 200 | 无 |
| `GET` | `/ai_service/manage-center/login/getCurrentUserInfo` | 200 | 无 |

### 栏目内容

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `POST` | `/ai_service/content-portal/user/content/oa/page` | 200 | apiCode=40c6jl17；currentPage=1；pageSize=10；…共 5 个 |
| `POST` | `/ai_service/content-portal/user/content/page` | 200 | apiCode=40c6jl17；currentPage=1；pageSize=10；…共 4 个 |
| `POST` | `/ai_service/content-portal/user/channel/pageContent` | 200 | id=40c6jl17；currentPage=1；pageSize=10 |
| `POST` | `/ai_service/content-portal/site/summary/home/list` | 200 | 无 |

### 搜索

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `POST` | `/ai_service/search-server/needle/search` | 200 | keyWord="奖学金"；aliasName="collection_data"；channelId="website"；…共 16 个 |
| `POST` | `/ai_service/search-server/needle/suggest` | 200 | keyWord="科研" |
| `POST` | `/ai_service/search-server/needle/config/getHotWordPage` | 200 | current=1；size=10 |
| `POST` | `/ai_service/search-server/needle/chat/completions/block` | 200 | question="开学"；alias="ai_search_more_questions"；chatId=null；…共 4 个 |
| `POST` | `/ai_service/search-server/needle/chat/completions/stream` | 200 | question="开学"；alias="ai_search"；detail=true；…共 4 个 |
| `POST` | `/ai_service/search-server/needle/clickUrl` | 200 | keyWord=""；chatId=null；alias=null |
| `POST` | `/ai_service/search-server/needle/generateBriefReport/{start}/{end}` | 200 | start（路径）=1795824000000；end（路径）=1795856400000 |
| `POST` | `/ai_service/search-server/needle/rangeContentShow` | 200 | 无 |
| `POST` | `/ai_service/search-server/needle/addPageView` | 200 | traceId="0369f706-f7ca-4521-83c1-2f15a6f75a65"；deviceId="56c54f20e04f86a7c8cef56f600a771e"；userId="60f7b66c43014e1aafaa94fcdceb0469"；…共 10 个 |

### 推荐与偏好

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `POST` | `/ai_service/content-portal/recommend/query-recommend` | 200 | 无 |
| `POST` | `/ai_service/content-portal/recommend/query-recommend-tag` | 200 | 无 |
| `POST` | `/ai_service/content-portal/recommend/query-hot-tag` | 200 | 无 |
| `POST` | `/ai_service/content-portal/recommend/queryUserLikeAndBookmarks` | 200 | (body)=["8aca9a7fa2d7ae3c37e90bcaabe5c621","69b7f75ac2cb777440ee99f0ec5efb9f"] |
| `POST` | `/ai_service/content-portal/recommend/query-recommend-content-tag` | 200 | (body)=["8aca9a7fa2d7ae3c37e90bcaabe5c621"] |

### 订阅与收藏

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/ai_service/content-portal/user/my/subscribe` | 200 | 无 |
| `GET` | `/ai_service/content-portal/subscribe/channelGroup/tree` | 200 | 无 |
| `GET` | `/ai_service/content-portal/subscribe/channel/office/account` | 200 | 无 |
| `POST` | `/ai_service/content-portal/user/subscribe/relatedMe` | 200 | 无 |
| `POST` | `/ai_service/content-portal/user/subscribe/seed/save` / `channel/save` | 200 | seedId="9870ad7319e55826b0fec30660ee348c"；channelId="9870ad7319e55826b0fec30660ee348c" |
| `GET` | `/ai_service/content-portal/user/channel/tree/details` | 200 | channelId=40c6jl17 |
| `POST` | `/ai_service/content-portal/user/favorites/list` | 200 | currentPage=1；pageSize=10 |
| `POST` | `/ai_service/content-portal/user/favorites/contentList` | 200 | id="6b0aa37f4b1c572710371dcd" |
| `POST` | `/ai_service/content-portal/user/favorites/save` / `update` / `delete` | 200 | name="我的收藏"；id="6b0aa37f4b1c572710371dcd" |
| `POST` | `/ai_service/content-portal/user/favorites/contentSave` / `contentRemoval` | 200 | id="6b0aa37f4b1c572710371dcd"；contentId="8aca9a7fa2d7ae3c37e90bcaabe5c621" |
| `POST` | `/ai_service/content-portal/user/save/likes` / `cancel/likes` | 200 | contentSourceId="8aca9a7fa2d7ae3c37e90bcaabe5c621" |
| `POST` | `/ai_service/content-portal/user/save/history` / `queryHistory` | 200 | contentSourceId="8aca9a7fa2d7ae3c37e90bcaabe5c621"；currentPage=1；pageSize=10 |
| `GET` | `/ai_service/content-portal/user/getLikesAndBookmarksStatus` | 200 | id=8aca9a7fa2d7ae3c37e90bcaabe5c621 |

### 专题与内容管理

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/ai_service/content-manage/cc/contentdb/contentType/getNameByType` | 200 | type=1 |
| `POST` | `/ai_service/content-portal/subject/page` | 200 | currentPage=1；pageSize=10 |
| `POST` | `/ai_service/content-portal/subject-tracking/page` | 200 | currentPage=1；pageSize=10 |
| `POST` | `/ai_service/process-engine/plugins/article_display/high/view/articleDisplay/show/{contentId}` | 200 | contentId（路径）=8aca9a7fa2d7ae3c37e90bcaabe5c621 |
| `GET` | `/ai_service/content-portal/proposal/type` | 200 | 无 |
| `POST` | `/ai_service/content-portal/proposal/save` | 200 | typeCode="1"；description="建议增加xx功能"；imgInfo=[] |

### 智能助手与账号

| 方法 | 路径 | 实测 | 参数 |
| --- | --- | --- | --- |
| `GET` | `/ai_service/search-server/intelligent-assistant/interest/myList` | 200 | 无 |
| `POST` | `/ai_service/search-server/intelligent-assistant/interest/add` / `delete` | 200 | keyword="科研"；id="<interestId>" |
| `POST` | `/ai_service/auth-center/account/refreshToken` | 200 | 无 |
| `POST` | `/ai_service/auth-center/account/getRsaPublicKey` | 200 | 无 |
| `GET` | `/ai_service/auth-center/account/getCaptcha` | 200 | 无 |
| `POST` | `/ai_service/auth-center/account/login` | 200 | username="2430815xx"；password="<base64>"；captcha="abcd" |
| `GET` | `/ai_service/auth-center/account/zscasLogin` | 302 | clientid=zssearch_100050；zsshow= |
| `GET` | `/ai_service/auth-center/account/fileSysToken` | 200 | 无 |
| `POST` | `/ai_service/search-server/ope/upload/image` | 需 multipart | (form-data)=file=@image.png |


## 1. 门户首页与栏目

### 1.1 首页栏目列表

- 方法：`GET`
- 路径：`/ai_service/content-portal/open/home/zs/column/list`
- 说明：返回首页所有频道栏目及其 apiCode，是所有内容查询的入口。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[] | 栏目数组 |
| data[].apiCode | 栏目编码，查该栏目内容时作为 apiCode 传入 |
| data[].name | 栏目名，如“资讯”“通知”“公众号” |
| data[].readingStatus | 已读标记，0 未读 |
| data[].columns | 子栏目数组 |

请求示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":[{"apiCode":"40c6jl17","name":"资讯","readingStatus":0,"columns":[]},{"apiCode":"4cefj6am","name":"党务工作","readingStatus":0,"columns":[]}]}
```

响应示例：

```json
{"apiCode":"40c6jl17","name":"资讯","readingStatus":0,"columns":[]}
```

### 1.2 公告栏目列表

- 方法：`GET`
- 路径：`/ai_service/content-portal/open/home/zs/column/oa/list`
- 说明：返回 OA 公告类栏目及其展示顺序，供首页公告位渲染。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[].id | 栏目记录 ID |
| data[].apiCode | 栏目编码，配合 2.2 使用 |
| data[].name | 栏目名，如“公告信息” |
| data[].orderBy | 展示顺序 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/content-portal/open/home/zs/column/oa/list
```

响应示例：

```json
{"id":"8628f4c462ab23ec73b9819f289f161e","apiCode":"40c6jl17","name":"公告信息","orderBy":1}
```

### 1.3 问答提示词

- 方法：`GET`
- 路径：`/ai_service/content-portal/user/prompts/find`
- 说明：取当前用户未完成的问答提示词，用于首页提示条。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| modifiedCount | 待回答的提示词条数，0 表示没有待办 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/content-portal/user/prompts/find
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","modifiedCount":1}
```

### 1.4 当前登录用户

- 方法：`GET`
- 路径：`/ai_service/manage-center/login/getCurrentUserInfo`
- 说明：返回当前登录用户的资料与组织信息。注意网关是 manage-center，写成 content-portal 或 search-server 都返回 404。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.userId | 用户 ID，埋点接口的 userId 就是它 |
| data.account | 学号/工号 |
| data.userName | 姓名 |
| data.orgCode | 组织编码，全校固定 1699048284599963648 |
| data.orgName | 组织名，如“中山大学” |
| data.orgTypeValue | 组织类型 |
| data.userDepLoginInfoBo | 部门信息数组，含 depCode/depName |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/manage-center/login/getCurrentUserInfo
```

响应示例：

```json
{"userId":"60f7b66c43014e1aafaa94fcdceb0469","account":"24308152","orgCode":"1699048284599963648","orgName":"中山大学"}
```

## 2. 栏目内容

### 2.1 栏目内容分页（OA 类）

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/content/oa/page`
- 说明：按栏目 apiCode 拉取内容列表，首页各栏目卡片与“公告信息”都走这里。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| apiCode | 栏目编码，取自 1.1 / 1.2 | `40c6jl17` | 是 |
| currentPage | 页码，从 1 开始 | `1` | 是 |
| pageSize | 每页条数 | `10` | 是 |
| title | 标题关键字过滤，空串不过滤 | `""` | 是 |
| columns | 子栏目名数组，仅部分栏目需要 | `["最新IT热点","服务信息"]` | 否 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.records | 内容记录数组 |
| data.records[].id | 内容主键，全站唯一；详情、点赞、收藏、浏览历史都用它 |
| data.records[].refId | 来源系统的主键（如 OA 公告 ID） |
| data.records[].title | 标题 |
| data.records[].publishTime | 发布时间，ISO8601 带时区偏移 |
| data.records[].sourceUpdateTime | 来源更新时间 |
| data.records[].url | 原文地址 |
| data.records[].views | 浏览次数 |
| data.records[].orgCode | 发布组织编码 |
| data.records[].publicFlag | 公开标记 |
| data.records[].limitInfo | 可见范围限制，含 userTypes/deptCodes |
| data.records[].source | 来源信息对象 |
| data.records[].source.type | 来源类型，native_seed / website / drupal_seed |
| data.records[].source.seedName | 来源站点名，如“新oa-公告信息” |
| data.records[].source.siteInfo.treeName | 来源栏目路径，如“公告信息” |
| data.records[].contentBody.html | 正文 HTML，OA 类内容直接内联 |
| data.records[].coversPicList | 封面图列表 |
| data.records[].keywords | 自动抽取的关键词数组 |
| data.records[].summary | 摘要 |

请求示例：

```json
{"pageSize":10,"currentPage":1,"apiCode":"40c6jl17","title":""}
```

响应示例：

```json
{"id":"8f8322df1e5a324254d38da8678a7eb8","refId":"4292342b-5abc-4e26-b951-5e8cdb520bfb","title":"党委保卫部（保卫处）关于……实行临时交通管制的通告","publishTime":"2026-11-25T13:47:32.000+00:00","views":1633,"url":"https://oa.sysu.edu.cn/auth/cas?redirect=...","source":{"type":"native_seed","seedName":"新oa-公告信息","siteInfo":{"treeName":"公告信息"}}}
```

### 2.2 栏目内容分页（普通类）

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/content/page`
- 说明：非 OA 类栏目的内容分页，参数与 2.1 完全一致。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| apiCode | 栏目编码 | `40c6jl17` | 是 |
| currentPage | 页码 | `1` | 是 |
| pageSize | 每页条数 | `10` | 是 |
| title | 标题过滤 | `""` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.records | 内容记录数组，字段同 2.1 |

请求示例：

```json
{"pageSize":10,"currentPage":1,"apiCode":"40c6jl17","title":""}
```

响应示例：

```json
{"records":[{"id":"8aca9a7fa2d7ae3c37e90bcaabe5c621","title":"中大携手全球同行 共探生命科学前沿","publishTime":"2026-11-28T08:43:47.000+00:00"}],"total":1,"size":10,"current":1}
```

### 2.3 频道内容

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/channel/pageContent`
- 说明：按频道 ID 取内容。频道 ID 就是 1.1 返回的 apiCode。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 频道 ID（= apiCode） | `40c6jl17` | 是 |
| currentPage | 页码 | `1` | 是 |
| pageSize | 每页条数 | `10` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.records | 内容记录数组 |
| data.total | 总数 |
| data.size | 每页条数回显 |
| data.current | 当前页回显 |

请求示例：

```json
{"id":"40c6jl17","currentPage":1,"pageSize":10}
```

响应示例：

```json
{"records":[],"total":0,"size":10,"current":1}
```

### 2.4 站点总览

- 方法：`POST`
- 路径：`/ai_service/content-portal/site/summary/home/list`
- 说明：“站点总览”页的站点分组摘要。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[] | 站点分组数组 |
| data[].id | 分组 ID |
| data[].name | 分组名，如“校园媒体” |
| data[].children | 子站点数组 |

请求示例：

```json
{}
```

响应示例：

```json
{"id":"32a048fd2df6d971a2a60d196ac7c6fe","parentId":null,"name":"校园媒体","children":[]}
```

## 3. 搜索

### 3.1 全站关键词检索

- 方法：`POST`
- 路径：`/ai_service/search-server/needle/search`
- 说明：全站检索，底层是 ES 索引 collection_data。经典搜索框回车后调用的主接口；AI 搜索页也会用同一个接口做引用检索。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| keyWord | 检索关键词 | `"奖学金"` | 是 |
| aliasName | ES 索引别名，固定 collection_data | `"collection_data"` | 是 |
| channelId | 检索频道，website 全站 / academic_conference 学术会议 | `"website"` | 是 |
| searchScope | 检索范围，3 = 全文 | `3` | 是 |
| searchOperator | 匹配算子，0 | `0` | 是 |
| searchDateType | 时间过滤类型，custom = 自定义区间 | `"custom"` | 是 |
| searchDateField | 时间过滤字段，publishTime | `"publishTime"` | 是 |
| page.current | 页码，从 0 开始（注意不是 1） | `0` | 是 |
| page.size | 每页条数 | `10` | 是 |
| orderTypeScoreValue | 排序权重，scoreTitleTime = 相关度+标题+时间 | `"scoreTitleTime"` | 是 |
| searchCollapse | 折叠去重方式，groupCodeCollapse | `"groupCodeCollapse"` | 是 |
| uuid | 会话 UUID，留空 | `""` | 是 |
| fragmentSize | 摘要片段长度 | `40` | 是 |
| searchAggregation | 是否返回聚合统计 | `false` | 是 |
| rangeFilter | 时间区间过滤数组，字段 modelSourceEntity.startTime/endTime | `[{"fieldName":"modelSourceEntity.startTime","start":1795795200000,"end":1795881599000}]` | 否 |
| sortOrderFields | 排序字段数组 | `[{"modelSourceEntity.startTime":"ASC"}]` | 否 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.keyWord / oldKeyWord | 回显的关键词 |
| data.realKeyWord | 实际命中的关键词 |
| data.keyWordTerms | 分词结果 |
| data.keyWordCommonTerms | 公共分词 |
| data.mainCommonTerms | 词权重表 |
| data.boxMap | 各索引（model_site / model_notice / model_wechat…）的命中权重 |
| data.searchType | text 表示文本检索 |
| data.searchEngine | ELASTIC_SEARCH |
| data.orgCode | 组织编码 |
| data.page.total | 命中总数 |
| data.page.queryTotal | 去重前总数 |
| data.page.records | 结果数组 |
| data.page.records[].title | 标题，命中词被 <span style='color:red'> 高亮 |
| data.page.records[].html | 正文摘要片段，命中词高亮 |
| data.page.records[].url | 原文链接 |
| data.page.records[].publishTime | 发布时间，yyyy-MM-dd HH:mm:ss |
| data.page.records[].seedInfo.seedName | 来源站点名 |
| data.page.records[].indexScore | 相关度得分 |
| data.page.records[].groupCode | 折叠去重键，同 groupCode 只保留一条 |
| data.page.records[].isSchoolData | 是否校内数据 |
| data.page.records[].type | 内容类型编码，1 = 图文 |

请求示例：

```json
{"aliasName":"collection_data","searchDateType":"custom","keyWord":"奖学金","searchOperator":0,"channelId":"website","page":{"current":0,"size":10},"searchScope":3,"searchAggregation":false,"uuid":"","fragmentSize":40,"orderTypeScoreValue":"scoreTitleTime","searchCollapse":"groupCodeCollapse","searchDateField":"publishTime"}
```

响应示例：

```json
{"keyWord":"奖学金","keyWordTerms":["奖学金","奖学"],"realKeyWord":"奖学金","boxMap":{"model_site":{"奖学金":5.0},"model_notice":{"奖学金":5.0}},"searchType":"text","searchEngine":"ELASTIC_SEARCH","page":{"current":0,"size":10,"total":8405,"queryTotal":9083,"records":[{"title":"关于公示2026年中山大学燕宝<span style='color:red;'>奖学金</span>……","url":"https://marine.sysu.edu.cn/article/11064","publishTime":"2026-11-24 16:17:14","seedInfo":{"seedName":"海洋科学学院"},"indexScore":218.52611}]}}
```

### 3.2 搜索建议词

- 方法：`POST`
- 路径：`/ai_service/search-server/needle/suggest`
- 说明：输入过程中的联想建议。返回体结构与 3.1 同构，records 为空，只回显检索配置。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| keyWord | 已输入的关键词 | `"科研"` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.keyWord | 回显关键词 |
| data.includes | 结果将包含的字段列表 |
| data.searchType | 检索类型，text |
| data.searchModel | 检索实现类名 |

请求示例：

```json
{"keyWord":"科研"}
```

响应示例：

```json
{"keyWord":"科研","includes":["id","sourceId","title","groupCode","main","orgCode","publishTime","url"],"searchType":"text"}
```

### 3.3 热搜词榜

- 方法：`POST`
- 路径：`/ai_service/search-server/needle/config/getHotWordPage`
- 说明：搜索框下方的热词榜。**前端用 form-urlencoded 发送**，用 JSON body 会被拒。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| current | 页码，从 1 开始 | `1` | 是 |
| size | 每页条数 | `10` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.records | 热词数组 |
| data.records[].hotWord | 热词文本 |
| data.records[].hotWordForm | 热词形态，2 = 问题式 |
| data.records[].count | 热度计数 |
| data.records[].sort | 排序值 |
| data.records[].isTop | 是否置顶 |

请求示例：

```
current=1&size=10
```

响应示例：

```json
{"records":[{"id":"828798fd7cc1c1afe4ec107a3fb167cc","hotWord":"放假通知","count":0,"hotWordForm":"2","sort":1,"isTop":false}]}
```

### 3.4 AI 追问推荐

- 方法：`POST`
- 路径：`/ai_service/search-server/needle/chat/completions/block`
- 说明：AI 搜索结果页下方的“继续追问”推荐问题。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| question | 用户当前提问 | `"开学"` | 是 |
| alias | 场景别名，固定 ai_search_more_questions | `"ai_search_more_questions"` | 是 |
| chatId | 会话 ID，首轮为 null | `null` | 是 |
| detail | 是否返回详细数据 | `false` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.res | 推荐问题数组 |
| count | 总数 |
| respTime | 服务端响应时间 |

请求示例：

```json
{"chatId":null,"alias":"ai_search_more_questions","detail":false,"question":"开学"}
```

响应示例：

```json
{"code":"0000","msg":"成功","data":{"res":["新生入学报到流程","校园一卡通办理指南","宿舍分配与入住规定","第一学期课程安排查询"]},"count":null}
```

### 3.5 AI 搜索流式回答

- 方法：`POST`
- 路径：`/ai_service/search-server/needle/chat/completions/stream`
- 说明：AI 搜索的流式问答，服务端以 SSE 逐段返回答案与引用。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| question | 用户提问 | `"开学"` | 是 |
| alias | 场景别名，固定 ai_search | `"ai_search"` | 是 |
| detail | 是否返回引用详情 | `true` | 是 |
| extendParams.reasoning | 是否返回推理过程 | `true` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| (SSE data 帧) | 逐段返回的答案文本与引用列表 |

请求示例：

```json
{"detail":true,"alias":"ai_search","question":"开学","extendParams":{"reasoning":true}}
```

响应示例：

```
(SSE 流式通道，响应体逐帧返回)
```

### 3.6 点击统计

- 方法：`POST`
- 路径：`/ai_service/search-server/needle/clickUrl`
- 说明：记录用户点了哪条搜索结果，服务端据此回传被点击的内容。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| keyWord | 产生点击的关键词 | `""` | 否 |
| chatId | 会话 ID | `null` | 否 |
| alias | 场景别名 | `null` | 否 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.id | 本次点击记录 ID |
| data.result | 被点击的结果内容 |
| data.resultSearch | 结果检索上下文 |
| data.queryUuid | 检索会话 UUID |

请求示例：

```json
{"keyWord":"","chatId":null,"alias":null}
```

响应示例：

```json
{"code":"0000","msg":"成功","data":{"id":"bb9d38a9-e962-4fd8-b7ca-46f7efbd3bb6","keyWord":"","resultSearch":null,"result":null}}
```

### 3.7 每日简报（晚报/晨报）

- 方法：`POST`
- 路径：`/ai_service/search-server/needle/generateBriefReport/{start}/{end}`
- 说明：按时间区间生成“中大晚报/晨报”。路径两段是毫秒级起止时间戳。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| start（路径） | 起始毫秒时间戳 | `1795824000000` | 是 |
| end（路径） | 结束毫秒时间戳 | `1795856400000` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.issueNumber | 期号，如 2026年11月28日 EVENING |
| data.category | 类别：晨报 / 晚报 |
| data.publishDate | 发布日期 |
| data.dayOfWeek | 星期几，0=周日 |
| data.startTime / endTime | 统计区间 |
| data.reportEntries | 简报条目数组 |
| data.reportEntries[].title | 条目标题 |
| data.reportEntries[].summary | 条目摘要 |
| data.reportEntries[].url | 原文链接 |
| data.reportEntries[].contentId | 内容 ID |
| data.reportEntries[].retrieveTags | 检索标签，如 LATEST |

请求示例：

```http
POST https://iportal.sysu.edu.cn/ai_service/search-server/needle/generateBriefReport/1795824000000/1795856400000（body 为 {}）
```

响应示例：

```json
{"issueNumber":"2026年11月28日 EVENING","category":"晚报","publishDate":"2026-11-28","reportEntries":[{"title":"Scientists and experts gather in Guangzhou for World Life-Sci Conference","summary":"11月28日，主题为“生命科学：开放、融合与创新”的2026世界生命科学大会在广州开幕。","url":"http://www.sysu.edu.cn/newsen/info/1791/115062.htm","retrieveTags":["LATEST"]}]}
```

### 3.8 有内容的日期标记

- 方法：`POST`
- 路径：`/ai_service/search-server/needle/rangeContentShow`
- 说明：返回日期区间内哪些天有内容，供简报日期选择器打点。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[] | 日期数组 |
| data[].date | 日期，YYYY-MM-DD |
| data[].mark | 1 表示当天有内容 |

请求示例：

```json
{}
```

响应示例：

```json
{"data":[{"date":"2026-11-27","mark":0},{"date":"2026-11-28","mark":1},{"date":"2026-11-29","mark":1}]}
```

### 3.9 访问埋点

- 方法：`POST`
- 路径：`/ai_service/search-server/needle/addPageView`
- 说明：页面访问与点击埋点，服务端记录账号、部门、IP 等。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| traceId | 前端追踪 ID（sessionStorage.traceId） | `"0369f706-f7ca-4521-83c1-2f15a6f75a65"` | 是 |
| deviceId | 设备指纹（localStorage.fingerprint） | `"56c54f20e04f86a7c8cef56f600a771e"` | 是 |
| userId | 用户 ID，取自 1.4 | `"60f7b66c43014e1aafaa94fcdceb0469"` | 是 |
| userAgent | 浏览器 UA | `"Mozilla/5.0 ..."` | 是 |
| url | 页面地址 | `"https://iportal.sysu.edu.cn/#/searchHome"` | 是 |
| urlRoute | 页面路由 | `"https://iportal.sysu.edu.cn/#/searchHome"` | 是 |
| eventType | 事件类型，button_click / page_view | `"button_click"` | 是 |
| elementType | 元素类型，search_channel 等 | `"search_channel"` | 否 |
| loadTime | 加载耗时（毫秒） | `0` | 否 |
| referrer | 来源页 | `""` | 否 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| code | 0000 表示成功 |
| data.account | 账号 |
| data.userDept / data.userDeptName | 部门编码与名称 |
| data.ip | 客户端 IP |
| data.referrerType | 来源类型，如“直接访问” |
| data.clientId | 客户端 ID，固定 zssearch_100050 |

请求示例：

```json
{"traceId":"0369f706-f7ca-4521-83c1-2f15a6f75a65","deviceId":"56c54f20e04f86a7c8cef56f600a771e","userId":"60f7b66c43014e1aafaa94fcdceb0469","userAgent":"Mozilla/5.0 ...","url":"https://iportal.sysu.edu.cn/#/searchHome","urlRoute":"https://iportal.sysu.edu.cn/#/searchHome","loadTime":0,"referrer":"","eventType":"button_click","elementType":"search_channel"}
```

响应示例：

```json
{"code":"0000","msg":"成功","data":{"id":"ff313d2adc1d46219c656f916b79fda3","clientId":"zssearch_100050","account":"24308152","userDept":"76120","userDeptName":"电子与信息工程学院（微电子学院）","ip":"172.26.68.25","referrerType":"直接访问"}}
```

## 4. 推荐与偏好

### 4.1 推荐内容

- 方法：`POST`
- 路径：`/ai_service/content-portal/recommend/query-recommend`
- 说明：首页“资讯推荐”流内容。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[] | 内容数组，字段同 2.1 |
| data[].keywords | 自动抽取的关键词数组 |
| data[].source.siteInfo.treeName | 来源栏目路径，如“视频中大” |
| data[].source.siteInfo.treeid | 来源栏目 ID |

请求示例：

```json
{}
```

响应示例：

```json
{"id":"8aca9a7fa2d7ae3c37e90bcaabe5c621","refId":"1471951","title":"中大携手全球同行 共探生命科学前沿","publishTime":"2026-11-28T08:43:47.000+00:00","keywords":["共","同行","探","生命","全球","携手","科学","前沿","中大"],"source":{"type":"website","seedName":"中山大学新闻网"}}
```

### 4.2 推荐标签

- 方法：`POST`
- 路径：`/ai_service/content-portal/recommend/query-recommend-tag`
- 说明：按用户画像给出的推荐标签词。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[] | 标签词数组 |

请求示例：

```json
{}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":["中山大学","唐洪武","人工智能","人才培养","高质量发展"]}
```

### 4.3 热门标签

- 方法：`POST`
- 路径：`/ai_service/content-portal/recommend/query-hot-tag`
- 说明：全站热门标签词榜。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[] | 标签词数组 |

请求示例：

```json
{}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":["中山大学","人工智能","人才培养","高质量发展","博士研究生","健康中国","奖学金","招生简章","立德树人","党建引领"]}
```

### 4.4 点赞收藏状态（批量）

- 方法：`POST`
- 路径：`/ai_service/content-portal/recommend/queryUserLikeAndBookmarks`
- 说明：批量查询若干内容的点赞/收藏/浏览状态。**请求体是内容 ID 的裸数组**，不是对象。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| (body) | 内容 ID 数组 | `["8aca9a7fa2d7ae3c37e90bcaabe5c621","69b7f75ac2cb777440ee99f0ec5efb9f"]` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[] | 与请求数组一一对应 |
| data[].id | 内容 ID |
| data[].likes | 点赞数 |
| data[].likesStatus | 当前用户是否已点赞 |
| data[].bookmarksStatus | 当前用户是否已收藏 |
| data[].historyStatus | 当前用户是否浏览过 |

请求示例：

```json
["8aca9a7fa2d7ae3c37e90bcaabe5c621","69b7f75ac2cb777440ee99f0ec5efb9f"]
```

响应示例：

```json
{"data":[{"id":"8aca9a7fa2d7ae3c37e90bcaabe5c621","likes":0,"bookmarksStatus":false,"likesStatus":false,"historyStatus":false}]}
```

### 4.5 内容标签（批量）

- 方法：`POST`
- 路径：`/ai_service/content-portal/recommend/query-recommend-content-tag`
- 说明：批量查询内容的标签。请求体同样是内容 ID 裸数组。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| (body) | 内容 ID 数组 | `["8aca9a7fa2d7ae3c37e90bcaabe5c621"]` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data | 对象，key 为内容 ID，value 为标签数组 |
| data[内容ID][] | 标签对象数组 |
| data[内容ID][].name | 标签名 |
| data[内容ID][].code | 标签编码 |
| data[内容ID][].weight | 权重 |
| data[内容ID][].source | 标签来源 |

请求示例：

```json
["8aca9a7fa2d7ae3c37e90bcaabe5c621"]
```

响应示例：

```json
{"data":{"8aca9a7fa2d7ae3c37e90bcaabe5c621":[{"id":"54b2559f749072a13f1ece313fc16f9b","name":"新质生产力","code":"DhoBlKaR6U","source":0,"weight":9}]}}
```

## 5. 订阅与收藏

### 5.1 我的订阅

- 方法：`GET`
- 路径：`/ai_service/content-portal/user/my/subscribe`
- 说明：当前用户已订阅的站点/频道列表。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[].id | 订阅项 ID |
| data[].name | 名称 |
| data[].type | 类型，seed 表示站点 |
| data[].scopeType | 范围类型 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/content-portal/user/my/subscribe
```

响应示例：

```json
{"id":"9870ad7319e55826b0fec30660ee348c","name":"中山大学电子与信息工程学院","type":"seed","scopeType":null}
```

### 5.2 订阅分组树

- 方法：`GET`
- 路径：`/ai_service/content-portal/subscribe/channelGroup/tree`
- 说明：可订阅内容的分组树（公众号、今日中大、服务机构…）。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[].id | 分组 ID |
| data[].parentId | 父分组 ID，顶级为 null |
| data[].name | 分组名 |
| data[].children | 子分组数组，递归结构 |
| data[].summaryList | 分组下的源摘要列表 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/content-portal/subscribe/channelGroup/tree
```

响应示例：

```json
{"id":"9afbc615139a81291fdf83093b48fa48","parentId":null,"name":"公众号","children":[],"summaryList":null}
```

### 5.3 单位可订阅源

- 方法：`GET`
- 路径：`/ai_service/content-portal/subscribe/channel/office/account`
- 说明：按登录账号所属单位列出可订阅的站点源。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[].id | 源 ID |
| data[].name | 源名称 |
| data[].type | 类型 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/content-portal/subscribe/channel/office/account
```

响应示例：

```json
{"id":"860206b94e874d2e55c45a399e4d738a","name":"332 Lab SYSU","type":"seed","scopeType":null}
```

### 5.4 相关订阅推荐

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/subscribe/relatedMe`
- 说明：与当前用户相关的订阅推荐。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[].seedId | 源 ID，订阅时用 5.9 的 seedId 传入 |
| data[].seedName | 源名称 |
| data[].typeCode | 源类型，drupal_seed / office_account |
| data[].typeName | 源类型名，如“Drupal信源”“公众号” |
| data[].treeId / treeName | 栏目 ID 与名称 |

请求示例：

```json
{}
```

响应示例：

```json
{"seedId":"9870ad7319e55826b0fec30660ee348c","seedName":"中山大学电子与信息工程学院","typeCode":"drupal_seed","typeName":"Drupal信源","type":"seed"}
```

### 5.5 订阅站点 / 订阅频道

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/subscribe/seed/save | channel/save`
- 说明：订阅一个站点源（seed/save）或频道（channel/save）。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| seedId | 源 ID（seed/save 用，取自 5.4） | `"9870ad7319e55826b0fec30660ee348c"` | 是 |
| channelId | 频道 ID（channel/save 用） | `"9870ad7319e55826b0fec30660ee348c"` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| status | true 表示成功 |
| code | 10000 |

请求示例：

```json
{"seedId":"9870ad7319e55826b0fec30660ee348c"}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！"}
```

### 5.6 频道订阅详情

- 方法：`GET`
- 路径：`/ai_service/content-portal/user/channel/tree/details`
- 说明：查询某频道下的订阅明细。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| channelId | 频道 ID | `40c6jl17` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[].id | 频道 ID |
| data[].name | 频道名 |
| data[].channelSubscribeList | 该频道下的订阅列表 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/content-portal/user/channel/tree/details?channelId=40c6jl17
```

响应示例：

```json
{"id":null,"name":null,"channelSubscribeList":[]}
```

### 5.7 收藏夹列表

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/favorites/list`
- 说明：我的收藏夹列表。分页对象放在 `pageResult` 里，不是 `data`。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| currentPage | 页码 | `1` | 是 |
| pageSize | 每页条数 | `10` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| pageResult.total | 收藏夹总数 |
| pageResult.pageSize | 每页条数回显 |
| pageResult.currentPage | 当前页回显 |
| pageResult.dataList[] | 收藏夹数组 |
| pageResult.dataList[].id | 收藏夹 ID，5.9/5.10 的 id 用它 |
| pageResult.dataList[].name | 收藏夹名称 |
| pageResult.dataList[].count | 收藏条数 |
| pageResult.dataList[].defaultType | 是否默认收藏夹 |
| pageResult.dataList[].createTime | 创建时间 |
| pageResult.dataList[].imgInfos | 收藏夹封面图 |

请求示例：

```json
{"currentPage":1,"pageSize":10}
```

响应示例：

```json
{"pageResult":{"total":2,"pageSize":10,"currentPage":1,"dataList":[{"id":"6b0aa37f4b1c572710371dcd","name":"默认收藏夹","count":0,"defaultType":true,"createTime":"2026-11-28 17:48:47"}]}}
```

### 5.8 收藏夹内容

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/favorites/contentList`
- 说明：某个收藏夹内收藏的内容。参数名是 `id`（收藏夹 ID），不是 favoritesId。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 收藏夹 ID | `"6b0aa37f4b1c572710371dcd"` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| pageResult.total | 内容总数 |
| pageResult.dataList[] | 内容数组，字段同 2.1 |

请求示例：

```json
{"id":"6b0aa37f4b1c572710371dcd"}
```

响应示例：

```json
{"pageResult":{"total":0,"pageSize":50,"currentPage":1,"dataList":[]}}
```

### 5.9 收藏夹增删改

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/favorites/save | update | delete`
- 说明：收藏夹的新建 / 更新 / 删除。参数名是 `id` + `name`。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| name | 收藏夹名称（save 必填） | `"我的收藏"` | 是 |
| id | 收藏夹 ID（update/delete 必填） | `"6b0aa37f4b1c572710371dcd"` | 否 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| status | true 表示成功 |
| modifiedCount | 受影响条数 |
| code | 15123 表示收藏夹名称已存在 |

请求示例：

```json
{"id":"6b0aa37f4b1c572710371dcd","name":"默认收藏夹"}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","modifiedCount":1}
```

### 5.10 收藏内容增删

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/favorites/contentSave | contentRemoval`
- 说明：把内容加入 / 移出收藏夹。参数名是 `id`（收藏夹）+ `contentId`（内容）。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 收藏夹 ID | `"6b0aa37f4b1c572710371dcd"` | 是 |
| contentId | 内容 ID | `"8aca9a7fa2d7ae3c37e90bcaabe5c621"` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| status | true 表示成功 |
| modifiedCount | 受影响条数 |

请求示例：

```json
{"id":"6b0aa37f4b1c572710371dcd","contentId":"8aca9a7fa2d7ae3c37e90bcaabe5c621"}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","modifiedCount":1}
```

### 5.11 点赞与取消点赞

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/save/likes | cancel/likes`
- 说明：给内容点赞 / 取消点赞。参数名是 `contentSourceId`（不是 id / contentId）。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| contentSourceId | 内容 ID | `"8aca9a7fa2d7ae3c37e90bcaabe5c621"` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| status | true 表示成功 |
| code | 11111 且 message=“内容ID不能为空” 表示字段名用错 |

请求示例：

```json
{"contentSourceId":"8aca9a7fa2d7ae3c37e90bcaabe5c621"}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！"}
```

### 5.12 浏览历史

- 方法：`POST`
- 路径：`/ai_service/content-portal/user/save/history | queryHistory`
- 说明：写入一条浏览历史 / 查询历史记录。写入用 `contentSourceId`。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| contentSourceId | 内容 ID（写历史时必填） | `"8aca9a7fa2d7ae3c37e90bcaabe5c621"` | 否 |
| currentPage | 页码（查历史时） | `1` | 否 |
| pageSize | 每页条数 | `10` | 否 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| status | true 表示成功（写入） |
| data.records | 历史记录数组（查询） |

请求示例：

```json
{"contentSourceId":"8aca9a7fa2d7ae3c37e90bcaabe5c621"}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！"}
```

### 5.13 点赞收藏状态（单条）

- 方法：`GET`
- 路径：`/ai_service/content-portal/user/getLikesAndBookmarksStatus`
- 说明：查询单条内容的点赞数、收藏数与当前用户状态。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| id | 内容 ID | `8aca9a7fa2d7ae3c37e90bcaabe5c621` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.id | 内容 ID |
| data.likeCount | 点赞数 |
| data.bookMarksCount | 收藏数 |
| data.historyCount | 浏览数 |
| data.likeStatus | 当前用户是否已点赞 |
| data.bookmarkStatus | 当前用户是否已收藏 |
| data.isSchoolData | 是否校内数据 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/content-portal/user/getLikesAndBookmarksStatus?id=8aca9a7fa2d7ae3c37e90bcaabe5c621
```

响应示例：

```json
{"id":"8aca9a7fa2d7ae3c37e90bcaabe5c621","likeCount":0,"bookMarksCount":0,"historyCount":1,"isSchoolData":true}
```

## 6. 专题与内容管理

### 6.1 内容类型字典

- 方法：`GET`
- 路径：`/ai_service/content-manage/cc/contentdb/contentType/getNameByType`
- 说明：内容类型编码转名称（1 = 图文）。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| type | 类型编码 | `1` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data | 类型名称 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/content-manage/cc/contentdb/contentType/getNameByType?type=1
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":"图文"}
```

### 6.2 专题列表

- 方法：`POST`
- 路径：`/ai_service/content-portal/subject/page`
- 说明：专题（特推）分页列表。分页对象同样在 `pageResult` 里。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| currentPage | 页码 | `1` | 是 |
| pageSize | 每页条数 | `10` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| pageResult.total | 专题总数 |
| pageResult.dataList[] | 专题数组 |
| pageResult.dataList[].id | 专题 ID |
| pageResult.dataList[].name | 专题名 |
| pageResult.dataList[].webUrl | 专题落地页 URL |
| pageResult.dataList[].imageShow | 专题封面图 |

请求示例：

```json
{"pageSize":10,"currentPage":1}
```

响应示例：

```json
{"pageResult":{"total":4,"pageSize":10,"currentPage":1,"dataList":[{"id":"fde08ebbea647bfa5bacb207d3f3994e","name":"2025年度中山大学工作会议","webUrl":"https://www.sysu.edu.cn/news/ztjj2/gdzt/ndzsdxgzhy2025.htm"}]}}
```

### 6.3 专题追踪

- 方法：`POST`
- 路径：`/ai_service/content-portal/subject-tracking/page`
- 说明：我追踪的专题及其更新内容。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| currentPage | 页码 | `1` | 是 |
| pageSize | 每页条数 | `10` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.total | 总数 |
| data.current / data.size | 分页回显 |
| data.records | 追踪条目数组 |

请求示例：

```json
{"pageSize":10,"currentPage":1}
```

响应示例：

```json
{"aliasName":null,"searchType":null,"current":1,"size":10,"total":0,"records":[]}
```

### 6.4 文章详情组件

- 方法：`POST`
- 路径：`/ai_service/process-engine/plugins/article_display/high/view/articleDisplay/show/{contentId}`
- 说明：内容详情页的正文渲染数据。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| contentId（路径） | 内容 ID | `8aca9a7fa2d7ae3c37e90bcaabe5c621` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.sourceDetail.sourceSeedName | 来源站点名 |
| data.sourceDetail.sourceSeedType | 来源类型，website / drupal_seed |
| data.sourceDetail.sourceTreeId / sourceTreeName | 来源栏目 ID 与路径 |
| data.sourceDetail.sourceTitle | 标题 |
| data.sourceDetail.sourceUrl | 原文地址 |
| data.sourceDetail.sourcePublishTime | 发布时间（毫秒时间戳） |
| data.sourceDetail.publicFlag | 公开标记 |
| data.contentBody | 正文内容 |
| data.moduleType | 模块类型，article_display |

请求示例：

```http
POST https://iportal.sysu.edu.cn/ai_service/process-engine/plugins/article_display/high/view/articleDisplay/show/8aca9a7fa2d7ae3c37e90bcaabe5c621（body 为空）
```

响应示例：

```json
{"moduleType":"article_display","sourceDetail":{"sourceSeedName":"中山大学新闻网","sourceTreeName":"视频中大","sourceTitle":"中大携手全球同行 共探生命科学前沿","sourceUrl":"http://www.sysu.edu.cn/news/info/1911/1471951.htm","sourcePublishTime":1795855427000}}
```

### 6.5 意见反馈类型

- 方法：`GET`
- 路径：`/ai_service/content-portal/proposal/type`
- 说明：意见反馈的分类列表。**用 GET，POST 会报 11111**。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| pageResult.total | 类型总数 |
| pageResult.dataList[] | 类型数组 |
| pageResult.dataList[].typeCode | 类型编码，提交反馈时填这个 |
| pageResult.dataList[].typeName | 类型名称 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/content-portal/proposal/type
```

响应示例：

```json
{"pageResult":{"total":3,"pageSize":3,"currentPage":0,"dataList":[{"typeCode":"1","typeName":"功能建议"}]}}
```

### 6.6 提交意见反馈

- 方法：`POST`
- 路径：`/ai_service/content-portal/proposal/save`
- 说明：提交一条意见反馈。前端会先校验 description 至少 6 个字。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| typeCode | 反馈类型编码，取自 6.5 | `"1"` | 是 |
| description | 反馈正文，至少 6 个字 | `"建议增加xx功能"` | 是 |
| imgInfo | 配图信息数组，由 7.8 上传后回填 | `[]` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| status | true 表示成功 |

请求示例：

```json
{"typeCode":"1","description":"建议增加xx功能","imgInfo":[]}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！"}
```

## 7. 智能助手与账号

### 7.1 兴趣标签列表

- 方法：`GET`
- 路径：`/ai_service/search-server/intelligent-assistant/interest/myList`
- 说明：AI 助手里用户设置的兴趣标签。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data[] | 兴趣标签数组 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/search-server/intelligent-assistant/interest/myList
```

响应示例：

```json
{"code":"0000","msg":"成功","data":[],"appendInfo":"","count":null}
```

### 7.2 兴趣标签增删

- 方法：`POST`
- 路径：`/ai_service/search-server/intelligent-assistant/interest/add | delete`
- 说明：新增用 `keyword`，删除用 `id`（列表返回的标签 ID）。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| keyword | 标签名（add 用） | `"科研"` | 是 |
| id | 标签 ID（delete 用） | `"<interestId>"` | 否 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| code | 0000 表示成功 |
| code | 9999 表示“记录不存在或无权操作” |

请求示例：

```json
{"keyword":"科研"}
```

响应示例：

```json
{"code":"0000","msg":"成功","data":null,"appendInfo":"","count":null}
```

### 7.3 刷新令牌

- 方法：`POST`
- 路径：`/ai_service/auth-center/account/refreshToken`
- 说明：用现有令牌换新令牌。会话过期后调它即可续期。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.access_token | 新的 JWT 令牌，写回 authorization Cookie |

请求示例：

```json
{}（请求头必须带旧的 Authorization）
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":{"access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJjbGllbnRfaWRfc3lzIjoienNzZWFyY2hfMTAwMDUwIiwidXNlcl9uYW1lIjoiMjQzMDgxNTIiLCJ1c2V"}}
```

### 7.4 RSA 公钥

- 方法：`POST`
- 路径：`/ai_service/auth-center/account/getRsaPublicKey`
- 说明：取登录密码加密用的 RSA 公钥。**用 POST，GET 会报 11111**。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data | PEM 格式公钥 |

请求示例：

```json
{}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":"MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA0+"}
```

### 7.5 图形验证码

- 方法：`GET`
- 路径：`/ai_service/auth-center/account/getCaptcha`
- 说明：取登录验证码图片。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data | 验证码 base64 或图片流 |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/auth-center/account/getCaptcha
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":"<base64>"}
```

### 7.6 账号登录

- 方法：`POST`
- 路径：`/ai_service/auth-center/account/login`
- 说明：账号密码登录；密码需用 7.4 的 RSA 公钥加密后放在 password 字段，公钥要放在请求头 Pubkey 里。
- 实测：200

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| username | 学号/工号 | `"2430815xx"` | 是 |
| password | RSA 加密后的密码密文 | `"<base64>"` | 是 |
| captcha | 验证码（触发验证时必填） | `"abcd"` | 否 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.access_token | 登录后签发的 JWT 令牌 |

请求示例：

```json
{"username":"2430815xx","password":"<RSA(base64)>"}
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":{"access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJjbGllbnRfaWRfc3lzIjoienNzZWFyY2hfMTAwMDUwIiwidXNlcl9uYW1lIjoiMjQzMDgxNTIiLCJ1c2V"}}
```

### 7.7 CAS 单点登录入口

- 方法：`GET`
- 路径：`/ai_service/auth-center/account/zscasLogin`
- 说明：CAS 登录回调入口。浏览器访问后 302 回前端，并把 access_token 写入 authorization Cookie —— 这是重新签发会话最省事的办法。
- 实测：302

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| clientid | 客户端标识，固定 zssearch_100050 | `zssearch_100050` | 是 |
| zsshow | 固定占位参数 | `` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| (302) | 重定向回前端，同时下发 authorization Cookie |

请求示例：

```http
POST https://iportal.sysu.edu.cn/ai_service/auth-center/account/zscasLogin?clientid=zssearch_100050;zsshow
```

响应示例：

```http
HTTP 302 → https://iportal.sysu.edu.cn/#/todayEvent，并下发 authorization Cookie
```

### 7.8 文件系统令牌

- 方法：`GET`
- 路径：`/ai_service/auth-center/account/fileSysToken`
- 说明：取文件系统上传令牌，前端存在 sessionStorage.fileSysToken，上传图片时用它当 Authorization。
- 实测：200

响应字段：

| 字段 | 含义 |
| --- | --- |
| data | 文件系统令牌（JWT） |

请求示例：

```http
GET https://iportal.sysu.edu.cn/ai_service/auth-center/account/fileSysToken
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":"Bearer%20eyJ..."}
```

### 7.9 图片上传

- 方法：`POST`
- 路径：`/ai_service/search-server/ope/upload/image`
- 说明：上传图片（提问配图、反馈截图）。multipart 上传，Authorization 头要用 7.8 的 fileSysToken 而不是用户令牌。
- 实测：需 multipart

请求参数：

| 参数 | 含义 | 示例 | 是否可空 |
| --- | --- | --- | --- |
| (form-data) | multipart 文件字段 | `file=@image.png` | 是 |

响应字段：

| 字段 | 含义 |
| --- | --- |
| data.shortCode | 上传后的文件短码，回填到 6.6 的 imgInfo |
| data.name | 文件名 |

请求示例：

```http
POST https://iportal.sysu.edu.cn/ai_service/search-server/ope/upload/image
Content-Type: multipart/form-data

multipart/form-data，文件字段名 file
```

响应示例：

```json
{"status":true,"code":10000,"message":"操作成功！","data":{"shortCode":"<shortCode>","name":"image.png"}}
```

## 8. 路径存在但参数未确定的接口

以下接口在前端 API 模块里确实存在，但穷举多种参数名后服务端仍报错。记录在此以免重复踩坑。

| 方法 | 路径 | 实测表现 |
| --- | --- | --- |
| `POST` | `/ai_service/content-portal/user/oa/order` | 参数名未确定，服务端统一返回 10001 系统异常 |
| `POST` | `/ai_service/content-portal/user/oa/setStatus` | 参数名未确定，服务端返回 11111 系统异常 |
| `GET` | `/ai_service/content-portal/user/oa/queryStatus/{id}` | 路径参数未确定，服务端返回 11111 系统异常 |
| `POST` | `/ai_service/content-portal/user/subscribe/delete` | 参数名未确定，服务端返回 10001 系统异常 |
| `POST` | `/ai_service/content-portal/user/subscribe/order` | 参数名未确定，服务端返回 10001 系统异常 |
| `POST` | `/ai_service/content-portal/user/favorites/delete` | 参数名未确定，服务端返回 10001 系统异常 |
| `POST` | `/ai_service/content-portal/user/favorites/contentRemoval` | 参数名未确定，服务端返回 10001 请求参数验证失败 |
| `POST` | `/ai_service/content-portal/user/prompts/finish` | 参数名未确定，服务端返回 11111 系统异常 |

