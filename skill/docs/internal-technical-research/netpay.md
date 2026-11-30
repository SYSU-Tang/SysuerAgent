# 网费在线系统接口参考（浏览器实测）

中山大学网络与信息中心网费在线系统 `netpay.sysu.edu.cn` 的完整接口索引。
每个接口都标注了 2026-11-28 用学生账号在真实浏览器（Chrome 158 + agent-browser HAR 录制）
逐页实测的结果，并附响应字段含义与示例。

共 23 个接口：16 个 `/netpay/c/site/*` 业务接口、2 个 `/netpay/*.do` 表单接口、
2 个支付跳转表单、3 个 CAS 登录相关入口。

> 本文只整理**网费在线系统自身**的接口。支付网关
> `fee.sysu.edu.cn`（微信/支付宝聚合支付）与财务清算系统
> `cwxt.sysu.edu.cn/FundingClearingSystem` 属于外部系统，其内部接口不在本文范围，
> 只记录 netpay 侧生成的跳转表单。

## 调用硬规则

1. **所有接口都是 `POST`，请求体是 `application/x-www-form-urlencoded`**。
   前端 `$.ajaxSetup({type:"POST", traditional:true})` 已在 `static/js/default.js` 全局设定，
   因此 `serviceIds` / `months` / `moneys` 这类数组会展开成重复键：
   `serviceIds=1&serviceIds=2`。
   **必须显式带上 `Content-Type: application/x-www-form-urlencoded`**——
   jQuery 的 `ajaxSettings.contentType` 默认就是它并由浏览器自动发送，
   但 `requests` / `curl` 不显式指定时**不会发这个头**，服务端按表单解析失败，
   写接口直接返回 `InvocationTargetException` 错误（详见「实测方法与复现」中的对照）。
2. 建议使用`curl.exe --noproxy '*'` 可用。
3. **鉴权只认 `JSESSIONID` Cookie**（由 CAS 登录后 `netpay` 下发）。
   `BIGipServerPool_netpay.sysu.edu.cn` 是负载均衡 cookie，随手带上即可。
   未登录时 HTTP 仍是 **200**，但响应头带 `ex-err-type: 1`，前端据此跳 `/netpay/casLogin`。
4. **响应是「用户 JSON + 分隔线 + 业务内容」两段拼接**，不是标准 JSON：

   ```
   {用户信息 JSON}
   ==============================
   <业务 HTML 片段 或 JSON>
   ```

   分隔线固定为 30 个 `=`。前端 `default.js` 用 `text.indexOf('==============================')`
   切分，前半段 `eval` 成 `user` 对象，后半段原样交给 `perform(user, data)`。
   **直接 `JSON.parse` 整个响应会失败**，必须先按分隔线切。
5. **响应体是 HTML 表格片段，不是 JSON**。列表类接口返回 `<table id="row">`，
   前端直接 `$('#all-services').html(data)` 插入 DOM。
   **例外**：`findPersonByNetID`、`findPersonById`、`savePersonMobile` 三个
   Ext 组件接口返回纯 JSON，整个响应没有分隔线。
6. **空列表标记是 `<tr class='empty'>`**：无数据时表格里只有一行
   `<tr class="empty"><td colspan="N">没有查询到您需要的记录。</td></tr>`，
   它也占一列位。解析方**必须先过滤 `class` 含 `empty` 的行**，
   否则按列取值会直接越界（实测 0 订单的新账号必踩）。
7. **`personal` 参数是核心开关**：`personal=1` 取个人入网服务，`personal=0` 取单位入网服务。
   实测同一账号 `bills` 在 `personal=1` 下返回「个人入网服务，共1条」，
   在 `personal=0` 下返回「单位入网服务，共0条」。该值由页面内
   `var isOrgAdmin = false/true` 决定：普通用户在 `my/*.jsp` 传 `1`，
   单位管理员在 `unit/*.jsp` 传 `0`。
8. **续费金额由前端算好再传**（`calcServFee`），服务端不重算。`moneys` 传什么就收什么，
   伪造金额是真实风险点，见文末「安全注意」。

## 认证与错误

### 登录入口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `netpay/casLogin` | 跳转 `https://cas.sysu.edu.cn/cas/login?service=https%3A%2F%2Fnetpay.sysu.edu.cn%2Fnetpay%2FcasLogin`，CAS 登录后 302 回 `netpay` 并下发 `JSESSIONID` |
| `GET` | `netpay/casLogout` | 注销，页面右上角「注销」链接 |
| `GET` | `netpay/index.jsp` | 首页；进入即调 `site/info` |

### 未登录响应

HTTP 状态码仍是 `200`，靠响应头区分：

```http
HTTP/1.1 200 200
Content-Type: text/html;charset=utf-8
ex-err-type: 1
```

```json
{
    "success": false,
    "contentTypeIsValid": true,
    "msg": "尊敬的用户，无法检验您的登陆信息，您的当前登陆可能已经由于超时而失效，请重新登陆系统。",
    "det": ""
}
```

### 业务异常响应

写操作参数不合法时返回同一形状，`msg` 是中文提示，`det` 是 Java 堆栈
（`java.lang.reflect.InvocationTargetException` + `com.campusoft.netc.web.gv.GroovyController`）。
**`det` 会把服务端框架细节暴露给前端，不要在对外产品里直接回显。**

