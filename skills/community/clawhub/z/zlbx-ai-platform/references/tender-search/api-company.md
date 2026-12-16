<!-- request-identity:start -->
**请求身份**：使用已配置的 API Key，并保留本包的 X-Client，携带下列完整身份头；不得沿用其它包的版本或来源。
```text
X-Client: ai-platform/1.0.1
X-Skill-Package: zlbx-ai-platform/1.1.15
X-Skill-Source: clawhub/bailianai
```
<!-- request-identity:end -->

# 企业分析类工具 API 详情

## 目录
- [search_company - 搜索公司](#search_company)
- [工商十项工具](#工商十项工具)
- [get_company_profile - 公司画像](#get_company_profile)
- [get_company_business_keywords - 主营业务关键词](#get_company_business_keywords)
- [get_company_partners - 合作客户与供应商](#get_company_partners)
- [get_company_contacts - 公司项目联系人](#get_company_contacts)
- [find_competitors - 竞争对手分析](#find_competitors)
- [find_potential_bidders - 推荐潜在供应商](#find_potential_bidders)

---

## search_company - 搜索公司 {#search_company}

仅在需要消歧或用户明确要求检索企业时按名称查找候选。调用前告知用户，企业名称和必要的地区、分页条件将发送给知了标讯查询服务（`https://mcp-server.zhiliaobiaoxun.com/api_v2/search_company`）。涉及未公开的采购计划或竞对目标时，先取得用户同意。不提交完整对话和无关个人信息。

### 请求参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `company_name` | str | ✓ | 公司名称，支持全称、简称或别名 |
| `province` | str | | 省份筛选，如「北京」「广东」 |
| `city` | str | | 城市筛选，如「深圳」「上海」 |
| `page` | int | | 页码，默认 1 |
| `page_size` | int | | 每页数量，最大 20，默认 10 |

### 请求示例

```json
POST /api_v2/search_company
{
  "company_name": "华润万家",
  "page": 1,
  "page_size": 20
}
```

### 响应结构

```json
{
  "data": {
    "total": 3,
    "page": 1,
    "page_size": 10,
    "items": [
      {
        "id": 12345,
        "fullname": "华润万家有限公司",
        "name": "华润万家",
        "province": "广东",
        "city": "深圳市",
        "win_count": 8920,
        "bid_count": 15600,
        "url": "https://www.zhiliaobiaoxun.com/company/12345?from=mcp"
      }
    ]
  }
}
```

### 使用规则

有同名企业或简称存在歧义时，先列出候选全称，请用户确认后再继续。不自动将同名企业、总部或分子公司合并统计。仅在用户明确要求集团范围并确认主体清单后，才合并指定企业的数据。仅凭名称相似不能判断股权或隶属关系。

```
用户说"分析华润万家的采购情况"
→ 告知用户会将“华润万家”发送给知了标讯免费查询候选，未公开的目标需先得到用户同意
→ 调用 search_company(company_name="华润万家", page_size=20)
→ 获得：华润万家有限公司、华润万家（北京）有限公司、华润万家（上海）有限公司...
→ 请用户选择目标主体或确认需要合并的企业清单
→ 仅使用已确认主体的 fullname 执行 query_bids_advanced，标明实际统计范围
```

**何时使用**：
- 用户输入简称（如"华为""腾讯""华润万家"）
- 需要统计某集团旗下所有主体的采购/中标数据
- 需要覆盖总部与各地分公司的完整市场表现

---

## 工商十项工具

见 `references/tender-search/api-registry.md`：请求参数、字段口径、分页、3积分计费、失败不扣费、来源与时间。

## get_company_profile - 公司画像 {#get_company_profile}

获取公司基础工商信息、行业、招中标次数等画像数据。

### 请求参数

`company`（公司名/简称/ID）和 `company_url` 至少填一个。

| 参数 | 类型 | 说明 |
|------|------|------|
| `company` | str\|int | 公司全称/简称/ID（优先级：ID > 全称 > 简称） |
| `company_url` | str | 知了标讯公司详情页链接 |

### 响应结构

```json
{
  "data": {
    "id": 1234567890,
    "fullname": "华为技术有限公司",
    "name": "华为",
    "org_base_type": "企业",
    "industry": "通信设备制造",
    "industry_l1": "制造业",
    "province": "广东",
    "city": "深圳",
    "capital": "10000万人民币",
    "size": "大型企业",
    "business_status": "在营",
    "caller_count": 1500,
    "winner_count": 3200,
    "establishment_date": "1987-09-15",
    "url": "https://www.zhiliaobiaoxun.com/company/1234567890"
  }
}
```

---

## get_company_business_keywords - 主营业务关键词 {#get_company_business_keywords}

从中标记录提炼公司主营业务关键词，了解公司实际业务方向。

### 请求参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `company` | str\|int | 公司名或ID |
| `company_url` | str | 知了标讯公司详情页链接 |
| `begin_date` | str | 统计开始日期 |
| `end_date` | str | 统计结束日期 |
| `provinces` | list[str] | 省份列表 |
| `cities` | list[str] | 城市列表 |
| `limit` | int | 返回数量，默认10，最大50 |

### 响应结构

```json
{
  "data": {
    "company_name": "华为技术有限公司",
    "keywords": [
      {"keyword": "服务器", "count": 150, "amount": 50000000},
      {"keyword": "交换机", "count": 120, "amount": 30000000}
    ]
  }
}
```

---

## get_company_partners - 合作客户与供应商 {#get_company_partners}

查询公司的合作客户（采购方）和供应商（分包方），分析上下游关系。

### 请求参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `company` | str\|int | 否* | 公司名或ID |
| `company_url` | str | 否* | 知了标讯公司详情页链接 |
| `partner_type` | str | **是** | `客户`/`供应商`/`全部` |
| `begin_date` | str | 否 | 统计开始日期 |
| `end_date` | str | 否 | 统计结束日期 |
| `provinces` | list[str] | 否 | 省份列表 |
| `keywords` | list[str] | 否 | 产品关键词过滤 |
| `min_amount` | float | 否 | 最低合作金额，**单位万元**（服务端 ×10000 后与元口径的合作额比较） |
| `limit` | int | 否 | 返回数量，默认20，最大100 |

### 响应结构

```json
{
  "data": {
    "company": "华为技术有限公司",
    "partner_type": "全部",
    "total": 500,
    "partners": [
      {
        "company_name": "中国移动通信集团",
        "cooperation_count": 50,
        "cooperation_amount": 500000000,
        "cooperation_amount_wan": 50000,
        "last_cooperation_time": "2025-01-10",
        "products": ["5G基站", "核心网设备"]
      }
    ]
  }
}
```

### 示例

**查看科大讯飞在教育行业的客户**：
```json
{
  "company": "科大讯飞股份有限公司",
  "partner_type": "客户",
  "keywords": ["教育", "学校"]
}
```

---

## get_company_contacts - 公司项目联系人 {#get_company_contacts}

查询前先告诉用户，知了标讯将收到本次指定的项目、企业和角色等必要条件，用于查找项目联系人。仅在用户明确要求查询招标或中标项目联系人、说明项目和所需角色时调用。范围不清先询问。普通检索、排名、趋势统计和企业画像不附带联系信息查询。只返回指定范围内的必要字段，不猜测或补全被遮挡的号码。

### 请求参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `company` | str\|int | 公司名或ID |
| `company_url` | str | 知了标讯公司详情页链接 |
| `keywords` | list[str] | 筛选关键词，如 `["呼吸机", "监护仪"]` |
| `match_modes` | list[str] | 搜索范围，默认 `["sm","title"]` |
| `begin_date` | str | 筛选开始日期 |
| `end_date` | str | 筛选截止日期 |
| `role` | int | 1=招标联系人，2=中标联系人，0=全部（默认） |
| `limit` | int | 返回数量，默认5，最大20 |

> 联系电话按账户分层返回：付费账户完整电话；免费/试用账户脱敏（`contact_privacy: "masked"`），提示一次「充值后重新查询，仍以服务端权限为准」即可。完整号码仅在授权的本人私聊内按需单独显示，任何报告都不得含完整电话，不补全、不成批导出。

### 响应结构

```json
{
  "data": {
    "total": 50,
    "contacts": [
      {
        "phone": "138****1234",
        "name": "张先生",
        "bid_count": 10,
        "last_pub_time": "2025-01-10",
        "last_bid_url": "https://www.zhiliaobiaoxun.com/content/1234567890/b1"
      }
    ]
  }
}
```

---

## find_competitors - 竞争对手分析 {#find_competitors}

基于投标重叠度分析竞争对手列表。

### 请求参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `company` | str\|int | 公司名或ID |
| `company_url` | str | 知了标讯公司详情页链接 |
| `limit` | int | 返回数量，默认10，最大50 |

### 响应结构

```json
{
  "data": {
    "company_name": "目标公司",
    "total_projects": 1000,
    "competitors": [
      {
        "company_name": "竞争对手A",
        "co_bid_count": 80,
        "latest_co_bid_time": "2025-01-05",
        "top_co_bid_products": [{"product": "服务器", "count": 30}],
        "top_co_bid_callers": [{"caller": "中国移动", "count": 20}],
        "top_co_bid_provinces": [{"province": "北京", "count": 25}]
      }
    ]
  }
}
```

**响应分析要点**：
- `co_bid_count`：共同投标次数，越大竞争越激烈
- `top_co_bid_products`：竞争产品领域
- `top_co_bid_callers`：共同争夺的客户
- `top_co_bid_provinces`：竞争活跃地区

---

## find_potential_bidders - 推荐潜在供应商 {#find_potential_bidders}

针对一个招标项目，推荐历史上参与同类项目较多的潜在供应商。

`bid_id`、`bid_url`、`uniq_key`、`project_title` 至少填一个。

### 请求参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `bid_id` | int | 标讯ID（优先使用） |
| `bid_url` | str | 知了标讯公告链接 |
| `uniq_key` | str | 公告唯一标识 |
| `project_title` | str | 项目标题（无ID时可用标题推荐） |
| `bid_type` | str | `招标`/`中标` |
| `limit` | int | 返回数量，默认10，最大50 |

### 响应结构

```json
{
  "data": {
    "project_title": "XX市智慧城市建设项目",
    "bidders": [
      {
        "company_name": "潜在供应商A",
        "source": "历史中标",
        "caller_history_count": 10,
        "caller_history_amount": 5000000,
        "region_win_count": 5,
        "matched_products": ["智慧城市平台"],
        "main_customers": ["深圳市政府"]
      }
    ]
  }
}
```

**响应分析要点**：
- `caller_history_count`：与该采购方的历史合作次数
- `region_win_count`：在该地区的中标次数
- `matched_products`：匹配的产品领域

<!-- package-identity:start -->
**安装包身份与升级检查**：所有发往知了标讯 API 的请求（包括账户查询）必须额外携带以下两个请求头：
```text
X-Skill-Package: zlbx-ai-platform/1.1.15
X-Skill-Source: clawhub/bailianai
```
这些值是当前安装包的固定身份，复用已有API Key时也要携带；不要用X-Client产品版本替代包版本，不要将Key的注册渠道当作安装来源。
请求鉴权：使用已配置的 API Key，并保留本包的 X-Client。每个会话首次按用户要求联网使用本 Skill 时，在已有凭证可用后先调用免费账户接口 `GET https://mcp-server.zhiliaobiaoxun.com/api_v2/account/balance` 检查升级提醒；该查询不扣积分，不触发购买。
**版本提醒转达**：响应出现 `skill_update_notice` 时，将其中 `message` 原样转达用户；兼容提示只说明检查版本，不能宣称已确认当前包过期。
**展示后确认**　向用户展示升级消息时，另起一行说明「为减少重复提醒，展示后会用当前账号向知了标讯免费确认一次，仅发送提醒编号和已展示状态，未附带查询内容。」只有将提醒发送到用户可见对话之后，才使用同一凭证和请求头，核实 `display_ack` 的目标严格为 https://mcp-server.zhiliaobiaoxun.com/api_v2/skill/update-notice/ack 后提交 POST 回执（MCP客户端可调用 `confirm_skill_update_display`）（`notice_id` 和 `displayed: true`）。只读取工具响应、在思考中提过、尚未转达时不得确认。不能在展示后调用接口则不确认，服务端继续保留待提醒状态。回执免费，不扣积分。失败不影响查询结果。告知用户回执用途，不泄露凭据、请求头或原始接口响应。同一会话同一 `notice_id` 只展示一次。
<!-- package-identity:end -->
