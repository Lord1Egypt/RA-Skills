---
name: fb-group
slug: fb-group
displayName: Facebook 小组采集
version: 1.0.0
description: Facebook 小组资料与公开帖子流采集工具（插件 1.34.0+ 能力 fb_group）。当用户给出 Facebook 小组链接（facebook.com/groups/<id或slug>/，含子路径）或数字小组 ID/slug，需要采集小组名称、隐私标签（公开/私密）、成员数、今日/本月发帖量、创建时间、小组简介与规则，以及小组内公开帖子正文、作者、点赞/评论/分享数、图片/视频等媒体字段并导出 CSV（Excel 直开），或提到“Facebook小组采集/FB小组帖子/脸书社群调研/采集某个FB group/小组规则与活跃度”时使用本 skill。走标准 /api/v1、token 计费（1 点/20 帖按实采退差，小组资料附带返回；需节点插件升级到 1.34.0 并在境外专属节点启用 Facebook）。**只采小组元信息与帖子流，不采集小组成员名单、不点击 Join；私密未加入小组按 unavailable 业务终态不返还。**
---

# Facebook 小组采集 Skill（fb-group）

## AI 调用来源参数（必填）

调用 CLI 时带上 `--skill-name fb-group --ai-entry <AI工具标识>`（例如 `--ai-entry claude-code`）。`--skill-name` 必须与目录 `package.json` 的 `name`（`fb-group`）一致。

## 核心信息

- **能力名**：`fb_group`（网关事件 `fb_group_task`，插件 1.34.0 新增）。
- **节点要求**：仅派发给 `features` 包含 `fb_group` 且被设为「采集境外/境外专属」、浏览器已登录 Facebook 的节点。未升级/未重载扩展的老节点不会收到本任务（若长时间无节点，提示用户升级插件到 1.34.0 并在 `chrome://extensions` 手动「重新加载」）。
- **计费**：`1 点 / 20 帖`（`unit=page20`，默认 price=1）。`--pages N` 预扣 `N × price` 点并下发 `target_count = N × 20`；按**实采帖子数**退差。
  - 小组元信息 `group`（20 个键）附带返回，不单独收费。
  - 小组真实 0 帖：正常返回小组资料并按 0 帖全额退差。
  - 私密未加入 / 小组不可用（回传 `fail_kind="unavailable"`）：**业务终态，不返还、不自动重试**。
  - 节点未登录 / 接口报错 / 超时（`api_error` 等）：服务端**全额返还**。
- **合规边界**：不采集小组成员名单、不做成员导出；只回传小组资料与帖子流（帖子作者属于帖子固有字段）。不点击 Join/Like 等按钮。

## 登录与配额

```bash
node cli.js quota --skill-name fb-group --ai-entry claude-code
# 若返回 code=1002 未登录：
node cli.js login --link            # 把 stderr 引导原样发给用户
node cli.js login --check --access-token "<access_token>"
```

遇到 `code=3001` 点数不足，CLI 自动弹出充值二维码（设 `XHS_NO_AUTO_PAY=1` 可关闭自动充值）。

## 采集命令

```bash
# 提交（小组链接、slug 链接或纯数字小组 ID 均可）
node cli.js submit --group-url "https://www.facebook.com/groups/605830585506971/" --pages 1 --wait \
  --skill-name fb-group --ai-entry claude-code

# 也兼容 --url 与纯数字 ID（本地归一化为 /groups/<id>/ 链接）
node cli.js submit --url 605830585506971 --pages 2 --wait --skill-name fb-group --ai-entry claude-code

# 查询结果（stdout JSON 中 result.group 即 20 键小组资料）
node cli.js query <task_id> --wait --skill-name fb-group --ai-entry claude-code

# 导出 CSV（含 group_meta_json 列 + 帖子明细列，带 BOM Excel 直开）
node cli.js export <task_id> --wait --out group_posts.csv --skill-name fb-group --ai-entry claude-code
```

### 参数说明

- `--group-url` / `--url`：小组链接（`/groups/<id或slug>/`，`/groups/<id>/posts/...` 子路径会自动归一到小组主页）、3~30 位纯数字小组 ID 或小组 slug。**每任务只采 1 个小组**（不支持批量多小组一个任务，请分次提交）。
- `--pages`：1~10 的整数，默认 1。每页按 20 帖计费与目标下发。
- `--wait`：提交后轮询直到终态并打印任务结果；不加则立即返回 `task_id`。
- `--timeout`：本地等待超时秒数（默认 300，滚动采集建议 300~600）。本地超时≠任务失败，服务端仍在跑，可稍后 `query --wait` 续查。

## 返回与 CSV 字段

`result.group`（20 键小组资料）：`group_id`, `name`, `url`, `privacy`（Public/Private）, `privacy_description`, `discoverability`, `discoverability_description`, `description`, `group_type`, `category`, `member_count`（精确整数或 null）, `member_count_text`, `new_members_text`, `posts_today`, `posts_month`, `created_time`（秒级时间戳或 null）, `created_time_text`, `rules`（`[{title,text}]`，未配置为 `[]`）, `avatar_url`, `cover_url`。

帖子流 CSV（`fb_group_posts`）除 `post_id/desc(对应description)/author_*/digg_count/comment_count/share_count/play_count/image_urls/play_urls` 外，包含 1.34.0 增强列：
- `group_meta_json`（20 键小组资料 JSON）、`group_id`、`group_name`
- `is_reshare` / `repost_json`（转发帖与被转发原帖摘要）、`link_url` / `link_title` / `link_description`（外链卡片）、`external_urls`
- `ai_self_disclosed` / `ai_detected` / `ai_label`（AI 生成标记）、`is_branded_content` / `is_sponsored` / `sponsor_name`（商业/赞助标记）
- `collaborators`（共创者）、`group_ref_json` / `topic_ref_json` / `location_json`（所属小组/话题/地理位置引用）、`translated_desc`、`music_title`、`author_follower_count`
- `raw_json`：单帖完整原始回传 JSON（无损兜底）。

注意：纯图片无文字帖 `description` 为 `""` 属正常；小组未配置规则时 `rules` 为 `[]`；帖子流穿插推荐内容已由插件端按小组归属严格过滤。

## 典型工作流（社群/小组调研）

1. 确认用户目标小组链接（不要拿 `/groups/feed` 动态流或 `/groups/discover` 推荐页当小组链接）与页数预算。
2. `submit --wait` 或 `submit` + `query --wait` → 读取 `result.group`（隐私、成员数、今日/月发帖、规则）与 `settle_charged/refunded_diff`。
3. `export --wait` 下载 CSV 做选题/讨论主题归纳；输出时区分**原始小组元数据、帖子样本统计与分析判断**。
4. 若返回 `fail_kind=unavailable` 且原因是私密未加入：如实告知用户当前登录账号不在该私密小组内，建议更换公开小组（不要反复重试浪费排队时间）。
