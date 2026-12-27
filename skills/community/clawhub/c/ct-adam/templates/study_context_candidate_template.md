# 研究上下文派生参数候选模板（K5 / SKILL.md §3.7、§22.23）

> 用途：人工审阅 `scripts/study_context.py --extract / --emit-spec-params` 产出的候选卡。
> 🔴 `status` 恒为 `PENDING`——本模块**只产候选**；是否采纳由人裁决（`ai_suggestion_adjudicate.py`）。
> ⚠️ `match_score` 是**检索匹配度，不是准确率/校准概率**，不得作验收阈值；必须随结果展示 `score_formula` 与免责声明。

## 候选卡

| 字段 | 内容 |
|---|---|
| 参数 ID | `<PARAM-XXX>` |
| 参数类别 | `<人群定义 / TEAE 窗 / 基线规则 / 访视窗 / 日期插补 / 治疗组 / 终点>`（七类之一） |
| 抽取值 | `<value>`（kind: `<text / duration_days / window_days>`） |
| `match_score` | `<0.0000>` — 检索匹配度，非准确率 |
| `score_formula` | `<从输出原样抄录，不得改写>` |
| `score_disclaimer` | `<从输出原样抄录；不得作为验收阈值>` |
| `status` | `PENDING`（AI/脚本产出即待裁决） |

## 证据链接（每条候选至少 1 条）

| 序号 | 文档 | 块序号 | 标题 | 标题路径 | 原文片段 |
|---|---|---|---|---|---|
| 1 | `<doc>` | `<block_idx>` | `<heading>` | `<heading_path>` | `<snippet>` |

> 无证据链接的候选不得进入裁决；原文片段须可在源文档中定位（doc + 标题路径 + snippet 三元组）。

## 人工裁决栏（人填，AI 禁填）

| 项 | 内容 |
|---|---|
| 裁决 | `<APPROVED / REJECTED / REOPENED>` |
| 裁决人 | `<adjudicator id>` |
| 时间 | `<YYYY-MM-DDTHH:MM:SS+08:00>` |
| 依据 | `<SAP §x / 方案 §x；无引用标 ⚠️ 官方核实>` |
| 备注 | `<采纳后写入哪份 spec 的哪个 params 字段>` |

## 校验入口

```bash
python scripts/study_context.py --docs <protocol.md> <sap.md> --emit-index --out out/study_index.md
python scripts/study_context.py --docs <protocol.md> <sap.md> --extract --out out/study_context.md
python scripts/study_context.py --docs <protocol.md> <sap.md> --emit-spec-params --out out/spec_candidates.json
```
