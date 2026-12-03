# 图书馆检索业务参考

## 适用范围

查询中山大学图书馆统一检索系统：高级检索、文献类型筛选、年份筛选、馆藏范围筛选、检索历史、检索建议、第三方数据库检索、精准匹配。使用前需确认存在实际执行工具和适用权限。

## 请求头与 Cookie（最简要求）

| 要素 | 必需性 | 说明 |
|---|---|---|
| 头 `Content-Type: application/json` | 必需 | POST JSON 请求必须 |
| 头 `Accept: application/json, text/plain, */*` | 建议保留 | 标准 JSON 接口 |
| 头 `Referer` | 必需 | 缺失可能返回 403（WAF） |
| 头 `User-Agent` | 建议保留 | WAF 存在 UA 黑名单策略，保留浏览器 UA 更稳妥 |
| 头 `Authorization: Bearer <BasicToken>` | 必需 | 需从 localStorage 获取 `BasicToken_sysu` 或 `BasicToken` |
| Cookie | 可省 | 公开检索接口无需登录态，但需 Bearer Token |

最简请求：`Content-Type: application/json` + `Referer: https://libis.sysu.edu.cn/` + `Authorization: Bearer <token>`；GET 参数放查询串。

## 基础配置

- **网关基址**：`https://libis.sysu.edu.cn/gateway/articlesearch/api/`
- **检索入口页**：`https://libis.sysu.edu.cn/articlesearch/web_searchingResult?high=h`
- **指纹接口**：`/useridentify/api/login-config/fingerprint`（GET，检索前自动调用）
- **Token 来源**：localStorage 中的 `BasicToken_sysu` 或 `BasicToken`

## 检索接口

第 4 列按请求格式给出参数：GET 为查询串，JSON 请求体为单行 JSON 骨架，表单请求为 form-urlencoded 串；括号内标注含义与必填性，未确认状态照实保留。

| 用户事项 | 方法 | 路径 | 请求参数（含义·必填性） | 操作性质 |
|---|---|---|---|---|
| 高级检索（主检索） | POST | `/search/asset-search@4` | 见下文「主检索请求体结构」 | 只读 |
| 检索表达式解析 | GET | `/search-tools/resolve-expression2-string-parameterized-rule` | `expression=检索表达式字符串（可选，为空时返回默认规则）` | 只读 |
| 检索条件回显 | POST | `/search-tools/show-as-search-condition` | 同主检索请求体，`requestAggsType=3` | 只读 |
| 精准匹配建议 | GET | `/search/accurate-match-asset@3` | `keyword=关键词（必填，URL 编码，多词用 ; 分隔）` | 只读 |
| 第三方数据库检索 | POST | `/thirdparty-search/thirdparty-search-main` | `{"pageIndex":页码（必填，从 1 开始），"pageSize":每页条数（必填，默认 10），"rule":规则对象（可选），"filterRule":过滤规则（可选），"tSearchType":第三方类型编码（必填，3=中文数据库，6=外文数据库）}` | 只读 |
| 访问指纹 | GET | `/useridentify/api/login-config/fingerprint` | 无参数 | 只读 |
| 行为日志上报 | POST | `/loganalysis/api/log-write/write-log` | 内部使用，无需外部调用 | 写入 |

## 主检索请求体结构

