---
name: th-search
slug: th-search
displayName: Threads 关键词与用户搜索
version: 1.1.0
description: 在用户要求按关键词搜索 Threads 公开帖子或用户（支持 top 综合 / recent 最新 / profiles 用户标签页，以及媒体类型、精确匹配、指定作者、日期窗口、话题/社区/趋势等高级筛选）时使用。每 20 条主结果 = 1 点数，按实采退差，零结果全额返还。走用户自有境外专属节点插件（v1.40.0+，需登录 Threads）。
---

# Threads 关键词与用户搜索 Skill（th-search）

能力名 `th_search`（网关事件 `th_search_task`），走 `/api/v1/platform/tasks`。支持 `top`（默认综合）、`recent`（最新）、`profiles`（搜索用户）三个标签页，以及 v1.40.0 高级搜索参数。

## 合规与使用边界（AI 必须遵守）

1. **由用户指定关键词**：只在用户给出明确搜索意图/关键词时使用，不自行批量构造关键词列表轮询抓取。
2. **不绕过权限**：只采集当前登录账号正常可见的公开搜索结果；私密未关注内容不可见不强行绕过。
3. **拒绝私信**：不接受 `/messages/` 私信链接作为搜索地址。
4. **标识用字符串**：`post_id`/`author_uid` 等十进制大数字段按字符串处理，避免精度丢失。

## 调用流程与 CLI 用法

```bash
# 综合搜索帖子（top，默认）
node cli.js submit --keyword "AI 新闻" --tab top --pages 1 --wait --skill-name th-search --ai-entry <ai-entry>
# 搜索用户（profiles，主结果为 12 键用户卡，落 th_search_users）
node cli.js submit --keyword "zuck" --tab profiles --pages 1 --wait --skill-name th-search --ai-entry <ai-entry>
# 高级筛选示例：限定图片 + 作者 + 近 7 天 + 精确匹配关闭
node cli.js submit --keyword "coffee" --tab recent --media-type image --from-author zuck --days 7 --exact-match false --wait --skill-name th-search --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out th_search.csv --skill-name th-search --ai-entry <ai-entry>
```

## 参数说明

- `--keyword`（必填，或用 `--search-url` / `--url` 传带 `q=` 参数的 Threads `/search` 链接）：最长 200 字符。
- `--tab`：`top`（默认；别名 `default`）、`recent`（别名 `latest`）、`profiles`（用户搜索；别名 `users`/`profile`/`user`）。
- `--tag-id`：话题标签 ID（带 `tag_id` 时插件走 `serp_type=tags`）。
- `--pages`：`1`–`10` 整数，默认 `1`，服务端下发 `target_count = pages * 20`。
- 高级筛选（均可选，显式非空才下发）：
  - `--media-type`：`image` / `video` / `text`（兼容 `photo(s)` 别名）。
  - `--exact-match`：`true` 或 `false`；不传则不写 `exact_match`，由平台默认。
  - `--from-author`：限定作者用户名（自动去单个 `@`）。
  - `--after-date` / `--before-date`：`YYYY-MM-DD` 或 `YYYYMMDD`；若起始日晚于截止日（窗口倒挂），服务端与插件一致地清空窗口（`window_cleared=true`），不报错。
  - `--days`：`1`–`3650` 整数；未给 `after_date` 时按当前 UTC 时间向前推 `days` 天生成 `after_date`。
  - `--lookback-min-unixtime` / `--lookback-max-unixtime`：`0`–`2147483647` 整数秒，仅在对应日期参数未显式给出时生效。
  - `--community-tag-id`（正整数、无前导零）与 `--community-tag-name`（最长 80 字符，仅在同时给 `community_tag_id` 时拼进 URL）。
  - `--trend-fbid`（数字趋势 ID）、`--meta-place-id`（地点 ID，字母数字 `._-` 最长 64 位）、`--include-sport-games`（布尔开关）。

## 结果与落库

- 主结果：`tab=top/recent` 为帖子列表（`notes`/`videos`，落 `th_search_items`）；`tab=profiles` 为用户卡列表（`users`/`notes`，落 `th_search_users`）。结果里的 `collected_count` 即主结果条数。
- 附加结果：`users`（附带的用户卡）、`communities`（社区卡，落 `th_search_communities`）、`keywords`（相关搜索词）、`search_meta`（11 键搜索元信息）、`sport_games`（若开启且平台返回）。导出 CSV 依次包含各段明细。

## 计费说明

- `unit=page20`：按 `pages` 预扣点数（每 20 条主结果 1 点，`pages=1` 预扣 1 点），完成后按主结果实采条数以 `bill_unit=20` 向上取整退差，不足 20 条按实采计、0 条全额退差。
- `unavailable`（如搜索页业务不可见）为终态不退差；接口/网络/超时异常 `ServiceFailure` 全额返还。

## 前置条件

- Node.js ≥ 18（零 npm 依赖）。首次使用执行 `login --link` 扫码登录。
- 采集节点：拆分插件 **v1.40.0+** 并在 `chrome://extensions` 重载；`features` 含 `th_search`；节点浏览器已由用户本人登录 Threads，且管理端设为**「境外专属」**。
- 配置文件默认 `~/.xhs-platform/config.json`。不要把 token 写进日志或聊天。

## 输出与错误处理

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":...,"message":"..."}`；提示走 stderr。
- 退出码：`0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name th-search` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name th-search --ai-entry claude-code`。
