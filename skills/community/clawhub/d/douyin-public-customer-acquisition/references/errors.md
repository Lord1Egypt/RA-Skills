# 退出码与错误码 → Agent 应对

> **何时读**：遇到非常见错误、或要核对完整应对表时再读。日常以 `SKILL.md` 错误摘要为准。

| error_code | 退出码 | 含义 | Agent 必须做什么 |
| --- | --- | --- | --- |
| `AUTH_REQUIRED` / `AUTH_ERROR` | 3 | token 未配置 / 无效 / **停用（业务 errcode 410 Gone）** / **未开通该接口（405）** / 过期 | **禁止重试**。引导到 [官网](https://www.guaikei.com) 检查、开通或续期 `GUAIKEI_API_TOKEN`。**不要**把 410/Gone 说成「搜索接口下线」或「任务已过期」 |
| `PLAN_LIMIT` | 1 | 套餐单次条数超限（常见于包月 Token） | **禁止同参重试**。转述 `message`；可建议降低 `--limit`（视频搜索/作品≤30，用户搜索≤20，评论≤50）或到官网升级按量；**须用户同意后再跑** |
| `INSUFFICIENT_BALANCE` | 1 | 按量 Token 余额不足（含详情接口余额预检） | **禁止同参重试**。引导官网充值；不要改参数反复试 |
| `RATE_LIMITED` | 1 | 短时间提交任务过多 | **禁止立即重试**。告知稍后；经用户同意后再跑 |
| `DAILY_LIMIT` | 1 | 今日消费已达每日上限 | **禁止同参重试**。转述 `message`；明日再试或到官网调整每日限额 |
| `INVALID_KEYWORD` | 1 | 关键词不合法（长度/是链接/含特殊符号） | 转述 `message`，请用户换词；**禁止自动改词重试** |
| `INVALID_URL` | 1 | 无法识别链接或 ID，或链接类型传错 | 请用户提供：主页链接（post），或视频/图文链接（comment / detail） |
| `INVALID_ARGS` | 2 | 参数解析失败，或枚举/范围越界 | 按 `--help` 或 [options.md](options.md) 修正后重试**一次**；**禁止改成默认值后自动再跑** |
| `NO_MATCH`（status=empty） | 0 | 无结果，**不是失败** | 如实告知；可建议放宽（`--time 0`、换更常用词），**经用户同意后**再试 |
| `TASK_FAILED` | 1 | 任务失败，或处理中开放窗已过（上游 errcode 12 且文案为「获取失败」） | 转述 `message`。**不要**用同一 `--id` 续查。再取数须用户同意后重新创建任务 |
| `INVALID_ARGS`（上游 12） | 1 | 缺关键字/url，或 `--id` 无效、找不到、不属于当前 TOKEN（文案「任务id错误」） | 核对参数或任务 id；不要当成采集失败 |
| `TIMEOUT` / `NETWORK_ERROR` | 1 | 等待预算（`--max-wait`，默认 120 秒）用尽、请求超时或网络错误 | 可告知用户后重试，**默认最多 1 次**。用信封 `request.id` 执行同一命令 `--id <uuid>` 续查，不要再带原业务参数。续查返回的 `request` 只有 `command` 和 `id`，原业务参数以首次调用的信封为准；改过 `--max-wait` 时续查也带上同一值。`--max-wait` 小于 120 时，可在累计约 4 分钟内多次续查。按量任务条数达数百以上且仍是 `TIMEOUT` 时，告知用户后可继续用同一 `--id` 续查。按 id 取数不走 60 分钟完成态窗口。进程被提前结束后，不要马上再跑同一条业务命令 |
| `API_SCHEMA_CHANGED` | 1 | 成功响应的结果结构与约定不一致 | 按失败报告 `message`。不要把它说成没有结果 |
| `API_ERROR` | 1 | 上游返回了未单独映射的业务码，或结果解析失败（含搜索类 13、作品/评论/详情无包月文案的 14） | 转述 `message`（含 `errcode=`）；**禁止**把裸 14 说成套餐超限；不反复重试 |
| `HTTP_404` / `HTTP_410` | 1 | 传输层路径不存在或 HTTP Gone | 如实报告；与业务码 410（TOKEN 停用→`AUTH_ERROR`）不同。不反复重试 |
| `HTTP_5xx` / `HTTP_*` | 1 | 其它 HTTP 失败，`HTTP_*` 为 `HTTP_<三位状态码>` | 如实报告 `message`，不编造原因，不反复重试 |
| `UNKNOWN` | 1 | 未预期的内部错误 | 如实报告 `message`，不反复重试 |
| `DOCTOR_FAIL` | 1 | `--doctor` 未通过（Node / TOKEN 格式 / 查询接口 HTTPS 任一项失败；HTTPS 须返回 2xx/3xx） | 读 `metadata.doctor.checks` 定位失败项；修好环境后再跑。不要当成取数失败去 `--id` 续查 |

信封与 `results` 形态见 [contract.md](contract.md)。
