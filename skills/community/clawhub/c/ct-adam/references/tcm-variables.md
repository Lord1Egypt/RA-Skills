# TCM 领域扩展变量参考（P2-3）

> 本文件定义 ct-adam 的中医药（TCM）领域扩展变量，命名与口径对齐
> `tcm-ct-biostatistician` 技能（SkillHub v1.0.0，中藏药临床试验生物统计编程专家），
> 便于两个技能用户互相迁移。扩展以「领域 spec」形式提供（`spec/adam_spec_tcm.yaml`），
> **零引擎改动**。

## ADSL 扩展变量

| 变量 | 标签 | 类型 | 取值/说明 | 对齐 tcm 技能 |
|---|---|---|---|---|
| SYNDTYPE | 证型 | text | 中医证候类型编码（如肝郁脾虚证） | SYNDTYPE |
| SYNDSCORE | 证候积分 | float | 证候量化积分（证候量表得分） | SYNDSCORE |
| SYNDEFF | 证候疗效 | text | CR/PR/SD/PD/NE（完全缓解/部分缓解/稳定/进展/未评估） | SYNDEFF |
| TMHIST | 藏医三因 | text | 隆/赤巴/培根病史分类（藏药试验） | TMHIST |
| FORMULACD | 复方编号 | text | 中药复方编号 | FORMULACD |

## BDS 派生说明

| PARAMCD | 标签 | 来源 | 方法 |
|---|---|---|---|
| SYNDCHG | 证候积分变化 | SYNDSCORE | 随访证候积分 − 基线证候积分 |

## 使用要点

1. **不污染核心引擎**：上述变量属于领域扩展，不影响 ADSL/BDS/OCCDS 标准推导；
   仅在研究显式采用 TCM 规格时由 `spec_drive.py` / 报告层引用。
2. **Define-XML 导出**：`define_xml.py` 会把 `adsl_extensions` 变量作为 ItemDef 纳入，
   `def:Origin` 标注 `Derived`，`Description` 取自本表标签。
3. **口径权威**：中医证候分类以《中医病证诊断疗效标准》等官方文件为准；
   凡涉及官方标准处标注 ⚠️ 官方核实（延续 ct-adam §8 合规硬规则）。
4. **onco 包对照**：肿瘤终点（ADRS/ADTTE）已由既有 `adrs_derive.py` / `adtte_derive.py` 覆盖，
   TCM 包与之并列，互不冲突。
