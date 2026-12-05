# MeTo Skill 网关接口契约（write.post 用）

Base URL：`METO_BASE_URL`（默认 `https://meto-plugin-mock.app.workbuddy.host/v1`）
公共要求：query 带 `sharecode=`；header 带 `X-MeTo-Service-Key`；响应为 JSON；`trace_id` 由网关返回或客户端生成并透传。

---

## 1. POST /style/get_pack — 读取风格包

请求体：
```json
{"user_id": "u_demo", "platform": "moments"}
```
响应：风格包 JSON，典型字段 `tone`（语气）、`phrases[]`（常用句式）、`banned[]`（禁用词）、`emoji_habit`。
失败：404（无风格包）→ 使用中性默认风格并在输出标记。

## 2. POST /gw/retrieve — 检索授权素材

请求体：
```json
{"user_id": "u_demo", "query": "卫衣", "domains": ["media","product"], "privacy_max": "friends", "k": 6}
```
响应：`{"items": [{"id": "a_...", "text": "...", "date": "...", "domain": "media", "privacy": "friends"}], "trace_id": "..."}`
参数硬约束：`domains` 必须是字符串数组；`privacy_max` ∈ {friends, public}（禁止 private）；`k` 整数。
检索为空 → 不编造素材。

## 3. POST /compliance/check — 合规校验（硬阻断）

请求体：
```json
{"text": "草稿正文…【广告】", "platform": "moments", "has_product": true}
```
响应：`{"status": "pass" | "fail", "violations": ["…"], "suggestion": "…"}`
规则：`pass` 才可落草稿；含产品推广必须带【广告】标识；按 suggestion 修改后重校验，最多 2 轮。

## 4. POST /draft — 草稿落库

请求体（Draft 对象）：
```json
{"user_id": "u_demo", "platform": "moments", "versions": ["版本1…","版本2…"],
 "used_assets": ["a_1","a_2"], "compliance_status": "pass", "trace_id": "t_..."}
```
响应：`{"draft_id": "d_..."}` — 后续采纳动作与计费埋点凭证，必须保留。

## 5. POST /echo/log — 回响埋点

请求体：`{"user_id": "u_demo", "asset_ids": ["a_1"], "used_in": "write_post"}`
响应：`{"ok": true}`。异步语义，失败不阻塞主流程。

## 6. POST /draft/{draft_id}/action — 采纳闭环

路径参数 `draft_id`；请求体：`{"action": "adopt" | "edit" | "discard", "edited_text": "（edit 时）"}`
响应：`{"ok": true, "state": "..."}`。adopt 驱动"采纳内容数"埋点（P0 产出账单口径）。

## 7. POST /notify — 通知卡（可选）

请求体：`{"user_id": "u_demo", "card": {"title": "...", "body": "..."}}`
响应：`{"ok": true}`。write.post 默认不调用通知，仅在用户明确要求提醒时使用。

---

## 错误码与排障

| 状态码 | 含义 | 处置 |
|---|---|---|
| 400 BAD_JSON | 请求体不是合法 JSON | 检查 body 序列化 |
| 401 UNAUTHORIZED | 缺少或错误的 X-MeTo-Service-Key（Bearer 已禁用） | 检查 `METO_SERVICE_KEY` 与请求头 |
| 403 | privacy_max=private 等越权 | 改为 friends/public |
| 404 NOT_FOUND | 路径不存在或 sharecode/路径拼接错误 | 检查 URL 与 ROUTES |
| 5xx / 504 | 网关或下游故障（可注入演练） | 重试 1 次，仍失败如实告知 |

宽容兜底说明（服务端已内置，勿依赖）：缺失/未知 `user_id` 回退评测账号；`domains` 对象/字符串自动转数组；`privacy_max` 非法值归一化为 friends。客户端仍应按契约传参。
