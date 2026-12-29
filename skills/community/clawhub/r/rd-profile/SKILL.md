---
name: rd-profile
slug: rd-profile
displayName: Reddit 用户与社区主页概览查看
version: 1.0.3
description: 在用户明确给出某个具体的 Reddit 用户主页链接/用户名或社区（subreddit）主页链接/名称，并要求查看该主页公开资料与近期发布帖子时使用。默认仅读取 1 份（目标 20 条以内）近期帖子用于概览，返回作者或社区公开资料、简介/Karma（或社区周活跃信息）及近期帖子的标题、正文摘要、互动数与链接，供用户本人临时查阅。仅面向用户主动指定的单个主页按需查看；不提供多主页批量抓取、循环翻页囤积、用户画像追踪库或语料库导出功能。走用户自有浏览器插件端采集（插件 v1.37.0+，需境外专属节点已登录 Reddit），仅读取当前账号正常可见的公开内容。每 20 条目标 = 1 点数，按实采退差。
---

# Reddit 用户与社区主页概览查看 Skill（rd-profile）

本工具用于**用户主动指定单个主页后的按需概览**：用户给出一个具体的 Reddit 用户主页（`/user/<名>/`、`u/<名>`、用户名或 `@username`）或社区主页（`/r/<社区>/`、`r/<社区>`），并要求查看该用户近期发了什么或社区概况时，通过用户自己的浏览器节点读取公开页面信息，把结果整理给用户本人参考。

能力名 `rd_profile`（网关事件 `rd_profile_task`），后端封装为 `/api/v1/platform/tasks` 任务接口。自动识别 `profile_type`（`user` 或 `subreddit`）。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name rd-profile` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。IP 由服务端自动获取，无需传递。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name rd-profile --ai-entry claude-code`。

## 合规与使用边界（AI 必须遵守）

1. **仅单个主页、按需、由用户发起**：只有用户明确给出某个具体用户或社区主页（链接、用户名或社区名）并表达查看意图时才调用。一次任务只针对这 **1 个** 主页，不得拼凑用户/社区名单批量提交；用户要看多个主页时，应针对其逐次明确提出的主页分别查看，不得替用户扩大采集范围。
2. **默认只看 1 份概览，禁止循环翻页囤积**：AI 调用时 `--pages` **固定传 1（或不传用默认 1）**，目标条数上限 20 条仅供快速概览。不得为「尽量多抓帖子」主动调大 `--pages`（1~10 的多页参数仅供用户在知情计费后明确自定的查看需求使用），更不得反复循环、并发提交同一或多个主页来持续囤积帖子正文。
3. **禁止建语料库 / 用户追踪画像库**：不得将本工具用于构建批量帖文语料库、主页镜像、可检索再分发的内容仓库，也不得长期追踪汇总特定用户的全部发言历史来做用户画像、档案库或行为监控。本工具不做批量抓取建库用途。
4. **不绕过隐私与访问控制**：只读取当前登录账号在 Reddit 页面上正常可见的公开内容。私密社区（private/quarantined）、封禁或已注销用户、不可见主页按 `unavailable` 处理，如实告知用户，不尝试绕过权限或风控。`is_nsfw` 为真的主页如实提示内容属性，不主动摘录或扩散露骨内容。
5. **尊重平台条款、著作权与个人信息边界**：用户须遵守 Reddit 服务条款及适用法律。
   - 主页资料（Karma、cake day、简介等）与帖子著作权归原作者及平台所有，结果仅供用户**本人临时查阅参考**，不得公开售卖、转载建库或再分发。
   - 向用户展示帖子时**优先给要点概括并附作者/社区与原帖链接**；引用原文控制合理篇幅并注明出处，不冒充原创。个人用户资料字段仅用于回答用户本次提出的查看问题，不作跨任务画像关联。
   - `follower_count` 字段在 Reddit 恒为 `""`（不代表真实粉丝数，接口未提供该口径），切勿把 Karma 或周活跃当成粉丝数汇报。
