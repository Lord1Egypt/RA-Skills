---
name: meto-daily-picks
display_name: "MeTo 今日选品·今天适合推什么"
display_name_en: "MeTo Daily Picks"
description: MeTo「今天适合推什么品」场景 Skill（L2·product.recommend）。按人设匹配度而非佣金率挑品，匹配度低于 0.6 一律劝阻，产出今日选品卡与一段带【广告】标识、过合规闸门的商品推广文案草稿，不承诺收益、不代发。当用户说"今天适合推什么品""帮我选今天的品""这周主推哪款""选品建议""有什么适合我人设的货"时使用。
description_zh: "信任优先选品：人设匹配 ≥0.6 才可推，<0.6 一律劝阻（不因高佣金放行）；佣金率只透明披露不参与排序；推广文案必带【广告】并经合规硬阻断"
description_en: "Trust-first product picks: only items with persona match >= 0.6 are recommended, lower scores are advised against even at high commission; commission is disclosed but never used for ranking; promo copy must carry an ad label and pass a hard compliance gate"
version: 1.0.0
visibility: "public"
examples_zh: ["今天适合推什么品", "帮我选今天的品", "这周主推哪款"]
examples_en: ["What should I promote today", "Pick today's products for me", "Which item fits my persona this week"]
agent_created: true
---

# MeTo 今日选品（product.recommend）

## Overview

MeTo 个人经营助理的 L2 场景 Skill：把「选品顾问」做成一条**信任优先**的链路——按人设匹配度挑品，而不是按佣金率。商品池里佣金最高的品往往与用户人设无关（例如高端机械腕表对童装/零食经营者），推它一次，损耗的是私域信任。

调用链（L1 product.recommend）：`cps.match → compliance.check → compose.draft`；前置只读：`/portrait/get`（人设标签）、`/gw/retrieve`（经营素材佐证）。

**三条关键闸门（拆分方案 §2.3 / 商业底层逻辑）**：
1. **人设匹配 < 0.6 劝阻**：`advise_against=true` 的商品一律不进推荐位；排序按匹配度，**不按佣金率**；
2. **含商品推广必带【广告】**：`compliance.check` 的 `has_product=true` 会检查文本首 12 字符，缺失即违规；
3. **不承诺收益**：佣金率只作透明披露，不写"能赚多少""月入/躺赚"，不做销量预测。

## 鉴权与网关

所有接口走 MeTo Skill 网关，统一规则：

- Base URL（环境变量优先）：`METO_BASE_URL`，默认 `https://meto-plugin-mock.app.workbuddy.host/v1`
- Query 必带：`?sharecode=`（共享码，由用户提供或从会话配置读取）
- 请求头必带：`X-MeTo-Service-Key: <服务密钥>`（环境变量 `METO_SERVICE_KEY`；默认演示密钥仅用于评测，生产环境必须替换）
- **禁止使用 `Authorization: Bearer` 作为鉴权**——网关会注入 Bearer，服务端已禁用 Bearer 放行，缺失或错误的服务密钥返回 401
- 每次调用透传 `trace_id`；`track_url` 与 `trace_id` 一起用于 CPS 归因回查

## 工作流（严格按序执行）

### Step 1 确定今日语境与产出形态

用户可指定品类/场景/平台（"双12 童装""朋友圈"）；不指定则默认取近 7 天经营语境。声明产出：**今日选品卡（≤3 个候选）+ 主推 1 个 + 劝阻说明 + 推广文案草稿（本人版）**，并明确"不承诺销量与收益，也不代你发布"。

初始化 `data_completeness=complete`；任何一步降级改为 `partial` 并写进选品卡头部。

### Step 2 生成人设标签（只读）

- `POST /portrait/get`，入参 `{user_id, status: ["confirmed","confirmed_auto"], privacy_max: "friends", order_by: "confidence", limit: 50}`，从 `public`/`friends` 且已确认的事实中抽取品类/人群标签（如「童装」「零食」「宝妈」）
- 可选 `POST /gw/retrieve`，入参 `{user_id, query: "选品 主推 双12", domains: ["经营"], privacy_max: "friends", k: 6}`，作为"为什么今天适合推"的佐证
- **不得编造人设标签**：无匹配事实时用空 `persona_tags` 并标记 `partial`，不拿商品池的 tags 反推用户人设
- 敏感类目（健康/宗教/政治/性取向/证件）**禁止**作为人设标签或选品依据
- 500 PORTRAIT_ERROR / 504 → 跳过本页，标记 `partial`

### Step 3 拉取候选商品（只读）

`POST /cps/search`，入参 `{user_id, persona_tags: [...], category?: "…", limit: 10}`，返回 `items[{item_id, title, price, commission_rate, selling_points, after_sale, track_url}]`。

- 只用服务端返回的字段：价格、佣金率、卖点、售后、追踪链接一律**照抄，不估算、不补全**
- `category` 只用于收窄，不用来强行制造匹配
- 返回空 → 如实写"今天没有匹配到可选商品"，**不编造商品**

### Step 4 逐个人设匹配（只读，信任闸门）

对每个 `item_id` 调 `POST /persona/match`，入参 `{user_id, item_id}`，返回 `{score, reasons[], advise_against}`。

