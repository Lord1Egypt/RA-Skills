# P21 规则覆盖矩阵（人读骨架）

> 模板用途：记录 P21 规则在 ct-adam 本地执行引擎中的覆盖与严重度分布。
> 字段真源：`scripts/p21_check.py`（`build_class_index` / `fitness_score` / `render_json`）、`references/rule_registry.json`、`references/pinnacle21_validation_rules/`。
> 纪律：本文件是骨架，不得当证据使用；实际数据由引擎报告与本 SOP 试运行产出，落 `var/`。

## 1. 元信息

| 项 | 值 |
|---|---|
| 规则快照日期 | `<2026-10-14｜来自 adam_version_pin.json>` |
| 目标市场 | `<all｜fda / pmda / nmpa / all>` |
| 规则集 | `<ADaM｜SDTM / Define-XML / ALL>` |
| 规则总数 | `<456｜P21 规则条数>` |
| 生成命令 | `<python scripts/p21_check.py --datasets <dir> --rules <file> --market <m>>` |

## 2. 执行覆盖（按七类检查器）

| 检查器类 | 负责规则 code（节选） | 覆盖数 | 市场最严严重度 | 执行状态 | 备注 |
|---|---|---|---|---|---|
| `duplicate` | `<AD0xxx…>` | `<N>` | `<Reject｜…>` | `<已执行>` | |
| `label-length` | `<…>` | `<N>` | `<…>` | `<已执行>` | |
| `varname-format` | `<…>` | `<N>` | `<…>` | `<已执行>` | |
| `flag-domain` | `<…>` | `<N>` | `<…>` | `<已执行>` | |
| `flag-consistency` | `<…>` | `<N>` | `<…>` | `<已执行>` | |
| `null-check` | `<…>` | `<N>` | `<…>` | `<已执行>` | |
| `missing-entity` | `<…>` | `<N>` | `<…>` | `<已执行>` | |
| **未执行（T2/T3 需元数据）** | `<…>` | `<N>` | `<N/A>` | `<未执行｜外置>` | 须写明原因，不得计入覆盖率分子 |

- `executed_rules` = `<N>`；`total_rules` = `<N>`；`unexecuted_rules` = `<N>`
- 覆盖率口径：`<已执行规则数 / 总数；未执行单列，不并入分母>`（口径须写明，禁止含糊）

## 3. Data Fitness Score

| 项 | 值 |
|---|---|
| fitness_score | `<0–100｜Reject 扣 10 / Error 扣 3 / Warning 扣 1；单规则封顶 20>` |
| grade | `<A｜B / C / D>` |
| grade_label | `<A（递交就绪）｜B（小问题待清）/ C（需返工）/ D（阻断）>` |
| by_severity | `Reject=<N>｜Error=<N>｜Warning=<N>` |
| 门控判定 | `<PASS｜EXECUTION BLOCKER（Reject/Error 未清零）>` |

## 4. 分歧与覆盖缺口登记

| 编号 | 类型 | 规则 code | 说明 | 处置 |
|---|---|---|---|---|
| `<G01>` | `<未执行｜分类未命中｜市场不适用｜需外置>` | `<…>` | `<…>` | `<人工裁决｜补规则｜外置 CORE>` |

> 三条纪律：① 规则分类未命中不得静默丢弃，须登记；② 市场不适用（severity=N/A）与未执行分开统计；③ 本矩阵不替代官方验证器结论（⚠️ 官方核实）。