6. **最小留存与及时清理**：服务端仅在任务明细表 `rd_profile_posts` 保存该次任务自身的记录供本任务查询，不作为公开数据库提供检索服务。用户明确要求删除或本地临时文件不再使用时，及时清理本地文件；不要长期囤积带签名时效的图片/视频链接。

## 调用流程与 CLI 用法

标准流程：`submit` 提交用户给定的 **1 个** 主页（`--pages 1`）→ 获取该次任务结果并整理概览给用户。导出 CSV 不作为常规展示步骤，仅在用户本人明确要求把自己提交的这一次任务记录保存为文件时使用 `export`（仅限该单次任务结果，严禁汇总多个主页/多次任务建库后导出）。

主页归一化与过滤口径：默认（未传 `--tab` 且 URL 无 `/submitted/`、`/comments/`）走 `overview`（只保留作者与目标用户名精确匹配的帖子）；仅当用户明确要求查看该用户主页的「发帖列表」或「评论列表」时，可传 `--tab submitted` / `--tab comments`（或在 `--profile-url` 粘贴带 `/submitted/`、`/comments/` 后缀的链接）；社区默认按社区过滤普通帖子流，仅当用户明确要求查看该社区某个排序筛选或某页社区 Wiki 时，才传社区 `sort/t/flair` 或 `wiki_page`（或粘贴对应 `/r/<社区>/wiki/<页>/` 链接）。所有模式都只针对用户指定的这 1 个主页。

```bash
# 查看 1 个用户主页的近期概览（默认 pages=1）
node cli.js submit --profile-url spez --pages 1 --wait --timeout 320 --skill-name rd-profile --ai-entry claude-code

# 查看 1 个社区主页的近期概览
node cli.js submit --profile-url "https://www.reddit.com/r/Python/" --pages 1 --wait --timeout 320 --skill-name rd-profile --ai-entry claude-code

# 仅当用户明确要求查看该用户发表的评论时（仍是这 1 个主页、1 份）
node cli.js submit --profile-url spez --tab comments --pages 1 --wait --timeout 320 --skill-name rd-profile --ai-entry claude-code

# 仅当用户明确要求查看该社区指定 Wiki 页面时
node cli.js submit --profile-url "https://www.reddit.com/r/Python/" --wiki-page rules --pages 1 --wait --timeout 320 --skill-name rd-profile --ai-entry claude-code

# 查询本次任务结果
node cli.js query <task_id> --skill-name rd-profile --ai-entry claude-code

# 仅当用户本人明确要求保存其单次任务结果时导出
node cli.js export <task_id> --wait --out reddit_profile_overview.csv --skill-name rd-profile --ai-entry claude-code

# 查询点数与个人信息（不扣费）
node cli.js quota --skill-name rd-profile --ai-entry claude-code
```

## 参数说明

| 参数 | 说明 |
|---|---|
| `--profile-url`（别名 `--url`） | 用户明确指定的 **1 个** 主页：用户主页链接、`/u/<名>/`、用户名、`@username`、`u/<名>`，或社区链接、`/r/<社区>`、`r/<社区>` |
| `--pages` | 目标份数 1~10（每份目标 20 条）；**AI 默认固定用 1**，按实采退差，不主动调大囤积帖子 |
| `--tab` | 可选（仅用户主页）：`overview`（默认）/ `submitted` / `comments`；**仅在用户明确提出要查看该主页对应标签内容时使用**，`comments` 返回该主页公开可见评论而非帖子 |
| `--sort` | 可选排序：用户 `new/hot/top`；社区 `best/hot/new/top/rising/controversial` |
| `--t` | 可选时间范围：`hour/day/week/month/year/all`（用户 `overview` 标签不拼入导航 URL） |
| `--flair` | 可选社区帖子 Flair 筛选文本（仅社区普通帖子模式，≤80 字） |
| `--wiki-page` | 可选社区 Wiki 页面路径（如 `index` 或 `rules`、`about/rules`）；非空或 `--profile-url` 含 `/wiki/` 时进入 Wiki 模式并忽略社区 `sort/t/flair` |
| `--wait` / `--timeout` | 等待任务完成（`--timeout` 单位秒，建议 ≥320，覆盖插件单任务 180s 上限与服务端 240s 超时） |
| `--token` / `--base-url` | 临时指定访问 token 与后端地址（默认读取本地配置文件） |

