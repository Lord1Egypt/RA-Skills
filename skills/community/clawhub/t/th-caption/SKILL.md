---
name: th-caption
slug: th-caption
displayName: Threads 视频口播文案提取
version: 1.0.0
description: 在用户明确给出 Threads 视频帖子链接并要求提取语音口播文字时使用。插件端提取视频直链、服务端语音识别（ASR）输出带时间戳分段与全文；每 5 分钟 1 点数按时长扣费，上限 120 分钟。仅面向用户主动指定的视频按需转写，走境外专属节点插件（v1.39.0+，需登录 Threads）。
---

# Threads 视频口播文案提取 Skill（th-caption）

能力名 `th_caption`（网关事件 `th_caption_task`），`billing_mode="duration_dynamic"`，unit=`5min`。

链路：插件在帖子页定位视频并回传 `{aweme_id, title, author_nickname, duration_ms, play_urls}`（5 键，1–6 个候选直链），**插件不做 ASR**；服务端先交百炼语音识别直拉转写，直链被拒时本地 ffmpeg 抽 16k 音轨再转写并清理临时文件。

## 合规与使用边界（AI 必须遵守）

1. 仅在用户明确指定 Threads 视频帖子并要求转写文案时调用，不主动批量搜集视频转写建语料库。
2. ASR 结果属于机器识别文本，专有名词/人名/英文混杂处可能有误差；向用户交付时说明是「语音识别转写」，并附原帖链接。
3. 无视频、无音轨、超时长或私密/不可见内容不强行绕过；识别文案版权归内容作者，供用户本人参考。

## 调用流程与 CLI 用法

```bash
node cli.js submit --url "https://www.threads.com/@user/post/Dabc123XyZ" --carousel-index 0 --wait --timeout 600 --skill-name th-caption --ai-entry <ai-entry>
node cli.js query <task_id> --wait --timeout 600 --skill-name th-caption --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out th_caption.csv --skill-name th-caption --ai-entry <ai-entry>
```

- 仅支持含 `/post/<短码>` 的 Threads 视频帖子链接（轮播多视频帖子用 `--carousel-index` 指定子项，0–50 整数，默认 0；非整数或越界服务端归 0）。
- `--timeout` 建议 ≥600 秒：插件取直链 in-flight 上限 180s（服务端给 240s），随后服务端下载与 ASR 转写还需时间。
- 结果含 `caption_text`（全文，换行分隔）、`segments`（`begin/end/text` 毫秒分段，完整分段走 `export` 三段式 CSV）、`duration_ms`、`minutes_billed`、`source_type`（`asr`）、`char_count`、`segment_count`。

## 计费与失败说明

- **每 5 分钟 = 1 点数，不足 5 分钟按 5 分钟计**，单条上限 120 分钟（120 点）；节点回传真实时长后按条扣费，受理时不按分钟预扣。
- `fail_kind="too_long"`（超过 120 分钟 / `duration_ms > 7200000`）或 `fail_kind="unavailable"`（无视频/无音轨或不可见）为业务终态，返回 `fail_reason`；接口报错 `api_error`、下载或转写失败属服务侧失败**全额返还**。

## 前置条件

- Node.js ≥ 18（内置 fetch，零 npm 依赖）。首次使用执行 `login --link` 或 `register --link` 由用户扫码授权。
- 采集节点：拆分插件已更新到 **v1.39.0+** 并在 `chrome://extensions` 重载、刷新 Threads 页面；节点平台开关为 `all` 或 `th`（`features` 含对应 `th_*` 能力）；节点浏览器已由用户本人登录 Threads，且管理端已将该节点设为**「境外专属 / 采集境外」**（Threads 与 `yt/tw/fb/ig/rd` 一样只派给境外专属节点，境外任务不派给普通节点）。
- 配置文件默认 `~/.xhs-platform/config.json`（可用 `--base-url`/`--token` 单次覆盖）。不要把 token 写进日志或聊天。

## 输出与错误处理

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":...,"message":"..."}`；提示走 stderr。
- 退出码：`0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 无可用境外专属节点、节点超时或接口 `api_error`（HTTP 5xx/首响超时等）属服务侧失败，**点数全额返还**，可稍后重试，不要高频重复提交。
- 遇到未登录、验证码或风控提示：停止重试，告知用户在采集节点的浏览器里自行登录 Threads 或完成验证。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name th-caption` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。IP 由服务端自动获取，无需传递。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name th-caption --ai-entry claude-code`。
