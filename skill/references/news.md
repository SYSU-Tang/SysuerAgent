# 逸讯资讯业务参考

## 适用范围

查询校园栏目及内容、全站搜索、热门词、AI 问答和当前用户自己的订阅收藏。接口索引不代表当前 Agent 已具备服务调用能力。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| 头 `Authorization: Bearer <access_token>` | 用户接口必需 | 缺失报 `code=496 用户登录信息已失效`；token 为 CAS 回跳的 access_token（JWT） |
| Cookie | 无需 | 不携带任何 Cookie 仍成功 |
| 头 `User-Agent` / `Referer` | 可省 | 缺失仍成功 |

最简请求（用户接口）：仅 `Authorization: Bearer <token>`。成功判据 `code==10000` 且 `status==true`（**不是 200**）。

例外：`/ai_service/content-portal/open/...` 公开接口（如栏目目录）与 `/ai_service/search-server/...` 搜索接口均无需任何鉴权头与 Cookie。

搜索接口（search-server）的成功判据与内容接口不同：`code=="0000"` 且 `msg=="成功"`；命中列表在 `data.page.records`、总数在 `data.page.total`（**不是** content-portal 的 `code==10000`）。

## 查询接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架，表单请求为 form-urlencoded 串；括号内标注含义与必填性。栏目/频道编码等取值来自页面配置，不写具体值。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 查询门户栏目目录 | GET | `/ai_service/content-portal/open/home/zs/column/list` | 无参数 | 只读 |
| 查询 OA 栏目目录 | GET | `/ai_service/content-portal/open/home/zs/column/oa/list` | 无参数 | 只读 |
| 查询首页栏目内容分页 | POST | `/ai_service/content-portal/user/content/oa/page` | `{"apiCode":"栏目编码（必填，取自栏目列表，取值来自页面配置）","currentPage":"页码（必填，从 1 开始）","pageSize":"每页条数（必填）","title":"标题关键字过滤（可选，空串不过滤）","columns":["子栏目名（部分栏目必填，取值来自页面配置）"]}` | 只读 |
| 查询门户内容分页 | POST | `/ai_service/content-portal/user/content/page` | `{"apiCode":"栏目编码（必填，取自栏目列表，取值来自页面配置）","currentPage":"页码（必填，从 1 开始）","pageSize":"每页条数（必填）","title":"标题关键字过滤（可选，空串不过滤）"}` | 只读 |
| 查询指定栏目的内容分页 | POST | `/ai_service/content-portal/user/channel/pageContent` | `{"id":"频道标识即栏目编码（必填，取值来自页面配置）","currentPage":"页码（必填，从 1 开始）","pageSize":"每页条数（必填）"}` | 只读 |
| 查询首页摘要内容 | POST | `/ai_service/content-portal/site/summary/home/list` | `{}`（无参数） | 只读 |
| 全站关键词搜索 | POST | `/ai_service/search-server/needle/search` | `{"keyWord":"检索关键词（必填，用户输入）","aliasName":"索引别名（必填，全站内容索引语义，取值来自页面配置）","channelId":"检索频道（必填，全站或学术会议，取值来自页面配置）","searchScope":"检索范围（必填，全文检索语义，取值来自页面配置）","searchOperator":"匹配算子（必填，取值来自页面配置）","searchDateType":"时间过滤类型（必填，自定义区间语义，取值来自页面配置）","searchDateField":"时间过滤字段（必填，发布时间语义，取值来自页面配置）","page":{"current":"页码（必填，从 0 开始）","size":"每页条数（必填）"},"orderTypeScoreValue":"排序权重（必填，相关度+标题+时间，取值来自页面配置）","searchCollapse":"折叠去重方式（必填，取值来自页面配置）","uuid":"会话标识（必填，留空）","fragmentSize":"摘要片段长度（必填，整数，取值来自页面配置）","searchAggregation":"是否返回聚合统计（必填，布尔语义）","rangeFilter":[{"fieldName":"时间字段名（必填，内容起止时间）","start":"区间起始（必填，毫秒时间戳）","end":"区间结束（必填，毫秒时间戳）"}],"sortOrderFields":[{"内容时间字段":"排序方向（必填，升序）"}]}` | 只读 |
| 公众号关键词搜索 | POST | `/ai_service/search-server/needle/search` | `{"keyWord":"检索关键词（必填，用户输入）","aliasName":"collection_data","channelId":"","searchScope":3,"searchOperator":0,"searchDateType":"custom","searchAggregation":false,"uuid":"","fragmentSize":40,"page":{"current":0,"size":10},"filterTerm":{"seedInfo.type.keyword":["office_account"]}}`（`filterTerm` 限定公众号信源；`page.current` 从 0 起） | 只读；无需鉴权 |
| 查询搜索建议 | POST | `/ai_service/search-server/needle/suggest` | `{"keyWord":"已输入关键词（必填，用户输入）"}` | 只读辅助查询 |
| 查询热门搜索词 | POST | `/ai_service/search-server/needle/config/getHotWordPage` | 表单串 `current=页码（必填，从 1 开始）&size=每页条数（必填）` | 只读 |
| 使用逸讯 AI 问答（阻塞式） | POST | `/ai_service/search-server/needle/chat/completions/block` | `{"question":"用户当前提问（必填）","alias":"场景别名（必填，固定追问推荐场景，取值来自页面配置）","chatId":"会话标识（必填，首轮为空）","detail":"是否返回详细数据（必填，布尔语义）"}` | 只读问答 |
| 使用逸讯 AI 问答（流式） | POST | `/ai_service/search-server/needle/chat/completions/stream` | `{"question":"用户提问（必填）","alias":"场景别名（必填，固定 AI 搜索场景，取值来自页面配置）","detail":"是否返回引用详情（必填，布尔语义）","extendParams":{"reasoning":"是否返回推理过程（必填，布尔语义）"}}` | 只读问答 |
| 查询本人订阅列表 | GET | `/ai_service/content-portal/user/my/subscribe` | 无参数 | 只读；本人范围 |
| 查询可订阅栏目树 | GET | `/ai_service/content-portal/subscribe/channelGroup/tree` | 无参数 | 只读 |
| 查询本人收藏夹列表 | POST | `/ai_service/content-portal/user/favorites/list` | `{"currentPage":"页码（必填，从 1 开始）","pageSize":"每页条数（必填）"}` | 只读；本人范围 |
| 查询指定收藏夹内容 | POST | `/ai_service/content-portal/user/favorites/contentList` | `{"id":"收藏夹标识（必填，来自本人收藏夹列表）"}` | 只读；本人范围 |
| 查询内容点赞/收藏状态 | GET | `/ai_service/content-portal/user/getLikesAndBookmarksStatus` | `id=内容标识（必填，来自内容列表）` | 只读 |
| 查询推荐标签 | POST | `/ai_service/content-portal/recommend/query-recommend-tag` | `{}`（无参数，按当前用户画像返回标签词数组） | 只读 |
| 查询推荐内容流 | POST | `/ai_service/content-portal/recommend/query-recommend` | `{}`（无参数，返回推荐内容数组） | 只读 |
| 查询与我相关的订阅推荐 | POST | `/ai_service/content-portal/user/subscribe/relatedMe` | `{}`（无参数，返回与本人相关的订阅信源；订阅时用其 `seedId`） | 只读；本人范围 |
| 批量查询内容点赞/收藏状态 | POST | `/ai_service/content-portal/recommend/queryUserLikeAndBookmarks` | 请求体为内容标识的裸数组（非对象），如 `["内容标识1","内容标识2"]`（取值来自内容列表） | 只读；本人范围 |

