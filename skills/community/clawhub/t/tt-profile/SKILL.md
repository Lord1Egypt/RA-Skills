---
name: tt-profile
slug: tt-profile
displayName: TikTok 博主主页作品
version: 1.0.0
description: 在用户明确指定 TikTok 博主（主页链接、@用户名 handle 或其作品链接）并要求查看博主资料或作品列表时使用。返回 14 键博主资料与作品流，支持 sort=latest/popular/oldest（1 点/20 条作品，按实采退差，零作品全额退差；博主不可见不返还）。需境外专属采集节点（登录 TikTok；sort 需插件 ≥1.43.0）。
---

# TikTok 博主主页作品 Skill（tt-profile）

能力名 `tt_profile`（网关事件 `tt_profile_task`），走 `/api/v1/platform/tasks`。单价 **1 点数/20 条作品**（`unit=page20`）。

## 合规与使用边界（AI 必须遵守）

1. **由用户明确指定博主**：只在用户给出具体博主主页、用户名或作品链接并要求采集时调用，不自行批量枚举用户。
2. **不绕过隐私与权限**：私密账号未关注、账号不存在或不可见属 `unavailable` 业务终态（**不返还**），不要尝试绕过权限或风控。
3. **尊重著作权**：作品文案与媒体版权归作者所有，汇报时附博主与作品链接；CDN 直链有时效。
4. **大 ID 用字符串**：`sec_uid`、`aweme_id` 等按字符串处理。

## 调用流程与 CLI 用法

```bash
node cli.js submit --profile-url "https://www.tiktok.com/@charlidamelio" --pages 2 --wait --skill-name tt-profile --ai-entry <ai-entry>
node cli.js submit --username charlidamelio --sort latest --pages 1 --wait --skill-name tt-profile --ai-entry <ai-entry>
# 给该博主的作品链接也可以（插件先解析作者，再新开其主页标签采集）：
node cli.js submit --post-url "https://www.tiktok.com/@charlidamelio/video/7351234567890123456" --wait --skill-name tt-profile --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out tt_profile.csv --skill-name tt-profile --ai-entry <ai-entry>
```

参数与定位方式：
- 支持 `--profile-url`（`https://www.tiktok.com/@handle` 或作品链接）、`--post-url` / `--url`（作品链接或主页链接）、`--username`（`@handle` 或裸 handle，1–24 位字母/数字/点/下划线）。
- **不支持仅给 `MS4w...` 开头的 `sec_uid` 单独定位**（插件无法拼主页地址，服务端与 CLI 均提前拒单）；请改传 `username`、`profile_url` 或作品链接。
- `--pages`：1–10 整数（默认 1），`target_count = pages × 20`。
- `--sort`：`latest`（最新，别名 `new`/`newest`）/ `popular`（最热，别名 `hot`/`most_liked`）/ `oldest`（最早，别名 `old`/`earliest`）。不传则不写 `sort`（插件默认最新）。**显式指定 `sort` 需插件 ≥1.43.0**（服务端下发时额外要求节点 `features` 含 `tt_challenge` 标记）。

## 协议与结果说明

- 服务端下发平铺 `data`：`profile_url`（`/@handle` 规范地址）或 `post_url`/`video_url`（作品链接）与 `aweme_id`、可选 `username`/`sec_uid`/`sort`、`target_count`、`scroll_interval_ms`、`no_new_content_rounds`。
- 插件回传基础 6 键：`{sec_uid, username, blogger_nickname, blogger(14键), videos(29键aweme), collected_count}`；从作品链接进入追加 `resolved_from: "video"`；显式传 `sort` 时回显 `sort`。
- 落库 **`tt_profile_videos`**：`sec_uid`、`username`、`blogger_nickname`、`sort`、`blogger_json`（14 键博主完整 JSON，含昵称/简介/国家/关注/粉丝/获赞/作品数/头像/认证等）+ 30 个作品列。返回 `result.blogger` 同时给出原始 14 键对象。

## 计费说明

- 1 点/20 条作品（`unit=page20`），预扣 `pages × 1` 点，按实采作品数结算退差，**零作品全额退差**。
- `unavailable`（博主不存在、私密未关注、主页不可见；含外层 `status="failed"` 且顶层 `fail_kind="unavailable"` 的 afterNav 不可见）为业务终态**不返还**；`api_error`、超时无响应**全额返还**。

## 前置条件

- Node.js ≥ 18；首次执行 `login --link` 或 `register --link` 扫码授权。
- 节点 `features` 含 `tt_profile`（`--sort` 还需 `features` 含 `tt_challenge` 标记 ≥1.43.0），浏览器已登录 TikTok，管理端设为**「境外专属」**。

## 输出与错误处理

- **stdout 只输出 JSON**，提示走 stderr；退出码 `0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 遇到未登录、验证码或风控：停止重试，告知用户在采集节点浏览器自行处理。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tt-profile` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name tt-profile --ai-entry claude-code`。
