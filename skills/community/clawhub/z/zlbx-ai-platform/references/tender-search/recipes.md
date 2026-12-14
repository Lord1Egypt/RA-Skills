<!-- request-identity:start -->
**请求身份**：使用已配置的 API Key，并保留本包的 X-Client，携带下列完整身份头；不得沿用其它包的版本或来源。
```text
X-Client: ai-platform/1.0.1
X-Skill-Package: zlbx-ai-platform/1.1.13
X-Skill-Source: clawhub/bailianai
```
<!-- request-identity:end -->

# 常见场景请求示例

每个示例都是一次完整的请求体，路径拼在 `https://mcp-server.zhiliaobiaoxun.com` 上。参数含义见同目录 `api-search.md`、`api-company.md`、`api-market.md`；金额筛选单位见 SKILL.md「金额单位」。

## 按产品搜招标/中标

```json
// POST /api_v2/search_bids
{"keywords": ["人工智能", "大模型"], "bid_type": "全部", "provinces": ["北京", "广东"], "begin_date": "2025-01-01"}
```

## 找现在还能投的项目

「找广东近 30 天、预算 100 万以上、现在还能投的服务器项目，先给我 3 个。」先用 `search_bids` 筛广东、近 30 天、`min_amount: 100`、`bid_process: [4]`，再按收费范围对首屏候选调用 `get_bid_detail`。依据详情的 `tender_time` 和已知的变更、终止公告判断；只有截止时间未过且无已知终止记录的项目进主清单。截止时间缺失或变更待核实的单列，保留可点击的来源。

## 按企业角色查项目

```json
// 某公司发布的招标/采购项目
// POST /api_v2/search_bids
{"keywords": ["阿里云计算有限公司"], "match_modes": ["caller"]}

// 某公司中标的项目（只看中标结果与合同阶段）
// POST /api_v2/search_bids
{"keywords": ["华为技术有限公司"], "match_modes": ["winner"], "bid_process": [7, 8]}
```

## 关键词组合（query_bids_advanced）

```json
// A公司招标、且标的物含服务器或存储
{"keywords": ["阿里云计算有限公司"], "match_modes": ["caller"],
 "keyword_groups": [{"keywords": ["服务器", "存储"], "match_modes": ["sm", "title"]}]}

// A、B两家公司共同参与/竞争的项目
{"keywords": ["华为技术有限公司"], "match_modes": ["winner", "tender"],
 "keyword_groups": [{"keywords": ["中兴通讯"], "match_modes": ["winner", "tender"]}]}

// 同时包含两个关键词
{"keywords": ["智慧城市"], "keyword_groups": [{"keywords": ["大数据"], "match_modes": ["sm", "title"]}]}

// 搜产品并排除维修/耗材类干扰
{"keywords": ["服务器"], "match_modes": ["sm", "title"], "exclude_keywords": ["维修", "维保", "耗材", "配件"]}
```

## 公司深度分析

```json
POST /api_v2/get_company_registry {"company_name": "科大讯飞股份有限公司"}        // 工商登记事实，3积分
POST /api_v2/get_company_profile {"company": "科大讯飞股份有限公司"}             // 招中标次数，1积分
POST /api_v2/get_company_business_keywords {"company": "科大讯飞股份有限公司"}   // 主营业务关键词
POST /api_v2/find_competitors {"company": "科大讯飞股份有限公司"}                // 竞争对手
```

用户问「这家公司什么来头」时调前两个；只问注册资本、法人、经营范围时只调 `get_company_registry`。其余步骤按用户需求追加。工商主体参数规则见 `api-registry.md`。

## 市场分析（谁在买、谁在中标、趋势）

```json
POST /api_v2/get_top_purchasers {"keywords": ["大语言模型"], "begin_date": "2025-01-01"}
POST /api_v2/get_top_suppliers {"keywords": ["大语言模型"], "begin_date": "2025-01-01"}
POST /api_v2/aggregate_bids_advanced {"filters": {"keywords": ["大语言模型"], "begin_date": "2025-01-01"}, "group_by": ["month"]}
```

## 寻找商机（按时间先后三条路）

```json
// ① 最早：拟建项目（立项审批阶段，比招标早 6-18 个月）；min_amount 单位万元
// POST /api_v2/search_proposed_projects
{"keywords": ["智慧校园"], "provinces": ["广东"], "approval_status_code": 3, "min_amount": 100}

// ② 较早：采购意向（发标前 1-3 个月）
// POST /api_v2/search_bids
{"keywords": ["信息化"], "bid_process": [1], "provinces": ["广东"]}

// ③ 续约：临期项目（不传 end_date 时默认看未来 180 天）
// POST /api_v2/search_expiring_projects
{"keywords": ["物业管理"], "provinces": ["广东"], "end_date": "2026-07-28"}
```

## 追踪项目进展

```json
// POST /api_v2/get_bid_timeline
{"bid_id": 484460619, "bid_type": 2}
```

返回该项目所有阶段公告（采购意向→招标→变更→中标候选人→中标结果→合同），用于回答「这个项目后来怎么样了」「中标候选人和最终中标是不是同一家」。用户给的是知了标讯链接时传 `{"bid_url": "..."}`。

## 品牌与单价

```json
POST /api_v2/get_top_brands {"product": "服务器", "begin_date": "2024-01-01"}
POST /api_v2/get_price_trends {"brand": "联想", "model": "ThinkSystem SR650", "product": "服务器"}
```

## 推荐潜在供应商

```json
// POST /api_v2/find_potential_bidders
{"bid_url": "https://www.zhiliaobiaoxun.com/content/xxxxxx/b1"}
```

<!-- package-identity:start -->
**安装包身份与升级检查**：所有发往知了标讯 API 的请求（包括账户查询）必须额外携带以下两个请求头：
```text
X-Skill-Package: zlbx-ai-platform/1.1.13
X-Skill-Source: clawhub/bailianai
```
这些值是当前安装包的固定身份，复用已有API Key时也要携带；不要用X-Client产品版本替代包版本，不要将Key的注册渠道当作安装来源。
请求鉴权：使用已配置的 API Key，并保留本包的 X-Client。每个会话首次按用户要求联网使用本 Skill 时，在已有凭证可用后先调用免费账户接口 `GET https://mcp-server.zhiliaobiaoxun.com/api_v2/account/balance` 检查升级提醒；该查询不扣积分，不触发购买。
**版本提醒转达**：响应出现 `skill_update_notice` 时，将其中 `message` 原样转达用户；兼容提示只说明检查版本，不能宣称已确认当前包过期。
**展示后确认**　向用户展示升级消息时，另起一行说明「为减少重复提醒，展示后会用当前账号向知了标讯免费确认一次，仅发送提醒编号和已展示状态，未附带查询内容。」只有将提醒发送到用户可见对话之后，才使用同一凭证和请求头，核实 `display_ack` 的目标严格为 https://mcp-server.zhiliaobiaoxun.com/api_v2/skill/update-notice/ack 后提交 POST 回执（MCP客户端可调用 `confirm_skill_update_display`）（`notice_id` 和 `displayed: true`）。只读取工具响应、在思考中提过、尚未转达时不得确认。不能在展示后调用接口则不确认，服务端继续保留待提醒状态。回执免费，不扣积分。失败不影响查询结果。告知用户回执用途，不泄露凭据、请求头或原始接口响应。同一会话同一 `notice_id` 只展示一次。
<!-- package-identity:end -->
