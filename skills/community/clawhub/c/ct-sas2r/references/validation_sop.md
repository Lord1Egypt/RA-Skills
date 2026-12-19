# 验证 SOP（Validation SOP for Open-Source R）

> 开源 R 包**不自带 GxP 验证**。本文件定义把"验证责任从 SAS 厂商转移到贵司"的操作：IQ/OQ/PQ、环境锁版、双重编程、主流校验工具 交叉核对。配套 sas_r_equivalence_catalog.md、conversion_contract.md。

---

## 1. 责任转移说明
使用开源 R 生态后，验证职责从 SAS 厂商转移到贵司：需自证包正确、环境可复现、结果等价。监管（FDA/EMA）看的是数据完整性、可追溯、可复现、符合 CDISC，而非软件品牌。

## 2. 环境固化（可复现性）
- **renv 锁版**：每次分析用 `renv::snapshot()` 生成 `renv.lock`，固定每个包版本；几年后凭 lock 重装可复现。
- **容器化**：`Docker` / `renv` + 固定基础镜像，固化 R 版本与系统库。
- **留痕**：每次运行记录 `sessionInfo()`（包版本、R 版本、平台），随交付物归档。

## 3. IQ / OQ / PQ
- **IQ（安装确认）**：从锁定来源安装，核对 `renv.lock` 版本与哈希；确认包来源可信（CRAN/ Posit Package Manager / R Universe）。
- **OQ（运行确认）**：跑包自带测试套件（`R CMD check` / `testthat`）通过；用 `riskmetric` 评估包风险（维护活跃度、测试覆盖、漏洞）；与已知好值（golden test）比对。
- **PQ（性能确认）**：在冻结数据上跑端到端流程，输出与基线一致；记录本次 `sessionInfo()`。

## 4. 双重编程（Double Programming）
- 同一分析由两人独立实现 R 版本（或一为翻译、一为独立重算），用 `ct-r-backend/lib/equivalence_check.R` 比对，产出"差异归因报告"。
- 逐项标注：等价 / 预期分歧（已在 SAP 登记选项）/ 需复核。
- **极简双编程模板（源码来源 Basil-stats/cdisc-clinical-trial-pipeline `qc_compare.R`）**：比对前先 `clean()` 归一化——剥离除 class 外所有 attributes、字符 NA→空串——再 `diffdf(clean(sas), clean(r), keys=..., tolerance=1e-8)`。三域 keys：ADSL=`USUBJID`、ADAE=`USUBJID+AESEQ`、ADTTE=`USUBJID+PARAMCD`。这是 `equivalence_check.R` compare_profile（attrs_cosmetic/na_tags）的极简独立实现，适合快速手算核对与新人培训；正式交付仍以 `equivalence_check.R` 的证据链为准。

## 5. 主流校验工具 交叉核对
- XPT + Define-XML 经 `ct-r-backend/lib/xpt_define_crosscheck.R` 做结构预检（主流校验工具 前 sanity gate）。
- 正式用 主流校验工具 校验（注意 Dataset-JSON v1.1 部分版本软件未支持，Pilot 5 即用 XPT 兜底）。
- 受控术语须符合 CDISC CT。

## 6. SOP 文档模板（建议归档项）
- 验证计划（范围、包清单、golden test 数据集）。
- IQ/OQ/PQ 记录（版本、测试输出、`sessionInfo()`）。
- 双重编程差异归因报告。
- 主流校验工具 校验报告。
- 风险登记（包风险、分歧项、残余风险）。
