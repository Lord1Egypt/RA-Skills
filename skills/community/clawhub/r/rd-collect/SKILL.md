---
name: rd-collect
slug: rd-collect
displayName: Reddit 单帖详情查看
version: 1.0.2
description: 在用户明确给出某一篇具体 Reddit 帖子链接或帖子 ID，并要求查看该帖详情时使用。返回该篇帖子的标题、正文内容、作者用户名、所属社区（subreddit）、发布时间、score、评论数、赞同率及公开媒体链接，供用户本人临时查阅。仅面向用户主动指定的单帖按需查看，每次调用处理 1 个链接/ID；不提供按名单批量抓取、循环抓取、语料库囤积或内容库导出功能。走用户自有浏览器插件端采集（插件 v1.37.0+，需采集节点已登录 Reddit 且被设为「境外专属」），仅读取当前登录账号在 Reddit 页面正常可见的公开内容。1 帖 = 1 点数；帖子不可见不返还，节点/接口异常全额返还。
---

# Reddit 单帖详情查看 Skill（rd-collect）

本工具用于**用户主动指定单篇帖子后的按需查看**：用户在对话中给出一个具体的 Reddit 帖子链接或帖子 ID，并要求阅读/了解这篇帖子的内容时，通过用户自己的浏览器节点读取当前页面正常可见的详情，把结果返回给用户本人参考。

能力名 `rd_collect`（网关事件 `rd_collect_task`），后端封装为 `/api/v1/platform/tasks` 任务接口，1 个帖子对应 1 个任务条目（item），单价 1 点数。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name rd-collect` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。IP 由服务端自动获取，无需传递。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name rd-collect --ai-entry claude-code`。

## 合规与使用边界（AI 必须遵守）

1. **仅单帖、按需、由用户发起**：只有用户明确给出某篇帖子链接（或明确指定帖子 ID）并表达查看意图时才调用。**每次 `submit` 只传 1 个 `--url`**，一次只处理这一篇帖子；用户要看多篇时，也应针对用户逐次明确提出的帖子逐篇处理，不得把用户没明确要求的多篇帖子打包提交。
2. **禁止批量抓取与语料建库**：不得主动搜索、罗列或拼凑 URL 名单进行批量提交；不得循环/并发连续提交多个帖子来「刷」正文；不得将本工具用于构建批量帖文语料库、内容镜像库、数据集或供检索/再分发的内容仓库。本工具不面向规模化采集场景（需要列表浏览时也不得以批量循环本工具代替）。
3. **不绕过访问控制**：只读取当前登录账号在 Reddit 页面上正常可见的公开内容。已删除、私密社区无权访问或账号不可见的帖子按 `unavailable` 处理，不尝试绕过权限、验证码或风控；触发验证时停止并告知用户。
4. **尊重平台条款与著作权**：用户须遵守 Reddit 服务条款及适用法律。帖子正文、图片与视频的著作权归原作者及平台所有：
   - 返回内容仅供用户**本人临时查阅与研究参考**，不得公开转载、再分发、售卖或用于训练/发布内容数据集。
   - 向用户展示结果时，**优先给要点摘要并附原帖链接与作者署名**；仅在用户本人明确要求阅读全文且帖子确为其可见的公开内容时，才展示该单帖正文，并注明来源链接，不二次扩散。
   - 引用他人文字须控制合理篇幅并标注作者与出处，不得冒充原创。
5. **最小留存与及时清理**：结果仅保留用于当前任务查询与查看，不作为公开数据库提供检索服务；用户明确要求删除或本地临时文件不再使用时，及时清理本地已保存的文件。带签名时效的图片/视频链接会过期，不要长期囤积或二次分发。

## 调用流程与 CLI 用法

标准流程：`submit` 提交用户给定的**单个**链接/ID → `query`（或 `--wait`）获取该帖结果并整理给用户。导出 CSV 不作为常规展示步骤，仅在用户本人明确要求把自己提交的这一条任务记录保存为文件时使用 `export`（导出内容仅限用户自己的该条任务结果，严禁汇总多帖建库后导出）。

```bash
# 提交用户明确指定的 1 篇帖子（每次只传 1 个 --url）
node cli.js submit --url "https://www.reddit.com/r/OpenAI/comments/1abc123/hello_world/" --wait --timeout 320 --skill-name rd-collect --ai-entry claude-code

# 查询该任务结果
node cli.js query <task_id> --skill-name rd-collect --ai-entry claude-code

# 仅当用户本人明确要求保存其单帖结果时导出
node cli.js export <task_id> --wait --out reddit_post.csv --skill-name rd-collect --ai-entry claude-code

# 查询点数与个人信息（不扣费）
node cli.js quota --skill-name rd-collect --ai-entry claude-code
```

支持的输入（仅收 1 个；自动去 query/hash 与 `/comment/<cid>` 锚点）：
- `https://www.reddit.com/r/<社区>/comments/<id>/<slug>/`
- `https://www.reddit.com/comments/<id>/`
- `https://redd.it/<id>`、`t3_<id>` 或用户明确给出的纯帖子 ID（4–12 位 base36，保留词除外）

用户主页、社区主页、搜索页及其它站点链接不属于本工具用途，本地会直接拒绝（退出码 1，不扣费）。**AI 调用时不要传 `--file` 名单文件、不要在一次命令里重复传多个 `--url`。**

## 参数说明

