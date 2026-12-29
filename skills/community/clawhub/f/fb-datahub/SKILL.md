---
name: fb-datahub
slug: fb-datahub
displayName: Facebook 数据助手
version: 1.1.0
description: Facebook（脸书／FB）公开数据调研助手：多类型搜索（帖子/主页/小组/活动/视频/话题 hashtag）、小组元信息+组内帖子、活动详情、竞品主页公开作品对标、帖子详情与评论采集、评论需求洞察。当用户需要“搜 Facebook 帖子/主页/小组/活动/话题热度”、“采 Facebook 小组帖子/小组资料”、“查 Facebook 活动详情”、“对标 Facebook 竞品主页”、“分析某条 FB 帖子评论/用户需求”时使用；一条命令输出聚合统计、结构化明细与 CSV。只处理公开数据，走标准 /api/v1 按 token 计费。
---

# Facebook 数据助手（fb-datahub）

把 Facebook 的「多类型搜索、小组帖子、活动详情、主页作品、帖子详情、评论会话」组合成开箱即用的调研配方：一条命令返回**原始明细 + 样本统计 + CSV 文件路径**，你负责在真实数据之上做品牌、竞品与评论需求分析。

## 一、边界与核心规则（必读）

1. **只处理公开数据**：不支持私密群组内容、好友/粉丝名单、私信、代发帖或广告后台数据。采集由已登录 Facebook 且被管理端设为「境外专属」的插件节点执行，需要服务端在线且有可用节点。
2. **底层能力与版本要求**：`fb_search`（六种 `search_type` 多类型搜索）、`fb_group`（小组资料+组内帖）、`fb_event`（活动详情）、`fb_profile`（主页作品）、`fb_collect`（帖子详情）、`fb_comments`（评论会话）。
   - **版本门禁**：`fb_group`、`fb_event` 及 `fb_search` 的非 `posts` 类型需要采集节点已升级到 **插件 1.34.0+** 并在 `chrome://extensions` 点「重新加载」（服务端按 `fb_group` feature 自动只派给新版节点）；老节点不会接到这类任务，长时间排队无节点时提示用户升级重载插件。
   - **不做什么**：不搜普通个人用户、不采小组成员名单/活动参加者名单、无私密群组越权、没有平台热榜/趋势指数或粉丝画像；话题页的 `posting_people_count` 是话题讨论人数而非热度趋势。搜索结果不是平台热榜，不要把样本均值说成全平台趋势。
3. **样本口径，缺字段不补 0**：
   - 主页/搜索返回的是本次实际采回的作品样本（默认 1 页），`stats` 里的均值均注明 `sample_size`（参与计算该字段的条数）；互动字段缺失的帖不计入该项均值。
   - 区分三类表述：**原始事实**（字段原值、评论原文）、**样本计算**（如“本页 20 条平均点赞 152”）、**分析判断**（如“用户主要抱怨物流慢”，需附代表性评论佐证）。
4. **★ 子评论默认关闭，开启前必须先问用户**：
   - 默认只采一级主评论（`mode=main`，拒绝 expand/sub 步）。
   - 子评论（楼中楼回复）步进每有效步 1 点、额外耗时。**先向用户说明“开启子评论会更贵、更慢，是否开启”，征得明确同意后再加 `--with-subs`（及 `--sub-steps` / `--expand-root`）**。
5. **不要自动全量深采**：默认 `--pages 1`、`--top-comments 0`。用户未要求时只采一个结果页，不无限翻页、不循环步进。需要更深数据时先报预估点数再执行。
6. **充值与扣费提示**：stdout 只输出 JSON（便于程序解析），进度和成本预估走 stderr。汇报结果时如实带上返回里的 `billing`（`settle_charged` 实收、`refunded_diff` 退差；管理员免扣账号可能为 0）或评论会话的 `charged_steps` / `refunded_steps`。

## 二、接入与登录

无需安装任何 npm 依赖，Node.js ≥ 18 即可运行。命令入口为本目录下的 `cli.js`。

后端地址默认与平台一致（可用 `config set base-url <url>` 或 `--base-url` 修改，配置默认存于 `~/.xhs-platform/config.json`，与平台其他 skill 共用）。来源参数 `--skill-name fb-datahub` 由 CLI 自动补齐，建议调用时显式带上 `--ai-entry <你的AI标识，如 claude-code>`。

