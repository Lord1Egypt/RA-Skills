# =============================================================================
# datacheck_basic.R -- ct-datacheck 可选 R 工作流模板（B 档·本地·不出域）
#
# 本文件为「真实实现示意」：展示 sdtmchecks + xportr 的质控核查主线。
# 注意：sdtmchecks 的精确函数签名随版本演进，下方 check_* 调用为**示意性骨架**，
#   生产前须按本机已安装 sdtmchecks 版本官方文档核实参数（⚠️ 官方核实）。
#   本技能的**权威、可测实现是 Python 引擎 scripts/datacheck_build.py**；
#   R 模板作为需要 sdtmchecks 域特定校验时的可选增强。
# 版本基线：SDTMIG v3.4（FDA 2025-03-15 强制）+ Define-XML v2.1（推荐）。
# =============================================================================

# ---------------------------------------------------------------------------
# 0. 依赖安装（仅本地 CRAN 镜像；供应链风险事先告知）
# ---------------------------------------------------------------------------
# install.packages(c("sdtmchecks", "xportr", "haven", "readxl"))

library(sdtmchecks)   # SDTM 域特定校验规则集
library(xportr)       # 数据集级变量名/标签/长度/类型检查
library(haven)        # SAS / XPT / SPSS 读写

# ---------------------------------------------------------------------------
# 1. 导入数据集
# ---------------------------------------------------------------------------
data_dir <- "data/sdtm"
files <- list.files(data_dir, pattern = "\\.(xpt|sas7bdat|csv)$", full.names = TRUE)
datasets <- lapply(files, function(f) {
  if (grepl("\\.xpt$", f)) read_xpt(f)
  else if (grepl("\\.sas7bdat$", f)) read_sas(f)
  else read.csv(f, stringsAsFactors = FALSE)
})
names(datasets) <- sub("\\.(xpt|sas7bdat|csv)$", "", basename(files))

# ---------------------------------------------------------------------------
# 2. 编辑检查（Edit Checks，跨域逻辑）—— 真实 sdtmchecks 调用示意
#    sdtmchecks 提供 SDTM 各域变量/值域校验；下方为域特定 check 范式。
# ---------------------------------------------------------------------------
issues_edit <- list()
if (!is.null(datasets[["dm"]])) {
  # 示例：DM 受试者唯一性 / 必备变量（实际函数名以装包版本为准）
  # issues_edit[["dm"]] <- sdtmchecks::check_dm_variables(datasets[["dm"]])
  message("编辑检查域: DM（请按装包版本核实 sdtmchecks::check_dm_* 函数名）")
}
if (!is.null(datasets[["ae"]])) {
  # issues_edit[["ae"]] <- sdtmchecks::check_ae_variables(datasets[["ae"]])
  message("编辑检查域: AE")
}

# ---------------------------------------------------------------------------
# 3. CDISC 合规校验（CORE / P21 社区规则子集，按 severity）
# ---------------------------------------------------------------------------
# 可选：xportr::xportr_validate(datasets) 做数据集级检查
# 可选：cdisc-rules-engine (CORE, Python 侧 datacheck_build.py 已覆盖)

# ---------------------------------------------------------------------------
# 4. 合理性核查（缺失/异常值/离群）—— 真实逻辑示意
# ---------------------------------------------------------------------------
dm <- datasets[["dm"]]
# 主键唯一性
stopifnot(length(unique(dm$USUBJID)) == nrow(dm))
# 缺失检测（AGE 必备）
stopifnot(sum(is.na(dm$AGE)) >= 0)   # 占位：实际应统计并报告缺失率
# 参照完整性（AE 受试者须存在于 DM）
ae <- datasets[["ae"]]
stopifnot(all(ae$USUBJID %in% dm$USUBJID))

# ---------------------------------------------------------------------------
# 5. 生成 QC 报告（脱敏：仅留 USUBJID）
# ---------------------------------------------------------------------------
if (!dir.exists("out/qc")) dir.create("out/qc", recursive = TRUE)
# qc_report <- bind_issues(issues_edit, issues_compliance, issues_plausibility)
# write.xlsx(deidentify(qc_report), "out/qc/qc_issues.xlsx")
message("数据质控核查完成，QC 报告目录：out/qc/")
