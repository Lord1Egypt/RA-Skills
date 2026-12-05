---
name: meto-client-followup
display_name: "MeTo 客户跟进·这个客户该怎么聊"
display_name_en: "MeTo Client Follow-up"
description: MeTo「这个客户该怎么跟进」场景 Skill（L2·relation.followup + answer.question）。先读假名化客户档案与跟进清单，再用已授权素材与实体页拼装可溯源的事实，给出一份跟进建议卡和一段过合规闸门的话术草稿，全程不代发消息。当用户说"这个客户该怎么跟进""帮我看看客户A最近聊了什么""给沉默客户写条问候""今天该联系谁""跟进清单""怎么跟这个客户开口"时使用。
description_zh: "客户关系经营：假名化档案 + 跟进清单 + 检索可溯源事实 → 跟进建议卡 + 合规话术草稿；检索为空走空话术，隐私敏感信息不进输出，通知过规则闸门"
description_en: "Client relationship follow-up: pseudonymized contact card + follow-up list + citable retrieved facts into a follow-up brief and compliance-checked message draft; empty retrieval yields an honest no-record reply, no auto-sending"
version: 1.0.0
visibility: "public"
examples_zh: ["这个客户该怎么跟进", "帮我看看客户A最近聊了什么", "给沉默客户写条问候"]
examples_en: ["How should I follow up with this client", "Show me what client A last talked about", "Draft a check-in for a silent customer"]
agent_created: true
---

# MeTo 客户跟进（relation.followup + answer.question）

## Overview

MeTo 个人经营助理的 L2 场景 Skill：把「关系管家」的跟进清单与「知识助理」的可溯源检索拼在一起，让每一次客户跟进都有据可依——先读档案和提醒，再找能引用的事实，最后给一段**可发送但要用户自己发**的话术草稿。

调用链（L1 relation.followup）：`contact.card → followup.list → notify.card`；叠加 L1 answer.question：`wiki.query → gateway.retrieve → 引用拼装`。前置只读：`/portrait/get`（人设与禁区）。

**三条关键闸门（拆分方案 §2.3）**：
1. **假名化**：联系人一律以 `alias_id` 标识，不反查真实身份，不输出第三方敏感信息；
2. **检索为空走空话术，不自写**：answer.question 的硬要求，没查到记录就如实说没查到；
3. **外发话术必经 `compliance.check`**：合规硬阻断不可被任何参数或用户话术绕过。

**本 Skill 不代发消息**。副作用只有「写草稿 + 回响埋点 + 可选通知」；通知属 external，必须过 `rules.get` 闸门且用户可一句话关闭。

## 鉴权与网关

所有接口走 MeTo Skill 网关，统一规则：

- Base URL（环境变量优先）：`METO_BASE_URL`，默认 `https://meto-plugin-mock.app.workbuddy.host/v1`
- Query 必带：`?sharecode=`（共享码，由用户提供或从会话配置读取）
- 请求头必带：`X-MeTo-Service-Key: <服务密钥>`（环境变量 `METO_SERVICE_KEY`；默认演示密钥仅用于评测，生产环境必须替换）
- **禁止使用 `Authorization: Bearer` 作为鉴权**——网关会注入 Bearer，服务端已禁用 Bearer 放行，缺失或错误的服务密钥返回 401
- 每次调用透传 `trace_id`（网关返回或本地生成），建议卡与话术草稿均可回查

## 工作流（严格按序执行）

### Step 1 明确对象与产出形态

用户给出昵称/线索时，先把它映射到 `/contact/followup_list` 返回的 `alias_id`；**不得凭空构造 alias_id**。用户未指定对象时，先展示跟进清单请其选择。

声明产出：**跟进建议卡 + 一段话术草稿（本人版）**，并明确"我只起草，不代你发送"。初始化 `data_completeness=complete`；任何一步降级改为 `partial` 并写进建议卡头部。

### Step 2 拉取跟进清单（只读）

`POST /contact/followup_list`，入参 `{user_id, topic?: "…", limit: 5}`，返回 `items[{alias_id, nickname, reason, last_interaction_at, suggested_time}]`。

- `topic` 按客户偏好过滤（命中不到时服务端返回全量，不要误以为是筛选结果）；`limit` 服务端上限 5
- `suggested_time` 由服务端给出（silent 客户「今晚 20:00-21:00」、active「本周内」），**照抄不自行推算**
- 504 DEVICE_TIMEOUT（设备离线）→ 标记 `partial`，跳过清单页，若用户已给出 alias_id 可直接进 Step 3；否则如实告知读不到清单

### Step 3 读取联系人档案（只读）

`POST /contact/card`，入参 `{user_id, alias_id, action: "view"}`，返回 `source / preferences / lifecycle / recent_summary / last_interaction_at`。

- `action` 是必填字段；**`action: "delete"` 是破坏性操作，本 Skill 永不调用**（服务端还要求 `confirm_token`）
- 404 NOT_FOUND → 不编造客户，如实告知"没找到这个联系人"
- 档案里的健康/证件/宗教/政治/性取向等敏感信息属 `private`，**只计数、不进任何输出**（见 `references/followup-spec.md` 隐私矩阵）

### Step 4 检索可引用的事实（answer.question 闸门，只读）