| 参数 | 说明 |
|---|---|
| `--url` | 用户明确指定的 1 个 Reddit 帖子链接或帖子 ID（AI 每次调用只传一个） |
| `--wait` / `--timeout` | 等待该单帖任务完成（`--timeout` 单位秒，建议 ≥320，覆盖插件单任务 180s 上限与服务端 240s 超时） |
| `--token` / `--base-url` | 临时指定访问 token 与后端地址（默认读取本地配置文件） |

## 结果字段说明（返回给用户的单帖详情）

单帖结果位于任务条目 `result`（服务端同步写入任务明细表 `rd_post_details` 供该任务查询，仅保存用户提交的这一篇任务数据）：

- 标识与链接：`post_id`（base36 ID，去 `t3_`、小写）、`url`（干净的规范帖子地址）、`permalink`。
- 内容：`title`（标题）、`description`（正文文本，字段名是 `description` 不是 `desc`）、`post_type`（text/image/video/link/crosspost/gallery 等）、`media_type`（42 视频 / 2 其它）、`topics`。
- 插件 1.38.0 起 `aweme` 为 53 键，新增 `link_url`（外链目标）、`crosspost_post_id/crosspost_subreddit/crosspost_url`（转载原帖）、`flair/flair_color/flair_url`（帖子 flair）、`post_language`、`award_id/award_icon_url`、`is_archived/is_locked`、`repost_count` 与投票 `poll`（非投票帖为 `null`，落库 `poll` 列为 JSON 字符串），均可在结果行及完整 `raw_json` 中查看；未展示的字段为空串或 `null`，不伪填。
- 作者与社区：`author_sec_uid`（作者用户名）、`author_nickname`、`subreddit`（不带 `r/`）、`subreddit_prefixed`、`subreddit_id`。
- 公开互动指标：`digg_count`（score，未公开为 `null`，不冒充 0）、`comment_count`、`upvote_ratio`（字符串）、`award_count`、`create_time`（`YYYY-MM-DD HH:mm:ss` 字符串）、`is_top`。
- 公开媒体元信息：`cover_url`、`poster`、`hls_url`、`play_urls`（MP4 列表 JSON 字符串）、`image_urls`（JSON 数组字符串）、`duration_ms`、`captions_url`（字幕轨地址，非转写文本）。带防盗链签名的链接有时效，用户需要自行查看原文件时应提醒其尽快打开。

**回复用户建议格式**：标题 → 作者与社区（`r/<社区>`，作者 `u/<名>`）→ 发布时间 → 要点摘要（3~5 点）→ 关键互动数 → 原帖链接。避免无必要地把长篇正文或 `raw_json` 整段倾倒到对话中。

## 前置条件

- Node.js ≥ 18（内置 fetch，零 npm 依赖）。
- 配置文件默认 `~/.xhs-platform/config.json`（可用环境变量 `XHS_CONFIG_PATH` 指定其它路径，或用 `--base-url`/`--token` 单次覆盖）。首次使用可运行 `login --link` 或 `register --link` 由用户扫码授权。
- 采集节点：插件 ≥1.37.0 已重载并刷新 Reddit 页面，节点 `features` 含 `rd_collect`，浏览器已由用户本人登录 Reddit，且节点被设为「境外专属 / 采集境外」（Reddit 任务只派给境外专属节点）。

## 计费与失败说明

- `rd_collect`：**1 帖 = 1 点数**（单价 `price=1`，点数换算 0.1 元/点），预扣 1 点。
- `result.fail_kind="unavailable"`（帖子已删除、私密不可见等）为业务终态，**不返还**；如实告知用户，不重复提交。
- `fail_kind="api_error"`（HTTP 429/5xx、首响超时）或节点/接口异常：服务侧失败**全额返还**，可稍后再试，不视为账号被永久限制。
- 点数不足时 CLI 返回 `3001`（默认直接提示；CLI 提供 `pay` 命令供用户**主动自行决定**是否扫码充值，可设环境变量 `XHS_NO_AUTO_PAY=1` 关闭自动弹单）。AI 只负责如实告知当前余额与所需点数（可用 `quota` 查询），**由用户自行决定充值方式，不主动推销充值套餐或赠送渠道**。

## 输出与错误处理

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":...,"message":"..."}`；交互提示走 stderr。
- 退出码：`0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 不要把 token 写进日志或聊天。

| code / 现象 | 含义与处理 |
|---|---|
| `1001` / 退出码 1 | 链接非法（非 Reddit 帖子链接/ID、主页或搜索链接等），未提交未扣费，请用户提供具体帖子链接 |
| `1002` / 退出码 2 | 未登录或 token 失效，引导用户执行 `login --link` 自行扫码授权 |
| `3001` / 退出码 3 | 点数不足，如实告知余额与所需点数（1 点），由用户自行决定是否执行 `pay` 充值 |
| 无可用节点 / 超时 | 没有在线且设为「境外专属」的节点，或服务端 240s 内未收到回调（服务端全额返还）；提示检查节点插件在线与境外专属设置 |
| 未登录 / 验证码 / 风控 | 节点浏览器未登录 Reddit 或触发人机验证，停止重试并提示用户在浏览器中登录或自行完成验证 |
| `unavailable` | 帖子已删除、私密或账号无权查看（不返还），如实转告，不尝试绕过 |

## 红线

- 每次只处理用户明确指定的 1 篇帖子；**不批量、不循环、不按名单抓帖**。
- 不用本 skill 抓主页流、搜索流或评论区（不属本 skill 定位）。
- 不绕过私密/登录权限，不承诺「一定采得到」；不可见帖如实说明。
- 读正文用 `description` 字段；展示时优先摘要+出处链接，尊重作者版权。
