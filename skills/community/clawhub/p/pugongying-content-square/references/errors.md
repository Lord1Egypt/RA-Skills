# 错误应对

## 退出码

| exit | 含义 |
| --- | --- |
| `0` | 成功 / 空结果（`NO_MATCH`）/ `dry_run` / `--version` / doctor 通过 |
| `1` | 业务或上游失败（含 `TIMEOUT`、`NETWORK_ERROR`、`API_ERROR`、doctor 未通过等） |
| `2` | 参数错误（`INVALID_ARGS`） |
| `3` | 鉴权（`AUTH_REQUIRED` / `AUTH_ERROR`） |

## error_code → Agent

| error_code | Agent |
| --- | --- |
| `AUTH_*` / `AUTH_REQUIRED` | 禁止重试；引导检查/开通 TOKEN |
| `PLAN_LIMIT` | 禁止同参重试；降 limit 须用户同意 |
| `INSUFFICIENT_BALANCE` / `DAILY_LIMIT` | 禁止同参重试 |
| `RATE_LIMITED` | 禁止立即重试 |
| `INVALID_ARGS` | 按 options.md 改一次；勿擅自改默认硬跑 |
| `NO_MATCH` | 如实无结果（exit 0）；可建议减少筛选 |
| `TIMEOUT` / `NETWORK_ERROR` | 同参续等最多 1 次；勿改参重做 |
| `API_ERROR` / `HTTP_404` / `HTTP_410` / `HTTP_*` | 禁止盲目同参重试；核对版本与 TOKEN |
| `DOCTOR_OK` / `DOCTOR_FAIL` | 仅 `--doctor`；未创建任务 |
| `DRY_RUN_OK` | 仅 `--dry-run`；未创建任务 |
| `UNKNOWN` | 未捕获异常兜底；勿循环重试 |
| `"1"`（内部） | 轮询「处理中」中间态，不会作为最终信封码透出 |

说明：`PATH_INVALID` / `DATA_INVALID` 为请求层内部护栏，正常 CLI 路径不会触达用户。
