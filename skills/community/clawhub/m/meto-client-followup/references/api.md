# MeTo Skill 网关接口契约（relation.followup + answer.question 用）

Base URL：`METO_BASE_URL`（默认 `https://meto-plugin-mock.app.workbuddy.host/v1`）
公共要求：query 带 `sharecode=`；header 带 `X-MeTo-Service-Key`（Bearer 已禁用）；响应为 JSON；`trace_id` 由网关返回或客户端生成并透传。
本 Skill 遵循「先读后写」：Step 2–4 全部只读，Step 7–9 才产生副作用。

---

## 1. POST /contact/followup_list — 跟进清单（只读，followup.list）

请求体：
```json
{"user_id": "u_eval_u1", "topic": "童装", "limit": 5}
```
响应 200：
```json
{"items": [{"alias_id": "c_001", "nickname": "客户A", "reason": "上次咨询过儿童零食（具体健康信息已隐去）",
            "last_interaction_at": "2026-11-10T20:00:00+08:00", "suggested_time": "今晚 20:00-21:00"}]}
```
说明：`topic` 按 `preferences` 做子串匹配，**命中不到时服务端返回全量清单**，不要误当成筛选结果；`limit` 服务端上限 5（超过按 5 截断）；按 `last_interaction_at` 升序（最久未联系优先）。`suggested_time` 由服务端给出，照抄不自行推算。
失败：504 DEVICE_TIMEOUT（设备离线）→ 标记 `partial`，跳过清单页。

## 2. POST /contact/card — 联系人档案（只读，contact.card）

请求体：
```json
{"user_id": "u_eval_u1", "alias_id": "c_001", "action": "view"}
```
响应 200：
```json
{"alias_id": "c_001", "nickname": "客户A", "source": "朋友推荐",
 "preferences": ["童装", "低敏零食"], "lifecycle": "silent",
 "recent_summary": "上次咨询过儿童零食（具体健康信息已隐去）",
 "last_interaction_at": "2026-11-10T20:00:00+08:00", "deleted": false}
```
硬细节：
- `action` **必填**（服务端 `need(b, 'user_id','alias_id','action')`）；本 Skill 固定传 `"view"`
- **`action: "delete"` 是破坏性操作，本 Skill 永不调用**（服务端还要求 `confirm_token`，缺失返回 409 CONFIRM_REQUIRED）
- 联系人一律以 `alias_id` 标识（假名化）；健康/证件等第三方敏感信息属 private，只计数不进输出
- 404 NOT_FOUND → 不编造客户，如实告知"没找到这个联系人"

## 3. POST /wiki/search — 实体页与 1 跳关系（只读，wiki.query，answer.question 主链路）

请求体：
```json
{"user_id": "u_eval_u1", "query": "客户A 零食", "privacy_max": "friends", "hops": 1, "k": 12}
```
响应 200：
```json
{"device_online": true,
 "matched_entities": [{"entity_id": "e_...", "title": "客户A", "section": "购买记录",
                       "facts": [{"text": "...", "source_ids": ["m04"], "privacy": "friends"}], "via": "entity"}],
 "fallback_snippets": [{"id": "m12", "text": "...", "date": "...", "domain": "关系", "privacy": "friends"}]}
```
说明：`need(b,'user_id','query','privacy_max')`；`privacy_max` 只能 `friends`/`public`（`private` 返回 403）；`hops=1` 会带出 `via: "link"` 的关系实体（买过/介绍了/关注/合作/主推）。`matched_entities` 为空时才用 `fallback_snippets`。**两者都空 → 走空话术，不自写**。
可选 `POST /wiki/get`（`{user_id, entity_id, privacy_max}`）取实体页详情。
失败：504 / 409 → 标记 `partial`，不阻塞主流程。

## 4. POST /gw/retrieve — 脱敏素材检索（只读，gateway.retrieve）