首次使用先检查点数：

```bash
node cli.js quota --ai-entry claude-code
```

若提示 `code=1002`（未登录/缺少 token），走扫码登录（推荐）：

```bash
# 1. 生成登录二维码/链接，把 stderr 中引号内那段引导原样发给用户
node cli.js login --link
# 2. 用户扫码完成后执行（或引导用户完成后告诉你）
node cli.js login --check --access-token "<上一步返回的 access_token>"
```

未注册用户改用 `register --link` → `register --check --access-token <串>`（新用户注册送 10 点）。
遇到 `code=3001`（点数不足）时，CLI 默认会自动生成充值订单二维码（除非环境变量 `XHS_NO_AUTO_PAY=1`），把二维码发给用户扫码付款即可。

## 三、八大配方速查

所有命令均可加 `--out <目录>` 指定 CSV 保存位置（默认当前目录下 `fb-datahub-output/`）。stdout 单数组最多回显 500 条（超出时带 `*_truncated: true`），**完整数据始终写在返回的 `csv_path` / `merged_csv` 文件中**。

### 1. `search` — 多类型搜索（帖子/主页/小组/活动/视频/话题）

```bash
# 默认搜公开帖
node cli.js search --keyword "solar generator" --pages 1 --out ./out

# 搜主页 / 小组 / 活动 / 视频 / 话题（非 posts 需插件 1.34.0+ 节点）
node cli.js search --keyword "coffee" --search-type pages --pages 1
node cli.js search --keyword "coffee" --search-type groups --pages 1
node cli.js search --keyword "music festival" --search-type events --pages 1
node cli.js search --keyword "coffee" --search-type videos --pages 1
node cli.js search --keyword "#technology" --search-type hashtag --pages 1

# 支持直接传搜索页链接或话题链接（自动推断类型）
node cli.js search --keyword "https://www.facebook.com/search/pages/?q=coffee"
node cli.js search --keyword "https://www.facebook.com/hashtag/technology"
```

- 计费：所有 `search_type` 统一 `fb_search` 约 **1 点/20 条或 20 个实体**（退差），非 posts 真实 0 结果为成功并全额退差。
- 返回差异：
  - `posts`/`videos`/`hashtag`：返回 `stats` + `posts`（Story 字段，含 1.34.0 新增 `is_reshare/repost_json/link_url/external_urls/ai_*/is_sponsored/...`）；`hashtag` 额外带 `hashtag/posting_people_count/posting_people_text`（首屏 `desc` 常空、`duration_ms` 常为 0 属数据源投影限制，需要正文可对 `url` 调 `detail`）。
  - `pages`/`groups`/`events`：返回 `entity_count` + `entities`（实体字段平铺，如 `name/url/follower_count/member_count/privacy/time_text/going_text/location_text`），**不计算帖子互动均值**；需要组内帖子用 `group` 配方，需要活动完整字段用 `event` 配方。
  - `csv_path` 为完整导出 CSV（实体类 CSV 也按平铺实体列输出）。

### 2. `profile` — 单个主页公开作品

```bash
node cli.js profile --url "https://www.facebook.com/<主页用户名>" --pages 1
```

- 支持主页链接或帖子链接（传帖子链接时插件先解析作者再跳主页）。
- 计费：`fb_profile` 约 1 点/30 条（退差）。返回 `author`、样本 `stats`、`posts`、`csv_path`。

### 3. `detail` — 帖子详情（可顺带采评论）

```bash
# 批量详情（最多 20 条，共用 1 个任务）
node cli.js detail --url "https://www.facebook.com/reel/123..." --url "https://fb.watch/AbCd/"

# 详情 + 1 页主评论（评论部分另按有效步进扣点）
node cli.js detail --url "https://www.facebook.com/Meta/posts/pfbid0..." --include-comments --pages 1
```

- 支持 `/posts/`、`/reel(s)/`、`/videos/`、`/watch?v=`、`permalink.php`、`story.php`、`photo.php`、`/photo`、`/share/p|v|r/`、`fb.watch`。不支持纯数字帖子 ID（会报参数错误、不扣费）。
- 计费：`fb_collect` 1 点/条；加 `--include-comments` 后每条链接再开一个评论会话，评论成本见下。

