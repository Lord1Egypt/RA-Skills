# 变更

## 2.0.0

- 单次命令默认最多等待 120 秒，新增 `--max-wait`（10–900 秒）调整；到时返回 `TIMEOUT` 与任务 id，可用 `--id` 续查。轮询间隔最长 10 秒。
- 大版本：四个命令走公共任务流水线。查询只接受任务 id，不再按关键词、链接或类目回落取数。
- Create 必须返回合法任务 uuid；缺失则立即失败，不查询。
- 新增 `--id`：可单独续查；与业务参数互斥。`--dry-run` 只校验格式（含 uuid）。热搜空参仍默认创建实时热搜。
- stdout 信封在拿到任务 id 后回传 `request.id`。`TIMEOUT` / `TASK_FAILED` 后用同一 `--id` 续查；仍「获取失败」则稍后再用同一 id，不要同参重新创建。
- 上游 12 按文案拆分：「获取失败」→ `TASK_FAILED`；「任务id错误」、缺参、搜索类型无效、热搜类目无效 → `INVALID_ARGS`。无包月文案的 14 映射为 `API_ERROR`，不再误判 `PLAN_LIMIT`。
- 评论入参对齐用户端文档：数字 mid、`https://t.cn/*` 与列出的正文链接。主页链接仍走博主微博命令。
- 搜索 / 评论 / 博主微博省略 `--limit` 仍默认 10。
- 文档改写时间窗：开放窗、去重窗、无 id 取数窗、CLI 等待不是同一个数；按 id 取数不走 60 分钟窗。

## 1.0.2

- 新增博主微博命令 `post-cli.js`：数字 UID 或主页链接拉取已发微博；`--limit 0` 只要博主资料。计费路径 `weibo/post`，包月最多 30。
- 四条命令共用同一套执行流程：参数校验、`--dry-run`、TOKEN 检查、创建任务与 JSON 信封。
- `--dry-run` 打印的 `request` 只含本命令真实字段。
- 加深闸门测试：各命令 `--version`、热搜空参默认实时热搜、非法类目/关键词/链接 fail-fast、无 TOKEN 时 `AUTH_REQUIRED`。

## 1.0.1

- 工程闸门：`npm test` / `npm run validate`（`scripts/pack-validate.js` + `check-version.js`）。
- CLI 支持 `--dry-run` / `--version` / `--doctor`（不创建计费任务）。
- 新增 `examples/` 脱敏样例信封。
- `package.json` 补 `files` 与 `test` / `validate` / `check` 脚本。
- 新增 [SECURITY.md](../SECURITY.md)：唯一外联域名、TOKEN 边界、默认不落盘、只读公开数据。

## 1.0.0

- 提供微博热搜、关键词搜索、单条微博评论三条命令。
- 热搜类目 7 个英文键，默认实时热搜。搜索类型 1-7。评论排序 0 热度、1 时间。
- 创建后按任务 id 查询。非法枚举直接失败。stdout 为 JSON 信封，日志在 stderr。
