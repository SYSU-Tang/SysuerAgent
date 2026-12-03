# 图书馆检索业务参考

## 适用范围

查询中山大学图书馆统一检索系统：高级检索、文献类型筛选、年份筛选、馆藏范围筛选、检索建议、第三方数据库检索、精准匹配。使用前需确认存在实际执行工具和适用权限。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| 头 `Authorization: Bearer <BasicToken>` | 必需 | 所有接口均需；缺失返回 HTTP 401 空响应体 |
| 头 `Content-Type: application/json` | 仅 POST JSON 需要 | 缺失或非 JSON 值时服务端无法解析请求体，报类型转换错误；GET 请求不需要 |
| Cookie | 可省 | 无 Cookie 可正常调用，鉴权仅依赖 Bearer Token |
| 头 `Referer` | 可省 | 非必需 |
| 头 `User-Agent` | 建议保留 | WAF 存在 UA 黑名单策略，保留浏览器 UA 更稳妥 |

- POST JSON 接口最简请求头：`Authorization: Bearer <token>` + `Content-Type: application/json`
- GET 接口最简请求头：仅 `Authorization: Bearer <token>`；GET 参数放查询串

**Token 说明**：Token 为 RS256 非对称签名 JWT（header: RS256，payload 含 OrgCode、iss: SmartLibrary.IdentityCenter、aud: WebApi），有效期约 2 小时（payload 的 `nbf` 到 `exp` 差值）。签名由服务端校验，自行构造或伪造返回 HTTP 401，不可自行签发。

### 获取 Token

通过匿名接口获取，无需登录、无需 Cookie：

```bash
curl -X POST "https://libis.sysu.edu.cn/jwt/api/Auth/AccessToken" \
  -H "Content-Type: application/json" \
  -d '{"orgCode":"sysu","OrgTokenLink":"https://libis.sysu.edu.cn/jwt/api/Auth/AccessToken"}'
```

响应：

```json
{
  "statusCode": "200",
  "data": {
    "token": "eyJ...",
    "tokenExpiredAt": "2026-12-03T14:30:47.3263667+08:00",
    "refreshToken": "...",
    "refreshTokenExpireAt": "2026-12-03T14:30:47.3263671+08:00"
  },
  "token_type": "Bearer"
}
```

- 取 `data.token` 作为 `Authorization: Bearer <token>` 的值
- 请求体字段 `orgCode` 为机构代码（中山大学为 `sysu`），`OrgTokenLink` 为接口地址自身
- 响应中的 `refreshToken` 无独立刷新端点，过期后重新调用本接口即可

### Token 的其他来源

检索入口页 `localStorage` 中的 `BasicToken` / `BasicToken_sysu`（页面加载时自动调用上述接口写入，每次加载都会刷新）。有效期限记录在 `_storageExpireInfo`。

## 基础配置

- **网关基址**：`https://libis.sysu.edu.cn/gateway/articlesearch/api/`
- **检索入口页**：`https://libis.sysu.edu.cn/articlesearch/web_searchingResult?high=h`
- **指纹接口**：`/useridentify/api/login-config/fingerprint`（GET，检索前自动调用，可忽略）

## 检索接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架，表单请求为 form-urlencoded 串；括号内标注含义与必填性，未确认状态照实保留。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 高级检索（主检索） | POST | `/search/asset-search@4` | 见下文「主检索请求体结构」 | 只读 |
| 检索表达式解析 | GET | `/search-tools/resolve-expression2-string-parameterized-rule` | `expression=检索表达式（必填，格式如 T=计算机、T=计算机+K=人工智能）` | 只读 |
| 检索条件回显 | POST | `/search-tools/show-as-search-condition` | 同主检索请求体 | 只读 |
| 精准匹配建议 | GET | `/search/accurate-match-asset@3` | `keyword=关键词（必填，URL 编码，多词用 ; 分隔）` | 只读 |
| 第三方数据库检索 | POST | `/thirdparty-search/thirdparty-search-main` | `{"pageIndex":页码（必填，从 1 开始），"pageSize":每页条数（必填），"rule":规则对象（必填，ruleBody 可为空串），"filterRule":过滤规则（必填，可为空），"tSearchType":第三方类型编码（必填，3=中文库，6=外文库）}` | 只读 |
| 访问指纹 | GET | `/useridentify/api/login-config/fingerprint` | 无参数 | 只读 |
| 获取访问令牌 | POST | `/jwt/api/Auth/AccessToken` | `{"orgCode":"机构代码（必填，中山大学为 sysu）","OrgTokenLink":"令牌接口地址（必填，填本接口地址）"}`（无需认证，返回 `data.token`） | 只读 |
| 行为日志上报 | POST | `/loganalysis/api/log-write/write-log` | 内部使用，无需外部调用 | 写入 |