```json
{
    "success": false,
    "contentTypeIsValid": true,
    "msg": "<中文错误提示>",
    "det": "java.lang.reflect.InvocationTargetException\n\tat ..."
}
```

> 实测发现：服务端把 `msg` 里的中文**写成了 ASCII 问号**，响应里实际是
> `"msg": "??????????????????????????????"`（原始字节全是 `0x3F`），
> 不是终端显示问题。**错误文案在服务端就已经丢失**，只能靠 `det` 里的堆栈定位。


另有一类**空响应**：`cancelOrder`、`stop`、`resume` 在参数无效时返回
`HTTP 200` 且 `Content-Length: 0`，body 完全为空。前端不读 body，
靠 `success` 回调 + `window.location.reload()` 判断，所以**脚本调用时必须另行验证状态**。

## 用户信息对象（每个响应都带）

响应第一段固定是当前登录用户（学生账号实测）：

```json
{
    "id": 708168,
    "admin": false,
    "netid": "tangxb6",
    "sn": "201812345678",
    "xm": "张三",
    "bmh": "76120",
    "bmmc": "电子与信息工程学院（微电子学院）",
    "campusCard": "",
    "discriminator": "3",
    "groupString": "",
    "unitManager": true,
    "address": "",
    "homePhone": "",
    "officePhone": "",
    "mobile": "",
    "email": "user@example.com"
}
```

| 字段 | 含义 | 示例 |
| --- | --- | --- |
| `id` | 用户主键，`person` 表 ID | `708168` |
| `admin` | 是否系统管理员 | `false` |
| `netid` | NetID 登录名 | `tangxb6` |
| `sn` | 学号 / 工号 | `201812345678` |
| `xm` | 姓名 | `张三` |
| `bmh` | 部门编号 | `76120` |
| `bmmc` | 部门名称 | `电子与信息工程学院（微电子学院）` |
| `campusCard` | 校园卡号 | `""`（未绑定） |
| `discriminator` | 用户类型：`2`=教工，`3`=学生 | `"3"` |
| `groupString` | 用户组 / 权限组标识 | `""` |
| `unitManager` | 是否单位管理员（决定 `personal` 取 0 还是 1） | `true` |
| `address` | 联系地址 | `""` |
| `homePhone` | 家庭电话 | `""` |
| `officePhone` | 办公电话 | `""` |
| `mobile` | 手机号 | `""` |
| `email` | 电子邮箱 | `user@example.com` |

> `orders` 与 `saveInfo` 的响应里**没有** `netid` / `sn` / `address` / `mobile` / `email`，
> 但**多了 `sfzh`**（身份证号）。这两个接口暴露的字段集与其它接口不一致，
> 抓包时不要假设字段一定齐全。

## 1. 会话与个人信息

### 1.1 我的信息 / 首页当前用户

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/info` | 200 | 无 | 用户 JSON + `{success: true}` |

响应第二段是 `{success: true}`（Ext JSON 格式，非 HTML）。

调用方：`static/js/index.js`、`static/js/account.js`。

### 1.2 保存个人信息

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/saveInfo` | 200 | 表单字段见下 | 用户 JSON + `{success: true}` |

`my/account.jsp` 的 `<form id='form' action="/netpay/c/site/saveInfo" method="post">`，
字段：

| 参数 | 含义 | 示例 | 校验 |
| --- | --- | --- | --- |
| `email` | 电子邮箱 | `user@example.com` | 必填，合法邮箱 |
| `mobile` | 手机号 | `13800000000` | 必填，11 位数字 |
| `homePhone` | 家庭电话 | `020000000` | 可选，8 位数字 |
| `officePhone` | 办公电话 | `020000000` | 可选，8 位数字 |
| `allPhone` | 隐藏字段，合计电话 | | 服务端字段 |
| `address` | 联系地址 | `广州市海珠区` | 可选，最长 30 |

> 实测传空值会写入空串，**不会**清空已有非空值之外的其它字段。
> 该接口只更新联系方式，不改 `netid` / `sn` / `xm` / `bmmc`。

## 2. 个人网络服务

