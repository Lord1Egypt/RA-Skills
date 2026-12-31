# Changelog

## 1.1.0

- 内容广场与找博主单次命令默认最多等待 120 秒，新增 `--max-wait`（10–900 秒）；到时返回 `TIMEOUT` 与 `request.id`，可用新增的 `--id` 续查。轮询间隔最长 10 秒
- 新增「找博主（笔记博主广场）」只读 CLI：`scripts/pugongying/blogger-search-cli.js`（对齐 `POST /api/pugongying/blogger-search/find` + `GET /api/pugongying/blogger-search/info`）
  - 覆盖 5 个顶层参数、34 个固定排序字段与 7 组完整筛选（`goal` / `blogger` / `fans` / `note` / `coop` / `live` / `flags`）
  - 支持全量扁平传统 flag（区间 `min:max` / `min:` / `:max`、可重复或逗号分隔数组）及嵌套 `--json-args`
- 新增「筛选字典查询」同步 CLI：`scripts/pugongying/blogger-filters-cli.js`（对齐 `GET /api/pugongying/blogger-search/filters`，不扣费）
  - 支持 `--key` 按键查、`--search` 本地搜索并输出可直接填入找博主命令的标准值/全路径/复合串/数字 ID，以及 `--raw` 原始树模式
- 扩展输出信封 Schema、新增 `assets/blogger_search_cli_req.schema.json` 与 `references/blogger-options.md`
- 修正后端错误码 `16` 误归 `PLAN_LIMIT` 的映射，补充找博主/筛选字典全套单测与 Go 固定枚举一致性测试

## 1.0.0

- 内容广场 8 榜只读 CLI + Agent Skill（对齐 guaikei `pugongying/content-square`）
- 统一 stdout JSON 信封、`--dry-run` / `--doctor` / `--version`、退出码 0/1/2/3
- 输入/输出 JSON Schema、本地 `npm test` / `npm run validate`
- `{baseDir}` 路径约定、SkillHub/ClawHub 安装说明、英文 `readme_en.md`、运行案例 `cases.md`