## 文献详情页接口

文献详情页路由：`/articlesearch/web_searchingDetail?id=<文献ID>`。页内数据由以下接口提供（基址同为 `/gateway/articlesearch/api/`）。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 文献详情 | GET | `/search/detail@3` | `id=文献ID（必填）+ t=时间戳（可选，防缓存）` | 只读 |
| 参考文献 | GET | `/search/reference-literature` | `id=文献ID（必填）+ t=时间戳（可选）` | 只读 |
| 相关文献 | GET | `/search/related-article` | `id=文献ID（必填）+ count=条数（可选，默认 10）` | 只读 |
| 收藏数 | POST | `/articlecollection/getarticlecollectioncount` | `articleid=文献ID（必填），查询串传参，无请求体` | 只读 |
| AI 翻译 | POST | `/ai/AITranslationStream` | `{"text":["标题","关键词串","摘要",...]}`（text 为待翻译文本数组） | 只读（SSE 流式） |
| 数据库收录类型字典 | GET | `/search-const/available-database-collect-kind` | 无参数 | 只读辅助 |
| 全部域名友好显示 | GET | `/search-const/all-available-domain-info-friendly-show` | 无参数 | 只读辅助 |
| 全局检索设置 | GET | `/global-search-settings/global-search-settings` | 无参数 | 只读辅助 |
| 首页检索框配置 | GET | `/search-box-configure/index-search-configure` | 无参数 | 只读辅助 |

**注意**：文献 ID 必须有效（来自检索结果 `hits.source[].articleId`）；失效 ID 会导致页内详情接口不触发，正文为空。

## 主检索请求体结构

```json
{
  "aggsField": "聚合字段名（可选，传具体值不改变分面输出，null 即可）",
  "usePreference": false,
  "sortTypes": "排序类型字符串（可选，空为默认）",
  "rule": {
    "ruleBody": "规则模板字符串（必填，语法见下文）",
    "ruleParameters": [
      {"value": "检索词", "key": "@T_xxx_0_f", "displayValue": null}
    ]
  },
  "filterRule": {"ruleBody": "", "ruleParameters": []},
  "sort": "",
  "sortMode": null,
  "searchFilterRule": {"ruleBody": "", "ruleParameters": []},
  "rf": {"ruleBody": "", "ruleParameters": []},
  "requestAggsType": "聚合类型（必填，1=基础结果，2=趋势聚合，3=分面聚合）",
  "pageIndex": "页码（必填，从 1 开始）",
  "pageSize": "每页条数（必填，0-200，默认 20）",
  "keywords": "关键词汇总（必填，与检索词一致即可，影响高亮）",
  "useCE": false,
  "useSynonym": false
}
```

### ruleBody 语法

**核心规则：`ruleParameters[].key` 必须与 `ruleBody` 中的占位符完全一致，否则报「未找到的参数」或「不能解析的表达式」。key 中的数字段为占位标识，任意数字均可，多行条件时递增区分（`@T_0_0_f`、`@K_1_0_f`、`@A_2_0_f`）。**

#### 单字段条件

| 格式 | 含义 | 服务端解析结果 |
|---|---|---|
| `T=@T_0_0_f` | 标题匹配（等号，分词级，命中更宽） | `(title_all=token_xxx)` |
| `T={@T_0_0_f]` | 标题匹配（大括号，短语级，命中更严） | `(title_all=phrase_xxx)` |