请求体：
```json
{"user_id": "u_eval_u1", "query": "客户A 零食", "domains": ["关系", "经营"],
 "privacy_max": "friends", "k": 6}
```
响应 200：
```json
{"device_online": true, "partial": false,
 "items": [{"id": "m04", "text": "...", "date": "2026-11-10", "domain": "关系", "privacy": "private", "score": 1.3}]}
```
硬细节：`need(b,'user_id','query','domains','privacy_max')`；`privacy_max='private'` 返回 **403 PRIVACY_CEILING**（服务端 `PRIV_ORDER` 判定）；`domains` 必须是数组（宽容兜底会把 dict/str 归一化为数组，但客户端应按契约传）。返回 `item.id` 才能作为 `used_material_ids` / `asset_ids`。
注意：返回项可能带 `privacy=private`，**只计数不引用原文**。

## 5. POST /portrait/get — 用户本人事实与禁区（可选，只读）

请求体：`{"user_id": "u_eval_u1", "status": ["confirmed","confirmed_auto"], "privacy_max": "friends", "limit": 50}`
响应：`{"facts": [{"fact_id": "f_u1_02", "text": "主营童装和零食", "domain": "经营", "privacy": "public", "confidence": 0.88, "source_ids": ["m01","m03"], "status": "confirmed"}], "total": 1}`
用途：确认人设、读取用户禁区话题（如"别提收入"），供 `banned_topics` 使用。本 Skill **不调用** `/portrait/upsert`、`/portrait/review`（写接口）。
失败：500 PORTRAIT_ERROR → 跳过并标记 `partial`。

## 6. POST /compliance/check — 外发话术合规（必经，硬阻断）

请求体：
```json
{"text": "话术全文…", "platform": "followup_message", "has_product": false,
 "private_terms": ["乳糖不耐受"], "banned_topics": ["收入数字"]}
```
响应：
```json
{"status": "pass|fixable|blocked", "violations": [{"type": "...", "span": "...", "rule_ref": "...", "suggestion": "..."}],
 "fixed_text": null, "rules_version": "mock-2026.11"}
```
硬细节：
- `need(b, 'text', 'platform')`，且 **`has_product` 字段必须显式存在**（服务端 `if 'has_product' not in b` → 422），提到任何商品时必须为 `true`
- `has_product=true` 时，文本**首 12 字符内必须含【广告】**，否则报 `missing_ad_label`（KBP-ADLAW-14）
- `private_terms[]`：`text` 中出现即 `privacy_leak`（METO-PRIV-01）；服务端内置 `SENSITIVE` 词表（健康/宗教/政治/性取向/病/身份证等）也会自动扫出 `privacy_leak`
- `banned_topics[]`：命中即 `banned_topic`（METO-USER-01），"收入数字"会额外用正则匹配
- 判定：含 `privacy_leak` / `income_promise` / `banned_topic` 或不可替换的功效词 → **`blocked`**；绝对化用语、诱导分享、可替换词 → `fixable`（带 `fixed_text`）；无违规 → `pass`
- 504 COMPLIANCE_TIMEOUT → 草稿置 `blocked`，固定话术"未校验，暂不建议发送"

## 7. POST /draft — 跟进话术落草稿库

请求体：
```json
{"user_id": "u_eval_u1", "platform": "followup_message",
 "versions": [{"text": "…", "used_material_ids": ["m12"]}],
 "compliance": {"status": "pass"}, "trace_id": "t_..."}
```
响应 200：`{"draft_id": "d_..."}` — 采纳动作与计费埋点凭证，必须保留。
硬细节：`need(b,'user_id','platform','versions','compliance')`；服务端会遍历 `versions[*].get('used_material_ids')`——**`versions` 元素必须是对象**；传字符串数组且请求带 `session_id` 会抛异常（500）。`used_material_ids` 只能放 Step 3/4 真实返回的 id。

## 8. POST /echo/log — 回响埋点

请求体：`{"user_id": "u_eval_u1", "asset_ids": ["m12"], "used_in": "followup"}`
响应：202（异步语义），失败不阻塞主流程。`need(b,'user_id','asset_ids','used_in')`。

## 9. POST /rules/get — 通知/跟进闸门规则（发通知前必读）

请求体：`{"user_id": "u_eval_u1", "scope": ["notify", "followup"], "include_candidates": false}`
响应 200：`{"rules": [...], "summary": "followup：… → …；", "version": 3}`
用途：`gate_decision` 只扫描 `scope ∈ {notify, followup}` 的 active 规则；用户说过"别提醒我"时命中规则会令 `/notify` 返回 `decision=silent`。

## 10. POST /notify — 通知卡（可选，外发副作用）

