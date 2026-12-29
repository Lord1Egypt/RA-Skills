---
name: th-quotes
slug: th-quotes
displayName: Threads 引用列表查看
version: 1.0.0
description: 在用户明确给出某篇 Threads 帖子并要求查看引用它的帖子列表时使用。支持 default 或 most_recent 排序，每 20 条 1 点数按实采退差。走境外专属节点插件（v1.40.0+，需登录 Threads）。
---

# Threads 引用列表查看 Skill（th-quotes）

能力名 `th_quotes`（网关事件 `th_quotes_task`），走 `/api/v1/platform/tasks`，计费口径 `unit=page20`（每 20 条主结果 = 1 点数，按实采退差）。

## 合规与使用边界（AI 必须遵守）

1. **用户发起、按需单次**：仅在用户明确提出相应采集需求并给出所需对象时调用，不自行批量提交或无限循环翻页。
2. 帖子不可见/已删除按 `unavailable` 业务终态处理（不返还、不重试）；不得尝试绕过私密权限。
3. **不绕过平台权限与风控**：遇到登录失效、验证码或风控提示，停止重试并提示用户在采集节点浏览器中自行登录或完成验证。
4. **标识用字符串**：`post_id`/`user_id`/`cid` 等数字 ID 均按字符串处理，不要转浮点数。
5. **如实汇报计费**：向用户汇报 `settle_charged`（实收点数）与 `refunded_diff`（退差点数），不要只报预扣点数。

## 调用流程与 CLI 用法

```bash
node cli.js submit ... --wait --timeout 600 --skill-name th-quotes --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name th-quotes --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out th_quotes.csv --skill-name th-quotes --ai-entry <ai-entry>
```

submit 完整参数速览：
```text
  submit --url <帖子链接/短码/post_id> [--sort default|most_recent] [--pages 1] [--wait] [--timeout 秒]
      --sort: default（默认排序/Top）或 most_recent（最新；别名 recent/latest/new）
```

## 参数规则

- `--url`（必填，也可用 `--video-url` 或 `--code` 传链接/短码/数字 post_id）：目标帖子；拒绝 `/messages/` 私信链接。
- `--sort`：`default`（默认，别名 `top`）或 `most_recent`（最新；别名 `recent`/`latest`/`new`）。
- `--pages`：1–10 页，默认 1（下发 `target_count = pages * 20`）。

- 本能力单次提交 **1 个任务项**（服务端按主结果统一计费口径）。非法参数 CLI 本地报错退出（退出码 1，不提交、不扣费）；CLI 未前置拦截的参数由服务端 `validate` 兜底拒绝。

## 结果与落库

- 返回 `notes`/`quotes`（引用项列表，`sort` 为归一后排序，`collected_count` 为引用帖条数），落库 `th_quote_items`，导出 CSV 为该表明细。
- 引用项字段含 `quote_id`、`post_id`、`code`、`url`、`text`、作者信息与 `raw_json`（完整原始 JSON）。

## 计费说明

- `unit=page20`：`pages`（1–10，默认 1）决定预扣点数（每 20 条 1 点）与下发 `target_count = pages * 20`；完成后按主结果实采条数以 `bill_unit=20` 向上取整结算并退还差额，实采 0 条全额退差。
- `fail_kind="unavailable"`（业务不可见）为终态**不退差**；`api_error`、超时、节点无响应等抛 `ServiceFailure` **全额返还**。

## 前置条件

- Node.js ≥ 18（内置 fetch，零 npm 依赖）。首次使用执行 `node cli.js login --link --skill-name th-quotes --ai-entry <ai-entry>` 由用户扫码登录。
- 采集节点：拆分插件已升级到 **v1.40.0+** 并在 `chrome://extensions` 重载、刷新 Threads 页面；节点 `features` 含 `th_quotes`；节点平台开关为 `all` 或 `th`；节点浏览器已由**用户本人**登录 Threads；管理端已将该节点设为**「境外专属 / 采集境外」**（Threads 为境外隔离平台，境外任务只派给境外专属节点）。
- 配置文件默认 `~/.xhs-platform/config.json`（可用 `--base-url` / `--token` 临时覆盖）。不要把 token 写进日志或聊天。

## 输出与错误处理

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":...,"message":"..."}`；提示走 stderr。
- 退出码：`0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 无可用境外专属节点或超时导致的失败，点数会全额返还；可间隔一段时间后再试，不要高频重复提交。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name th-quotes` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。IP 由服务端自动获取，无需传递。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name th-quotes --ai-entry claude-code`。
