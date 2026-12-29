---
name: tt-caption
slug: tt-caption
displayName: TikTok 视频口播文案提取
version: 1.0.0
description: 在用户给出 TikTok 视频链接并要求提取口播文案/转写文字/语音转文字时使用。插件提取视频直链后由服务端 ASR 语音识别输出带时间戳分段与全文（每 5 分钟 1 点数，按真实时长结算退差，上限 120 分钟；图文或不可见/超时长不返还，接口异常全额返还）。需境外专属采集节点（登录 TikTok）。
---

# TikTok 视频口播文案提取 Skill（tt-caption）

能力名 `tt_caption`（网关事件 `tt_caption_task`），走 `/api/v1/platform/tasks`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户给出具体 TikTok 视频链接并要求转写文案时调用，不自行批量搜集视频链接转写。
2. **不支持图文作品**：`/photo/<id>` 图文作品没有音轨，CLI 与服务端均提前拒绝；插件侧若回 `unavailable` 也属业务终态。
3. **尊重著作权与平台规则**：转写文本仅供用户个人学习/整理参考，汇报时注明作者与原视频链接，不要冒充原创或用于侵权搬运。
4. **不绕过权限或风控**：遇到登录、验证码、风控或不可见提示，停止重试并告知用户在采集节点浏览器自行处理。

## 调用流程与 CLI 用法

```bash
node cli.js submit --url "https://www.tiktok.com/@user/video/7351234567890123456" --wait --timeout 900 --skill-name tt-caption --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name tt-caption --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out tt_caption.csv --skill-name tt-caption --ai-entry <ai-entry>
# 自定义时长上限（1~120 分钟，默认 120）：
node cli.js submit --url 7351234567890123456 --max-duration-min 30 --wait --skill-name tt-caption --ai-entry <ai-entry>
```

支持的输入：`tiktok.com` 的 `/@handle/video/<id>` 链接、含 `modal_id` 的链接或 15–25 位纯数字视频 ID（统一规范化为 `/video/<id>` 链接下发 `video_url`）。单次最多 **20 条**，支持 `--url` 多次或 `--file`。
可选参数：`--max-duration-min`（1–120 分钟）或 `--max-duration-ms`，服务端换算为 `max_duration_ms`（上限 120×60000 ms）随平铺事件下发插件。

## 协议与结果说明（重要）

- 插件端**只做取直链前置，不做 ASR**：`tt_caption_task` 回传的 `result` 是**平铺 5 键** `{aweme_id, title, author_nickname, duration_ms, play_urls}`（不是 `result.caption` 包裹，服务端 `flat_result=True` 读取）。
- 业务分支：`result.fail_kind="unavailable"`（图文或不可见）与 `result.fail_kind="too_long"`（超时长）为业务终态；接口异常 / `play_urls` 为空为外层 `status="failed"` + 顶层 `fail_kind="api_error"`。
- 服务端拿到 `play_urls` 后走 ASR（百炼直拉或本地 ffmpeg 抽音轨兜底，`Referer: https://www.tiktok.com/`），转写结果落库 **`tt_caption_data`**：`aweme_id`、`title`、`author_nickname`、`duration_ms`、`minutes_billed`、`asr_task_id`、`source_type`、`segment_count`、`char_count`、`caption_text`（全文）、`segments_json`（分段）、`source_url`。

## 计费说明

- **每 5 分钟时长 = 1 点数**（不足 5 分钟按 5 分钟向上取整，`unit=5min`），单条上限 120 分钟，按真实视频时长结算退差。
- `unavailable`（图文/不可见）与 `too_long`（超时长）不返还；`api_error`、转写失败、节点异常全额返还。

## 前置条件

- Node.js ≥ 18。首次使用执行 `login --link` 或 `register --link` 由用户扫码授权。
- 采集节点：`features` 含 `tt_caption`（插件版本支持 TikTok 基础能力即可，不强制 ≥1.43.0），浏览器已登录 TikTok，且管理端设为**「境外专属」**。
- 整单超时：插件 inflight 硬超时 180s，服务端插件等待 240s，ASR 另计，建议 `--wait --timeout 900` 或先非 `--wait` 提交后用 `query --wait` 查询。

## 输出与错误处理

- **stdout 只输出 JSON**，提示走 stderr；退出码 `0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 遇到未登录、验证码或风控提示：停止重试，告知用户在采集节点的浏览器里自行处理。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tt-caption` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name tt-caption --ai-entry claude-code`。
