# MeTo Skill 网关接口契约（weekly.report 用）

Base URL：`METO_BASE_URL`（默认 `https://meto-plugin-mock.app.workbuddy.host/v1`）
公共要求：query 带 `sharecode=`；header 带 `X-MeTo-Service-Key`（Bearer 已禁用）；响应为 JSON；`trace_id` 由网关返回或客户端生成并透传。
本 Skill 遵循「先读后写」：Step 2–4 全部只读，Step 6–8 才产生副作用。

---

## 1. POST /gw/increment — 本周新增素材（只读，capture.ingest 增量）

请求体：
```json
{"user_id": "u_demo", "since": "2026-11-26", "limit": 200, "only_unused_hours": true}
```
响应 200：
```json
{"items": [{"id": "m01", "summary": "11/20 语音：双12想主推加绒卫衣", "type": "voice",
            "domain": "经营", "privacy": "public", "ingested_at": "2026-11-20T09:00:00+08:00"}],
 "next_cursor": null}
```
说明：`since` 按 ISO 日期字符串前缀匹配；`only_unused_hours=true` 过滤已被 `echo.log` 使用过的素材（用于识别"沉睡资产"）；`privacy` ∈ {public, friends, private}，**private 只计数不展示原文**。
失败：504 DEVICE_TIMEOUT（设备离线）→ 标记 `partial`，只基于已确认画像继续。

## 2. POST /portrait/get — 事实与画像读取（只读，memory.fact）

请求体：
```json
{"user_id": "u_demo", "status": ["confirmed", "confirmed_auto"], "order_by": "updated_at", "limit": 50}
```
响应 200：
```json
{"facts": [{"fact_id": "f_u1_02", "text": "主营童装和零食", "domain": "经营",
            "privacy": "public", "confidence": 0.88, "source_ids": ["m01", "m03"],
            "status": "confirmed", "version": 1, "updated_at": "..."}], "total": 1}
```
说明：可用 `domains[]`、`privacy_max`（仅 public/friends）、`order_by: confidence` 过滤。本 Skill 不调用 `/portrait/upsert`、`/portrait/review`（写接口）。
失败：500 PORTRAIT_ERROR → 跳过事实页并标记 `partial`。

## 3. POST /wiki/search + POST /wiki/get — 实体页与 1 跳关系（可选，只读）

请求体：`{"user_id": "u_demo", "query": "双12"}` / `{"user_id": "u_demo", "entity_id": "e_..."}`。
用途：识别孤岛笔记、建立双向链接，作为"资产候选"的策展依据。失败可跳过，标记 `partial`，不阻塞主流程。

## 4. POST /report/weekly_stats — 周产出聚合（契约缺口 C-1）

请求体：
```json
{"user_id": "u_demo", "since": "2026-11-26", "until": "2026-12-03"}
```
期望响应 200：
```json
{"drafts_generated": 8, "drafts_adopted": 5, "quota_used": 62, "quota_total": 100,
 "cps_commission_yuan": 0, "trace_ids": ["t_..."]}
```
> ⚠️ **契约状态**：该接口为 S8 平台组待补齐的周报聚合契约，Mock V1.2 **未实现**（ROUTES 中无此路径）。
> 返回 404 NOT_FOUND 属预期，走降级（见 §11），**不要当作故障重试**，也不要提示"路径配错"。

## 5. POST /draft — 周报落草稿库

请求体：
```json
{"user_id": "u_demo", "platform": "weekly_report",
 "versions": [{"text": "《数据资产周报》…", "used_material_ids": ["m01", "m03"]}],
 "compliance": {"status": "pass"}, "trace_id": "t_..."}
```
响应 200：`{"draft_id": "d_..."}` — 采纳动作与计费埋点凭证，必须保留。
硬细节：服务端 `h_draft_save` 要求 `compliance` 字段，且会遍历 `versions[*].get('used_material_ids')`——**`versions` 元素必须是对象**；若传字符串数组且请求带 `session_id`，服务端会抛异常（500）。`used_material_ids` 只能放 Step 2 返回的真实 id。

## 6. POST /echo/log — 回响埋点

请求体：`{"user_id": "u_demo", "asset_ids": ["m01"], "used_in": "weekly_report"}`
响应：202（异步语义），失败不阻塞主流程。