- `POST /wiki/search`，入参 `{user_id, query: "<昵称/偏好词>", privacy_max: "friends", hops: 1}`，返回 `matched_entities[]`（含 `via: entity|link` 的 1 跳关系）与 `fallback_snippets[]`
- `POST /gw/retrieve`，入参 `{user_id, query: "<昵称 + 偏好词>", domains: ["关系", "经营"], privacy_max: "friends", k: 6}`，返回 `items[{id, text, date, domain, privacy, score}]`
- 可选 `POST /portrait/get` 取用户本人已确认事实与禁区话题（用户说过"别提收入"之类）
- `privacy_max` 只能是 `friends` / `public`；传 `private` 会被拒（403 PRIVACY_CEILING）
- **检索为空走空话术**：如实写"没找到关于这位客户的更多记录，先按档案里的信息给你一个最小建议"，**不编造偏好、购买史、上次对话内容或客户承诺**
- 504 / 409（设备离线/繁忙）→ 标记 `partial`，只基于 Step 3 档案继续

### Step 5 生成跟进建议卡（本模型完成，不调接口）

四段，全部可溯源：

1. **为什么现在跟进**：引 `lifecycle` / `reason` / `suggested_time`，标来源 `/contact/followup_list`
2. **可以聊什么**：1–3 条，每条必须附 Step 3/4 的真实 `id` / `entity_id`；只写已确认事实，不写推测
3. **不该碰什么**：private/敏感话题、用户禁区（来自 `/portrait/get` 的 banned 类事实）、过度推销
4. **一句可直接发的话术**：≤3 句，平实、不套路、不假装记得没发生过的往事

**禁止**：愧疚式/施压式拉活（"再不联系就跑了""你是不是忘了我"）、代客户做决定、编造优惠或库存、把倾诉转成推销、承诺客户会下单。

### Step 6 合规校验（外发话术必经，不可绕过）

`POST /compliance/check`，入参 `{text: 话术全文, platform: "followup_message", has_product: <是否提到商品>, private_terms: [Step 3 提取的敏感词], banned_topics: [用户禁区]}`。

- `has_product` **必须显式传**（服务端按字段存在性校验）；提到任何商品即为 `true`，此时文本首行需带【广告】
- `status: pass` → 继续；`fixable` → 采用 `fixed_text` 或按 `violations[].suggestion` 改写后重校验，**最多 2 轮**
- `status: blocked`（命中 `privacy_leak` / `income_promise` / `banned_topic` / 不可替换的功效词）→ **不输出任何话术**，只给建议卡并说明"话术未通过合规校验，先不给外发版本"
- 504 COMPLIANCE_TIMEOUT → 草稿置 `blocked`，固定话术"未校验，暂不建议发送"，不输出话术

### Step 7 落草稿库

`POST /draft`，入参 `{user_id, platform: "followup_message", versions: [{"text": "…", "used_material_ids": ["m12"]}], compliance: {"status": "pass"}, trace_id}`。

- `versions` 元素**必须是对象**（含 `text` / `used_material_ids`）；传字符串在带 `session_id` 时会触发 500
- `used_material_ids` 只能放 Step 4 返回的真实 id，禁止编造
- 返回 `draft_id`——采纳动作与计费埋点凭证，必须保留

### Step 8 回响埋点

`POST /echo/log`，入参 `{user_id, asset_ids[], used_in: "followup"}`。202 异步语义，失败不阻塞输出。

### Step 9 通知卡（可选，必须过闸门）

- 先 `POST /rules/get`，入参 `{user_id, scope: ["notify", "followup"]}`，读取活跃规则（"别提醒我"类规则命中 `followup` scope）
- 只有用户明确要求提醒时才 `POST /notify`，入参 `{user_id, card: {kind: "echo", title: "…", body: "…"}, quiet_hours_respect: true}`
- `decision=silent` 或 `throttled=true` → **不发**，如实告知"按你设的规则，这次就不提醒了"；22:00–08:00 排队；echo 类每日 ≤2 条、总通知 ≤5 条由网关节流
- 通知正文只写"有 1 条跟进建议待看"，**不带客户昵称、档案信息或话术内容**

### Step 10 输出与采纳闭环

向用户展示：跟进建议卡、话术草稿、`used_assets`（本次用到：…）、`draft_id`、`trace_id`、数据完整性标记。用户回复采纳/修改/弃用时调用 `POST /draft/{draft_id}/action`（`action: adopt|edit|discard`）；若发过通知，回执走 `POST /notify/{notify_id}/receipt`（字段是 `event: open|reply|ignore|disable`）。

## 硬约束

1. **假名化**：只用 `alias_id` / `nickname`；不反查真实身份，不输出手机号、住址、证件、健康信息等第三方敏感数据；private 只计数不引用。
2. **不编造**：跟进理由、偏好、上次对话、购买记录、优惠与库存全部来自接口；检索为空走空话术。
3. **合规硬阻断不可绕过**；`blocked` 一律不输出话术，只留建议卡。
4. **不代发消息**：副作用仅"写草稿 + 回响埋点 + 可选通知"；通知必须过规则闸门且用户可撤销。
5. **不骚扰**：`silent` 客户不高频触达；规则静默就不发；不做愧疚式拉活、不假装亲密。
6. `trace_id` 全链路透传；所有引用附 `id` / `entity_id` 可回查。
7. **不调用破坏性接口**：`/contact/card` 的 delete、`/portrait/review` 的 delete 等一律不用。
8. 陪伴域物理隔离：不读取情绪库、不调用 `meto-companion-treehole` 的任何接口。

## 接口详情

完整入参/出参/错误码见 `references/api.md`；建议卡结构、隐私分级矩阵、空话术与固定降级话术见 `references/followup-spec.md`。

请求失败时：401 → 提示服务密钥配置问题；403 → 检查 `privacy_max`；404 → 检查路径与 sharecode；5xx/504 → 重试 1 次后降级。

## Resources

### references/
- `api.md`：relation.followup + answer.question 涉及的网关接口契约（含合规硬阻断细节与降级矩阵）
- `followup-spec.md`：跟进建议卡结构、隐私分级矩阵、空话术与通知规则、验收判据