```json
{
  "aggsField": "聚合字段名（可选，docType/year/MO，不聚合时为 null）",
  "usePreference": false,
  "sortTypes": "排序类型字符串（可选，空为默认相关度，可选值见下表）",
  "rule": {
    "ruleBody": "规则模板字符串（必填，如 T=@T_xxx_0_f[*]A={@A_xxx_0_f]）",
    "ruleParameters": [
      {"value": "检索词1", "key": "@T_xxx_0_f", "displayValue": null},
      {"value": "检索词2", "key": "@A_xxx_0_f", "displayValue": null}
    ]
  },
  "filterRule": {"ruleBody": "", "ruleParameters": []},
  "sort": "排序字段（可选）",
  "sortMode": null,
  "searchFilterRule": {"ruleBody": "", "ruleParameters": []},
  "rf": {"ruleBody": "", "ruleParameters": []},
  "requestAggsType": 聚合类型（必填，1=基础聚合，2=趋势聚合，3=分面聚合）,
  "pageIndex": 页码（必填，从 1 开始）,
  "pageSize": 每页条数（必填，默认 20，最大 200）,
  "keywords": "关键词汇总字符串（必填，多词用 ; 分隔）",
  "useCE": false,
  "useSynonym": false
}
```

### ruleBody 模板说明

- `T=@T_xxx_0_f`：标题字段精确匹配
- `A={@A_xxx_0_f]`：作者字段模糊匹配（大括号表示模糊）
- `[*]A=`：逻辑与（AND）连接
- `[+]A=`：逻辑或（OR）连接
- `[-]A=`：逻辑非（NOT）连接
- 多行条件：`{{SECRET_xxx}}[*]T={@T_0_0_f][*]K={@K_1_0_f][-]A={@A_2_0_f]`，每行对应一个字段代码（T/K/A/S/O/TS/P/PU/L/C/F），key 后缀递增（_0_、_1_、_2_...）
- 字段代码见下文「检索字段代码表」

### requestAggsType 说明

| 值 | 含义 | 返回数据 |
|---|---|---|
| 1 | 基础聚合 | 总命中数、文献列表、高亮片段 |
| 2 | 趋势聚合 | `postingTrend` 年份分布统计 |
| 3 | 分面聚合 | `clusterItems` 文献类型/馆藏范围/年份等分面 |

### sortTypes 可选值（实测）

| 值 | 含义 | 备注 |
|---|---|---|
| `""` (空) | 默认/相关度 |  |
| `relevance` | 相关度 |  |
| `date_desc` | 日期降序 |  |
| `date_asc` | 日期升序 |  |
| `pubdate_desc` | 出版日期降序 |  |
| `pubdate_asc` | 出版日期升序 |  |
| `cited_desc` | 被引量降序 |  |
| `download_desc` | 下载量降序 |  |

### useCE、useSynonym 作用（实测）

| 字段 | 作用 | 实测现象 |
|---|---|---|
| `useCE` | 扩展检索/同义词展开相关 | 设为 true 时，返回的 `esJson` 中 `isSynonym` 仍为 0，具体效果需进一步验证 |
| `useSynonym` | 同义词展开 | 设为 true 时，返回的 `esJson` 中 `isSynonym` 仍为 0，具体效果需进一步验证 |

### rf 字段用途（实测）

- **相关反馈/推荐查询**：在 `ruleBody` 中追加额外条件
- 格式：`{"ruleBody": "{{SECRET_xxx}}", "ruleParameters": [{"value": "词", "key": "@T_0_0_f", "displayValue": null}]}`
- 实测：传入后，生成的 ES 查询中 `rule` 字段会包含原规则 AND rf 规则（如 `(title_all=token_xxx AND author_all=phrase_yyy) AND (title_all=token_zzz)`）

### searchFilterRule 与 filterRule 的区别（实测）

| 字段 | 作用 | 实测现象 |
|---|---|---|
| `filterRule` | 主筛选条件（文献类型、年份、馆藏范围等） | 传入后生效，影响 `hits.total` 和返回记录 |
| `searchFilterRule` | 二次检索/检索内筛选条件 | 传入后同样生效，与 `filterRule` 叠加；前端“二次检索”功能使用此字段 |

两者结构相同，均为 `{"ruleBody": "", "ruleParameters": [{"value": "3", "key": "docType", "displayValue": "期刊文献"}]}` 格式。

## 检索字段代码表

