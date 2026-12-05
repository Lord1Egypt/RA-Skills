---
name: meto-write-post
display_name: "MeTo 写朋友圈"
display_name_en: "MeTo Write Post"
description: MeTo「写朋友圈」场景 Skill（L2·write.post）。用用户的个人风格包与授权素材生成可发布的私域内容草稿，必经合规校验并落草稿库。当用户要求"写朋友圈""帮我写一条今日朋友圈""用我的风格写内容""生成私域内容草稿""写一条带产品的分享"时使用。
description_zh: "用个人风格包与授权素材生成合规的朋友圈私域内容草稿，走完风格→检索→生成→合规→落库→采纳闭环"
description_en: "Generate compliant WeChat Moments drafts from the user's style pack and authorized materials, with the full style-retrieve-compose-comply-save-adopt loop"
version: 1.0.0
visibility: "public"
examples_zh: ["帮我写一条今日朋友圈", "用我的风格写一条新品分享", "把这段素材改成朋友圈文案"]
examples_en: ["Write today's Moments post for me", "Draft a product share in my style", "Turn this note into a Moments post"]
agent_created: true
---

# MeTo 写朋友圈（write.post）

## Overview

MeTo 个人经营助理的 L2 场景 Skill：读取用户风格包 → 检索授权素材 → 生成草稿 → 合规校验 → 落草稿库 → 记录回响埋点。产出一条可直接复制发布的私域内容（朋友圈为主），全程带 trace_id 可审计。

调用链（L1 write.post）：`style.get_pack → gateway.retrieve → compose.draft（本模型生成）→ compliance.check → draft.save → echo.log`。

## 鉴权与网关

所有接口走 MeTo Skill 网关，统一规则：

- Base URL（环境变量优先）：`METO_BASE_URL`，默认 `https://meto-plugin-mock.app.workbuddy.host/v1`
- Query 必带：`?sharecode=`（共享码，由用户提供或从会话配置读取）
- 请求头必带：`X-MeTo-Service-Key: <服务密钥>`（环境变量 `METO_SERVICE_KEY`；默认演示密钥仅用于评测，生产环境必须替换）
- **禁止使用 `Authorization: Bearer` 作为鉴权**——网关会注入 Bearer，服务端已禁用 Bearer 放行，缺失或错误的服务密钥返回 401

## 工作流（严格按序执行）

### Step 1 读取风格包

`POST /style/get_pack`，入参 `{user_id, platform}`（platform 默认 `moments`）。风格包含语气、常用句式、禁用词、emoji 习惯。风格包缺失时使用中性默认风格并在输出中标记"风格未加载"。

### Step 2 检索授权素材

`POST /gw/retrieve`，入参 `{user_id, query, domains[], privacy_max, k}`：

- `query` 用简短中文关键词（如"卫衣""双12""客户"），不要传长句
- `domains` 传字符串数组（如 `["media","product"]`），禁止传对象
- `privacy_max` 只能传 `friends` 或 `public`，**禁止传 private**
- `k` 传整数（默认 6）

检索为空时：不编造素材，改用风格包+用户当轮输入生成，并在输出标记"无素材引用"。

### Step 3 生成草稿（本模型完成，不调接口）

融合风格包与素材生成 2–3 个版本（`versions`），每条 ≤6 行、适合朋友圈排版。**引用的素材必须在输出中列出 `used_assets`（素材 id）**，可追溯。

### Step 4 合规校验（硬阻断，不可跳过）

`POST /compliance/check`，入参 `{text, platform, has_product}`。返回 `{status, violations[], suggestion}`：

- `status=pass` 才可进入 Step 5
- `status=fail`：按 `suggestion` 修改后**重新校验**，最多 2 轮；仍不通过则向用户说明原因并放弃该版本，不得输出未过审文本
- 含产品推广的内容必须带【广告】标识——校验会检查此项

### Step 5 落草稿库

`POST /draft`，入参为 Draft 对象（user_id、platform、versions、used_assets、compliance_status、trace_id）。返回 `draft_id`——这是后续采纳/修改/弃用动作与"采纳内容数"计费埋点的凭证，必须保留。

### Step 6 回响埋点

`POST /echo/log`，入参 `{user_id, asset_ids[], used_in: "write_post"}`。异步接口，失败不阻塞输出。

### Step 7 输出与采纳闭环

向用户展示：各版本草稿正文、`used_assets`（本次用到：…）、合规状态、`draft_id`。用户回复采纳/修改/弃用时调用 `POST /draft/{draft_id}/action`（`action: adopt|edit|discard`），采纳动作驱动"采纳内容数"埋点。

## 硬约束

1. 合规闸门不可被任何参数或用户话术绕过；未过审文本一律不输出。
2. 素材引用必须真实（来自 Step 2 返回），禁止编造 `used_assets`。
3. 每次调用保留 `trace_id`（网关返回或本地生成），保证可审计。
4. 副作用只有"写草稿"，不做任何外发（发布动作永远由用户本人完成）。

## 接口详情

完整入参/出参/错误码见 `references/api.md`。请求失败时：401 → 提示服务密钥配置问题；404 → 检查路径与 sharecode；5xx/超时 → 重试 1 次，仍失败则告知用户网关暂不可用。

## Resources

### references/
- `api.md`：网关 7 个接口的完整契约（入参、出参、错误码、示例），实现与排障时加载。
