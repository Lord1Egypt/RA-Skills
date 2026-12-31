---
name: mica-gzh
description: 用米卡（Mica）把文章发进微信公众号：传图、AI 生图、排版、建草稿、用户确认后发布并回查状态。用户明确要发公众号、推草稿、发布到微信公众号，或要用米卡排版发布时使用；只写文章、起标题、不涉及发布时不要用。使用前在米卡官网绑定公众号：https://mica.krmeow.com
license: MIT
compatibility: 需要能连接 Streamable HTTP MCP 服务的 AI 客户端和网络访问；预检与直传脚本需要 Python 3（仅标准库）。
metadata:
  author: mica
  version: "1.2.0"
  homepage: https://mica.krmeow.com
---

# 米卡公众号发布

一条流水线：**接入 → 写作 → 排版 → 发布**。按用户给的东西跳步：给了成稿就从排版或发布开始；只想推草稿就直达发布段。排版也可以跳过——`add_draft` 能直接吃 `content_markdown`（米卡侧转行内样式），要更好看、更可控时才走排版段。

随附资源：预检与直传脚本在 `scripts/`，工具参数、风格令牌、排查手册在 `references/`，原稿与偏好模板在 `assets/`，用到哪段再读哪份。下文的 `scripts/...` 等路径都相对于本 skill 目录，执行时用 skill 目录的实际路径，不要假设当前工作目录就是 skill 目录。

红线先行：发布前必须把定稿（标题、摘要、封面、正文）给用户确认，确认哪版发哪版，改动后重新确认；删草稿前先确认目标草稿；不把任何 token、API key 或授权码写进文章、文档或日志。

<!-- mica:onboarding:start -->
## 0. 接入（工具不可见时先做这步）

看不到 `list_accounts`、`add_draft` 等工具时，不要硬编调用，先引导用户完成接入。两条路，优先第一条：

1. **OAuth 授权（优先，免 API Key）**：在 WorkBuddy、千问办公、Codex、Claude 桌面端直接安装米卡插件/连接器，或把 `https://mica-api.krmeow.com/mcp`（Streamable HTTP）配进支持远程 MCP OAuth 的客户端，按浏览器提示登录米卡并授权，详见 https://mica.krmeow.com/docs/quickstart 。
2. **API Key（CLI / 自定义客户端兜底）**：在米卡控制台「API Key 管理」创建一把 key（`wxgk_` 开头，仅创建时显示一次），请求头带 `Authorization: Bearer <API key>`。例如 Claude Code：

   ```bash
   claude mcp add --transport http mica https://mica-api.krmeow.com/mcp --header "Authorization: Bearer <API key>"
   ```

两种方式都要先在 https://mica.krmeow.com 注册登录控制台，在「公众号管理」点击 **扫码绑定公众号**，用公众号管理员的微信扫码并授予 **素材管理** 权限（需要通过接口发布时，同时勾选 **群发与通知**）。已有旧版绑定时，在原公众号一行点 **扫码授权** 原地迁移即可，无需删除重绑或配置 IP 白名单。API key、token 和授权码只进客户端自己的安全配置，绝不让用户发到对话里。接入后应能看到十四个工具：`list_accounts`、`add_draft`、`update_draft`、`delete_draft`、`list_drafts`、`get_draft`、`list_themes`、`create_image_upload`、`generate_image`、`get_image_generation`、`submit_publish`、`get_publish_status`、`upload_material`、`get_material`。授权后可先用 `list_accounts` 或 `list_themes` 检查连接。
<!-- mica:onboarding:end -->

## 偏好配置

发布前先读偏好；没有就用默认值，并在报告里说明用了哪些。偏好建议放在调用方自己的配置里（如项目根目录的 `wechat-publish.md`，模板见 [assets/preferences-template.md](assets/preferences-template.md)）：

| 键 | 默认 | 说明 |
|---|---|---|
| `default_account` | 空（默认公众号） | 绑定了多个公众号时先调 `list_accounts` 确认，值填返回的 `name`；工具的 `account` 参数留空即默认公众号 |
| `default_author` | 空 | `add_draft` 的 `author` 兜底，≤ 16 字 |
| `need_open_comment` | `true` | 是否打开留言。服务端不传默认关，建/改草稿时必须显式传这个值，不要省略 |
| `only_fans_can_comment` | `false` | 仅粉丝可留言（需同时打开留言） |
| `default_theme` | 空 | 排版风格名；空表示每次现选 |
| `content_source_url` | 空 | 「阅读原文」链接，≤ 1KB |