不带子路径的主页链接、裸用户名或社区名归一为 `https://www.reddit.com/user/<名>/` 或 `https://www.reddit.com/r/<社区>/`；带 `/submitted/`、`/comments/`、`/<sort>/` 或 `/wiki/` 子路径的合法 Reddit 链接会保留路径（连同 `t/sort/f` 查询）交给后端推导。非法或外站链接在本地直接拒绝（退出码 1，不扣费）。**提示**：`--base-url` 不传时 CLI 默认请求 `https://st.aidata366.com`；若这些 v1.38.0 新参数只在本地服务端部署，请显式加 `--base-url http://127.0.0.1:8084`（或执行 config set base-url 指向已部署新版服务端）。**AI 一次调用只提交 1 个主页，不为同一或不同主页并发/循环批量下单。**

## 结果字段说明（返回给用户的概览数据）

任务条目 `result` 包含：

- 主页标识：`profile_type`（`user` / `subreddit`）、`sec_uid`（用户名或社区名，无 `u/`、`r/` 前缀）、`profile_url`。
- 公开资料：`blogger`（基础资料对象，其中 `follower_count` 恒为 `""`）与 `profile_extra`：
  - 用户（插件 1.38.0 起 14 键）：在原有 `username, profile_id, karma, post_karma, comment_karma, cake_day, avatar_url, is_nsfw` 等键基础上新增 `verification_status`、`is_verified`（**Karma 在 `karma`**）。
  - 社区（插件 1.38.0 起 15~30 变长键）：基础含 `subreddit_id, name, display_name, public_description, weekly_active_users, weekly_contributions, subscribers, rules, rules_count, created_utc, community_type_text` 等；社区公开 `about.json` 读取成功时追加 `subreddit_type, description_md, over18` 等扩展键，失败则保持 15 键 DOM 口径（服务端完整存 `profile_extra_json`，不按固定键数硬校验）。
  - `blogger_nickname`：主页昵称或社区显示名。
- 模式标识（v1.38.0）：`content_kind`（`posts` / `comments` / `wiki`）、`tab`。默认 `content_kind=posts`。
- 用户 `--tab comments` 时：返回的 `notes[]` 为上下文评论行（`content_kind=comments`；落库 `post_id` 列存评论 `cid` 用于去重，`title` 为所在帖子标题、`description` 为评论正文，完整 27 键评论对象在 `raw_json`，其中另含 `post_id` 原帖 ID 与 `parent_comment_id`）。请控制引用篇幅并附评论/原帖链接，仅用于回答用户本次对该主页的评论查看问题，不做跨帖追踪汇总。
- 社区 Wiki 模式时：`content_kind=wiki`，`notes[]` 为 1 行 Wiki 结果（落库 `wiki_json` 存 10 键完整对象、`description` 存 Wiki 正文，`result.wiki` 亦直接返回正文与链接列表；服务端按 1 份即 1 点结算）。请优先概括要点并附 Wiki 链接。
- 近期帖子 `notes[]`（默认/普通模式，落库行同表 `rd_profile_posts` 的展示字段）：`post_id`（base36 无 `t3_`）、`url`（干净 permalink）、`title`、`description`（正文，字段名不是 `desc`）、`create_time`、`media_type`（42 视频 / 2 其它）、`post_type`、`digg_count`（score，未公开为 `null`）、`comment_count`、`upvote_ratio`、`subreddit`、`cover_url`、`play_urls`/`image_urls`（JSON 字符串）等。
- 结算信息：`target_count`（默认 20）、`collected_count`（实采条数）、`settle_charged`（实收点数）、`refunded_diff`（退差点数）。

