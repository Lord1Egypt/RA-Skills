# SAS→R 翻译规则补充：基于 sas2r-agent 基准的实证分析

> 来源：2026-11-28 对 `tomasantony/sas2r-agent` + `sas2r-benchmark` 两个竞品仓库的回测分析。
> 数据支撑：1502 份带成败标签的 script.R + compare.json；100 个 SAS 程序；77 个可比 dataset 样本。
> 本文件是 `sas_r_equivalence_catalog.md` §2 与 SKILL.md §6 的补充，不替代原表。

## 1. 竞品 18 条 SYSTEM 规则与 ct-sas2r 覆盖度对照

竞品 `agent/prompts.py` 的 SYSTEM 常量有 18 条规则。逐条映射到 ct-sas2r：

| # | 竞品规则 | ct-sas2r 覆盖 | 缺口/处理 |
|---|---|---|---|
| 1 | 单一 ```r 代码块输出 | 不适用（LLM 方言契约已有 schema） | — |
| 2 | Rscript 非交互运行 | 部分（allowlist 有 r_runtime） | 可补：禁止 install.packages/交互输入的 preflight 检查 |
| 3 | 限定可用包 | ✅ allowlist.json required/optional/ecosystem | — |
| 4 | .xpt/.sas7bdat 用 haven 读取 | ✅ dataset_validator.R Tier 0 | — |
| 5 | 输出到 OUT_DIR | 部分 | 可补：输出契约校验（每个 expected artifact 是否有对应文件） |
| 6 | SAS 语义：字符序排序、MEANS/FREQ 默认、half-away 舍入、缺失排序 | ✅ 舍入/缺失/排序已在 §6 | — |
| 7 | 严格单格式日期解析（禁 tryFormats/multi-order） | ⚠️ 日期原点已覆盖，单格式解析未显式 | **补入 §2** |
| 8 | PROC IMPORT 每列一个 informat（GUESSINGROWS） | ❌ 未覆盖 | **补入 §2** |
| 9 | 上游 SDTM/ADaM 缺失时按 CDISC 定义派生 | 部分（U8 分域编排可派生） | 可补：显式规则条目 |
| 10 | Join hygiene：合并前删除非键重复列 | ❌ 未覆盖 | **补入 §2** |
| 11 | 表格须含 PROC 默认打印的每个块 | ❌ 未覆盖 | **补入 §2**（text 失败 733 次的主因） |
| 12 | PROC FREQ CHISQ 全套统计量及公式 | ❌ 未覆盖 | **补入 §2** |
| 13 | PROC LIFETEST 细节（受限均值 SE 的 m/(m-1)、完整协方差矩阵） | 部分（生存 ties 已覆盖） | **补入 §2** |
| 14 | title/footnote 逐字复制 | ❌ 未覆盖 | 可补：TLF artifact audit 的文本检查 |
| 15 | PICTURE 格式截断（除非 ROUND）；w.d 半 away 舍入 | ⚠️ 舍入已覆盖，PICTURE 截断未覆盖 | **补入 §2** |
| 16 | PROC SUMMARY/MEANS CLASS 无 NWAY 的全部 _TYPE_ 组合 | ❌ 未覆盖 | **补入 §2** |
| 17 | 中间步骤贴近 SAS 结构 | 不适用（工程约定） | — |
| 18 | 控制台不打印全量数据 | 不适用（工程约定） | — |

## 2. 应补入等价目录的具体规则（带实证依据）

以下规则的必要性由回测数据支撑，不是纯理论：

### 2.1 研究日数 STDY/ENDY 推导（高频出错列）
回测统计 dataset mismatch 的 `worst_columns`：AESTDY/AEENDY 各 15 次、TRSTDY 14 次、DSSTDY/LBSTDY/RSSTDY 各 9 次。
SAS 的研究日数是 `date - RFSTDTC + 1`（首日=1，治疗前为负），R 侧 `as.integer(date - ref)` 差 1 是常见错误。
- 规则：`STDY = as.integer(date - ref) + ifelse(date >= ref, 1, 0)`；ENDY 同理
- 关联变量：AESTDY/AEENDY/TRSTDY/DSSTDY/LBSTDY/ADT 等所有 `*DY`

### 2.2 AVALC 字符结果缺失映射（缺失 20 次）
`AVALC` 是 dataset mismatch 中缺失次数最多的列（20 次）。SAS 的 `AVALC` 缺失可能是 `.`、空串或特定标签（如 "NOT EVALUABLE"），R 侧需保留原语义。
- 规则：字符型缺失不得统一转 NA，按 SAS 格式定义区分 `.`/` `/`NA`

### 2.3 PROC 默认打印块（text 失败 733 次的主因）
text artifact 失败远多于 dataset/figure：1433 次 text 检查中 733 次失败。样例缺失数字多为统计量（如 `0.3598 6.3899`）——即 PROC 默认打印块没生成。
- 规则：翻译必须包含 PROC 默认输出的所有块（MEANS/UNIVARIATE 的默认统计量集、FREQ 的各表、LIFETEST 的乘积极限表），不能只写 headline

### 2.4 PROC FREQ CHISQ 全套统计量
竞品 v3 prompt 用 5 个程序（P009/P036/P040/P045/P053）验证了这条规则的价值。
- 规则：每个 two-way 表（含每个 BY 组、第三变量每层、overall）都打印 `Statistics for Table of A by B`，含 9 个统计量（Chi-Square / Likelihood Ratio / Continuity Adj / Mantel-Haenszel / Phi / Contingency / Cramer's V）及其公式，4 位小数，`Prob <.0001` 格式

### 2.5 PROC LIFETEST 受限均值 SE
- 规则：`SE = sqrt(m/(m-1) * sum_i A_i^2 * d_i / (n_i*(n_i-d_i)))`，其中 m = 事件数、A_i = 从 t_i 到最后事件时间的曲线下面积；遗漏 `m/(m-1)` 因子是常见错误

### 2.6 PROC IMPORT 每列单一 informat
- 规则：按 GUESSINGROWS 扫描全列后决定唯一日期顺序，所有行用同一格式解析；不得逐行选择

### 2.7 PICTURE 格式截断
- 规则：`picture pct "009.9)"` 对 13.095 得 `(13.0)`（截断非四舍五入），实现为 `floor(x*10)/10`；`put(13.095,5.1)` 才是 `13.1`

### 2.8 CLASS marginals（无 NWAY）
- 规则：`PROC SUMMARY/MEANS with CLASS` 且无 `NWAY` 时，输出所有 `_TYPE_` 组合（detail + 各边际 + 总计），需校验单元格之和等于边际

### 2.9 严格单格式日期解析
- 规则：每列用 ONE 显式 `as.Date(x, format=...)`；禁用 `tryFormats` 和多顺序 lubridate 解析器（`%Y/%m/%d` 会吞掉 dd/mm/yyyy）

### 2.10 Join hygiene
- 规则：合并前删除/重命名两表共有的非键列；合并后用 `stopifnot()` 校验过滤列存在；SAS 会填充而 R 得 0 行的过滤是 join bug

## 3. 已覆盖无需补充的竞品规则

以下 11 类已在 SKILL.md §6 / `divergences.yml`（11 条）中：舍入、生存 ties、缺失值、日期原点、收敛/自由度、SS 类型、MMRM 协方差、随机数种子、缺失排序位置、百分位数算法、非参校正。

竞品规则 6（SAS 字符序排序、half-away 舍入）已由本技能覆盖，且本技能的 11 类分歧覆盖面比竞品更广（竞品无 SS 类型/MMRM/随机种子等非翻译类规则）。

## 4. 与 ct-sas2r 现有验证体系的关系

- 本文件补充的是**翻译规则层**（生成正确的 R），不替代**验证层**（equivalence_check.R / macro_scan.R）。
- 补入后的使用方式：U3（分歧对齐）查本表新增条目；U7（平行运行）的 `equivalence_check.R` 仍按容量判据执行。
- 与 provenance_chain.R 的关系：每条按本表修正的翻译，应在 provenance 记录里标注 `rule_id`（如 `STDY_002`），便于统计规则有效性。
