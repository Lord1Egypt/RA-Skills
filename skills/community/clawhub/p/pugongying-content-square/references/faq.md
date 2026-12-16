# FAQ

**TOKEN / 费用**：真拉取需 `GUAIKEI_API_TOKEN`（未配置会 `AUTH_REQUIRED`）。`--dry-run` / `--doctor` / `--version` **免 Key**。到 https://www.guaikei.com 开通；本技能免费，数据按官网**按量或包月**计费。内容广场：包月单次最多 **10** 条，按量单次最多 **1000** 条。AI Agent 不代收GUAIKEI费用。

**路径**：始终 `node "{baseDir}/scripts/pugongying/content-square-cli.js"`（`{baseDir}` = 技能根，须解析为绝对路径，勿原样留下）。

**Windows（PowerShell 5.1）**：

- **优先传统 flag**，中文用双引号：`--type 2 --industry "美妆个护" --limit 10`
- **不要**用 `--json-args '{"type":2,...}'`（单引号也无法保住 JSON 内双引号，会变成 `{type:2}` 导致解析失败）
- 若 stdout 中文乱码，先执行：`[Console]::OutputEncoding = [Text.Encoding]::UTF8`
- `--json-args` 仅适合 bash / cmd，或 Agent **直接 spawn**（不经 PowerShell 再包引号）时使用；且不可与其它 flag（含 `--dry-run`）混用，须把 `dry_run` 写进 JSON

**落盘**：默认不落盘；`--save` 或可选环境变量 `GUAIKEI_ENABLE_LOG=1` → 临时目录 `pugongying-guaikei/logs/<北京时间YYYY-MM-DD>/`。

**和关键词搜索区别**：本技能只拉蒲公英「学内容 → 创意灵感 → 内容广场」各 Tab 热门笔记快照，不是全站搜笔记。
