# 错误应对

## 退出码

| exit | 含义 |
| --- | --- |
| `0` | 成功 / 空结果（`NO_MATCH`）/ `dry_run` / `--version` / doctor 通过 |
| `1` | 业务或接口失败（含 `TIMEOUT`、`NETWORK_ERROR`、`API_ERROR`、doctor 未通过等） |
| `2` | 参数错误（`INVALID_ARGS`） |
| `3` | 鉴权（`AUTH_REQUIRED` / `AUTH_ERROR`） |

## error_code → Agent

| error_code | Agent |
| --- | --- |
| `AUTH_*` / `AUTH_REQUIRED` | 禁止重试；引导检查/开通 `GUAIKEI_API_TOKEN` |
| `PLAN_LIMIT` | 禁止同参重试；降 limit（包月最多 10 条）须用户同意 |
| `INSUFFICIENT_BALANCE` / `DAILY_LIMIT` | 禁止同参重试 |
| `RATE_LIMITED` | 禁止立即重试 |
| `INVALID_ARGS` | 按 `options.md` / `blogger-options.md` 或 `blogger-filters-cli.js` 改一次；勿擅自改默认硬跑 |
| `NO_MATCH` | 如实无结果（exit 0）；可建议放宽筛选或核对字典取值（注意：按量套餐下找博主空结果仍按 1 页计费） |
| `TIMEOUT` / `NETWORK_ERROR` | 有 `request.id` 时用 `request.command` 对应的脚本执行 `--id <uuid>` 续查，不要再带原业务参数。续查返回的 `request` 只有 `command` 和 `id`，回溯原业务参数请看首次信封；改过 `--max-wait` 时续查也带上同一值。默认最多 1 次。`--max-wait` 小于 120 时，可在累计约 4 分钟内多次续查。按量任务条数达数百以上且仍是 `TIMEOUT` 时，告知用户后可继续用同一 `--id` 续查。无 `request.id`（创建阶段或筛选字典）时同参重试最多 1 次。勿改参重做 |
| `API_ERROR` / `HTTP_404` / `HTTP_410` / `HTTP_*` | 禁止盲目同参重试；核对版本与 TOKEN。续查时 `API_ERROR` 含「获取失败」（任务失败或开放窗已过）或「任务id错误」时，不要再用同一 `--id` 续查 |
| `DOCTOR_OK` / `DOCTOR_FAIL` | 仅 `--doctor`；未创建任务。`DOCTOR_OK` 只表示本地检查通过，未验证 TOKEN 有效性、余额或接口权限 |
| `DRY_RUN_OK` | 仅 `--dry-run`；未创建任务 |
| `UNKNOWN` | 未捕获异常或未登记的内部错误码兜底；勿循环重试 |
| `"1"`（内部） | 轮询「处理中」中间态；Create/同步请求重试耗尽后收口为 `TIMEOUT`，不会作为最终信封码透出 |

说明：`HTTP_*` 指 `HTTP_<三位状态码>` 一类动态码。`PATH_INVALID` / `PARAM_INVALID` / `DATA_INVALID` 为请求层内部护栏，正常 CLI 路径不会触达用户；若触达，信封归为 `UNKNOWN`。