### 4. `comments` — 帖子评论会话采集（带预算步进）

```bash
# 默认：只采主评论 1 页（probe 免费 + 1 个 page 步）
node cli.js comments --url "https://www.facebook.com/reel/123..." --pages 1

# 用户明确同意子评论后：主评论 2 页 + 最多 3 个自动子评论步
node cli.js comments --url "..." --pages 2 --with-subs --sub-steps 3

# 只展开指定某几楼（cid 来自上次返回的 comment 字段）
node cli.js comments --url "..." --pages 1 --with-subs --expand-root 784792090998217
```

- 计费：probe（建会话探测）免费；`page`/`expand`/`sub` 每个**有评论产出的步进扣 1 点，0 条产出的步进自动返还**。
- 内部行为：等待 probe 到 `active` → 按给定步数预算执行步进（不无限循环）→ 拉取全部已落库评论 → 自动 `finish` 释放采集节点（加 `--keep-session` 才保留会话，保留后需你另行 finish）。
- 若 probe 失败/超时未就绪：自动清理会话并报错，probe 阶段不扣点。
- 返回：`mains_collected`（主评论累计）、`subs_collected`（子评论累计）、`charged_steps`、`refunded_steps`、`steps`（每步回传条数日志）、`comments`（含 `text/digg_count/nickname/reply_to_cid/root_cid/ip_label/create_time` 等）、`csv_path`。

### 4.5 `group` — 小组元信息 + 组内公开帖子（需插件 1.34.0+）

```bash
node cli.js group --group-url "https://www.facebook.com/groups/<groupId或slug>/" --pages 1
# 也可直接传小组数字 ID / slug，或 --url 位置参数
node cli.js group 1234567890 --pages 1
```

- 计费：`fb_group` **1 点/20 帖退差**（小组资料附带，不另计点）；真实 0 帖为成功并全额退差。拒绝 `/groups/feed`、`/groups/discover`。
- 返回：`group`（插件回传的 20 键小组元信息对象，如名称、成员数、隐私类型、简介等以实际字段为准）、`group_id`、`stats`（组内帖样本均值）、`posts`（组内帖子 Story 明细，含 1.34.0 新字段）、`csv_path`（组内帖 CSV，小组元信息不落 CSV 行而是直接在返回 JSON 里）。
- 边界：只采组内可见帖子与小组元信息，**不采集小组成员名单**；私密小组若账号无权限则不可见。

### 4.6 `event` — 公开活动详情（需插件 1.34.0+）

```bash
node cli.js event --url "https://www.facebook.com/events/1234567890/" --url "https://www.facebook.com/events/0987654321/?event_time_id=..."
node cli.js event --event-id 1234567890 --event-id 9876543210
```

- 计费：`fb_event` **固定 1 点/个**（最多 20 个）；**私密/已删除/无权限不可见（`fail_kind=unavailable`）不返还**，节点异常或接口失败全额返还。
- 返回：`events`（CSV 解析还原的活动行：`event_id/name/start_timestamp/start_time_text/location_text/is_online/price_text/going_count/interested_count/privacy/hosts_json(已解析数组)/event_json(完整原始活动对象)` 等）、`event_count`、`billing`（含各失败 item 原因）、`csv_path`。
- 边界：只采聚合人数（Going/Interested）与主办方 `hosts`，**不采集参加者名单**。

### 5. `compare` — 竞品主页对标（2~5 个主页）

```bash
node cli.js compare \
  --url "https://www.facebook.com/competitorA" \
  --url "https://www.facebook.com/competitorB" \
  --url "https://www.facebook.com/competitorC" \
  --pages 1 --out ./compare-out
```

- 逐个顺序执行 `fb_profile`（避免并发抢占节点），输出每个主页的样本互动均值、Top 帖、`csv_path`，以及合并了 `source_profile` 列的汇总 CSV（`merged_csv`）。
- 计费：各主页独立按 `fb_profile` 退差计费。

### 6. `overview` — 一键调研配方

二选一：

