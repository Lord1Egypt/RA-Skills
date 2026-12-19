# SAS↔R 等价目录补编（2026-11-29）

> 本文件是 `sas_r_equivalence_catalog.md` 的增量补编，不替代主目录。
> 来源：SAS2R 生态统计默认值纪律（原理提炼）+ CDISC AC/DC 方法输出规格。
> 与主目录 §2 冲突时以主目录为准，并报告冲突。

## 新增分歧条目（建议并入主目录 §2 时同步三处）

| 分歧 | SAS 行为 | R 行为 | 处理 |
|---|---|---|---|
| 箱线图分位数 | PROC BOXPLOT/UNIVARIATE PCTLDEF=5（Q1=1,Q3=5 for c(0..5,20)） | base R boxplot 用 Tukey hinges（1.5/4.5） | 显式传源四分位数/围栏/须端点/离群点；用 `graphics::bxp` 或 `geom_boxplot(stat="identity")` |
| 图形内统计重算 | 图中统计与汇总表同源 | 绘图函数可再次重算，导致图与表不一致 | 汇总表正确 ≠ 图正确；两者分别核验 |
| 围栏 vs 须端点 | 围栏是 1.5×IQR 切点，须是实际观测端点 |  naive 实现把围栏当须 | 分开计算：`inside` 的 min/max 作须 |
| 统计默认值穿透 | 源选项贯穿汇总→图形→格式化 | 每步可能回到 R 默认 | 每步显式携带定义；最后走 tlf_block_audit.R |
| 展示值 format 截断 | SAS numeric format 控制显示 | `round()`/`sprintf()` 不保留 SAS 格式 | 底层值与展示值分别核对 |

## 判据示例（验收用例，非强制实现）

无权重、`c(0,1,2,3,4,5,20)`、PCTLDEF=5、1.5×IQR：
- Q1=1, Q3=5；围栏 = -5 和 11；须 = 0 和 5；离群点 = 20
- base R hinges = 1.5 和 4.5（**不同**）
- 小样本/贴近围栏的数据才会暴露默认差异，大样本规整数据会掩盖

## 与 CDISC 方法输出块的联动

`cdisc_method_output_specs.md` 定义了 39 个方法必须输出的块。本补编的"统计默认值穿透"
决定了**块内数值是否正确**；方法输出块清单决定了**块是否出现**。两者是 TLF 核验的两个维度：
1. `tlf_block_audit.R` → 块在不在
2. `equivalence_check.R --profile strict_meta` → 数值对不对（1e-8）
3. 本补编 → 图形内的统计定义对不对