### 2.1 个人服务列表（可续费）

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/bills` | 200 | `personal=1` | 服务表格 HTML |

请求参数：

| 参数 | 含义 | 示例 | 可空 |
| --- | --- | --- | --- |
| `personal` | `1`=个人服务，`0`=单位服务 | `1` | 否 |
| `sortValue` | 排序：`0`服务升序，`1`服务降序，`2`过期日期升序，`3`过期日期降序 | `0` | 是 |
| `pageNo` | 页码，从 1 开始 | `1` | 是 |
| `pageSize` | 每页条数 | `20` | 是 |
| `account` | 传任意值（`account`）触发列表重载 | `account` | 是 |

响应 HTML 表格列（实测 11 列）：

| 列 | 标题 | 内容 |
| --- | --- | --- |
| 1 | 序号 | 行序号 |
| 2 | 服务 | 服务账号（= NetID） |
| 3 | 校区（园） | `东` / `南` / `北` / `珠海` |
| 4 | 地址 | `未定` |
| 5 | MAC 地址 | `--` |
| 6 | 部门 | 部门全称 |
| 7 | 使用者 | 姓名 |
| 8 | 状态 | `在用` / `已暂停` |
| 9 | 过期日期 | `2026-12-08` |
| 10 | 续费时长 | `<select class='feeSel' c='101' s='1268515' e='2026-12-08' l='tangxb6'>` |
| 11 | 金额 | `<span id='1268515-fee'>0.0</span>` |

`feeSel` 下拉框的属性是**续费下单的关键参数**：

| 属性 | 含义 | 示例 |
| --- | --- | --- |
| `s` | 服务 ID（下单传 `serviceIds`） | `1268515` |
| `c` | 业务类型 ID（决定单价） | `101` |
| `e` | 当前过期日期 | `2026-12-08` |
| `l` | 服务账号 | `tangxb6` |

选项值：`0`=--、`1..11`=1~11 个月、`12`=1 年、`24`=2 年。

响应尾部还有分页脚本：

```html
<script>
	var size = 1;
	if(size==20||size==50||size==100){
		document.getElementById("select").value="0";
	}else{
		document.getElementById("select").value=1;
	}
</script>
```

`size` 即当前 `pageSize` 回显值。

### 2.2 单位服务列表

与 2.1 **同一个接口**，只需把 `personal` 改成 `0`：

```powershell
curl.exe -sS --noproxy '*' -X POST `
  -H "Cookie: JSESSIONID=..." `
  -H "Referer: https://netpay.sysu.edu.cn/netpay/unit/pay.jsp" `
  -H "X-Requested-With: XMLHttpRequest" `
  "https://netpay.sysu.edu.cn/netpay/c/site/bills" -d "personal=0"
```

实测响应：`单位入网服务，共0条。`（本账号不是单位管理员，故为空）。

## 3. 暂停与恢复

### 3.1 可暂停/恢复的服务列表

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/stopAndResumeList` | 200 | `personal=1` | 服务表格 HTML |

表格 10 列：序号、服务、地址、MAC 地址、部门、使用者、状态、过期日期、**暂停日期**、操作。

> **注意过期日期格式**：本表的过期日期是英文格式 `Dec 8, 2026`（`MMM d, yyyy`），
> 而 `bills` 表是 `yyyy-M-d`。客户端解析过期日期必须同时兼容两种格式；
> `暂停日期` 列在未暂停时为 `--`。

操作列直接给出后端参数：

```html
<a href='javascript:void(0)' onclick='stop("1268515",10)'>暂停</a>
```

第二个参数是**剩余有效期天数**，前端据此判断是否够 30 天。

### 3.2 暂停网络服务

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/stop` | 200（无效 id 时 body 为空） | `serviceId` | 空 body |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `serviceId` | 服务 ID（来自 3.1 的 `stop(...)` 第一个参数） | `1268515` |

**业务约束（前端强制，服务端也应校验）**：剩余有效期 ≥ 30 天才允许暂停；
暂停最短 7 天；即时生效。

### 3.3 恢复网络服务

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/resume` | 200（无效 id 时 body 为空） | `serviceId` | 空 body |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `serviceId` | 服务 ID | `1268515` |

**业务约束**：暂停满 7 天才可正常恢复；提前恢复本次暂停作废且过期日期不顺延。
服务类型 `NetService` 与 `NoCertificateNetService` 都受此限制。

## 4. 新开户交费

### 4.1 可开户项目列表

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/initPay` | 200 | `personal=1` | 开户项目表格 HTML |

表格 10 列：序号、服务、地址、MAC 地址、部门、使用者、状态、续费时长、**费用类型**、金额。

`personal=1` 与 `personal=0` 实测返回**完全一致**（本账号无可开户项目，两种都返回
「没有查询到您需要的记录。」），说明该接口不按个人/单位过滤。

「费用类型」列区分三类费用，前端按 `businessId` 分别计价：

| 类型 | businessId | 计价 |
| --- | --- | --- |
| 学生网络管理费 | `101` | 30 元/月；满 12 月按 300 元/年 |
| 教职工网络管理费 | `102` | 30 元/月；满 12 月按 360 元/年 |
| B 类学生/教工网络费 | `222` / `263` | 45 元/月；满 12 月按 540 元/年 |
| 单位网络管理费 | `105` | 15 元/月；满 12 月按 150 元/年 |
| 单位网络管理费（机房、图书馆电子阅览室） | `106` | 30 元/月（不按 12 月封顶） |

## 5. 资源服务续费（单位）

### 5.1 资源服务列表

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/resource` | 200 | `personal=1` | 资源表格 HTML |

表格 8 列：类型、资源、地址、部门、状态、过期日期、续费时长、金额。

`personal` 对本接口**无区分作用**（`1` 与 `0` 实测一致）。

资源类单价（前端 `resource.js` 的 `calcServFee`）：

| 资源 | businessId | 年费 |
| --- | --- | --- |
| 域名 | `112` | 100 元 |
| 公用工作邮箱 | `141` | 0 元 |
| 标准型虚拟机（机关） | `302` | 600 元 |
| 标准型虚拟机（学院） / 高级型虚拟机（机关） | `303` / `305` | 1200 元 |
| 标准型虚拟机（附属） / 高级型虚拟机（学院） | `304` / `306` | 2400 元 |
| 高级型虚拟机（附属） | `307` | 4800 元 |
| 代理主机 | `107` | `3000 + 30 × 台数` |

