# FAQ

**TOKEN / 费用**：真拉取（含查筛选字典）需 `GUAIKEI_API_TOKEN`（未配置会 `AUTH_REQUIRED`）。`--dry-run` / `--version` **免 Key**。`--doctor` 不计费，只检查 TOKEN 格式，未配置或格式不对会返回 `DOCTOR_FAIL`；通过也不代表 TOKEN 有效或余额充足。到 https://www.guaikei.com 开通；本技能免费，数据按 `www.guaikei.com` 的**按量或包月**套餐计费。内容广场与找博主：包月单次均最多 **10** 条，按量单次最多 **1000** 条（找博主按量默认 20 条、每页 20 条；筛选字典同步查询不扣费；按量套餐下找博主请求成功但返回空列表仍按 1 页计费）。AI Agent 不代收 GUAIKEI 费用。

**路径**：始终使用绝对路径调用 `node "{baseDir}/scripts/pugongying/<脚本>.js"`（`{baseDir}` = 技能根，须解析为绝对路径，勿原样留下）：
- 内容广场：`content-square-cli.js`
- 找博主：`blogger-search-cli.js`
- 筛选字典：`blogger-filters-cli.js`

**Windows（PowerShell 5.1）**：

- **优先传统 flag**，中文用双引号：`--content-tag "美妆,面部保养" --fans-count "10000:50000" --limit 10`
- **不要**用 `--json-args '{"type":2,...}'`（单引号也无法保住 JSON 内双引号，会变成 `{type:2}` 导致解析失败）
- 若 stdout 中文乱码，先执行：`[Console]::OutputEncoding = [Text.Encoding]::UTF8`
- `--json-args` 仅适合 bash / cmd，或 Agent **直接 spawn**（不经 PowerShell 再包引号）时使用；且不可与其它 flag（含 `--dry-run` / `--version` / `--doctor`）混用，须把 `dry_run` 写进 JSON

**找博主区间的写法**：传统 flag 使用 `min:max`、`min:` 或 `:max`（双端非负也支持 `min-max`），例如 `--fans-count "10000:50000"`、`--pic-price ":10000"`、`--reply-48h "80:"`。千赞笔记比例与邀约 48h 回复率按 `0-100` 填写。

**等待与续查**：内容广场与找博主单次默认最多等 120 秒，`--max-wait` 可设 10–900 秒（`--json-args` 写 `max_wait`）。首次创建任务的请求最多占 20 秒，所以设成 10–19 秒时，网络卡住仍可能耗到约 20 秒。`TIMEOUT` / `NETWORK_ERROR` 时用信封 `request.id` 执行同一命令 `--id <uuid>`（或 `{"id":"<uuid>"}`），不要再带原筛选参数。续查返回的 `request` 只有 `command` 和 `id`，原筛选参数以首次信封为准。筛选字典为同步查询，不支持这两个参数。

**落盘**：默认不落盘；`--save` 或可选环境变量 `GUAIKEI_ENABLE_LOG=1` 会把 `success` 与 `empty` 信封写入临时目录 `pugongying-guaikei/logs/<北京时间YYYY-MM-DD>/`。

**和全站搜索区别**：内容广场只拉蒲公英 8 大商业笔记榜单快照；找博主只拉笔记博主广场公开选号列表，均不是小红书全站搜笔记。