#### 多字段连接

| 语法 | 含义 |
|---|---|
| `T=@T_0_0_f[*]A={@A_0_0_f]` | 标题 AND 作者 |
| `T=@T_0_0_f[+]A={@A_0_0_f]` | 标题 OR 作者 |
| `T=@T_0_0_f[-]A={@A_0_0_f]` | 标题 NOT 作者 |
| 句首 `[*]` 可省略 | `{{SECRET_xxx}}` 与 `{{SECRET_xxx}}[*]T={...` 等价 |

**行数限制**：ruleBody 支持任意多行条件（OR 连接 11 行正常返回），无服务端行数上限。行数过多时 AND 组合可能因无匹配文献而返回 0 条。

**无效格式**：
- `[*]B={@B_0_0_f]` → 「暂不支持该key值：B」（B 不是合法字段代码）
- `T=[@T_0_0_f*]` 等带星号写法 → 「未找到的参数」（无前缀匹配语法）

### requestAggsType 说明

| 值 | 含义 | 返回数据 |
|---|---|---|
| 1 | 基础结果 | `hits.total` + `hits.source` 文献列表 |
| 2 | 趋势聚合 | `postingTrend` 年份分布 |
| 3 | 分面聚合 | `clusterItems` 八个分面：限定范围/文献类型/年份/主题/语言/中图分类/学科分类/重要收录 |

三种类型均返回 `hits` 文献列表；`aggsField` 保持 null 即可。

### filterRule 与 searchFilterRule

两者结构相同，均追加到服务端查询的过滤部分，可叠加生效。**过滤条件需使用 ruleBody 语法（字段代码+检索词），不支持 key-value 形式的字段值筛选**（如 `{"value": "3", "key": "docType"}` 不生效）。

### rf 字段

- 作用：相关反馈，追加额外检索条件，与主条件 AND 组合。
- 常规调用传空 `{"ruleBody": "", "ruleParameters": []}` 即可。

### useSynonym 同义词展开

| 参数 | 效果 |
|---|---|
| `useSynonym: true` | 启用同义词扩展检索，命中数显著增加（如「计算机」扩展为「电子计算机;electronic computer;电脑;computer」），响应 `isSynonym=1`，`synonymToken` 返回扩展词列表 |
| `useSynonym: false` | 不扩展，`isSynonym=0`，`synonymToken` 为空 |

`useCE` 传入 true/false 无差异，作用未确认。`sortTypes` 传空串即可，排序效果未确认。

### 检索字段代码表

| 代码 | 显示名 | 服务端底层字段 |
|---|---|---|
| TKS | 篇关摘 | `tka_all` |
| T | 标题 | `title_all` |
| K | 关键词 | `keyword_all` |
| A | 作者 | `author_all` |
| S | 摘要 | `abstract` / `abstract_alt` |
| O | 作者单位 | `organ_all` |
| TS | 丛书名 | `title_series` |
| P | 出版物名称 | `source_all` |
| PU | 出版社 | `publisher` |
| L | 中图分类号 | `clc_code`（需精确分类号） |
| C | 学科分类号 | `cnedu_code`（需学科编码） |
| F | 基金 | `fund` |

### 逻辑运算符

| 符号 | 含义 | ruleBody 写法 |
|---|---|---|
| `[*]` | AND | `T=@T_0_0_f[*]K={@K_1_0_f]` |
| `[+]` | OR | `T=@T_0_0_f[+]K={@K_1_0_f]` |
| `[-]` | NOT | `T=@T_0_0_f[-]K={@K_1_0_f]` |

### 第三方检索类型编码

| tSearchType | 含义 | 行为 |
|---|---|---|
| 3 | 中文库 | 返回 200，`isThirdparty: true`，带中文库 `hits` |
| 6 | 外文库 | 返回 200，`isThirdparty: true`，带外文库 `hits`（单页上限 10000） |
| 4、7 | 未配置 | 返回 500「暂无第三方检索接口配置」 |
| 0、1、2、5、8、9、10 | 无效 | 返回 499「非法请求」 |