代理主机的 `feeSel` 多一个属性 `splitcount`，记录台数：

```html
<select class='feeSel' c='107' splitcount='3' ...>
```

## 6. 单位服务管理

### 6.1 服务与使用人列表

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/listServices` | 200 | `personal=0` | 服务表格 HTML |

表格 11 列：序号、服务、MAC 地址、部门、校区（园）、**楼号**、**房号**、使用者、**手机号码**、状态、操作。

操作列直接给出 `modify` 的全部入参：

```html
<a href='javascript:void(0)'
   onclick='modify("708168","1268515","","","未定","","张三","","")'>编辑</a>
```

依次是 `personId`、`serviceId`、MAC 地址、IP 地址、楼号、房号、使用者、手机号、`user_id`。

### 6.2 按 NetID 查用户

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/findPersonByNetID` | 200 | `netId` | Ext JSON |

请求：

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `netId` | 要查询的 NetID | `tangxb6` |

响应（实测命中）：

```json
{
    "success": true,
    "totalProperty": 1,
    "data": {
        "ID": 708168,
        "ZGH": "201812345678",
        "EMAIL": "user@example.com",
        "NETID": "tangxb6",
        "NAME": "张三",
        "MASKEDMOBILE": null,
        "DISCRIMINATOR": "3"
    }
}
```

查不到时 `data` 为 `undefined`（前端提示「未找到该NetID。」）。

本接口同样是**纯 Ext JSON**，没有 `=====` 分隔线。


### 6.3 按用户 ID 查用户

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/findPersonById` | 200 | `id`、`name` | Ext JSON |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `id` | **服务记录上的 `user_id`**（不是用户主键 `personId`） | `1268515` 对应服务上的 `user_id` |
| `name` | 联系人姓名 | `张三` |

> **注意这个坑**：前端 `modifyService.js` 里，调用方传的
> `var user_id = serviceForm.getForm().findField('user_id').getValue()`，
> 即**服务上的 `user_id`**，而不是 `modify()` 的第一个参数 `personId`。
> 实测传 personId（`708168`）时返回 `{"success":true,"id":"0"}`——
> 看起来成功，其实是没查到。

id 不存在或类型不匹配时实测返回：

```json
{"success": true, "id": "0"}
```

`id` 为字符串 `"0"` 表示未命中。前端据此提示「未找到该 NetID。」并重置表单。

本接口是**纯 Ext JSON**，整个响应就是一个 JSON 对象，**没有** `=====` 分隔线，
与 1.x / 2.x 那种「用户 JSON + 分隔线 + HTML」的形式不同。


### 6.4 保存用户手机号

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/savePersonMobile` | 200 | `user_id`、`mobile` | Ext JSON |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `user_id` | 用户主键 | `708168` |
| `mobile` | 手机号（11 位，`/^1[3-9]\d(?:\d{4}\|\*{4})\d{4}$/`） | `13800000000` |

响应：

```json
{"success": true, "totalProperty": 1, "data": {"MOBILE": "13800000000"}}
```

### 6.5 保存 IP 服务配置

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/saveIpService.do` | 403（未授权时） | 见下 | HTML / JSON |

注意路径是 **`.do` 后缀**，不在 `/netpay/c/site/` 命名空间下。

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `personId` | 使用人主键 | `708168` |
| `serviceId` | 服务 ID | `1268515` |
| `buildingNo` | 楼号 | `A101` |
| `roomNo` | 房号 | `201` |
| `contactName` | 联系人姓名 | `张三` |
| `contactPhone` | 联系电话 | `13800000000` |
| `user_id` | 用户主键（与 `personId` 一般相同） | `708168` |

未登录时返回 **HTTP 403** + Tomcat 的「资源或业务被限制访问 Access Forbidden」页面。

## 7. 下单与支付

### 7.1 生成网银订单（微信/支付宝）

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/prepareOrder` | 200 | `type`、`serviceIds[]`、`months[]`、`moneys[]` | 支付跳转表单 HTML |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `type` | 支付场景，固定 `web` | `web` |
| `serviceIds` | 服务 ID 数组（重复键展开） | `1268515&serviceIds=1268516` |
| `months` | 续费月数数组，与 serviceIds 一一对应；**支持小数**，`0.5` 即 15 天（实测通过并出表单，但网页端下拉无此档） | `1&months=2`；`months=0.5` |
| `moneys` | 金额数组，与 serviceIds 一一对应 | `30&moneys=60` |

`my/pay.jsp` 单条示例：

```powershell
curl.exe -sS --noproxy '*' -X POST `
  -H "Cookie: JSESSIONID=..." `
  -H "Referer: https://netpay.sysu.edu.cn/netpay/my/pay.jsp" `
  -H "X-Requested-With: XMLHttpRequest" `
  "https://netpay.sysu.edu.cn/netpay/c/site/prepareOrder" `
  -d "type=web&serviceIds=1268515&months=1&moneys=30"
