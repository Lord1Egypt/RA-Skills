#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pseudocode.py -- ADaM 推导伪代码中间层（K1，源自 PharmaSUG 2026 AI-278：SDD / Pseudocode 中间层）

定位（ct-update 升级项 K1）：
  YAML/JSON spec → **Structured Pseudocode** → 确定性引擎(adam_build) → ADaM 数据集。
  本模块把 adam_build 引擎当前硬编码的推导逻辑编码为一份「结构化伪代码」中间表示：

    - 人可读、可审计、可独立于 Python/R 存在（业务/统计人员审 Spec 与 Pseudocode，
      不审代码 —— 对齐 AI-278 核心观点「人审核的是 Spec 不是代码」）；
    - 每条输出变量 = Source → Dependency → Derivation 逐步链路；
    - 含 Inputs / Parameters / Baseline 规则 / DateWindow / Missing 处理；
    - 引用 ADaMIG v1.1 作为溯源锚点（精确章节号以 ⚠️ 官方核实 标注）。

  这是 spec 与确定性引擎之间的「可审核中间表示」桥梁，也是未来 Rule Contract（K2）与
  Metadata Lineage（K4）的数据底座。

纯标准库、不联网、零外部依赖（与 ct-adam B 档红线一致）。

设计要点：
  - DERIVATION_RULES 为「单一真源（single source of truth）」：每条规则是一个 dict，
    描述一个 (dataset, variable) 的推导语义。新增变量规则只需追加一条 dict，无需改动
    引擎或 emit 逻辑。
  - 注册表为「种子版」：覆盖各域核心/概念性重要变量；未登记变量会自动降级为
    passthrough / engine-derived 占位条目，保证输出对 spec 始终完整。
  - 推导语义严格对齐 adam_build.py 当前实现（build_adsl / build_adae / _build_bds_domain /
    _select_baseline / _ady / _age_bucket），避免伪代码与引擎脱节。