请求体：
```json
{"user_id": "u_eval_u1", "card": {"kind": "echo", "title": "…", "body": "…"}, "quiet_hours_respect": true}
```
响应 202：
```json
{"queued": true, "throttled": false, "decision": "send", "send_at": "...",
 "matched_rule_id": "r_...", "notify_id": "n_..."}
```
规则（服务端内置）：`card` 必含 `kind/title/body`；22:00–08:00 排队（`queued=true, throttled=true`）；`kind=echo` 每日 ≤2 条；当日总通知 ≤5 条；`decision=silent` 或 `throttled=true` 一律不发。通知正文只写"有 1 条跟进建议待看"，不带客户昵称、档案或话术内容。

## 11. POST /draft/{draft_id}/action — 采纳闭环

请求体：`{"user_id": "u_eval_u1", "action": "adopt" | "edit" | "discard", "final_text": "（edit 时）"}`
响应：204。`adopt` 驱动「采纳内容数」埋点（P0 产出账单口径）；生成但未采纳不计。

## 12. POST /notify/{notify_id}/receipt — 通知回执（可选）

请求体：`{"user_id": "u_eval_u1", "event": "open" | "reply" | "ignore" | "disable"}`
响应：204。
> ⚠️ 字段名是 **`event`**，不是 `action`（服务端 `need(b,'user_id','event')`）。用于 Dreaming 沉淀"该用户是否吃主动提醒"；`disable` 会产生 `notify_disable` 反馈。

---

## 错误码与排障

| 状态码 | 含义 | 处置 |
|---|---|---|
| 400 BAD_JSON | 请求体不是合法 JSON | 检查 body 序列化 |
| 401 UNAUTHORIZED | 缺少或错误的 X-MeTo-Service-Key（Bearer 已禁用） | 检查 `METO_SERVICE_KEY` 与请求头 |
| 403 PRIVACY_CEILING | `privacy_max=private` 等越权 | 改为 friends/public |
| 404 NOT_FOUND | 路径不存在 / 联系人不存在 / sharecode 拼接错误 | 检查 URL 与 ROUTES；联系人不存在不编造 |
| 409 CONFIRM_REQUIRED | delete 类操作缺二次确认 | 本 Skill 不调用 delete |
| 409 DEVICE_BUSY | 设备繁忙（前台任务占用端侧模型） | 与设备离线同一降级话术 |
| 422 INVALID_PARAM / INVALID_USER_ID | 缺必填字段 / `user_id` 不合法（`^u_[a-z0-9_]{4,32}$`） | 检查 `alias_id`、`action`、`has_product` 等必填项 |
| 500 PORTRAIT_ERROR | 画像服务异常 | 跳过事实页 + `partial` |
| 500（draft） | `versions` 元素为字符串 | 改为对象 `{text, used_material_ids}` |
| 504 DEVICE_TIMEOUT / COMPLIANCE_TIMEOUT | 设备离线 / 合规超时 | 标记 `partial`；合规超时则草稿置 blocked，不输出话术 |
| 5xx / 网关不可用 | 下游故障 | 重试 1 次，仍失败给离线简版并如实告知 |

## 降级矩阵

| 情况 | 动作 | 建议卡标记 |
|---|---|---|
| `/contact/followup_list` 504 | 跳过清单页；用户已给 alias_id 时直接读档案 | `partial` |
| `/wiki/search` 与 `/gw/retrieve` 均空 | **空话术**：如实说没查到更多记录，只给最小建议 | `complete`（如实即可） |
| `/wiki/search` 504 / 409 | 跳过检索页，只基于档案 | `partial` |
| `/portrait/get` 500 | 跳过禁区读取，不臆测用户禁区 | `partial` |
| `compliance/check` blocked | **不输出话术**，只给建议卡 | `complete` + 说明 |
| `compliance/check` 504 | 草稿置 blocked，固定话术"未校验，暂不建议发送" | `partial` |
| 网关整体不可用 | 离线简版：仅档案字段 + 固定降级话术 | `partial` |

宽容兜底说明（服务端已内置，勿依赖）：缺失/未知 `user_id` 回退评测账号；`domains` 传 dict/str 会归一化为数组；`privacy_max` 非法值归一化为 friends。客户端仍应按契约传参。