```

响应（实测成功下单）：

```html
<form action='https://fee.sysu.edu.cn/gateway/unifiedorder/pagepay' method='post'>
		<input type='hidden' name='mch_id' value='sysuNetFee'/>
		<input type='hidden' name='out_trade_no' value='2026112803446663'/>
		<input type='hidden' name='scene' value='web'/>
		<input type='hidden' name='page_url' value='https://netpay.sysu.edu.cn/netpay/gneteReceipt'/>
		<input type='hidden' name='notify_url' value='https://netpay.sysu.edu.cn/netpay/gneteBgReceipt'/>
		<input type='hidden' name='person_code' value='201812345678'/>
		<input type='hidden' name='charset' value='utf-8'/>
	    <input type='hidden' name='timestamp' value='20261128204610762'/>
	    <input type='hidden' name='time_expire' value='1440'/>
		<input type='hidden' name='version' value='2.0'/>
		<input type='hidden' name='pay_info' value='{"total_money":"30.0","items":[{"item_code":"128","item_money":"30.0"}]}'/>
		<input type='hidden' name='sign' value='3A70F1F8A99FCC0C733DBA7E1322F272'/>
</form>
```

| 表单字段 | 含义 |
| --- | --- |
| `mch_id` | 商户号，固定 `sysuNetFee` |
| `out_trade_no` | **netpay 生成的订单号**（也是后续 `continueToPay` / `cancelOrder` 的入参） |
| `scene` | 场景，固定 `web` |
| `page_url` | 支付完成后的前台回跳页 |
| `notify_url` | 支付结果异步通知地址（服务端） |
| `person_code` | 缴费人学号/工号 |
| `timestamp` | 毫秒时间戳 |
| `time_expire` | 订单有效期（分钟），实测 `1440` |
| `version` | 网关版本，实测 `2.0` |
| `pay_info` | JSON 字符串，含 `total_money` 与 `items[]`（`item_code` / `item_money`） |
| `sign` | 签名（32 位大写十六进制） |

前端拿到这段 HTML 后，塞进 `#submitArea` 并 `submit()` 到新窗口，跳转支付网关。

### 7.2 生成校内转账订单

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/prepareOrder2` | 200 | `type`、`serviceIds[]`、`months[]`、`moneys[]`、`remark` | 支付跳转表单 HTML |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `type` | 固定 `financial` | `financial` |
| `serviceIds` | 服务 ID 数组 | `1268515` |
| `months` | 续费月数数组 | `1` |
| `moneys` | 金额数组 | `30` |
| `remark` | 备注（`initPay` 场景下含开户费/建网费 `poundage`） | `""` |

响应：

```html
<form action='https://cwxt.sysu.edu.cn/FundingClearingSystem/CBS/addTbTempOrderInformations' method='post'>
	<input type='hidden' name='post_Object' value='{"orderId":"2026112803446664","orderAmount":"30.0","orderReason":"%E7%BD%91%E7%BB%9C%E7%AE%A1%E7%90%86%E8%B4%B9","orderRemark":"","busInfoCode":"wf","check":"C03580A73615B58AC41D38E1EF844C3E"}'></input>
</form>
```

`post_Object` 解码后：

```json
{
  "orderId": "2026112803446664",
  "orderAmount": "30.0",
  "orderReason": "网络管理费",
  "orderRemark": "",
  "busInfoCode": "wf",
  "check": "C03580A73615B58AC41D38E1EF844C3E"
}
```

### 7.3 继续网银支付

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/continueToPay` | 200 | `out_trade_no` | 支付跳转表单 HTML |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `out_trade_no` | 订单号 | `2026112803446663` |

响应结构与 7.1 相同（同一个 `fee.sysu.edu.cn` 表单），但 `time_expire` 字段不再出现
（续单不重新计时）。

### 7.4 继续校内转账支付

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/continueToPay2` | 200 | `out_trade_no` | 支付跳转表单 HTML |

响应结构与 7.2 相同。

### 7.5 取消订单

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/cancelOrder` | 200（body 为空） | `orderId`、`type` | 空 body |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `orderId` | 订单号 | `2026112803446663` |
| `type` | 订单类型：`web`=网银，`financial`=校内转账 | `web` |

实测取消后订单状态变为「已取消」，且订单列表出现该记录。
**`type` 必须与订单实际类型匹配**：对 `web` 订单传 `financial` 会取消失败
（状态仍为「未付款」）。

> 本轮 A/B 复测补充：取消类型不匹配时响应同样是 **200 + 空 body**，
> 无任何错误提示；只能从订单列表回显状态才能发现取消未生效。
> 这与 `stop` / `resume` 的空响应行为一致，是本系统的通用模式。

### 7.6 订单转他人支付（授权代付）

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/authorizeOrder` | 表单提交（未实测成功） | `orderId`、`select`、`input` | Ext JSON `msg` |

注意路径是 `/netpay/authorizeOrder`，**不在** `/netpay/c/site/` 命名空间下。

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `orderId` | 要授权的订单号（隐藏字段） | `2026112303443225` |
| `select` | 代付者标识类型：`1`=NetID，`2`=职工号/学号 | `1` |
| `input` | 代付者标识，最长 15 字符 | `tangxb6` |

### 7.7 取消代付

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/cancelAuthorize` | 200 | `orderId` | 两段式响应 |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `orderId` | 订单号 | `2026112303443225` |