"""

import json

SCHEMA = "ct-adam-pseudocode-k1/1.0"

# ---------------------------------------------------------------------------
# 规则 helper
# ---------------------------------------------------------------------------

def _rule(dataset, variable, title, kind, source_domain, inputs,
          dependencies, derivation, baseline_rule=None, date_window=None,
          missing=None, reference=None, parameters=None):
    """构造一条推导规则 dict。

    kind: passthrough | flag | derived | timing | param-mapped
    derivation: list[str] 逐步伪代码（中英文，人可读）
    """
    return {
        "dataset": dataset,
        "variable": variable,
        "title": title,
        "kind": kind,
        "source_domain": source_domain,
        "inputs": inputs,
        "dependencies": dependencies,
        "parameters": parameters or [],
        "derivation": derivation,
        "baseline_rule": baseline_rule,
        "date_window": date_window,
        "missing": missing,
        "reference": reference,
    }


def _pass(dataset, variable, title, source_domain):
    return _rule(
        dataset, variable, title, "passthrough", source_domain,
        [source_domain], [],
        ["源值原样透传，无重算 / Source value passed through unchanged"],
        reference="ADaMIG v1.1（源域→ADaM 透传变量）")


# ---------------------------------------------------------------------------
# 推导规则注册表（种子版 · 单一真源）
# ---------------------------------------------------------------------------

DERIVATION_RULES = {}


def _register(r):
    DERIVATION_RULES[(r["dataset"].upper(), r["variable"].upper())] = r


# === ADSL（受试者水平） ===
_register(_pass("ADSL", "USUBJID", "Unique Subject Identifier / 受试者唯一标识", "DM"))
_register(_pass("ADSL", "SUBJID", "Subject Identifier / 受试者编号", "DM"))
_register(_pass("ADSL", "SITEID", "Study Site Identifier / 研究中心", "DM"))
_register(_pass("ADSL", "ARM", "Planned Arm / 计划治疗臂", "DM"))
_register(_pass("ADSL", "ARMCD", "Planned Arm Code / 计划治疗臂编码", "DM"))
_register(_pass("ADSL", "AGE", "Age / 年龄", "DM"))
_register(_pass("ADSL", "SEX", "Sex / 性别", "DM"))
_register(_pass("ADSL", "RACE", "Race / 种族", "DM"))
_register(_pass("ADSL", "ETHNIC", "Ethnicity / 民族", "DM"))
_register(_pass("ADSL", "RANDDT", "Randomization Date / 随机化日期", "DM/EX"))
_register(_pass("ADSL", "TRTSDT", "First Treatment Date / 首次给药日期", "DM/EX"))
_register(_pass("ADSL", "TRTEDT", "Last Treatment Date / 末次给药日期", "DM/EX"))

_register(_rule(
    "ADSL", "AGEGR1", "Age Group / 年龄分组", "derived", "DM",
    ["AGE"], [],
    [
        "按 AGE 整数分桶 / Bucket AGE into groups:",
        "  AGE < 18        → '<18'",
        "  18 <= AGE < 65  → '18-64'",
        "  65 <= AGE < 75  → '65-74'",
        "  AGE >= 75       → '>=75'",
        "非数值/缺失      → ''（空白，不猜测）",
    ],
    reference="ADaMIG v1.1（人口学派生变量；⚠️ 官方核实：分组切点以方案 SAP 为准）"))

_register(_rule(
    "ADSL", "TRT01P", "Planned Treatment / 计划治疗组", "derived", "EX/DM",
    ["EX.TRT01P", "DM.ARM"], [],
    [
        "优先取 EX.TRT01P（实际随机/给药记录中的计划治疗组）",
        "缺失时回退 DM.ARM（ demographics 中的计划臂）",
    ],
    reference="ADaMIG v1.1 §2（ADSL 治疗组派生）"))

_register(_rule(
    "ADSL", "TRT01A", "Actual Treatment / 实际治疗组", "derived", "EX/DM",
    ["EX.TRT01A", "DM.ARM"], [],
    [
        "优先取 EX.TRT01A（实际给药记录中的实际治疗组）",
        "缺失时回退 DM.ARM",
    ],
    reference="ADaMIG v1.1 §2（ADSL 治疗组派生）"))

_register(_rule(
    "ADSL", "SAFFL", "Safety Analysis Set Flag / 安全性分析集标志", "flag", "EX",
    ["EX (受试者级给药记录)"], [],
    [
        "若受试者在 EX 中存在任意给药记录（接受过研究药物）→ 'Y'",
        "否则 → 'N'",
        "ADSL 受试者集合：默认装载源 DM 全量；SAP 规定人群口径时用 --adsl-population "
        "只保留对应标志为 'Y' 的受试者（过滤后为空则回退全量并告警）",
    ],
    date_window="⚠️ 安全集入组标准与 ADSL 装载口径均以 SAP 为准；口径写入 "
                "build_manifest.json.buildOptions",
    reference="ADaMIG v1.1（分析集标志；⚠️ 官方核实：安全集入组标准以 SAP 为准，"
              "本引擎以「有 EX 记录」近似）"))

_register(_rule(
    "ADSL", "RANDFL", "Randomization Flag / 随机化标志", "flag", "DM",
    ["DM.RANDDT"], [],
    [
        "若 DM.RANDDT 非空 → 'Y'",
        "否则 → 'N'",
    ],
    reference="ADaMIG v1.1（随机化标志）"))

_register(_rule(
    "ADSL", "COMPFL", "Completion Flag / 完成标志", "flag", "DM/EX",
    ["DM.TRTEDT", "EX.TRTEDT"], [],
    [
        "若 TRTEDT（末次给药日）非空 → 'Y'（近似「完成治疗」）",
        "否则 → 'N'",
        "⚠️ 本引擎以 TRTEDT 非空近似完成；真实完成定义须由 SAP 规定",
    ],
    reference="ADaMIG v1.1（完成/终止标志；⚠️ 官方核实具体口径）"))

_register(_rule(
    "ADSL", "ITTFL", "Intent-To-Treat Set Flag / 意向治疗分析集标志", "flag", "ADSL",
    ["SAFFL"], ["SAFFL"],
    [
        "ITTFL = SAFFL（ITT 通常以安全人群为基）",
    ],
    reference="ADaMIG v1.1（分析集标志；⚠️ 官方核实：ITT 定义以 SAP 为准）"))

_register(_rule(
    "ADSL", "FASFL", "Full Analysis Set Flag / 全分析集标志", "flag", "ADSL",
    ["SAFFL"], ["SAFFL"],
    [
        "FASFL = SAFFL（FAS 通常等同安全人群）",
    ],
    reference="ADaMIG v1.1（分析集标志；⚠️ 官方核实：FAS 定义以 SAP 为准）"))

_register(_rule(
    "ADSL", "PPSFL", "Per-Protocol Set Flag / 符合方案集标志", "flag", "ADSL",
    ["COMPFL", "SAFFL"], ["COMPFL", "SAFFL"],
    [
        "若 COMPFL == 'Y' 且 SAFFL == 'Y' → 'Y'",
        "否则 → 'N'",
    ],
    reference="ADaMIG v1.1（分析集标志；⚠️ 官方核实：PPS 偏离定义以 SAP 为准）"))


# === ADAE（OCCDS） ===
_register(_pass("ADAE", "AETERM", "Reported Term / 报告术语", "AE"))
_register(_pass("ADAE", "AEDECOD", "Dictionary-Derived Term (PT) / 编码术语", "AE"))
_register(_pass("ADAE", "AEBODSYS", "Body System / 身体系统(SOC)", "AE"))
_register(_pass("ADAE", "AESEV", "Severity / 严重程度", "AE"))
_register(_pass("ADAE", "ASEV", "Analysis Severity / 分析用严重程度", "AE"))
_register(_pass("ADAE", "AESER", "Serious Event / 严重事件", "AE"))
_register(_pass("ADAE", "AEREL", "Causality / 因果关系", "AE"))
_register(_pass("ADAE", "AEACN", "Action Taken / 采取的措施", "AE"))
_register(_pass("ADAE", "AESTDTC", "Start Date-Time Char / 起始日期原文", "AE"))
_register(_pass("ADAE", "AEENDTC", "End Date-Time Char / 结束日期原文", "AE"))

_register(_rule(
    "ADAE", "ASEVN", "Severity (Numeric) / 严重程度数值化", "derived", "AE",
    ["AESEV"], [],
    [
        "将 AESEV 数值化（供严重程度排序/取最重事件）:",
        "  MILD     → 1",
        "  MODERATE → 2",
        "  SEVERE   → 3",
        "其他/缺失 → 空白",
    ],
    reference="ADaMIG v1.1 §4（OCCDS 严重程度数值化；⚠️ 官方核实等级映射）"))

_register(_rule(
    "ADAE", "ASTDT", "Analysis Start Date / 分析用起始日期", "timing", "AE",
    ["AE.AESTDTC"], [],
    [
        "解析 AE.AESTDTC 为分析日期",
        "默认拒绝部分日期（仅年/年月），不做隐式填补 / Reject partial dates, no imputation",
        "若 SAP 规定日插补：--ae-partial-date-impute day-first → YYYY-MM 补当月 01 日，"
        "YYYY 仍留空（不猜测月份）",
    ],
    date_window="⚠️ 部分日期口径由 SAP 规定；本引擎默认留空，日插补须显式开启并置 ASTDTF='D'",
    missing="部分日期且未开启插补 → ASTDT 空白（不猜测）",
    reference="ADaMIG v1.1 §4（OCCDS 日期解析）"))

_register(_rule(
    "ADAE", "ASTDTF", "Start Date Imputation Flag / 起始日插补标志", "flag", "ADAE",
    ["ASTDT", "AE.AESTDTC"], [],
    [
        "ASTDT 由部分日期插补而来 → 'D'（日被插补）",
        "ASTDT 直接解析自完整日期或留空 → 空白",
    ],
    missing="未插补 → 空白",
    reference="ADaMIG v1.1 §4（插补须可追溯）"))

_register(_rule(
    "ADAE", "AENDT", "Analysis End Date / 分析用结束日期", "timing", "AE",
    ["AE.AEENDTC"], [],
    [
        "解析 AE.AEENDTC 为分析日期",
        "拒绝部分日期（仅年/年月），不做隐式填补",
    ],
    reference="ADaMIG v1.1 §4（OCCDS 日期解析）"))

_register(_rule(
    "ADAE", "ADY", "Analysis Relative Day / 相对研究日", "timing", "ADAE/ADSL",
    ["ASTDT/AENDT", "ADSL.TRTSDT"], [],
    [
        "以首次给药日(TRTSDT)为第 1 天，无第 0 天 / TRTSDT = day 1, no day 0:",
        "  若 日期 >= TRTSDT → (日期 - TRTSDT) + 1",
        "  若 日期 <  TRTSDT → (日期 - TRTSDT)",
        "任一日期缺失 → 空白（不猜测）",
    ],
    date_window="相对研究日以 TRTSDT 为锚，与 TRTEMFL 窗口无关"
                "（--ae-window-days 只改标志、不改 ADY）；⚠️ ASTDT 若来自部分日期插补，"
                "ADY 随之基于插补日计算（口径须由 SAP 规定）",
    missing="TRTSDT 或事件日期缺失 → ADY 空白",
    reference="ADaMIG v1.1 §4（OCCDS 相对日 ADY）"))

_register(_rule(
    "ADAE", "TRTEMFL", "Treatment-Emergent Flag / 治疗期发生事件标志", "flag", "ADAE/ADSL",
    ["ASTDT", "ADSL.TRTSDT", "ADSL.TRTEDT"], ["ASTDT"],
    [
        "若 ASTDT >= TRTSDT（起始日不早于首次给药日）→ 'Y'",
        "若 ASTDT <  TRTSDT → 'N'",
        "默认不设上限（多数 SAP 口径）；若 SAP 规定随访窗，用 --ae-window-days N 追加"
        "「ASTDT <= TRTEDT + N 天」上限，TRTEDT 缺失时不做上限判定",
        "任一日期缺失 → 空白（不猜测）",
    ],
    date_window="⚠️ 官方核实：治疗期发生窗口由 SAP 规定——默认「起始日不早于首次给药日」"
                "且无上限；随访窗（末次给药 + X 天）须用 --ae-window-days 显式开启，"
                "窗口值不得硬编码猜测",
    missing="ASTDT 或 TRTSDT 缺失 → 空白",
    reference="ADaMIG v1.1 §4（治疗期发生事件定义）"))

_register(_rule(
    "ADAE", "AOCCFL", "First Occurrence (Subject) / 受试者内首次发生标志", "flag", "ADAE",
    ["USUBJID", "ASTDT", "SEQ"], [],
    [
        "按 (USUBJID) 分组，取时序最早一条（日期优先，缺日期者按 SEQ 殿后）",
        "该首条 → AOCCFL = 'Y'，其余 ''",
    ],
    reference="ADaMIG v1.1 §4（首次发生标志，subject 级）"))

_register(_rule(
    "ADAE", "AOCCSFL", "First Occurrence (Subject×SOC) / 受试者×SOC 首次发生标志", "flag", "ADAE",
    ["USUBJID", "AEBODSYS", "ASTDT", "SEQ"], [],
    [
        "按 (USUBJID, AEBODSYS) 分组，取时序最早一条",
        "该首条 → AOCCSFL = 'Y'，其余 ''",
    ],
    reference="ADaMIG v1.1 §4（首次发生标志，subject×SOC 级）"))

_register(_rule(
    "ADAE", "AOCCPFL", "First Occurrence (Subject×PT) / 受试者×PT 首次发生标志", "flag", "ADAE",
    ["USUBJID", "AEDECOD", "ASTDT", "SEQ"], [],
    [
        "按 (USUBJID, AEDECOD) 分组，取时序最早一条",
        "该首条 → AOCCPFL = 'Y'，其余 ''",
    ],
    reference="ADaMIG v1.1 §4（首次发生标志，subject×PT 级）"))

_register(_rule(
    "ADAE", "ANL01FL", "Primary Analysis Record Flag / 主分析记录标志", "flag", "ADAE",
    ["TRTEMFL"], ["TRTEMFL"],
    [
        "若 TRTEMFL == 'Y'（治疗期发生事件）→ ANL01FL = 'Y'",
        "否则 → 空白",
    ],
    reference="ADaMIG v1.1 §4（分析记录标志；⚠️ 官方核实具体用途）"))

_register(_rule(
    "ADAE", "PARAM", "Parameter / 参数（发生数参数化）", "param-mapped", "AE/内部",
    ["常量 'Adverse Event Occurrence'"], [],
    [
        "本引擎将每条 AE 事件参数化为「不良事件是否发生」",
        "PARAM = 'Adverse Event Occurrence'（固定）",
    ],
    reference="⚠️ 官方核实：OCCDS 上 PARAM/PARAMCD/AVAL 参数化约定（本引擎按发生数"
              "参数化以支持下游统一 PARAM/AVAL 接口；若申报包要求严格 OCCDS 结构须裁剪）"))

_register(_rule(
    "ADAE", "PARAMCD", "Parameter Code / 参数编码（发生数参数化）", "param-mapped", "AE/内部",
    ["常量 'AEOCCUR'"], [],
    [
        "PARAMCD = 'AEOCCUR'（固定；每条事件 AVAL=1）",
    ],
    reference="⚠️ 官方核实：同 PARAM（OCCDS 参数化约定）"))

_register(_rule(
    "ADAE", "AVAL", "Analysis Value / 分析值（发生数）", "param-mapped", "AE/内部",
    ["常量 1"], [],
    [
        "AVAL = 1（每条 AE 事件计 1 次发生）",
    ],
    reference="⚠️ 官方核实：同 PARAM（OCCDS 参数化约定）"))

_register(_rule(
    "ADAE", "AVALC", "Analysis Value (Char) / 分析值(字符)", "param-mapped", "AE",
    ["AEDECOD"], [],
    [
        "AVALC = AEDECOD（以编码术语作为字符型分析值）",
    ],
    reference="⚠️ 官方核实：同 PARAM（OCCDS 参数化约定）"))

# ADAE 受试者级透传/回挂（OCCDS，与 ADLB/ADVS 同构但源域为 AE/ADSL）
_register(_pass("ADAE", "STUDYID", "Study Identifier / 研究标识", "AE/DM"))
_register(_pass("ADAE", "USUBJID", "Unique Subject Identifier / 受试者唯一标识", "AE"))
_register(_rule("ADAE", "TRTA", "Actual Treatment / 实际治疗组", "derived", "ADSL",
          ["ADSL.TRT01A"], [], ["回挂 ADSL.TRT01A"],
          reference="ADaMIG v1.1 §4（OCCDS 治疗组回挂）"))
_register(_rule("ADAE", "TRTP", "Planned Treatment / 计划治疗组", "derived", "ADSL",
          ["ADSL.TRT01P"], [], ["回挂 ADSL.TRT01P"],
          reference="ADaMIG v1.1 §4（OCCDS 治疗组回挂）"))
_register(_rule("ADAE", "SAFFL", "Safety Set Flag / 安全集标志", "derived", "ADSL",
          ["ADSL.SAFFL"], [], ["回挂 ADSL.SAFFL"],
          reference="ADaMIG v1.1 §4（OCCDS 回挂）"))
_register(_pass("ADAE", "SRCDOM", "Source Domain / 源域", "AE"))
_register(_pass("ADAE", "SRCSEQ", "Source Sequence / 源序列", "AE"))
_register(_rule("ADAE", "TRACE", "Derivation Trace / 推导溯源", "derived", "引擎",
          ["AETERM", "AEDECOD", "ASTDT", "AENDT", "TRTEMFL"], [],
          ["引擎生成的 JSON 推导路径元数据（U5 TRACE）"],
          reference="ADaMIG v1.1 / Define-XML（可追溯性）"))

# ADSL 受试者级透传/溯源补登
_register(_pass("ADSL", "STUDYID", "Study Identifier / 研究标识", "DM"))
_register(_rule("ADSL", "TRACE", "Derivation Trace / 推导溯源", "derived", "引擎",
          ["SAFFL", "RANDFL", "COMPFL", "ITTFL", "FASFL", "PPSFL"], [],
          ["引擎生成的 JSON 推导路径元数据（U5 TRACE）"],
          reference="ADaMIG v1.1 / Define-XML（可追溯性）"))


# === ADLB / ADVS（BDS，结构同构） ===
# 用通配 dataset 键，emit 时按数据集名解析（LB/VS 推导同构）
def _bds_rule(variable, title, kind, source_domain, inputs, dependencies,
              derivation, baseline_rule=None, date_window=None,
              missing=None, reference=None, parameters=None):
    for ds in ("ADLB", "ADVS"):
        _register(_rule(ds, variable, title, kind, source_domain, inputs,
                        dependencies, derivation, baseline_rule, date_window,
                        missing, reference, parameters))


_bds_rule("STUDYID", "Study Identifier / 研究标识", "passthrough", "LB/VS",
          ["LB/VS.STUDYID"], [], ["源值透传"], reference="ADaMIG v1.1 §3（BDS 透传）")
_bds_rule("USUBJID", "Unique Subject Identifier / 受试者唯一标识", "passthrough", "LB/VS",
          ["LB/VS.USUBJID"], [], ["源值透传"], reference="ADaMIG v1.1 §3（BDS 透传）")
_bds_rule("TRTA", "Actual Treatment / 实际治疗组", "derived", "ADSL",
          ["ADSL.TRT01A"], [], ["回挂 ADSL.TRT01A"], reference="ADaMIG v1.1 §3（BDS 治疗组回挂）")
_bds_rule("TRTP", "Planned Treatment / 计划治疗组", "derived", "ADSL",
          ["ADSL.TRT01P"], [], ["回挂 ADSL.TRT01P"], reference="ADaMIG v1.1 §3（BDS 治疗组回挂）")
_bds_rule("SAFFL", "Safety Set Flag / 安全集标志", "derived", "ADSL",
          ["ADSL.SAFFL"], [], ["回挂 ADSL.SAFFL"], reference="ADaMIG v1.1 §3（BDS 回挂）")
_bds_rule("SRCDOM", "Source Domain / 源域", "passthrough", "内部",
          ["LB / VS"], [], ["标记源域（LB 或 VS）"], reference="ADaMIG v1.1 §3（可追溯）")
_bds_rule("SRCSEQ", "Source Sequence / 源序列", "passthrough", "LB/VS",
          ["LB/VS.SEQ"], [], ["源记录序列号，缺失时按读入序补位"], reference="ADaMIG v1.1 §3（可追溯）")
_bds_rule("TRACE", "Derivation Trace / 推导溯源", "derived", "引擎",
          ["PARAMCD", "AVAL", "AVISIT", "ABLFL", "BASE", "CHG"], [],
          ["引擎生成的 JSON 推导路径元数据（U5 TRACE）"], reference="ADaMIG v1.1 / Define-XML（可追溯性）")

_bds_rule("PARAM", "Parameter / 参数", "param-mapped", "LB/VS",
          ["TEST", "UNIT"], [],
          [
              "PARAM = TEST",
              "若 UNIT 非空 → PARAM = TEST + ' (' + UNIT + ')'（带单位后缀）",
          ],
          reference="ADaMIG v1.1 §3（BDS 参数命名）")

_bds_rule("PARAMCD", "Parameter Code / 参数编码", "param-mapped", "LB/VS",
          ["TESTCD", "TEST"], [],
          [
              "PARAMCD = TESTCD（大写）",
              "TESTCD 缺失时由 PARAM 派生（≤8 位字母数字）",
              "⚠️ spec 的 params 白名单可增删 PARAMCD（规格驱动项 G/H）",
          ],
          parameters=["spec.params: 决定最终保留哪些 PARAMCD 的白名单"],
          reference="ADaMIG v1.1 §3（PARAMCD ≤8 字符字母数字）")

_bds_rule("PARAMN", "Parameter Number / 参数序号", "param-mapped", "内部",
          ["PARAMCD"], [],
          [
              "按 PARAMCD 字典序稳定编号：sorted(PARAMCD 集合) → 1,2,3,...",
              "确定性、跨运行可复现",
          ],
          reference="ADaMIG v1.1 §3（PARAMN 排序编号）")

_bds_rule("AVAL", "Analysis Value (Num) / 分析值(数值)", "param-mapped", "LB/VS",
          ["STRESN", "ORRES"], [],
          [
              "AVAL = STRESN（标准数值）",
              "STRESN 缺失时回退数值型 ORRES",
          ],
          missing="STRESN 与 ORRES 均非数值 → AVAL 空白",
          reference="ADaMIG v1.1 §3（BDS 分析值）")

_bds_rule("AVALC", "Analysis Value (Char) / 分析值(字符)", "param-mapped", "LB/VS",
          ["STRESC", "ORRES"], [],
          [
              "AVALC = STRESC（标准字符）",
              "STRESC 缺失时回退 ORRES",
          ],
          reference="ADaMIG v1.1 §3（BDS 分析值字符型）")

_bds_rule("ANRIND", "Reference Range Indicator / 参考范围指示", "passthrough", "LB/VS",
          ["NRIND"], [], ["源 NRIND 透传（如 LOW/HIGH/NORMAL/ABNORMAL）"],
          reference="ADaMIG v1.1 §3（参考范围指示；⚠️ 官方核实取值集）")

_bds_rule("ADT", "Analysis Date / 分析日期", "timing", "LB/VS",
          ["DTC"], [],
          ["解析 LB/VS.--DTC 为分析日期；拒绝部分日期，不做隐式填补"],
          reference="ADaMIG v1.1 §3（BDS 日期解析）")

_bds_rule("ADY", "Analysis Relative Day / 相对研究日", "timing", "LB/VS/ADSL",
          ["ADT", "ADSL.TRTSDT"], [],
          [
              "以首次给药日(TRTSDT)为第 1 天，无第 0 天:",
              "  若 ADT >= TRTSDT → (ADT - TRTSDT) + 1",
              "  若 ADT <  TRTSDT → (ADT - TRTSDT)",
              "任一日期缺失 → 空白",
          ],
          missing="TRTSDT 或 ADT 缺失 → ADY 空白",
          reference="ADaMIG v1.1 §3（BDS 相对日 ADY）")

_bds_rule("AVISIT", "Visit Name / 访视名称", "derived", "LB/VS/内部",
          ["VISIT", "is_base", "post"], [],
          [
              "若源含 VISIT → 透传 VISIT",
              "否则按时序派生:",
              "  基线记录      → 'Baseline'",
              "  后基线记录    → 'Visit k'（k 自增）",
              "  基线前筛查    → 'Screening'",
          ],
          date_window="⚠️ 官方核实：真实 AVISIT 须按 SAP 访视窗(visit windowing)归窗；"
                      "本派生仅为无访视列时的确定性兜底，不可直接用于申报",
          reference="ADaMIG v1.1 §3（BDS 访视命名；⚠️ 官方核实）")

_bds_rule("AVISITN", "Visit Number / 访视序号", "derived", "LB/VS/内部",
          ["VISITNUM", "is_base", "post"], [],
          [
              "若源含 VISITNUM → 透传",
              "否则: Baseline=0 / Visit k=k / Screening=-1",
          ],
          reference="ADaMIG v1.1 §3（BDS 访视序号；⚠️ 官方核实）")

_bds_rule("ABLFL", "Baseline Flag / 基线标志", "flag", "LB/VS/内部",
          ["USUBJID", "PARAMCD", "ADT", "AVAL", "BLFL"], [],
          [
              "基线记录判定见 _select_baseline（见 BASE 规则）",
              "选中记录的 ABLFL = 'Y'，其余 ''",
          ],
          baseline_rule="见 BASE 的 baseline_rule（references/baseline-extraction.md PART A §1–§4）",
          reference="ADaMIG v1.1 §3（BDS 基线标志）")

_bds_rule("BASETYPE", "Baseline Type / 基线类型", "derived", "内部",
          [], [],
          [
              "单一基线定义时留空（''）",
              "仅当多种基线定义并存时才填充",
          ],
          reference="ADaMIG v1.1 §3（BASETYPE；⚠️ 官方核实）")

_bds_rule("BASE", "Baseline Value / 基线值", "derived", "LB/VS/内部",
          ["USUBJID", "PARAMCD", "ADT", "AVAL", "BLFL"], [],
          [
              "按 (USUBJID, PARAMCD) 分组，调用 _select_baseline 选基线记录:",
              "  1) 上游显式基线标志(--BLFL/--LOBXFL=='Y')最高优先（视同 SAP 指定）",
              "  2) 否则: 首次给药日当天或之前的最后一个非缺失值（同日视为给药前）",
              "  3) 两者皆无 → 基线缺失（空白）",
              "⚠️ 严禁以给药后值替代基线",
              "选中基线值复制到该受试者 × PARAMCD 的每一条记录",
          ],
          baseline_rule="优先级: 显式基线标志 > 末次给药前非缺失值 > 缺失;"
                        "严禁以给药后值顶替（baseline-extraction.md §1 规则4）",
          missing="无合格基线记录 → BASE 空白（且 CHG/PCHG 一并空白）",
          reference="ADaMIG v1.1 §3 + references/baseline-extraction.md PART A §1–§4")

_bds_rule("BASEC", "Baseline Value (Char) / 基线值(字符)", "derived", "LB/VS/内部",
          ["BASE 记录的 AVALC"], [],
          ["取基线记录的 AVALC 作为字符型基线值；无基线 → 空白"],
          reference="ADaMIG v1.1 §3（BDS 字符型基线）")

_bds_rule("CHG", "Change from Baseline / 较基线变化", "derived", "LB/VS/内部",
          ["AVAL", "BASE"], ["BASE"],
          [
              "仅后基线记录(post-baseline)填充:",
              "  CHG = AVAL − BASE",
              "基线记录本身与基线前记录 → 空白（不填 0）",
          ],
          missing="BASE 缺失或非后基线记录 → CHG 空白",
          reference="ADaMIG v1.1 §3（BDS 变化量）")

_bds_rule("PCHG", "Percent Change from Baseline / 较基线变化百分比", "derived", "LB/VS/内部",
          ["CHG", "BASE"], ["BASE", "CHG"],
          [
              "PCHG = 100 × CHG / BASE",
              "BASE == 0 或 BASE 缺失 → 空白（除零保护）",
          ],
          missing="BASE 为 0 或缺失 → PCHG 空白（除零保护）",
          reference="ADaMIG v1.1 §3（BDS 变化百分比；baseline-extraction.md §4 除零保护）")

_bds_rule("ANL01FL", "Primary Analysis Record Flag / 主分析记录标志", "flag", "LB/VS/内部",
          ["AVAL"], [],
          [
              "若 AVAL 非缺失 → ANL01FL = 'Y'",
              "否则 → 空白",
          ],
          reference="ADaMIG v1.1 §3（BDS 分析记录标志；⚠️ 官方核实具体用途）")


# ---------------------------------------------------------------------------
# emit：从 spec 编译结构化伪代码中间表示
# ---------------------------------------------------------------------------

def _generic(variable, dataset, source_domain):
    return _rule(
        dataset, variable, variable, "engine-derived", source_domain or "引擎",
        [], [],
        ["引擎推导，但本注册表尚未登记显式规则 / Derived by engine; rule not yet "
         "registered in pseudocode registry"],
        reference="⚠️ 待补：请在 DERIVATION_RULES 登记该变量规则")


def _lookup(dataset, variable):
    return DERIVATION_RULES.get((dataset.upper(), variable.upper()))


def emit_pseudocode(spec, spec_path=None):
    """从 spec（{dataset: {fields, colmap, params}}）编译结构化伪代码中间表示。

    返回 dict：
      {
        "schema": ..., "generated_from": ..., "datasets": {
          DATASET: {
            "source_spec_fields": [...], "source_spec_colmap": {...},
            "source_spec_params": [...], "variables": [rule-or-generic, ...]
          }
        }
      }
    未登记变量自动降级为 generic 占位，保证对 spec 始终完整。
    """
    datasets = {}
    for ds, body in spec.items():
        ds_u = str(ds).strip().upper()
        body = body if isinstance(body, dict) else {}
        fields = list(body.get('fields') or [])
        colmap = body.get('colmap') or {}
        params = body.get('params') or []
        # 源域推断（用于 generic 占位）
        src = "LB/VS" if ds_u in ("ADLB", "ADVS") else (
            "AE" if ds_u == "ADAE" else ("DM/EX" if ds_u == "ADSL" else "引擎"))
        variables = []
        for v in fields:
            v_u = str(v).strip().upper()
            rule = _lookup(ds_u, v_u)
            if rule is None:
                rule = _generic(v_u, ds_u, src)
            variables.append(rule)
        datasets[ds_u] = {
            "source_spec_fields": fields,
            "source_spec_colmap": colmap,
            "source_spec_params": params,
            "variables": variables,
        }
    return {
        "schema": SCHEMA,
        "generated_from": spec_path or "<inline>",
        "note": ("本中间表示把 adam_build 引擎的推导逻辑编码为可审核伪代码；"
                 "种子注册表覆盖各域核心变量，未登记变量以 engine-derived 占位。"
                 "分析集/基线/访视窗等口径以 SAP 与 ADaMIG v1.1 官方原文为准"
                 "（⚠️ 官方核实）。"),
        "datasets": datasets,
    }


# ---------------------------------------------------------------------------
# Markdown 渲染（人读）
# ---------------------------------------------------------------------------

def render_markdown(pc):
    """把中间表示渲染为可读 Markdown（供业务/统计人员审阅）。"""
    lines = []
    lines.append("# ADaM 推导伪代码中间表示（K1 · Structured Pseudocode）")
    lines.append("")
    lines.append(f"- **schema**: `{pc['schema']}`")
    lines.append(f"- **generated_from**: `{pc['generated_from']}`")
    lines.append("")
    lines.append("> " + pc["note"])
    lines.append("")
    for ds, info in pc["datasets"].items():
        lines.append(f"## {ds}（{len(info['variables'])} 个变量）")
        lines.append("")
        for v in info["variables"]:
            lines.append(f"### {v['variable']} — {v['title']}")
            lines.append(f"- **类型 kind**: `{v['kind']}`")
            lines.append(f"- **源域 source_domain**: {v['source_domain']}")
            if v["inputs"]:
                lines.append(f"- **输入 inputs**: {', '.join(v['inputs'])}")
            if v["dependencies"]:
                lines.append(f"- **依赖 dependencies**: {', '.join(v['dependencies'])}")
            if v["parameters"]:
                lines.append(f"- **规格参数 parameters**: {', '.join(v['parameters'])}")
            if v["baseline_rule"]:
                lines.append(f"- **基线规则 baseline_rule**: {v['baseline_rule']}")
            if v["date_window"]:
                lines.append(f"- **时间窗 date_window**: {v['date_window']}")
            if v["missing"]:
                lines.append(f"- **缺失处理 missing**: {v['missing']}")
            if v["reference"]:
                lines.append(f"- **溯源 reference**: {v['reference']}")
            lines.append(f"- **推导 derivation**:")
            for step in v["derivation"]:
                lines.append(f"    - {step}")
            lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    # 自测：直接运行可打印样例（需配合 spec 文件；此处仅做结构冒烟测试）
    import sys
    if len(sys.argv) > 1:
        from spec_yaml import load_yaml_spec, parse_yaml  # noqa
        # 容错：允许直接传 yaml 路径
        try:
            import spec_drive  # noqa
            sp = spec_drive.load_spec(sys.argv[1])
            print(json.dumps(emit_pseudocode(sp, sys.argv[1]),
                             ensure_ascii=False, indent=2))
        except Exception as e:  # noqa
            print(f"[自测失败] {e}")
    else:
        print("用法: python pseudocode.py <spec.yaml|spec.json>")
