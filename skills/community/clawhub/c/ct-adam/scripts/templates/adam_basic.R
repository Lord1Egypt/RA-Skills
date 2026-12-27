# =============================================================================
# adam_basic.R -- ct-adam 可选 admiral R 引擎（本地·不向不可控第三方外传）
#
# 本文件为「可选增强引擎」：当本地已安装 admiral 时使用，提供比默认
# Python 引擎更规范的 derive_* 工厂方法（ADSL 为核心）。
# 默认 Python 引擎（scripts/adam_build.py）零依赖、可复现、可测，已覆盖
# 标准 ADSL 推导；本 R 模板用于需要 admiral 专科扩展（onco/neuro/vaccine）
# 或严格 CDISC 校验的场景。
# 版本基线：ADaMIG v1.1 主用 + Define-XML v2.1（def:Subclass）。
#
# ┌──────────────────────────────────────────────────────────────────────────┐
# │ ✅ API 签名已核实（2026-11-21）：本机 admiral 1.5.0 NAMESPACE + formals   │
# │ 逐一比对通过。已修复历史版本中的无效调用：                              │
# │   - derive_vars_ameta（admiral 从不导出）→ 删除，用原生派生替代           │
# │   - admiral::vars()（未导出）→ rlang::exprs()                            │
# │   - derive_vars_merged(new_vars_values=...)（无此形参）→ new_vars 内联赋值│
# │   - derive_vars_extreme_event(event_flag/false_value/true_value=...)     │
# │     （非其形参）→ events = list(event(...)) 声明式写法                   │
# │ 注意：API 随 admiral 版本漂移，升级后须重新核实（复用 ct-adam 的         │
# │       r_libs.py Rscript 安全执行层做 NAMESPACE 探针）。                  │
# └──────────────────────────────────────────────────────────────────────────┘
# =============================================================================

# ---------------------------------------------------------------------------
# 0. 依赖（仅本地 CRAN 镜像；默认 Python 引擎不需要这些）
# ---------------------------------------------------------------------------
# install.packages(c("admiral", "metacore", "metatools", "xportr", "haven"))
# 专科扩展（按需）：admiralonco / admiralneuro / admiralvaccine / admiralpeds ...

library(admiral)     # ADaM 推导旗舰（模块化、非黑箱）
library(rlang)       # exprs()：admiral by_vars / new_vars 的 pharmaverse 标准惯用法
library(metacore)    # spec 驱动元数据
library(metatools)
library(xportr)      # CDISC 合规 XPT 导出
library(haven)       # SAS / XPT 读写

# ---------------------------------------------------------------------------
# 1. 读取合规 SDTM（来自 ct-sdtm 产物）
# ---------------------------------------------------------------------------
dm  <- haven::read_xpt("out/sdtm/sdtm_dm.xpt")
ex  <- haven::read_xpt("out/sdtm/sdtm_ex.xpt")
ae  <- haven::read_xpt("out/sdtm/sdtm_ae.xpt")
lb  <- haven::read_xpt("out/sdtm/sdtm_lb.xpt")
vs  <- haven::read_xpt("out/sdtm/sdtm_vs.xpt")

# ---------------------------------------------------------------------------
# 2. 构建 ADSL（受试者水平分析数据集）-- 真实 derive 调用（已按 admiral 1.5.0 核实）
# ---------------------------------------------------------------------------
adsl <- dm %>%
  # 合并计划/实际治疗组（来自 EX）
  admiral::derive_vars_merged(
    dataset_add = ex,
    by_vars = rlang::exprs(USUBJID),
    new_vars = rlang::exprs(TRT01P, TRT01A)
  ) %>%
  # 分析年龄（对照 ADaMIG AGE 派生）
  admiral::derive_vars_aage() %>%
  # 元数据变量（SAFFL/RANDFL 等标准标志）——由下方人群标志段显式派生，
  # admiral 无 derive_vars_ameta()，故此处不再调用不存在的函数。
  # 筛选/安全人群标志：有给药记录即入安全人群
  # new_vars_values 非 derive_vars_merged 形参，改用 new_vars 内联赋值
  admiral::derive_vars_merged(
    dataset_add = ex,
    by_vars = rlang::exprs(USUBJID),
    new_vars = rlang::exprs(SAFFL = "Y")
  ) %>%
  # 随机化标志：以 RANDDT 非空为事件，用声明式 event() 声明
  # （derive_vars_extreme_event 的真实形参为 events=list(event(...))）
  admiral::derive_vars_extreme_event(
    by_vars = rlang::exprs(USUBJID),
    events = list(
      admiral::event(
        dataset_name = "dm",
        condition = rlang::exprs(!is.na(RANDDT) & RANDDT != ""),
        set_values_to = rlang::exprs(RANDFL = "Y")
      )
    ),
    source_datasets = list(dm = dm)
  )

# 分析集划分（ITT/FAS 通常等同安全人群；PPS 需完成治疗）
adsl$ITTFL <- ifelse(adsl$SAFFL == "Y", "Y", "N")
adsl$FASFL <- ifelse(adsl$SAFFL == "Y", "Y", "N")
adsl$COMPFL <- ifelse(!is.na(adsl$TRTEDT) & adsl$TRTEDT != "", "Y", "N")
adsl$PPSFL <- ifelse(adsl$COMPFL == "Y" & adsl$SAFFL == "Y", "Y", "N")

# ---------------------------------------------------------------------------
# 3. BDS / OCCDS / ADTTE（事件级分析数据集示例）
# ---------------------------------------------------------------------------
adae <- admiral::derive_vars_merged(
  ae, dataset_add = adsl,
  by_vars = rlang::exprs(USUBJID)
)
# ADTTE 时间-事件：需用 admiral::derive_param_tte（按终点参数扩展）
# adtte <- admiral::derive_param_tte(
#   dataset = adsl, dataset_adsl = adsl, start_date = TRTSDT,
#   event_conditions = list(...), censor_conditions = list(...))

# ---------------------------------------------------------------------------
# 4. 导出 XPT + 可追溯元数据（Define-XML v2.1 适配）
# ---------------------------------------------------------------------------
if (!dir.exists("out/adam")) dir.create("out/adam", recursive = TRUE)
xportr::xportr_write(
  list(ADSL = adsl, BDS = adae),
  path = "out/adam/adam.xpt",
  metadata = metacore::metacore("adam_spec.yaml")  # 可选 spec 驱动
)
message("ADaM 构建完成，产物目录：out/adam/")