| 代码 | 显示名 | 含义 | 备注 |
|---|---|---|---|
| TKS | 篇关摘 | 题名/关键词/摘要联合检索 | 默认综合字段 |
| T | 标题 | 题名/书名/文章标题 | 最常用 |
| K | 关键词 | 主题词/关键词 |  |
| A | 作者 | 作者/编者/发明人 |  |
| S | 摘要 | 摘要/内容提要 |  |
| O | 作者单位 | 作者单位/机构 |  |
| TS | 丛书名 | 丛书/系列书名 |  |
| P | 出版物名称 | 期刊名/会议名/报纸名 |  |
| PU | 出版社 | 出版社/发行单位 |  |
| L | 中图分类号 | 中国图书馆分类法分类号 |  |
| C | 学科分类号 | 学科分类/杜威分类等 |  |
| F | 基金 | 基金项目/资助编号 |  |

## 匹配类型

| 前端显示 | 规则体现 | 说明 |
|---|---|---|
| 模糊 | 字段代码用大括号 `{@A_xxx}` | 包含匹配 |
| 精确 | 字段代码用等号 `T=@T_xxx` | 精确匹配 |

## 逻辑运算符

| 符号 | 含义 | ruleBody 中写法 |
|---|---|---|
| AND | 且 | `[*]A=` |
| OR | 或 | `[+]A=` |
| NOT | 非 | `[-]A=` |

## 文献类型代码表（docType / 筛选值）

| 值 | 显示名 | 备注 |
|---|---|---|
| 1 | 图书 |  |
| 3 | 期刊文献 |  |
| 4 | 学位论文 |  |
| 5 | 标准 |  |
| 6 | 会议 | 会议论文/会议录 |
| 7 | 专利 |  |
| 8 | 法律法规 |  |
| 9 | 成果 | 科技成果/研究成果 |
| 10 | 多媒体 | 音视频/电子资源 |
| 11 | 报纸 |  |
| 12 | 科技报告 | 技术报告/研究报告 |
| 14 | 资讯 | 新闻资讯/行业资讯 |
| 17 | 司法案例 | 法律判例/案例 |

筛选时通过 `filterRule.ruleParameters` 传入，格式：`{"value": "1", "key": "docType", "displayValue": "图书"}`。

## 馆藏范围代码表（MO 字段）

| 值 | 显示名 | 备注 |
|---|---|---|
| sysu@1 | 馆藏纸本资源 | 实体馆藏 |
| sysu@2 | 馆藏电子资源 | 全文电子资源 |

筛选时通过 `filterRule.ruleParameters` 传入，格式：`{"value": "sysu@1", "key": "MO", "displayValue": "馆藏纸本资源"}`。

## 年份筛选

- 字段名：`year`
- 值：四位数年份字符串，如 `"2024"`
- 支持范围：检索结果中 `postingTrend` 返回的年份区间（约 2007–2026）

## 响应通用结构

```json
{
  "statusCode": 200,
  "data": { ... },
  "succeeded": true,
  "errors": null,
  "extras": null,
  "timestamp": 1796229388
}
```

- `statusCode`：业务状态码，200 成功，400 参数校验失败，499 业务参数错误，500 服务端异常
- `succeeded`：布尔成功标志
- `errors`：失败时的错误信息
- `data`：成功时的业务数据，结构随接口而异

### 主检索成功响应 data 结构（requestAggsType=1/2 时）