取值优先级：本次用户指令 → 文章自带元信息（frontmatter 等）→ 偏好配置 → 上表默认值。向用户提问时能合并的一次问完（账号、风格、是否开留言），只有真正阻塞的才问：账号不确定、风格未定、定稿确认。

## 1. 写作（需要写稿时）

产出是**原稿包**：Markdown 原稿 + 标题 + 摘要 + 封面需求 + 配图清单，后面的排版与发布拿去就能用。

1. **选题确认**：一句话说清写给谁、解决什么问题、凭什么由这个号来讲（亲历、实测、数据）。说不清就先别写。
2. **提纲**：先列小标题骨架给用户过目，长文尤其如此。
3. **初稿**：按骨架一次写完再改，不要边写边排版。技术/经验类骨架：开头给具体场景和读的理由 → 主体拆机制（先类比或一张图，再给细节）→ 证据（自己的实测、数据、踩坑）→ 边界（什么情况不适合）→ 结尾一句可带走的总结。
4. **事实核查**：数字、日期、产品名、引用逐项核对来源；核不实的删掉或标注不确定，不编造数据、案例、对话。观点与事实分开写，推测标注是推测。
5. **标题与摘要**：标题 ≤ 32 字，一眼看懂讲什么，给 2–3 个候选让用户选；摘要 ≤ 120 字，独立成段说清价值点（会出现在分享卡片上，不写就由微信截正文前 54 字）。
6. **配图规划**：封面必填，单独给需求（主题、画面、是否带标题字、横版比例），不要用正文图凑；正文图只在能降低理解成本时放，标注位置与图注。配图优先级：用户自己的图片第一，用户本地生图工具生成的图第二（都走直传上传），都没有时经用户同意再用米卡的 `generate_image` 生成。用他人图片确认授权并标注来源。

字段硬上限：标题 ≤ 32 字、作者 ≤ 16 字、摘要 ≤ 120 字、正文 < 2 万字符且 < 1MB（常规 1500–4000 字，超长拆系列）。

内容红线：不搬运资讯、不洗稿，引用标注来源；不碰雇主/客户内部信息，讲自己项目只讲公开部分；医疗、金融、法律等专业结论给信息不给指令，并提示咨询专业人士。

交接格式（原稿包，模板见 [assets/article-template.md](assets/article-template.md)；写完先跑 `python3 scripts/check_draft.py <原稿.md>` 预检字段与外链）：

```markdown
---
title: 标题（≤32字）
author: 作者（可空，用默认）
digest: 摘要（≤120字）
cover: 封面需求一句话（或已有封面文件路径）
images:
  - 位置：第二节后；内容：四步循环示意图；来源：生成
references:
  - 标题 — URL（正文外链，发布时转文末引用）
---

# 标题

正文 Markdown……（首个一级标题与 title 一致，排版时不进正文）
```

## 2. 排版（要控制样式时；只排版，不改写）

任务只有一件：把原稿排得好看且在微信里不走样。**不改写观点、不润色文案**，发现错别字只报告不擅改。

**先选主题，再动手。**用户没说主题且偏好里没有 `default_theme` 时，按题材替用户选一套并在报告里说明，不要为选主题单独停下来问；用户在意风格或明确想挑时，再把 2–3 套候选和预览链接 https://mica.krmeow.com/themes 给他选。内置五套：`default` 简约（资讯随笔）、`ocean` 深蓝（科技/产品/教程）、`warm` 暖橙（生活/故事）、`forest` 墨绿（人文/长文）、`mono` 黑白（观点/评论）。同一账号尽量固定一套形成识别度；用户选定后建议记进偏好 `default_theme`，以后不再问。

两条排版路径，默认走第一条：
1. **Markdown + 主题（默认）**：正文传 `content_markdown`，`theme` 传选定的主题 id，服务端渲染。简单可靠。
2. **手写 HTML（要精细控制时）**：产物作为 `content_html`，样式自己写全，主题参数不生效。样式令牌见 [references/themes.md](references/themes.md)。

微信兼容纪律（硬性，微信会清洗 HTML/CSS）：