## 响应通用结构

```json
{
  "statusCode": 200,
  "data": { ... },
  "succeeded": true,
  "errors": null,
  "extras": null,
  "timestamp": 1796263339
}
```

- `statusCode`：200 成功；400 参数校验失败；499 业务参数错误；500 服务端异常
- HTTP 状态码与 statusCode 通常一致，但 401（无 Token）时 body 为空

### 主检索 data 核心结构

```json
{
  "hits": {
    "total": 135,
    "source": [
      {
        "articleId": "2031624246243",
        "articleTitle": "文献标题",
        "articleType": 3,
        "pub_year_display": 2026,
        "sourceCollection": [
          {"title": "万方中文期刊", "url": "加密串", "originalAddress": "https://www.wanfangdata.com.cn/..."}
        ]
      }
    ]
  },
  "postingTrend": [{"key": 2007, "doc_count": 0}],
  "clusterItems": [
    {"displayTitle": "限定范围", "clusterFieldName": "MO", "children": [
      {"displayTitle": "馆藏纸本资源", "value": "sysu@1", "count": 293}
    ]},
    {"displayTitle": "文献类型", "clusterFieldName": "TY", "children": [
      {"displayTitle": "期刊文献", "value": "3", "count": 88}
    ]},
    {"displayTitle": "年份", "clusterFieldName": "Y", "children": [
      {"displayTitle": "2026", "value": "2026", "count": 135}
    ]}
  ],
  "took": 370,
  "isSynonym": 0,
  "synonymToken": ""
}
```

**注意**：文献列表在 `data.hits.source`，总数在 `data.hits.total`。同一文献可能因多库收录出现多条 `hits.source` 记录，按 `articleId` 去重。`isSynonym`/`synonymToken` 反映同义词展开状态。

### 文献详情响应结构

`/search/detail@3` 的 `data` 为文献对象，字段极多（约 200+）。常用核心字段：

| 字段 | 含义 |
|---|---|
| `id` / `_id` / `rawid` | 文献标识 |
| `title` / `title_alt` | 标题（中文/别名） |
| `type` / `raw_type` / `doc_type` | 文献类型编码 |
| `author` / `author_1st` / `author_cluster` | 作者 |
| `organ` / `organ_1st` | 作者单位 |
| `abstract` / `abstract_alt` | 摘要 |
| `keyword` / `keyword_alt` | 关键词（分号分隔） |
| `doi` / `issn` / `isbn` / `cn_num` | 出版物编号 |
| `journal_name` / `journal_id` | 期刊名/期刊 ID |
| `pub_year_display` / `pub_date_display` / `year_issue` | 发表年份/日期/年卷期 |
| `volume` / `issue` / `page_info` / `begin_page` / `end_page` | 卷期页码 |
| `clc_code` / `clc_name` / `cnedu_code` / `cnedu_name` | 中图分类/学科分类 |
| `sourceCollection` | 收录来源数组，每项含 `title`（数据库名）、`originalAddress`（原文链接）、`url`（跳转加密串） |
| `extensionFields` | 扩展字段数组 |
| `ref_cnt` / `cited_cnt` / `exist_ref` | 参考文献数/被引数/是否有参考文献 |
| `fulltext_type` / `medium` / `medium_owner` | 全文类型/载体/馆藏介质 |
| `language` / `country` / `provider` | 语种/国家/数据商 |
| `fund` / `fund_info` | 基金信息 |

其他字段还包括核心期刊标记（`journal_core_mark`）、JCR/SCI/Scopus 指标（`jcr_*`、`scopus_*`、`esi_*`）、专利/法律/学位论文专用字段等，按需取用。

`/search/related-article` 的 `data` 为文献数组（默认 10 条），元素结构与检索结果 `hits.source` 一致。

`/search/reference-literature` 的 `data` 为参考文献数组（本篇为空数组）。

`/ai/AITranslationStream` 返回 `text/event-stream`（SSE），每个事件为 `data: {json}`，字段 `text` 为译文片段（逐词/逐段推送），`over` 标记是否结束：