## 8. 我的订单

### 8.1 订单列表

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/orders` | 200 | `pageNo` | 订单表格 HTML |

| 参数 | 含义 | 示例 | 可空 |
| --- | --- | --- | --- |
| `pageNo` | 页码，从 1 开始 | `1` | 是 |

表格 10 列：订单号、所有者、金额、支付方式、订单时间、订单状态、服务（条数）、代支付者、明细、操作。

实测行示例：

```html
<tr class="odd">
	<td style="text-align:center">		2026112303443225
</td>
	<td style="text-align:center">		张三
</td>
	<td style="text-align:center">		15(元)
</td>
	<td style="text-align:center">		网银
	</td>
	<td style="text-align:center">		2026-11-23 19:31
</td>
	<td style="text-align:center">		<span style='color: green'>成功</span>
	</td>
	<td style="text-align:center">		1条
</td>
	<td style="text-align:center">		--
</td>
	<td style="text-align:center">		<a href='javascript:void(0)' onclick='detail("2026112303443225")'>明细</a>
</td>
	<td style="text-align:center"></td>
</tr>
```

| 字段 | 含义 | 示例 |
| --- | --- | --- |
| 订单号 | netpay 订单号，即 `out_trade_no` | `2026112303443225` |
| 支付方式 | `网银` / `校内转账` | `网银` |
| 订单状态 | `成功` / `已取消` / `未付款` / `已过期` | `成功` |
| 代支付者 | `--` 表示无代付 | `--` |

实测本账号 32 笔订单的状态分布：`成功` 17、`已取消` 10、`已过期` 5、`未付款` 0
（未付款是刚创建未支付的临时状态）。

### 8.1.1 未付款订单的操作锚（客户端分流的关键）

只有 `未付款` 行的第 10 列才带三个操作锚；其余状态的行只有「明细」。
实测未付款网银单与校内转账单的完整锚结构：

| 状态 | 操作锚（onclick） | 说明 |
| --- | --- | --- |
| 全部 | `detail("订单号")` | 查看明细，文本「明细」 |
| 未付款·网银 | `pay("订单号")` | 继续支付，文本「支付」，对应 `continueToPay` |
| 未付款·校内转账 | `pay2("订单号")` | 继续支付，文本「支付」，对应 `continueToPay2` |
| 未付款·网银 | `cancelOrder("订单号","web")` | 取消，文本「取消」 |
| 未付款·校内转账 | `cancelOrder("订单号","financial")` | 取消，文本「取消」 |
| 未付款·全部 | `authorization("订单号")` | 转交代付，文本「转交代付」 |

实测未付款网银单行原文（脱敏）：

```html
<tr class="odd">
	<td>2026112803446681</td><td>张三</td><td>30(元)</td><td>网银</td>
	<td>2026-11-28 21:09</td><td><span style='color: red'>未付款</span></td>
	<td>1条</td><td>--</td>
	<td><a href='javascript:void(0)' onclick='detail("2026112803446681")'>明细</a></td>
	<td>
		<a href='javascript:void(0)' onclick='pay("2026112803446681")'>支付</a> |
		<a href='javascript:void(0)' onclick='cancelOrder("2026112803446681","web")'>取消</a> |
		<a href='javascript:void(0)' onclick='authorization("2026112803446681")'>转交代付</a>
	</td>