## 7. POST /rules/get — 通知闸门规则（发通知前必读）

请求体：`{"user_id": "u_demo", "scope": ["notify"], "include_candidates": false}`
响应 200：`{"rules": [...], "summary": "notify：… → …；", "version": 3}`
用途：发通知前读取活跃规则；用户说过"别提醒我"时，规则会令 `/notify` 返回 `decision=silent`。

## 8. POST /notify — 通知卡（可选，外发副作用）

请求体：
```json
{"user_id": "u_demo", "card": {"kind": "echo", "title": "本周周报已生成", "body": "…"},
 "quiet_hours_respect": true}
```
响应 202：
```json
{"queued": true, "throttled": false, "decision": "send", "send_at": "...",
 "matched_rule_id": "r_...", "notify_id": "n_..."}
```
规则（服务端内置）：`card` 必含 `kind/title/body`；22:00–08:00 排队（`queued=true, throttled=true`）；echo 类每日 ≤2 条；当日总通知 ≤5 条；`decision=silent` 或 `throttled=true` 一律不发。通知正文只写"周报已生成"，不带周报内容。

## 9. POST /draft/{draft_id}/action — 采纳闭环

请求体：`{"user_id": "u_demo", "action": "adopt" | "edit" | "discard", "final_text": "（edit 时）"}`
响应：204。`adopt` 驱动"采纳内容数"埋点（P0 产出账单口径）；生成但未采纳不计。

## 10. POST /notify/{notify_id}/receipt — 通知回执（可选）

请求体：`{"user_id": "u_demo", "action": "open" | "dismiss"}`。用于 Dreaming 规则学习"该用户是否吃主动提醒"。

## 11. POST /compliance/check — 分享版合规（仅分享版必经）

请求体：`{"text": "分享版周报正文…", "platform": "weekly_share", "has_product": false}`
响应：`{"status": "pass" | "fail", "violations": ["…"], "suggestion": "…"}`
规则：`pass` 才可输出分享版；含推广内容必须带【广告】标识；按 suggestion 修改后重校验，最多 2 轮。本人版不调用此接口。

---

## 错误码与排障

| 状态码 | 含义 | 处置 |
|---|---|---|
| 400 BAD_JSON | 请求体不是合法 JSON | 检查 body 序列化 |
| 401 UNAUTHORIZED | 缺少或错误的 X-MeTo-Service-Key（Bearer 已禁用） | 检查 `METO_SERVICE_KEY` 与请求头 |
| 403 PRIVACY_CEILING | `privacy_max=private` 等越权 | 改为 friends/public |
| 404 NOT_FOUND | 路径不存在或 sharecode/路径拼接错误 | 检查 URL 与 ROUTES；**C-1 `/report/weekly_stats` 例外 → 降级** |
| 409 DEVICE_BUSY | 设备繁忙（前台任务占用端侧模型） | 与设备离线同一降级话术 |
| 500 PORTRAIT_ERROR | 画像服务异常 | 跳过事实页 + `partial` |
| 504 DEVICE_TIMEOUT | 设备离线或超时 | 标记 `partial`，只基于已确认画像回答并提示结果不完整 |
| 5xx / 网关不可用 | 下游故障 | 重试 1 次，仍失败生成离线简版并如实告知 |

## 降级矩阵（C-1 未就绪期间）

| 情况 | 动作 | 周报标记 |
|---|---|---|
| `/report/weekly_stats` 404 | 用本地可核对的 `draft_id` / `echo.log` 聚合；只认用户主动采纳动作 | `partial`，缺失数字写"—（本周未采集）" |
| `/gw/increment` 504 | 跳过资产增量页，只基于已确认画像 | `partial` |
| `/portrait/get` 500 | 跳过事实与画像页 | `partial` |
| 网关整体不可用 | 离线简版：仅已确认事实 + 固定降级话术 | `partial` |
| C-1 接口补齐后 | 用服务端聚合数字替换本地聚合 | `complete` |

宽容兜底说明（服务端已内置，勿依赖）：缺失/未知 `user_id` 回退评测账号；`privacy_max` 非法值归一化为 friends。客户端仍应按契约传参。