```json
{
  "searchJournal": false,
  "bookGuide": false,
  "isThirdparty": false,
  "patent": false,
  "highlightToken_Regex": null,
  "postingTrend": [{"key": 2024, "doc_count": 22}, ...],
  "clusterItems": [
    {"displayTitle": "限定范围", "value": null, "count": 0, "clusterFieldValue": 39, "clusterFieldName": "MO", "children": [
      {"displayTitle": "馆藏纸本资源", "value": "sysu@1", "count": 293, "clusterFieldValue": 39, "clusterFieldName": "MO", "children": []},
      {"displayTitle": "馆藏电子资源", "value": "sysu@2", "count": 1526, "clusterFieldValue": 39, "clusterFieldName": "MO", "children": []}
    ]},
    {"displayTitle": "文献类型", "value": null, "count": 0, "clusterFieldValue": null, "clusterFieldName": null, "children": [
      {"displayTitle": "图书", "value": "1", "count": 1489, "clusterFieldValue": 39, "clusterFieldName": "MO", "children": []},
      {"displayTitle": "期刊文献", "value": "3", "count": 190, "clusterFieldValue": 39, "clusterFieldName": "MO", "children": []}
    ]},
    {"displayTitle": "年份", "value": null, "count": 0, "clusterFieldValue": null, "clusterFieldName": null, "children": [
      {"displayTitle": "2024", "value": "2024", "count": 22, "clusterFieldValue": null, "clusterFieldName": "year", "children": []}
    ]}
  ],
  "records": [...],
  "total": 1819,
  "pageIndex": 1,
  "pageSize": 20
}
```

### 精准匹配建议响应 data 结构

```json
[]
```
返回建议词数组，空数组表示无建议。

### 第三方检索错误响应示例

```json
{
  "statusCode": 499,
  "data": null,
  "succeeded": false,
  "errors": "检索条件不能为空",
  "extras": null,
  "timestamp": 0
}
```

## 第三方检索 tSearchType 编码表（实测）

| 值 | 含义 | 备注 |
|---|---|---|
| 1 | 未知 | 返回 499 "非法请求" |
| 2 | 未知 | 返回 499 "非法请求" |
| 3 | 中文数据库 | 成功，返回 `isThirdparty: true` |
| 4 | 未知 | 返回 500 "暂无第三方检索接口配置" |
| 5 | 未知 | 返回 499 "非法请求" |
| 6 | 外文数据库 | 成功，返回 `isThirdparty: true`，命中数大 |
| 7 | 未知 | 返回 499 "非法请求" |
| 8 | 未知 | 返回 499 "非法请求" |
| 9 | 未知 | 返回 499 "非法请求" |
| 10 | 未知 | 返回 499 "非法请求" |

## 分页与排序

- 分页：`pageIndex`（从 1 开始），`pageSize`（默认 20，**最大 200**，超出返回 400 "The field PageSize must be between 0 and 200."）
- 排序：`sortTypes` 可传上表值，具体可选值以前端下拉为准
- **不支持游标/滚动分页**：测试 `scroll_id`、`cursor`、`after`、`search_after` 均无效，响应中无对应字段

## 典型调用示例

### 1. 标题模糊检索“计算机”，获取基础结果与分面

```bash
curl -X POST "https://libis.sysu.edu.cn/gateway/articlesearch/api/search/asset-search@4" \
  -H "Content-Type: application/json" \
  -H "Referer: https://libis.sysu.edu.cn/" \
  -H "Authorization: Bearer <BasicToken>" \
  -d '{
    "aggsField": null,
    "usePreference": false,
    "sortTypes": "",
    "rule": {
      "ruleBody": "T=@T_0_0_f[*]A={@A_0_0_f]",
      "ruleParameters": [
        {"value": "计算机", "key": "@T_0_0_f", "displayValue": null},
        {"value": "计算机", "key": "@A_0_0_f", "displayValue": null}
      ]
    },
    "filterRule": {"ruleBody": "", "ruleParameters": []},
    "sort": "",
    "sortMode": null,
    "searchFilterRule": {"ruleBody": "", "ruleParameters": []},
    "rf": {"ruleBody": "", "ruleParameters": []},
    "requestAggsType": 2,
    "pageIndex": 1,
    "pageSize": 20,
    "keywords": "计算机;计算机",
    "useCE": false,
    "useSynonym": false
  }'
```

### 2. 组合筛选：标题含“计算机” AND 文献类型=期刊文献 AND 年份=2024

