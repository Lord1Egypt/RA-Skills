# 小红书蒲公英广场（内容广场 + 找博主）

**小红书蒲公英只读技能**：支持 **内容广场 8 榜商业笔记快照** 与 **找博主（笔记博主广场）多维选号 + 筛选字典查询**，输出统一结构化 JSON 信封。面向种草选题、对标笔记、达人筛选与投放参考——**不是**小红书全站关键词搜索。

## 工程资产（可本地自检）

- **三个脚本**（无 npm 运行时依赖）：
  - 内容广场：`scripts/pugongying/content-square-cli.js`
  - 找博主（笔记博主广场）：`scripts/pugongying/blogger-search-cli.js`
  - 找博主筛选字典：`scripts/pugongying/blogger-filters-cli.js`
- **输入/输出契约**：`assets/content_square_cli_req.schema.json`、`assets/blogger_search_cli_req.schema.json`、`assets/output_envelope.schema.json`
- **稳定错误码 + 退出码 0/1/2/3**：见 `references/errors.md`
- **闸门**：`--dry-run`（**免 API Key** 先验参）、`--doctor`（本地检查，不验证 TOKEN 有效性）、`--version`
- **等待与续查**：内容广场与找博主单次默认最多等 120 秒（`--max-wait` 10–900 秒）；`TIMEOUT` / `NETWORK_ERROR` 时用信封 `request.id` 执行 `--id` 续查
- **测试**：`npm test`、`npm run validate`

## 安装

```bash
# SkillHub / Workbuddy（务必带 --dir）
skillhub install pugongying-content-square --dir ~/.workbuddy/skills

# ClawHub / OpenClaw
clawhub install pugongying-content-square
```

安装后入口：`node "{baseDir}/scripts/pugongying/<脚本>.js"`（`{baseDir}` = 含 `SKILL.md` 的技能根，须解析为绝对路径）。

## 快速体验（免 Key）

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --dry-run --type 2 --industry "美妆个护" --limit 10
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --dry-run --keyword "咖啡" --fans-count "10000:50000" --limit 10
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --dry-run --key content_tags --search "美妆"
```

## 真拉取与计费

本技能**免费**；数据来自第三方 **GUAIKEI API**（需自备 `GUAIKEI_API_TOKEN`）。

1. 前往 https://www.guaikei.com 开通 TOKEN（按量或包月套餐，计费标准以页面为准）
2. 配置 `GUAIKEI_API_TOKEN`
3. 示例：

```bash
# 内容广场
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 2 --industry "美妆个护" --limit 10

# 找博主：先查字典（同步不扣费），再找博主
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key content_tags --search "美妆"
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --content-tag "美妆,面部保养,面部清洁" --fans-count "10000:50000" --column mEngagementNum --limit 10
```

**额度**：内容广场与找博主包月单次均最多 **10** 条；按量单次最多 **1000** 条（找博主按量默认 20 条、每页 20 条；按量套餐下请求成功但空列表仍按 1 页计费）。超限 `PLAN_LIMIT`。筛选字典同步查询不扣费。可选 `GUAIKEI_ENABLE_LOG=1` 或 `--save` 落盘成功与空结果 JSON。

英文摘要 → [readme_en.md](readme_en.md)。运行案例 → [references/cases.md](references/cases.md)。

## 后端接口

- 内容广场：`POST /api/pugongying/content-square/hot` + `GET /api/pugongying/content-square/info?id=<uuid>`（详见 `references/options.md`）
- 找博主筛选字典：`GET /api/pugongying/blogger-search/filters?key=...`（同步查询，不扣费）
- 找博主：`POST /api/pugongying/blogger-search/find` + `GET /api/pugongying/blogger-search/info?id=<uuid>`（详见 `references/blogger-options.md`）
