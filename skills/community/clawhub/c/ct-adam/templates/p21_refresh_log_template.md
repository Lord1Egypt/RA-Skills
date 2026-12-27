# 主流校验工具规则库刷新记录（P3 治理）

> 用途：每次本地刷新 `references/pinnacle21_validation_rules/*.json` 与 `references/rule_registry.json` 留下可追溯记录。
> 纪律：默认零联网；`--fetch SRC` 仅接受本地路径；URL 须显式 `--allow-network`（例外路径，操作员在受控环境完成）。写保护时回退 `.new`，不得强覆盖。

## 1. 刷新标识

| 项 | 内容 |
|---|---|
| 刷新单号 | `<P21-REFRESH-YYYYMMDD-NN>` |
| 时间 / 操作员 | `<YYYY-MM-DDTHH:MM:SS+08:00>` / `<human id>` |
| 来源类型 | `<local directory / local file / URL(例外，须 --allow-network)>` |
| 来源路径 / URL | `<path or url>` |
| 来源可信性确认 | `<官方来源 + 校验方式；不可信不得入快照>` |

## 2. 快照变更

| 项 | 变更前 | 变更后 |
|---|---|---|
| `p21_rules` 条数 | `<N>` | `<M>` |
| `internal_contracts` 条数 | `<N>` | `<M>` |
| `generated` 时间戳 | `<old>` | `<new>` |
| 涉及文件 | `<ADaM.json / SDTM.json / Define-XML.json>` | `<...>` |
| 写保护回退 `.new` | `<无 / 有：文件名>` | `<...>` |

## 3. 差异复核

- [ ] 新增规则逐条列出 ID 与严重级：`<...>`
- [ ] 删除/停用规则逐条列出并说明原因：`<...>`
- [ ] 规则 ID 冲突已裁定：`<...>`
- [ ] 与 `references/adam_rule_contracts.yaml` 无重复口径冲突：`<...>`

## 4. 重跑与提交

| 项 | 内容 |
|---|---|
| 注册表重建 | `python scripts/build_rule_registry.py --out references/rule_registry.json` |
| 血缘挂接 | `python scripts/metadata_lineage.py --emit --out out/lineage_p21.json` |
| 回归测试 | `<python -m unittest discover -s tests — 结果>` |
| 提交确认 | `<未提交 / 已提交（须用户授权）；不得自动 push>` |

## 5. 红线

- [ ] 未联网（或例外路径已记录授权）
- [ ] 未覆盖写保护文件
- [ ] 未改生产代码 / SKILL.md；未升版、未发布、未推送
