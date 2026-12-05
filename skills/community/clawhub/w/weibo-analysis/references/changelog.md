# 变更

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