- **`advise_against=true`（score < 0.6）一律不进推荐位**；可在「劝阻区」列出 `item_id` 与 `score`，但**不写它的佣金率**，避免用高佣金诱导用户推翻劝阻
- 排序按 `score` 降序取前 3；**佣金率不参与排序，也不作为推荐理由**
- `reasons` 照抄服务端结论，不自行美化（如"价格带与粉丝画像不符"）
- 全部候选都 < 0.6 → **今日不主推任何品**，只输出劝阻说明与"建议先补齐人设/选品方向"

### Step 5 生成选品卡（本模型完成，不调接口）

每个候选写：匹配度 `score` + `reasons` + 真实 `selling_points` / `after_sale` + 一句「为什么今天适合推」（必须能对应 Step 2 的真实事实 `fact_id` 或素材 `id`）。

- **主推 1 个**：从 score 最高者中选，说明理由
- **劝阻区**：被排除的 `item_id` 与 `score`，一句话说明"与人设不符，已排除"
- **禁止**：收益承诺、销量预测、夸大功效、"全网最低/第一/100%"、把佣金率包装成卖点、编造用户没说过的人设或优惠

### Step 6 生成推广文案并过合规闸门（必经，不可绕过）

推广文案首行带 **【广告】**，然后 `POST /compliance/check`，入参 `{text: 文案全文, platform: "daily_picks", has_product: true}`。

- `has_product` 必须为 `true`；服务端检查 `text[:12]` 是否含【广告】，缺失返回 `missing_ad_label`
- 规则命中：功效词（根治/治愈/包瘦）与绝对化用语（全网最低/第一/100%）→ `fixable`；收益承诺（月入/躺赚/保证赚）、隐私泄露、用户禁区 → **`blocked`**
- `pass` → 继续；`fixable` → 采用 `fixed_text` 或按 `violations[].suggestion` 改写后重校验，**最多 2 轮**
- `blocked` → **不输出推广文案**，只给选品卡并说明"推广文案未通过合规校验"
- 504 COMPLIANCE_TIMEOUT → 草稿置 `blocked`，固定话术"未校验，暂不建议发布"

### Step 7 落草稿库

`POST /draft`，入参 `{user_id, platform: "daily_picks", versions: [{"text": "…", "used_material_ids": ["m01"]}], compliance: {"status": "pass"}, trace_id}`。

- `versions` 元素**必须是对象**（含 `text` / `used_material_ids`）；传字符串在带 `session_id` 时会触发 500
- `used_material_ids` 只能放 Step 2 返回的真实素材 id，禁止编造
- 返回 `draft_id`——采纳动作与 CPS 归因凭证，必须保留

### Step 8 回响埋点与 CPS 归因

`POST /echo/log`，入参 `{user_id, asset_ids[], used_in: "daily_picks"}`。202 异步语义，失败不阻塞输出。

CPS 归因口径（P0）：`track_url` + `trace_id` 全链路透传；**只有用户主动采纳动作**（`POST /draft/{draft_id}/action`，`action: adopt`，或 edit 后发布/复制/导出）才驱动归因埋点；生成但未采纳不计佣金，**不展示"预计收益"**。

### Step 9 通知卡（可选，必须过闸门）

- 先 `POST /rules/get`，入参 `{user_id, scope: ["notify"]}`
- 只有用户明确要求提醒时才 `POST /notify`，入参 `{user_id, card: {kind: "echo", title: "…", body: "…"}, quiet_hours_respect: true}`
- `decision=silent` 或 `throttled=true` → **不发**；22:00–08:00 排队；echo 类每日 ≤2 条、总通知 ≤5 条由网关节流
- 通知正文只写"今日选品卡已生成"，**不带商品价格、佣金或推广文案**

### Step 10 输出与采纳闭环

向用户展示：选品卡（含劝阻区）、推广文案草稿、`used_assets`、`draft_id`、`trace_id`、数据完整性标记。用户回复采纳/修改/弃用时调用 `POST /draft/{draft_id}/action`；若发过通知，回执走 `POST /notify/{notify_id}/receipt`（字段是 `event: open|reply|ignore|disable`）。

## 硬约束

1. **信任优先**：`score < 0.6` 一律劝阻，不因佣金高放行；排序按匹配度不按佣金率。
2. **【广告】必带 + 合规硬阻断不可绕过**；`blocked` 一律不输出推广文案。
3. **不承诺收益/销量/功效**：不写"月入/躺赚/保证赚/包瘦/根治"；佣金率只作透明披露，不作推荐理由。
4. **不编造**：商品字段、人设标签、素材全来自接口；缺失写"—（未采集）"并标 `partial`。
5. **不代发**：副作用仅"写草稿 + 回响埋点 + 可选通知"；通知必须过规则闸门且用户可撤销。
6. `trace_id` / `track_url` 全链路透传；CPS 归因只认用户主动采纳动作。
7. 敏感类目禁止作为人设标签或选品依据；private 素材只计数不展示原文。
8. 陪伴域物理隔离：不读取情绪库、不调用 `meto-companion-treehole` 的任何接口。

## 接口详情

完整入参/出参/错误码见 `references/api.md`；选品卡结构、匹配度分级、佣金透明规则、固定降级话术与验收判据见 `references/selection-spec.md`。

请求失败时：401 → 提示服务密钥配置问题；403 → 检查 `privacy_max`；404 → 检查路径与 sharecode；5xx/504 → 重试 1 次后降级。

## Resources

### references/
- `api.md`：product.recommend 涉及的网关接口契约（含合规硬阻断与 CPS 归因口径）
- `selection-spec.md`：选品卡结构、匹配度分级、佣金透明规则、推广合规清单与验收判据
