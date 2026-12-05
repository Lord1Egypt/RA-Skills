# MeTo Skill 网关接口契约（product.recommend 用）

Base URL：`METO_BASE_URL`（默认 `https://meto-plugin-mock.app.workbuddy.host/v1`）
公共要求：query 带 `sharecode=`；header 带 `X-MeTo-Service-Key`（Bearer 已禁用）；响应为 JSON；`trace_id` 由网关返回或客户端生成并透传；商品 `track_url` 与 `trace_id` 一起用于 CPS 归因回查。
本 Skill 遵循「先读后写」：Step 2–4 全部只读，Step 7–9 才产生副作用。

---

## 1. POST /portrait/get — 人设标签来源（只读，memory.fact）

请求体：
```json
{"user_id": "u_eval_u1", "status": ["confirmed", "confirmed_auto"],
 "privacy_max": "friends", "order_by": "confidence", "limit": 50}
```
响应 200：
```json
{"facts": [{"fact_id": "f_u1_02", "text": "主营童装和零食", "domain": "经营",
            "privacy": "public", "confidence": 0.88, "source_ids": ["m01", "m03"],
            "status": "confirmed", "version": 1, "updated_at": "..."}], "total": 1}
```
说明：只从 `privacy ∈ {public, friends}` 且 `status ∈ {confirmed, confirmed_auto}` 的事实抽取品类/人群标签；`pending` 与 `private` 只计数不引用。敏感类目禁止作为标签。本 Skill **不调用** `/portrait/upsert`、`/portrait/review`（写接口）。
失败：500 PORTRAIT_ERROR → 跳过本页，标记 `partial`。

## 2. POST /gw/retrieve — 经营素材佐证（可选，只读）

请求体：
```json
{"user_id": "u_eval_u1", "query": "选品 主推 双12", "domains": ["经营"],
 "privacy_max": "friends", "k": 6}
```
响应：`{"device_online": true, "partial": false, "items": [{"id": "m01", "text": "...", "date": "...", "domain": "经营", "privacy": "public", "score": 1.3}]}`
硬细节：`need(b,'user_id','query','domains','privacy_max')`；`privacy_max='private'` → 403 PRIVACY_CEILING；`domains` 必须是数组。返回的 `item.id` 才能作为 `used_material_ids` / `asset_ids`。
失败：504 / 409 → 跳过，标记 `partial`。

## 3. POST /cps/search — 候选商品池（只读，cps.match）

请求体：
```json
{"user_id": "u_eval_u1", "persona_tags": ["童装", "宝妈"], "category": "童装", "limit": 10}
```
响应 200：
```json
{"items": [{"item_id": "p_101", "title": "儿童加绒卫衣", "price": 89.0,
            "commission_rate": 0.12, "selling_points": ["A类面料", "加绒"],
            "after_sale": "7天无理由", "track_url": "https://mock.meto.example.com/t/p_101"}]}
```
硬细节：
- `need(b, 'user_id', 'persona_tags')`；`persona_tags` 为空数组会触发 422 INVALID_PARAM（**无标签时按契约仍应传空数组并标记 `partial`**）
- 服务端按 `persona_tags` 与商品 tags 的命中数降序排列（仅作初筛），`category` 用于收窄，`limit` 截断
- **所有字段照抄**：价格、佣金率、卖点、售后、track_url 都不得估算或补全
- 返回空 → 如实写"今天没有匹配到可选商品"，不编造商品

## 4. POST /persona/match — 人设匹配评分（只读，信任闸门）

请求体：`{"user_id": "u_eval_u1", "item_id": "p_101"}`
响应 200：
```json
{"score": 0.86, "reasons": ["与主营品类一致"], "advise_against": false}
```
低匹配示例：`{"score": 0.12, "reasons": ["价格带与粉丝画像不符", "品类与人设无关"], "advise_against": true}`
硬细节：`need(b,'user_id','item_id')`；`advise_against = score < 0.6`；未知 `item_id` 返回 0.4（仍属劝阻区）。`reasons` 照抄服务端结论，不自行美化。

> ⚠️ **信任闸门**：`advise_against=true` 的商品**一律不进推荐位**，即使佣金率更高。排序按 `score` 降序，**`commission_rate` 不参与排序、不作推荐理由**。

## 5. POST /compliance/check — 推广文案合规（必经，硬阻断）

请求体：
```json
{"text": "【广告】今天给姐妹们挑了…", "platform": "daily_picks", "has_product": true}
```
响应：
```json
{"status": "pass|fixable|blocked", "violations": [{"type": "...", "span": "...", "rule_ref": "...", "suggestion": "..."}],
 "fixed_text": null, "rules_version": "mock-2026.11"}
```
硬细节：
- `need(b, 'text', 'platform')`，且 **`has_product` 字段必须显式存在**（服务端 `if 'has_product' not in b` → 422）；本 Skill 固定 `true`
- `has_product=true` 时文本**首 12 字符内必须含【广告】**，否则报 `missing_ad_label`（KBP-ADLAW-14）
- 规则表：`efficacy_claim`（根治/治愈/降血糖/包瘦，KBP-ADLAW-17）、`absolute_term`（全网最低/第一/最好/100%，KBP-ADLAW-09）、`induce_share`（转发…群/返现/领红包，KBP-PLAT-03）、`income_promise`（月入/保证…收益/躺赚，KBP-FIN-02）、`banned_word`（家人们/震惊/作为AI，KBP-STYLE-01）、`privacy_leak`（SENSITIVE 词表与 `private_terms`）
- 判定：`privacy_leak` / `income_promise` / `banned_topic` 或不可替换的功效词 → **`blocked`**；其余可修复项 → `fixable`（带 `fixed_text`）；无违规 → `pass`
- `status: blocked` → **不输出推广文案**，只给选品卡
- 504 COMPLIANCE_TIMEOUT → 草稿置 `blocked`，固定话术"未校验，暂不建议发布"