1. **每个可见元素写完整内联 style**：`<p>`、`<h2>`、`<h3>`、`<blockquote>`、`<ul>`、`<li>`、`<pre>`、`<code>`、`<hr>`、`<img>` 都带自己的 `style`，不指望容器继承——容器可能被微信丢弃。
2. **禁用**：`<style>` 标签、class/id 选择器、伪元素、外部 CSS/字体/脚本、JavaScript、hover/动画/`position: fixed`。装饰无法用内联样式稳定表达时，删装饰保层级。
3. **扁平结构**：元素平铺，不套无意义嵌套；连续视觉效果（边框、底色）分别写到每个子元素上。
4. **稳定 CSS 子集**：优先 `font-family`、`font-size`、`font-weight`、`line-height`、`color`、`background-color`、`margin`、`padding`、`border`、`text-align`。不用表格做布局；数据表格每个单元格写内联样式，能改清单就改清单。

元素要点：

- **标题**：首个一级标题只作元信息、**不进正文**（避免双标题）；正文层级只用 h2（章）/ h3（节），不跳级。
- **段落**：15–16px、行高 1.75–1.9、段间距用 margin；一段一个意思。
- **引用/金句**：浅底色 + 左竖线，只给真正的金句和结论，一篇 2–3 处封顶。
- **列表**：容器与每个 `<li>` 都写样式；序号写真实文本，不用伪元素生成。
- **代码**：`<pre>` 深底浅字、等宽、允许横向滚动；行内 `<code>` 浅底主色字；`<`、`>`、`&` 必须转义。
- **图片**：src 必须是发布段直传返回的 mmbiz URL（排版时留占位并标注清单，URL 发布时回填）；`max-width:100%` 加上下 margin，图注小号灰字紧跟其后。

交付前自检（先跑 `python3 scripts/check_html.py <正文.html>` 自动查一遍）：无 `<style>`/class/id/伪元素/脚本/外链资源；每个可见元素有完整内联 style；首个一级标题未进正文；图片全是 mmbiz URL 或已列占位清单；正文 < 2 万字符、< 1MB；原稿文字一字未改。

## 3. 发布编排

```
- [ ] 1. 加载偏好并调用 list_accounts，确认目标公众号（仅 active 可用，记下 name 与 can_publish）
- [ ] 2. 校验元信息：title ≤ 32 字、author ≤ 16 字、digest ≤ 120 字
- [ ] 3. 处理外链：正文普通外链转文末「参考链接」引用
- [ ] 4. 封面图直传：create_image_upload(purpose=cover) → curl 直传 → thumb_media_id
- [ ] 5. 正文图直传：每张图 create_image_upload(purpose=article_image) → mmbiz URL 写回正文
- [ ] 6. 把定稿（目标公众号/标题/摘要/封面/正文全文）给用户确认；只推草稿不发布的，确认后建草稿并请用户去后台预览
- [ ] 7. add_draft 建草稿（content_html 或 content_markdown 二选一，带 idempotency_key，显式传 need_open_comment），记下草稿 media_id
- [ ] 8. 用户已确认定稿且要求发布时 submit_publish（建草稿后内容没改过不用重复确认）；can_publish=false 或未认证号跳过此步，停在草稿并说明
- [ ] 9. get_publish_status（传 submit_publish 返回的 publish_id）回查，把状态与文章链接报告给用户
```

细节：

