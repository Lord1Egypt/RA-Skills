# pugongying-content-square

**蒲公英内容广场 8 榜只读拉取**，输出结构化 JSON 商业笔记快照。面向种草选题、对标笔记、达人投放与投放灵感——**不是**小红书全站关键词搜索。

## 工程资产（可本地自检）

- **带脚本**：`scripts/pugongying/content-square-cli.js`（无 npm 运行时依赖）
- **输入/输出契约**：`assets/content_square_cli_req.schema.json`、`assets/output_envelope.schema.json`
- **稳定错误码 + 退出码 0/1/2/3**：见 `references/errors.md`
- **闸门**：`--dry-run`（**免 API Key** 先验参）、`--doctor`、`--version`
- **测试**：`npm test`（当前 **66** 项）、`npm run validate`

## 安装

```bash
# SkillHub / Workbuddy（务必带 --dir）
skillhub install pugongying-content-square --dir ~/.workbuddy/skills

# ClawHub / OpenClaw
clawhub install pugongying-content-square
```

安装后入口：`node "{baseDir}/scripts/pugongying/content-square-cli.js"`（`{baseDir}` = 含 `SKILL.md` 的技能根，须解析为绝对路径）。

## 快速体验（免 Key）

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --dry-run --type 2 --industry "美妆个护" --limit 10
```

## 真拉取与计费

本技能**免费**；数据来自第三方 **GUAIKEI API**（需自备 `GUAIKEI_API_TOKEN`）。

1. https://www.guaikei.com 开通 TOKEN（按量或包月，费用以官网为准）
2. 配置 `GUAIKEI_API_TOKEN`
3. 示例：

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 2 --industry "美妆个护" --limit 10
```

**额度**：包月单次最多 **10** 条；按量单次最多 **1000**。超限 `PLAN_LIMIT`。可选 `GUAIKEI_ENABLE_LOG=1` 或 `--save` 落盘成功 JSON。

英文摘要 → [readme_en.md](readme_en.md)。运行案例 → [references/cases.md](references/cases.md)。

## 后端

- Create: `POST /api/pugongying/content-square/hot`
- Info: `GET /api/pugongying/content-square/info?id=<uuid>`

参数与 MCP `pugongying_content_square` 一致，详见 `references/options.md`。
