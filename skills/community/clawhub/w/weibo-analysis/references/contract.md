# 输出信封

stdout 只有一份 JSON。日志在 stderr。解析结果时只取 stdout，不要用 `2>&1` 合并；stderr 不是交互终端时不输出横幅和颜色码。

```json
{
  "status": "success",
  "error_code": "OK",
  "message": "搜索任务完成",
  "timestamp": "2026-11-25 21:40:00",
  "request": {
    "command": "search",
    "keyword_raw": "AI 教程",
    "keyword": "AI 教程",
    "search_type": 1,
    "limit": 10,
    "id": "123e4567-e89b-42d3-a456-426614174000"
  },
  "metadata": {
    "skill_version": "2.0.0",
    "runtime_version": "v22.0.0",
    "execution_time": 1200,
    "total": 50
  },
  "results": [],
  "cost": 0.1
}
```

- `status`：`success` / `empty` / `error` / `dry_run`。
- `error_code` 取值：`OK`、`NO_MATCH`、`DRY_RUN_OK`、`DOCTOR_FAIL`、`INVALID_KEYWORD`、`INVALID_URL`、`INVALID_ARGS`、`AUTH_REQUIRED`、`AUTH_ERROR`、`PLAN_LIMIT`、`INSUFFICIENT_BALANCE`、`RATE_LIMITED`、`DAILY_LIMIT`、`TASK_FAILED`、`TIMEOUT`、`NETWORK_ERROR`、`HTTP_5xx`、`API_ERROR`、`API_SCHEMA_CHANGED`、`UNKNOWN`，或 `HTTP_<三位状态码>`（如 `HTTP_404`）。`HTTP_*` 表示这一类动态码。未登记的内部错误码归为 `UNKNOWN`。
- `empty` 的 `error_code` 是 `NO_MATCH`，退出码 0。`results` 省略。
- `dry_run` 的 `error_code` 是 `DRY_RUN_OK`。业务调用时 `request` 为将发送的业务参数；`--id` 续查时 `request` 为 `{ command, id }`。
- `--doctor` 使用同一信封：通过为 `status=success` + `OK`，未通过为 `status=error` + `DOCTOR_FAIL`；`results` 为 `null`；检查详情在 `metadata.doctor`（`ok` 与 `checks`）。`checks.token.verified` 固定为 `false`，表示只校验了 TOKEN 格式，未验证有效性、余额或接口权限。`request.mode` 为 `doctor`。`--version` 打印纯文本版本，`--help` 打印帮助，二者不是本信封。
- `cost` 没有时整字段省略。热搜按次；搜索 / 博主微博约每 10 条一页；评论约每 20 条一页。
- `metadata.total` 只在热搜成功时出现，等于榜单条数。搜索和评论看 `results.length`。博主微博看 `results.post.length`（资料模式可能只有 `user`）。
- `request` 只使用这些字段：`command`（必有）、`id`、`mode`（仅 `--doctor`）、`category`、`keyword_raw`、`keyword`、`search_type`、`url`、`sort`、`limit`。各命令只带自己用到的字段。Create 成功后以及 `--id` 续查过程中带 `id`。`--id` 续查时，无论成功、empty 还是错误，`request` 都只有 `{ command, id }`。CLI 不保存原业务参数，需要回溯时以首次调用的信封为准。

## 上游异步任务（Create → `/info`）

| 步骤 | 约定 |
| --- | --- |
| Create 成功出参 | 顶层 `id`：标准 36 字符 uuid。缺失或形态不符 → 立即失败，**不查询** |
| 查询 `/info` | **只传** `id`（请求层仍可附加 `_` / `skill_name`），**不带** keyword/url/category 等业务字段 |
| CLI `--id` | 跳过 Create，直接按 id 查询。可单独出现；与业务参数混用 → `INVALID_ARGS` |
| `--dry-run --id` | 只校验 uuid 格式，不访问计费接口 |
| CLI `--max-wait` | 本次命令等待上限，10–900 秒，默认 120。从命令开始计时；轮询到点中止并返回 `TIMEOUT` 与 `request.id`。Create 请求不按该上限截断，以免丢失任务 id，单次最长 20 秒；剩余预算不足一次完整请求时不再重试 Create。因此 `--max-wait` 小于 20 时，总耗时最多约 20 秒。该值不写入信封 `request` |

按 id 取数不使用无 id 查询的 60 分钟完成态窗口。处理中开放窗到期后 `/info` 回 errcode 12「获取失败」，Skill 映射为 `TASK_FAILED`。同一数字若文案为「任务id错误」、「请提供…」、搜索类型无效或热搜类目无效，映射为 `INVALID_ARGS`。

条目字段对照用户端微博 API 文档。脱敏样例（非实时）见 [../examples/](../examples/)。

## results 里看什么

热搜每条常见字段：`rank`、`title`、`hot`、`label`、`query`、`flag`。向用户摘排名、标题、热度。

搜索每条常见字段：`text`、`url`、`created_at`、`reposts_count`、`comments_count`、`attitudes_count`、`user`。用户搜索看 `user`（`name`、`followers_count`、`description`）。话题看 `topic`，超话看 `chaohua`。有视频时看 `video`。

博主微博 `results` 是对象：`limit=0` 时主要看 `user`（`name`、`followers_count`、`friends_count`、`statuses_count`、`description`、`verified_reason` 等）；`limit>0` 时看 `post[]`（`text`、`url`、`created_at`、互动数、`pics`、`video`、`retweeted`）。列表内嵌 `post[].user` 字段较少，完整资料用 `--limit 0`。

评论每条常见字段：`text`、`created_at`、`like_counts`、`user.screen_name`。楼中楼在 `comments`。

向用户摘这些字段。不要粘贴整份 JSON。