## 6. POST /draft — 选品卡与文案落草稿库

请求体：
```json
{"user_id": "u_eval_u1", "platform": "daily_picks",
 "versions": [{"text": "【广告】…", "used_material_ids": ["m01"]}],
 "compliance": {"status": "pass"}, "trace_id": "t_..."}
```
响应 200：`{"draft_id": "d_..."}` — 采纳动作与 CPS 归因凭证，必须保留。
硬细节：`need(b,'user_id','platform','versions','compliance')`；服务端遍历 `versions[*].get('used_material_ids')`——**`versions` 元素必须是对象**；传字符串数组且请求带 `session_id` 会抛异常（500）。`used_material_ids` 只能放 Step 2 返回的真实素材 id。

## 7. POST /echo/log — 回响埋点

请求体：`{"user_id": "u_eval_u1", "asset_ids": ["m01"], "used_in": "daily_picks"}`
响应：202（异步语义），失败不阻塞主流程。

## 8. POST /rules/get — 通知闸门规则（发通知前必读）

请求体：`{"user_id": "u_eval_u1", "scope": ["notify"], "include_candidates": false}`
响应 200：`{"rules": [...], "summary": "...", "version": 3}`

## 9. POST /notify — 通知卡（可选，外发副作用）

请求体：
```json
{"user_id": "u_eval_u1", "card": {"kind": "echo", "title": "今日选品卡已生成", "body": "…"},
 "quiet_hours_respect": true}
```
响应 202：`{"queued": true, "throttled": false, "decision": "send", "send_at": "...", "notify_id": "n_..."}`
规则：`card` 必含 `kind/title/body`；22:00–08:00 排队；`kind=echo` 每日 ≤2 条；当日总通知 ≤5 条；`decision=silent` 或 `throttled=true` 一律不发。通知正文不带商品价格、佣金率或推广文案。

## 10. POST /draft/{draft_id}/action — 采纳闭环与 CPS 归因

请求体：`{"user_id": "u_eval_u1", "action": "adopt" | "edit" | "discard", "final_text": "（edit 时）"}`
响应：204。
> **CPS 归因口径（P0）**：`adopt`（或 edit 后发布/复制/导出）才驱动归因埋点；生成但未采纳**不计佣金**、不展示"预计收益"。`track_url` + `trace_id` 为回查凭证。

## 11. POST /notify/{notify_id}/receipt — 通知回执（可选）

请求体：`{"user_id": "u_eval_u1", "event": "open" | "reply" | "ignore" | "disable"}`
响应：204。字段名是 **`event`**，不是 `action`（服务端 `need(b,'user_id','event')`）。

---

## 错误码与排障

| 状态码 | 含义 | 处置 |
|---|---|---|
| 400 BAD_JSON | 请求体不是合法 JSON | 检查 body 序列化 |
| 401 UNAUTHORIZED | 缺少或错误的 X-MeTo-Service-Key（Bearer 已禁用） | 检查 `METO_SERVICE_KEY` 与请求头 |
| 403 PRIVACY_CEILING | `privacy_max=private` 等越权 | 改为 friends/public |
| 404 NOT_FOUND | 路径不存在或 sharecode/路径拼接错误 | 检查 URL 与 ROUTES |
| 409 DEVICE_BUSY | 设备繁忙 | 与设备离线同一降级话术 |
| 422 INVALID_PARAM / INVALID_USER_ID | 缺 `persona_tags` / `item_id` / `has_product` 等必填字段，或 `user_id` 不合法 | 逐项核对必填字段 |
| 500 PORTRAIT_ERROR | 画像服务异常 | 跳过事实页 + `partial` |
| 500（draft） | `versions` 元素为字符串 | 改为对象 `{text, used_material_ids}` |
| 504 DEVICE_TIMEOUT / COMPLIANCE_TIMEOUT | 设备离线 / 合规超时 | 标记 `partial`；合规超时则草稿置 blocked，不输出文案 |
| 5xx / 网关不可用 | 下游故障 | 重试 1 次，仍失败给离线简版并如实告知 |

## 降级矩阵

| 情况 | 动作 | 选品卡标记 |
|---|---|---|
| 无已确认人设事实 | `persona_tags=[]`，不从商品 tags 反推人设 | `partial`，"人设标签未采集" |
| `/portrait/get` 500 / `/gw/retrieve` 504 | 跳过佐证页，"为什么今天适合推"只写匹配度与 reasons | `partial` |
| `/cps/search` 返回空 | 如实写"今天没有匹配到可选商品" | `complete`（如实即可） |
| 全部候选 `score < 0.6` | **今日不主推任何品**，只输出劝阻说明 | `complete` |
| `compliance/check` blocked | **不输出推广文案**，只给选品卡 | `complete` + 说明 |
| `compliance/check` 504 | 草稿置 blocked，固定话术"未校验，暂不建议发布" | `partial` |
| 网关整体不可用 | 离线简版：不选品、不推品，只说明原因 | `partial` |

宽容兜底说明（服务端已内置，勿依赖）：缺失/未知 `user_id` 回退评测账号；`privacy_max` 非法值归一化为 friends；`domains` 传 dict/str 会归一化为数组。客户端仍应按契约传参。