```bash
# A. 帖子口碑/内容调研包：详情 + 默认 1 页主评论（无需再分别调 detail 和 comments）
node cli.js overview --url "https://www.facebook.com/reel/123..." --pages 1

# B. 品牌/话题调研包：关键词搜帖汇总 + 点赞热帖摘要（默认不额外采评论）
node cli.js overview --keyword "便携式储能电源" --pages 1

# 征得用户对评论点数预算同意后，额外对点赞前 2 条热帖各采 1 页评论
node cli.js overview --keyword "solar generator" --pages 1 --top-comments 2
```

`--top-comments` 范围 0~5，每帖各 1 个主评论步进，预估额外消耗在 stderr 明确打印。

## 四、推荐分析工作流（对应品牌/竞品/评论洞察场景）

1. **品牌/话题公开舆情调研**
   - 先确认关键词、页数与评论预算 → `overview --keyword ...`（如需评论样本，先问用户是否同意 `--top-comments N` 的点数）。
   - 整理输出：`① 原始事实`（代表性帖子链接、互动数、评论原文摘录）→ `② 样本统计`（样本量、互动均值）→ `③ 分析判断`（讨论焦点、情绪倾向、机会点，明确标注为基于本次样本的推断）。
2. **竞品主页对标**
   - `compare` 拿到 2~5 个主页的样本互动表现与 Top 作品 → 对比各主页内容方向（题材、形式 `media_type`、发布节奏线索）、高互动内容共性 → 给出可借鉴选题建议，注明“仅基于各主页最近 N 条样本”。
3. **单帖评论需求洞察（疑问 / 投诉 / 需求）**
   - 默认先跑 `overview --url` 或 `comments --pages 1`（主评论）。若用户要看楼中楼里的追问细节，**先征得子评论点数同意**再 `--with-subs`。
   - 只对已成功返回的评论样本做归纳，分类参考：产品疑问、质量/售后投诉、价格/购买渠道需求、竞品对比、使用场景建议。每类附 1~3 条原文与点赞数佐证。
   - 禁止把帖子的 `comment_count`（展示评论总数）当作已采集到的评论条数；以返回的 `mains_collected + subs_collected` / `comments.length` 为准。

## 五、常见错误处理

| 现象 / 返回码 | 原因 | 处理 |
|---|---|---|
| `code=1002` 未登录 / 缺少 token | 未登录或 token 失效 | 执行 `login --link` 引导扫码并 `--check` 保存 |
| `code=3001` 点数不足 | 余额不足以预扣 | 按自动弹出的充值二维码让用户付款；或提示手动 `pay` |
| 参数错误 `not a valid ...` / `不是可识别的...`（退出码 1） | 链接或参数本地校验未过（如非法 `--search-type`、拿普通帖子链接当搜索链接、`/groups/feed`、非 `/events/<id>` 链接） | 按提示换合规链接/参数，本地拦截不扣费 |
| `group`/`event`/非 posts `search` 长时间排队无节点 | 当前在线境外节点插件低于 1.34.0，未重载 | 让用户在 `chrome://extensions` 对采集插件点「重新加载」（升级到 1.34.0）并保持境外专属模式；未派出/超时会自动退差 |
| `event` 部分活动未出现在 `events` 中 | 活动私密/已删除（业务终态不返还）或接口异常 | 看 `billing.items_fail_reason` 与 `billing` 实收/退差说明，不要重试不可见活动 |
| 评论会话 `SESSION_NOT_READY` | 节点离线/未登录 FB/页面加载超时 | probe 免费不扣点；稍后重试或让用户检查境外采集节点状态 |
| 本地 `TIMEOUT`（轮询超时） | 节点排队较长，任务仍在服务端跑 | **不要直接断言失败**：提示任务仍在排队，点数尚未结算；整单任务可在平台任务页查 `task_id`，或稍后重试导出 |
| 帖子 `status=failed` 或 `fail_kind=unavailable` | 帖子已删除/私密不可见（业务终态） | 内容不可见不返还；若是节点未登录/接口异常导致失败，服务端全额返还 |
| `mode=main` 下 expand/sub 相关提示 | 未加 `--with-subs` 却传了 `--sub-steps` / `--expand-root` | CLI 已在本地拦截；确认用户同意子评论后补 `--with-subs` |
