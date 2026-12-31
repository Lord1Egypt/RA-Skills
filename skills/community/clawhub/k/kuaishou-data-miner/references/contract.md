# 契约补充

> **何时读**：核对 stdout 信封时以 `assets/output_envelope.schema.json` 与 `assets/*_cli_*.schema.json` 为准。本节只补充**上游 REST**异步任务与 CLI 信封的边界。

## 统一信封与任务 id

Create 成功后，后续成功 / empty / 错误 / TIMEOUT / NETWORK_ERROR 信封的 `request.id` 为任务 uuid。`--id` 续查时，无论成功、empty 还是错误，`request` 都只有 `{ command, id }`。CLI 不保存原业务参数，需要回溯时以首次调用的信封为准。已有 `request.id` 时，`TIMEOUT` / `NETWORK_ERROR` 的 `message` 会提示用同一命令加 `--id` 续查。

`error_code` 是 `output_envelope.schema.json` 列出的稳定码，或 `HTTP_<三位状态码>`（如 `HTTP_404`）。`HTTP_*` 表示这一类动态码。未登记的内部错误码归为 `UNKNOWN`。`request` 只包含该 schema 列出的字段。

日志只写 stderr。解析结果时只取 stdout，不要用 `2>&1` 合并；stderr 不是交互终端时不输出横幅和颜色码。

`--doctor` 使用同一信封：通过为 `status=success` + `OK`，未通过为 `status=error` + `DOCTOR_FAIL`；`results` 为 `null`；检查详情在 `metadata.doctor`（`ok` 与 `checks`）。`checks.token.verified` 固定为 `false`，表示只校验了 TOKEN 格式，未验证有效性、余额或接口权限。`request.mode` 为 `doctor`。`--version` 打印纯文本版本，`--help` 打印帮助，二者不是本信封。

## 上游异步任务（Create → `/info`）

异步命令对 guaikei REST：

| 命令 | Create | 查询 |
| --- | --- | --- |
| search | `POST /api/kuaishou/search/keyword` | `GET /api/kuaishou/search/info` |
| post | `POST /api/kuaishou/post/url` | `GET /api/kuaishou/post/info` |
| comment | `POST /api/kuaishou/comment/url` | `GET /api/kuaishou/comment/info` |
| hot | `POST /api/kuaishou/hot/category` | `GET /api/kuaishou/hot/info` |

| 步骤 | 约定 |
| --- | --- |
| Create 成功出参 | 顶层 `id`：标准 36 字符 uuid。缺失或形态不符 → 立即失败，**不查询** |
| 查询 `/info` | **只传** `id`（请求层仍可附加 `_` / `skill_name`），**不带** keyword/url/category 等业务字段 |
| CLI `--id` | 跳过 Create，直接按 id 查询。可单独出现；与业务参数混用 → `INVALID_ARGS` |
| CLI `--max-wait` | 本次命令等待上限，10–900 秒，默认 120。从命令开始计时；轮询到点中止并返回 `TIMEOUT` 与 `request.id`。Create 请求不按该上限截断，以免丢失任务 id，单次最长 20 秒；剩余预算不足一次完整请求时不再重试 Create。因此 `--max-wait` 小于 20 时，总耗时最多约 20 秒 |
| `--dry-run --id` | 只校验 uuid 格式，不访问计费接口 |

按 id 取数不使用无 id 查询的 60 分钟完成态窗口。处理中开放窗到期后 `/info` 回 errcode 12「获取失败」，Skill 映射为 `TASK_FAILED`。同一数字若文案为「任务id错误」或「请提供…」，映射为 `INVALID_ARGS`。

热榜成功时 `data` 为数组，字段与用户端 API 文档一致，CLI 原样透出。热榜取数解析失败回上游 13，Skill 映射为 `API_ERROR`。REST 直连时非法 `category` 会被后端改成 `default`；本 Skill 对显式非法类目直接 `INVALID_ARGS`。

错误应对全表见 [errors.md](errors.md)。