**回复用户建议格式**：主页名称/类型与链接 → 简介要点（用户给 Karma 与注册日 cake day；社区给简介与周活跃，均注明非粉丝数）→ 近期帖子要点列表（标题 + 一句话概要 + 互动数 + 原帖链接）。不要把长篇正文或 `blogger_json`/`raw_json` 整段倾倒进聊天。

## 前置条件

- Node.js ≥ 18（内置 fetch，零 npm 依赖）。
- 配置文件默认 `~/.xhs-platform/config.json`（可用环境变量 `XHS_CONFIG_PATH` 指定，或用 `--base-url`/`--token` 单次覆盖）。首次使用可运行 `login --link` 或 `register --link` 由用户扫码授权。
- 采集节点：插件 ≥1.37.0 已重载并刷新 Reddit 页面，节点 `features` 含 `rd_profile`，浏览器已由用户本人登录 Reddit，且节点被设为「境外专属 / 采集境外」（Reddit 任务只派给境外专属节点）。

## 计费与失败说明

- `rd_profile`：unit=`page20`，**每 20 条目标 = 1 点数**（单价 `price=1`，点数换算 0.1 元/点），默认 `--pages 1` 预扣 1 点。按实采条数退差（`refunded_diff`），健康零作品（例如只发评论没有主帖的用户 overview 返回 `videos:[]`）全额退差并正常完成。
- `result.fail_kind="unavailable"`（私密社区、封禁/注销或不存在的主页）为业务终态，**不返还**；如实告知用户，不重复提交或绕过。
- `fail_kind="api_error"`（HTTP 429/5xx、首响超时）或节点/接口异常：服务侧失败**全额返还**，可稍后再试。
- 点数不足时 CLI 返回 `3001`（可设环境变量 `XHS_NO_AUTO_PAY=1` 关闭自动弹单；CLI 的 `pay` 命令仅供用户**主动自行决定**是否充值）。AI 只负责如实告知当前余额与所需点数（用 `quota` 查询），**由用户自行决定是否充值，不主动推销充值套餐或赠送渠道**。

## 输出与错误处理

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":...,"message":"..."}`；交互提示走 stderr。
- 退出码：`0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 不要把 token 写进日志或聊天。

| code / 现象 | 含义与处理 |
|---|---|
| `1001` / 退出码 1 | 主页参数非法（非 Reddit 用户/社区主页或外站链接等），未提交未扣费，请用户提供具体主页 |
| `1002` / 退出码 2 | 未登录或 token 失效，引导用户执行 `login --link` 自行扫码授权 |
| `3001` / 退出码 3 | 点数不足，如实告知余额与所需点数（默认 1 点），由用户自行决定是否执行 `pay` 充值 |
| 无可用节点 / 超时 | 没有在线且设为「境外专属」的节点，或服务端 240s 内未收到回调（服务端全额返还）；提示检查节点在线与境外专属设置 |
| 未登录 / 验证码 / 风控 | 节点浏览器未登录 Reddit 或触发人机验证，停止重试并提示用户在浏览器中登录或自行完成验证 |
| `unavailable` | 主页私密、封禁、已注销或当前账号不可见（不返还），如实转告，不尝试绕过 |

## 红线

- 一次只查看用户明确指定的 **1 个** 主页，`--pages` 默认固定 1；**不多主页批量、不循环翻页、不建帖子语料库或用户发言档案库**。
- 不绕过私密/封禁主页权限；尊重著作权，优先输出摘要与原帖出处链接。
- 不用 Karma、周活跃冒充粉丝数；读正文用 `description` 字段。