```
data: {"success":false,"type":"message","text":"Research","over":false,...}

data: {"success":false,"type":"message","text":" on Deep Learning","over":false,...}
```

### 检索条件回显响应

`show-as-search-condition` 返回 `data` 为字符串，中文可读格式（如 `"标题=YOLO26"`），用于展示当前检索条件。

### 表达式解析响应

`resolve-expression2-string-parameterized-rule?expression=T=YOLO26` 返回主检索可用的 rule 结构：

```json
{"ruleBody": "{{SECRET_xxx}}", "ruleParameters": [{"key": "@T_xxx_t", "value": "YOLO26", "displayValue": null}]}
```

### 精准匹配建议响应

返回 `data` 为数组。常规检索词（中英文、单字、多词）均返回空数组，建议词生成条件未确认，实际用途不明。

## 典型调用示例

### 1. 标题检索

```bash
curl -X POST "https://libis.sysu.edu.cn/gateway/articlesearch/api/search/asset-search@4" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <BasicToken>" \
  -d '{
    "aggsField": null,
    "usePreference": false,
    "sortTypes": "",
    "rule": {
      "ruleBody": "T=@T_0_0_f",
      "ruleParameters": [
        {"value": "YOLO26", "key": "@T_0_0_f", "displayValue": null}
      ]
    },
    "filterRule": {"ruleBody": "", "ruleParameters": []},
    "sort": "",
    "sortMode": null,
    "searchFilterRule": {"ruleBody": "", "ruleParameters": []},
    "rf": {"ruleBody": "", "ruleParameters": []},
    "requestAggsType": 1,
    "pageIndex": 1,
    "pageSize": 20,
    "keywords": "YOLO26",
    "useCE": false,
    "useSynonym": false
  }'
```

### 2. 标题 AND 摘要组合

```json
{
  "rule": {
    "ruleBody": "T=@T_0_0_f[*]S={@S_0_0_f]",
    "ruleParameters": [
      {"value": "YOLO26", "key": "@T_0_0_f", "displayValue": null},
      {"value": "深度学习", "key": "@S_0_0_f", "displayValue": null}
    ]
  },
  "requestAggsType": 1,
  "pageIndex": 1,
  "pageSize": 20,
  "keywords": "YOLO26;深度学习"
}
```

### 3. 启用同义词扩展检索

```json
{
  "rule": {
    "ruleBody": "K=@K_0_0_f",
    "ruleParameters": [{"value": "计算机", "key": "@K_0_0_f", "displayValue": null}]
  },
  "requestAggsType": 1,
  "pageIndex": 1,
  "pageSize": 20,
  "keywords": "计算机",
  "useSynonym": true
}
```

### 4. 获取分面

```json
{
  "rule": {
    "ruleBody": "T=@T_0_0_f",
    "ruleParameters": [{"value": "YOLO26", "key": "@T_0_0_f", "displayValue": null}]
  },
  "requestAggsType": 3,
  "pageIndex": 1,
  "pageSize": 5,
  "keywords": "YOLO26"
}
```

### 5. 表达式解析

```
GET /search-tools/resolve-expression2-string-parameterized-rule?expression=T%3DYOLO26
→ {"ruleBody":"{{SECRET_xxx}}","ruleParameters":[{"key":"@T_xxx_t","value":"YOLO26","displayValue":null}]}
```

## 错误码速查

| statusCode | errors 典型文案 | 含义 |
|---|---|---|
| 200 | null | 成功 |
| 400 | "The field PageSize must be between 0 and 200." | pageSize 超限 |
| 500 | "不能解析的表达式" | ruleBody 语法错误（如裸 token 无字段前缀） |
| 500 | "未找到的参数:@T_0_0_f" | ruleBody 占位符与 ruleParameters.key 不匹配 |
| 500 | "暂不支持该key值：B" | ruleBody 使用了不存在的字段代码 |
| 499 | "非法请求" / "检索条件不能为空" | 第三方检索参数缺失或 tSearchType 无效 |
| HTTP 401 | （空响应体） | 缺少 Authorization: Bearer 头 |