```json
{
  "rule": {
    "ruleBody": "T=@T_0_0_f[*]A={@A_0_0_f]",
    "ruleParameters": [
      {"value": "计算机", "key": "@T_0_0_f", "displayValue": null},
      {"value": "计算机", "key": "@A_0_0_f", "displayValue": null}
    ]
  },
  "filterRule": {
    "ruleBody": "",
    "ruleParameters": [
      {"value": "3", "key": "docType", "displayValue": "期刊文献"},
      {"value": "2024", "key": "year", "displayValue": "2024"}
    ]
  },
  "requestAggsType": 1,
  "pageIndex": 1,
  "pageSize": 20,
  "keywords": "计算机;计算机"
}
```

### 3. 高级检索多行：标题=计算机 AND 关键词=人工智能 NOT 作者=机器学习

```json
{
  "rule": {
    "ruleBody": "T=@T_0_0_f[*]T={@T_0_0_f][*]K={@K_1_0_f][-]A={@A_2_0_f]",
    "ruleParameters": [
      {"value": "计算机", "key": "@T_0_0_f", "displayValue": null},
      {"value": "计算机", "key": "@A_0_0_f", "displayValue": null},
      {"value": "人工智能", "key": "@K_1_0_f", "displayValue": null},
      {"value": "人工智能", "key": "@A_1_0_f", "displayValue": null},
      {"value": "机器学习", "key": "@T_2_0_f", "displayValue": null},
      {"value": "机器学习", "key": "@A_2_0_f", "displayValue": null}
    ]
  },
  "requestAggsType": 1,
  "pageIndex": 1,
  "pageSize": 20,
  "keywords": "计算机;计算机;人工智能;人工智能;机器学习;机器学习"
}
```

### 4. 仅获取分面聚合（不返回文献列表）

```json
{
  "aggsField": "docType",
  "requestAggsType": 3,
  "pageIndex": 1,
  "pageSize": 0,
  "keywords": "计算机;计算机"
}
```

### 5. 第三方数据库检索（中文库 tSearchType=3）

```json
{
  "pageIndex": 1,
  "pageSize": 10,
  "rule": {
    "ruleBody": "T=@T_0_0_f[*]A={@A_0_0_f]",
    "ruleParameters": [
      {"value": "计算机", "key": "@T_0_0_f", "displayValue": null},
      {"value": "计算机", "key": "@A_0_0_f", "displayValue": null}
    ]
  },
  "filterRule": {"ruleBody": "", "ruleParameters": []},
  "tSearchType": 3
}
```

## 错误码速查

| statusCode | errors 典型文案 | 含义 |
|---|---|---|
| 200 | null | 成功 |
| 400 | "The field PageSize must be between 0 and 200." | 参数校验失败 |
| 499 | "检索条件不能为空" / "非法请求" / "Value cannot be null. (Parameter 'condition')" | 请求体缺失必要字段或 rule 为空 |
| 500 | "暂不支持该key值：B" / "暂无第三方检索接口配置" | 服务端规则解析异常或功能未配置 |

## 待确认 / 未完全验证项

- `useCE`、`useSynonym` 具体触发条件与效果（疑为扩展检索/同义词展开，但实测 `isSynonym` 均为 0）
- `rf` 字段完整用途（疑为相关反馈/推荐，实测会追加到 ES 查询 rule 中）
- `searchFilterRule` 与 `filterRule` 的精确业务边界（前端“二次检索”使用前者）
- 第三方检索 `tSearchType` 完整编码表（已知 3=中文，6=外文，其余多为 499/500）
- 是否支持检索历史/保存检索/订阅检索相关接口（前端有"订阅此检索""收藏"入口，但点击未触发可观测 API 请求，疑需登录态或为前端本地功能）
- 高级检索多行条件的最大行数限制
- `sortTypes` 除上表外是否还有其他值（如前端显示的"综合排序"对应何值）