</tr>
```

校内转账单唯一区别：支付锚是 `pay2(...)`、取消锚第二参是 `"financial"`、
支付方式列文本是「校内转账」。

**客户端解析要点**：

1. 判断「是否未付款」用**是否存在 `pay(` / `pay2(` 锚**，比解析状态列文本可靠
   （状态列文本带 `<span>` 包裹，各状态颜色不同）。
2. **支付方式分流应取自取消锚的 type 参数**（`web` / `financial`），
   与 `cancelOrder` 的入参天然一致，不必再解析支付方式列文本。
3. 取消订单时 `type` **必须与订单实际类型匹配**：对校内转账单传 `web` 取消无效
   （状态仍是「未付款」，且响应是 200 空 body，无任何错误提示）。

本接口的用户 JSON 段**没有** `netid`/`sn`/`address`/`mobile`/`email`，但**有 `sfzh`**（身份证号）。

### 8.2 订单明细

| 方法 | 路径 | 实测 | 请求参数 | 响应 |
| --- | --- | --- | --- | --- |
| `POST` | `netpay/c/site/order` | 200 | `id` | 明细表格 HTML |

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `id` | 订单号 | `2026112303443225` |

响应表格 6 列：服务类型、服务、状态、过期日期、地址、续费/续期。

```html
<tr class="odd">
	<td style="text-align:center;width:50px;">		认证
	</td>
	<td style="text-align:center;width:50px;">		tangxb6
	</td>
	<td style="text-align:center;width:40px;">		在用
	</td>
	<td style="text-align:center;width:130px;">		2026-11-23->2026-12-08
</td>
	<td style="text-align:center;width:80px;">		未定
	</td>
	<td style="text-align:center;width:50px;">			15元/15天
</td>
</tr>
```

「过期日期」列的 `起->止` 就是本次订单的续费区间。

### 8.3 打印支付单

前端直接开新窗口，非 AJAX：

```js
window.open("https://cwxt.sysu.edu.cn/FundingClearingSystem/print!printOrder?orderId=" + id + "&busInfCode=wf");
```

## 9. 支付回调（非前端调用）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `netpay/gneteReceipt` | 支付完成后的前台回跳页（`page_url`），由支付网关浏览器跳转 |
| `POST` | `netpay/gneteBgReceipt` | 支付结果异步通知（`notify_url`），由支付网关服务端调用 |

这两个是**支付网关 → netpay** 的方向，不是浏览器主动调用，脚本化排查时可忽略。

## 接口速查表

| # | 方法 | 路径 | 请求参数 | 实测 | 分类 |
| --- | --- | --- | --- | --- | --- |
| 1 | `POST` | `netpay/c/site/info` | 无 | 200 | 1.1 |
| 2 | `POST` | `netpay/c/site/saveInfo` | `email,mobile,homePhone,officePhone,allPhone,address` | 200 | 1.2 |
| 3 | `POST` | `netpay/c/site/bills` | `personal,sortValue,pageNo,pageSize,account` | 200 | 2.1 / 2.2 |
| 4 | `POST` | `netpay/c/site/stopAndResumeList` | `personal` | 200 | 3.1 |
| 5 | `POST` | `netpay/c/site/stop` | `serviceId` | 200 空 body | 3.2 |
| 6 | `POST` | `netpay/c/site/resume` | `serviceId` | 200 空 body | 3.3 |
| 7 | `POST` | `netpay/c/site/initPay` | `personal` | 200 | 4.1 |
| 8 | `POST` | `netpay/c/site/resource` | `personal` | 200 | 5.1 |
| 9 | `POST` | `netpay/c/site/listServices` | `personal` | 200 | 6.1 |
| 10 | `POST` | `netpay/c/site/findPersonByNetID` | `netId` | 200 | 6.2 |
| 11 | `POST` | `netpay/c/site/findPersonById` | `id,name` | 200 | 6.3 |
| 12 | `POST` | `netpay/c/site/savePersonMobile` | `user_id,mobile` | 200 | 6.4 |
| 13 | `POST` | `netpay/saveIpService.do` | `personId,serviceId,buildingNo,roomNo,contactName,contactPhone,user_id` | 403 未授权 | 6.5 |
| 14 | `POST` | `netpay/c/site/prepareOrder` | `type,serviceIds[],months[],moneys[]` | 200 | 7.1 |
| 15 | `POST` | `netpay/c/site/prepareOrder2` | `type,serviceIds[],months[],moneys[],remark` | 200 | 7.2 |
| 16 | `POST` | `netpay/c/site/continueToPay` | `out_trade_no` | 200 | 7.3 |
| 17 | `POST` | `netpay/c/site/continueToPay2` | `out_trade_no` | 200 | 7.4 |
| 18 | `POST` | `netpay/c/site/cancelOrder` | `orderId,type` | 200 空 body | 7.5 |
| 19 | `POST` | `netpay/authorizeOrder` | `orderId,select,input` | 表单 | 7.6 |
| 20 | `POST` | `netpay/c/site/cancelAuthorize` | `orderId` | 200 | 7.7 |
| 21 | `POST` | `netpay/c/site/orders` | `pageNo` | 200 | 8.1 |
| 22 | `POST` | `netpay/c/site/order` | `id` | 200 | 8.2 |
| 23 | `GET` | `netpay/casLogin` / `netpay/casLogout` | 无 | 302 | 登录 |

## 实测方法与复现

本次用 **真实浏览器 + HAR 录制** 抓取，而不是读 JS 猜：

```powershell
# 1. 复用仓库里的 netpay 登录目标拿会话
cd E:\SysuerSkills\sysu_assistant
$s = py -3.14 -m sysu_assistant login netpay --show-cookies | ConvertFrom-Json

# 2. 把 JSESSIONID 写成 agent-browser 的 state 文件
py -3.14 -c "
import json, pathlib
c = json.loads(pathlib.Path('login_netpay.json').read_text(encoding='utf-8-sig'))['cookies']
st = {'cookies':[{'name':'JSESSIONID','value':c['JSESSIONID'],'domain':'netpay.sysu.edu.cn',
                   'path':'/','httpOnly':True,'secure':True,'expires':-1,'sameSite':'None'}],'origins':[]}
pathlib.Path('netpay_state.json').write_text(json.dumps(st, ensure_ascii=False), encoding='utf-8')
"

# 3. 带 state 打开浏览器，逐页访问并录 HAR
agent-browser --session netpay2 --state .\netpay_state.json `
  network har start .\netpay.har --content all
agent-browser --session netpay2 open "https://netpay.sysu.edu.cn/netpay/my/pay.jsp"
# ... 逐页 open，HAR 自动收录
agent-browser --session netpay2 network har stop .\netpay.har
```

> 注意：`agent-browser cookies set` 在本机**不生效**（Cookie 没有落到请求头，
> HAR 里 `request.cookies` 为空），必须用 `--state` 文件注入。
> 另外 state 文件**不能带 BOM**，否则报 `Invalid state file`。

逐接口的实测结果、请求参数、响应键与状态码见 `netpay-verification.json`。

### Content-Type 对照实验（关键）

同一个 `prepareOrder` 请求，只改 `Content-Type`：

| Content-Type | 响应 | 结果 |
| --- | --- | --- |
| 不传 | 5490 B，`success:false` + `InvocationTargetException` | **失败** |
| `application/x-www-form-urlencoded` | 1352 B，含 `out_trade_no` 的支付表单 | **成功** |
| `application/x-www-form-urlencoded; charset=utf-8` | 1352 B，同上 | **成功** |

浏览器不会出这个问题，因为 jQuery 的 `ajaxSettings.contentType` 默认就是
`application/x-www-form-urlencoded` 并自动发送；而 `requests` / `curl`
不显式指定时**不发这个头**，服务端按表单解析失败。
**所有用脚本调 netpay 的代码都必须显式设置这个头。**

参考实现：

```python
session.headers.update({
    "Content-Type": "application/x-www-form-urlencoded",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": "https://netpay.sysu.edu.cn/netpay/my/pay.jsp",
})
```

### 客户端兼容性实测（A/B）

为验证第三方客户端（如 App）能否脱离浏览器环境直接调用，补充了以下 A/B 实验：

| 实验 | 结果 | 结论 |
| --- | --- | --- |
| 只带 UA + `accept-language`，不带 Referer / X-Requested-With 调 `orders`、`bills` | 200，两段响应完整 | **两个头非必需** |
| `months=0.5`（15 天档） | 200，返回含 `out_trade_no` 的支付表单 | **小数月数服务端接受**；网页端下拉无此档，属客户端自造档位 |
| 空列表响应 | 只有 `<tr class="empty">` | 解析方必须过滤，否则按列取值越界 |
| 未付款订单行锚 | `pay(`/`pay2(`/`cancelOrder(...,type)`/`authorization(...)` | 见 8.1.1；支付/取消分流可从锚参数直接取 |
| 暂停锚 `stop("1268515",10)` 数字参数无引号 | 通用正则 `(.+?)\("(.*?)","?(.*?)"?.*\)` 可匹配 | 第三参可能是数字，解析时按字符串处理 |

客户端（App）侧已确认的两个典型错误：

1. **把 `未付款` 判定建立在此前「只有未付款行才有支付锚」之上的实现是对的**；
   但分流如果只用 `continueToPay`，校内转账单会跳到错误的网关
   （应按取消锚的 `type` 分流到 `continueToPay` / `continueToPay2`）。
2. **`stopAndResumeList` 的过期日期列是英文格式**（`Dec 8, 2026`），
   而 `bills` 是 `yyyy-M-d`；客户端固定用单一格式解析会在续费弹窗里得到空日期。


## 安全注意

1. **`moneys` 由客户端传入且服务端未复算**（实测 `prepareOrder` 传 `moneys=30`，
   返回的 `pay_info.total_money` 就是 `30.0`）。服务端应按 `businessId` 与
   `months` 重算金额，否则存在篡改金额风险。
2. **`det` 字段回传完整 Java 堆栈**（含 `com.campusoft.netc.web.gv.GroovyController`、
   行号），会泄露服务端实现细节。
3. **`orders` / `saveInfo` 的响应含身份证号 `sfzh`**，而 `info` 不含——
   同一用户在不同接口拿到的字段集不一致，容易在日志里漏脱敏。
4. **`saveIpService.do` 与 `/netpay/c/site/*` 的鉴权方式不同**（前者 403，
   后者 200 + `ex-err-type`），统一鉴权中间件需要覆盖两类。
5. **未登录时 HTTP 200**，只靠 `ex-err-type: 1` 响应头判断。任何「以 200 为成功」
   的客户端逻辑都会把未登录误判为成功。

## 已知未覆盖

- `unit/pay.jsp`、`unit/resource.jsp`、`unit/modify.jsp` 的**单位侧真实数据**未取到：
  本账号 `personal=0` 时单位服务列表为空，单位管理员视角的行数据未验证。
- `prepareOrder` / `prepareOrder2` 的**成功下单路径已验证**（返回支付表单），
  但支付网关 `fee.sysu.edu.cn` 内部接口与支付完成回调 `gneteBgReceipt`
  的处理逻辑未抓（后者是服务端方向）。
  **特别地：第三方客户端 POST 到 `fee.sysu.edu.cn` 网关后能否拿到 302 Location
  未验证**（App 侧依赖这个跳转拿收银台 URL）。
- `authorizeOrder`（订单转他人支付）只确认了前端提交的字段，
  成功授权的响应格式未实测。
- `stop` / `resume` 的**成功响应**未实测（会真实改变网络服务状态），
  只确认了参数无效时返回 200 空 body。
- `personal` 的完整取值域未穷举，只验证了 `0` 与 `1`。
- `months` 的小数取值域只验证了 `0.5`；其它小数（如 `0.25`）未测。
- 「未登录时 `Invoke-RestMethod` 是否被拦截」在 netpay 上未验证
  （jwxt 的结论不能照搬，见硬规则 2）。