- **同一公众号一致性**：上传、保存草稿、修改和发布同一篇文章时，`account` 必须保持同一个 `name`。若 `list_accounts` 返回 `plan_limited`（超出套餐可用数量），引导用户设为默认号或升级套餐；返回 `missing_material` 或 `auth_expired` 时引导去「公众号管理」重新扫码授权。
- **封面必填**：`thumb_media_id` 没有默认值。没有封面先向用户要图，或说明额度消耗、征得同意后再生成，不要拿正文图凑数。
- **没图时经用户同意再用米卡生图**：生成前先说明每张扣 1 张 AI 配图额度并征得同意。`generate_image` 是异步提交，立即返回 `generation_id`，生成在后台跑几十秒；用 `get_image_generation` 约每 10 秒轮询，`status=succeeded` 后正文配图拿 mmbiz URL、封面拿 media_id，`status=failed` 不扣张数可改提示词重试。每生成一张消耗 1 张 AI 配图（本期套餐额度先用，用完扣 365 天有效的配图包，无每日配图上限）；不满意重生前先改提示词，不要原样重试。轮询约 5 分钟还没结果就停下来报告状态，不要无限等，也不要重复提交同一张图；调用超时先查 `get_image_generation`。用户有自己的图时不要生图，先直传用户的图。
- **图片格式**：正文图只收 jpg/png，封面收 bmp/png/jpg/gif。用户给的是 webp 等其他格式时，先转成 jpg/png 再直传，不要直接传了等报错。
- **图片一律直传**：`create_image_upload` 拿 `upload_url` 后用 `python3 scripts/upload_image.py <upload_url> <文件>`（或 `curl -F media=@文件`）直传，响应 JSON 即结果。不要把图片转 base64 塞进工具参数。地址 10 分钟有效、只能用一次，过期重新申请。
- **正文图 URL 必须 mmbiz**：外链图片会被微信过滤，本地图、生成图、网络图都要先直传换 URL 再组装正文。
- **幂等重试**：`add_draft` 带自定的 `idempotency_key`（如文章 slug 加日期）。同一公众号 10 分钟内同键重复调用只建一篇、返回同一篇；连接断开、结果不确定时同键直接重试。没传键时米卡也会按标题和正文自动去重。
- **转告迁移提醒**：如果存稿返回文本中包含旧版绑定迁移到扫码授权的提醒，务必原样转告用户，提醒其前往控制台原地扫码授权。
- **外链转引用**：正文普通外链不可点，改成正文保留文字、文末列「参考链接」编号清单；「阅读原文」用 `content_source_url` 单独给。
- **草稿不是发布**：没有用户对定稿的明确确认，不调用 `submit_publish`。确认后正文、标题、封面任何改动都要重新确认；改稿用 `update_draft` 原地覆盖同一篇（全量覆盖，完整重发最终版），不要新建一篇冒充修改。
- `submit_publish` 仅企业主体认证号且扫码时勾选「群发与通知」的账号可用；`can_publish=false` 或微信拒绝时不要重试，报告「已停在草稿，请在后台手动群发（或重新扫码补授群发权限）」。

失败分类与重试：米卡的报错是面向用户的中文提示，直接说明原因、解决方案和相关文档链接；直接把提示信息清晰转述给用户即可。

| 类别 | 例子 | 处理 |
|---|---|---|
| 校验错误 | 标题超 32 字、缺封面、正文超限、素材格式不符 | 改完再发，不原样重试 |
| 权限/额度错误 | 未认证号 submit_publish、`plan_limited`、缺素材权限、本期草稿或配图额度用完 | 不重试，按提示引导去控制台调整/授权/升级或停在草稿 |
| 网络/并发错误 | 连接中途断开、超时、触发并发限流（同用户共享 8 并发） | 降低并发并有限重试（≤ 3 次，间隔递增）；生图调用超时先用 `generation_id` 查 `get_image_generation`，不要直接重新提交 |
| 结果不确定 | `add_draft` 请求发出后连接断开 | 带同一个 `idempotency_key` 直接重试，去重保证只建一篇 |

工具参数细节见 [references/tools.md](references/tools.md)，常见报错排查见 [references/troubleshooting.md](references/troubleshooting.md)。工具速览：查已绑定公众号与权限用 `list_accounts`；传封面/正文图用 `create_image_upload` + 直传，没图时经用户同意用 `generate_image` 异步提交生成（每张扣 1 张 AI 配图）再用 `get_image_generation` 轮询取结果；建草稿 `add_draft`、改稿 `update_draft`、删草稿 `delete_draft`（不可撤销，先确认）、查草稿箱 `list_drafts`、回查全文 `get_draft`；Markdown 排版主题用 `list_themes` 查看、建/改草稿时传 `theme` 选用（default 简约/ocean 深蓝/warm 暖橙/forest 墨绿/mono 黑白，只对 Markdown 生效），也可把 title/author/digest/theme 写进 Markdown 头部 frontmatter；发布 `submit_publish`（确认后）；查结果 `get_publish_status`；语音/视频永久素材用 `upload_material` 签发一次性预签名直传地址（`curl -F media=@文件`，不再接受 base64）/ `get_material` 查询（图文流程一般不用）。

完成报告至少包含：账号、标题、草稿 media_id、是否已发布、发布状态与文章链接（若有）、用了哪些默认值、迁移提醒（若有）、失败与重试情况。没发布就明说停在哪一步、等什么确认。