### 页面与接口对应

门户部分页面按栏目拼装内容，对应关系如下（栏目/频道编码均取自栏目目录，不写死）：

| 页面 | 取内容所用的接口 | 说明 |
|---|---|---|
| 今日中大 / OA 公告 | `open/home/zs/column/oa/list` + `user/content/oa/page` | 先取 OA 栏目目录，再按每个栏目的 `apiCode` 分页取内容；个别栏目需在请求体追加 `columns` 指定子栏目 |
| 资讯 / 通知卡片 | `recommend/query-recommend-tag` + `recommend/query-recommend` | 卡片路由的 `id` 即栏目编码；标签词用于热点展示，推荐流返回主内容 |
| 活动卡片 | `search-server/needle/search` | 频道与检索类型填活动频道编码；`rangeFilter` 用 `modelSourceEntity.endTime` 过滤未结束活动，`sortOrderFields` 按 `modelSourceEntity.startTime` 升序 |

活动记录的时间、地点、校区、主讲、主办、报名方式等字段位于记录的 `modelSourceEntity` 中。

## 操作接口

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 订阅栏目或专题 | POST | `/ai_service/content-portal/user/subscribe/seed/save`；`/ai_service/content-portal/user/subscribe/channel/save` | seed/save：`{"seedId":"信源标识（必填，来自订阅推荐或可订阅源列表）"}`；channel/save：`{"channelId":"频道标识（必填，来自可订阅栏目树）"}` | 写入；当前可执行性需工具确认 |
| 收藏夹新增、更新或删除 | POST | `/ai_service/content-portal/user/favorites/save`；`/ai_service/content-portal/user/favorites/update`；`/ai_service/content-portal/user/favorites/delete` | save：`{"name":"收藏夹名称（必填，用户提供）"}`；update：`{"id":"收藏夹标识（必填，来自本人收藏夹列表）","name":"收藏夹名称（必填）"}`；delete：`{"id":"收藏夹标识（必填，来自本人收藏夹列表）"}` | 写入；删除须确认 |
| 收藏或移除内容 | POST | `/ai_service/content-portal/user/favorites/contentSave`；`/ai_service/content-portal/user/favorites/contentRemoval` | `{"id":"收藏夹标识（必填，来自本人收藏夹列表）","contentId":"内容标识（必填，来自内容列表）"}` | 写入；须确认 |
| 点赞或取消点赞 | POST | `/ai_service/content-portal/user/save/likes`；`/ai_service/content-portal/user/cancel/likes` | `{"contentSourceId":"目标内容标识（必填，来自内容列表）"}` | 写入；须用户明确要求 |

## 结果解释

栏目与搜索接口返回内容列表和分页结果；建议与热门词仅用于辅助检索；AI 问答返回针对用户问题的生成回答，需与来源内容区分；订阅、收藏和状态接口限于当前用户可访问的个人数据。

## 限制

搜索接口的多数配置字段取值来自页面配置，不能猜测或写死；部分栏目/专题标识未在本参考确认。浏览历史的查询路径记录不完整，未列为可用接口。收藏订阅等写入接口虽有路径记录，但当前 Agent 是否可执行须由实际工具确认，执行前需取得明确确认。不得查询或展示他人订阅与收藏。