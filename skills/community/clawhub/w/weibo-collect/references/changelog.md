# 变更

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
