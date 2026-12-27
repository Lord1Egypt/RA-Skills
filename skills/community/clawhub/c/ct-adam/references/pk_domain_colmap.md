# CDISC PK 域列映射（NCA→XPT 用）

> **状态**：⚠️ **官方核实** — 下列变量取自 ADaMIG v1.1 公开约定，具体必填性/受控术语/版本以官方原文为准；本表仅用于本地确定性映射，**不得**当作法规结论。
> **用途**：`scripts/nca_to_xpt.py` 把 `t2_nca_pk.py` 的 NCA 参数结果投影为 ADPC/PP 风格的 ADaM 数据集并导出 XPT。
> **边界**：不生成 DM/EX（属上游 SDTM 层，由 ct-sdtm 负责）；不复制任何商业软件的专有 worksheet 模板。

## 1. PP（PK Parameters，BDS 风格）

每受试者 × 每 PARAMCD 一行。PARAMCD 由 NCA 参数名映射：

| NCA 键 | PARAMCD（建议） | PARAM（建议） | 单位来源 |
|---|---|---|---|
| CMAX | CMAX | Maximum Concentration | CONCU |
| TMAX | TMAX | Time of Maximum Concentration | TIMEU |
| AUCLAST | AUCLAST | Area Under Curve to Last Observation | CONCU·TIMEU |
| AUCINF_OBS | AUCINF | Area Under Curve to Infinity (Observed) | CONCU·TIMEU |
| HL_LAMBDA_Z | HL | Half-life (Terminal) | TIMEU |
| LAMBDA_Z | LAMBDAZ | Terminal Elimination Rate | 1/TIMEU |
| CL | CL | Clearance | DOSEU/TIMEU |
| CMAXD（若扩展） | CMAXD | Dose-normalized Cmax | CONCU/DOSEU |

PP 核心列（⚠️ 官方核实必填性）：`STUDYID USUBJID PARAMCD PARAM AVAL AVALU AVISIT AVISITN ADT ADY ABLFL SRCDOM SRCSEQ TRACE`

## 2. ADPC（PK Concentration，BDS 风格）

来自 `adpc_derive.py` 的 `(TIME, CONC, BLQ, NCA_READY)` 序列，逐观测一行：

| ADPC 列 | 来源 | 说明 |
|---|---|---|
| USUBJID | ADPC.USUBJID | 受试者 ID |
| PARAMCD | ADPC.PARAMCD |  analyte 参数代码 |
| AVAL | CONC（BLQ 时为 None） | 分析值 |
| ADT / ADY | NOMINAL_TIME / ACTUAL_TIME 派生 | ⚠️ 日期口径须对照 SAP |
| BLQ | ADPC.BLQ | 低于定量下限标志 |
| SRCDOM / SRCSEQ | 固定 `PC` / 源序号 | 溯源 |
| TRACE | 派生链 | ct-adam §22.3 |

## 3. 设计约束

- `dataset_name` 显式传入 `export_to_xpt()`，不从文件名推断——避免 NCA 结果文件名与域名不一致。
- v5 数据集名 ≤8 字符：`ADPC`/`PP`/`ADSL` 均合规。
- 所有输出保留 TRACE / SRCSEQ 溯源列，与 ct-adam 血缘契约一致。
- 本表不含受试者真实值，仅列名与映射规则，符合 B 档边界。
