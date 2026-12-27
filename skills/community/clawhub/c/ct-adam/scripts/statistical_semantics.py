#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""statistical_semantics — 临床研究统计语义标注字典（ct-base 单一真源，2026-12-08）。

来源：从 MLDE（文献核心数据提取幻灯版）的 references/statistical_conventions.md、
extraction_schema.md §3.8 吸收，由 meta-analysis 2026-12-08 首度落地后上收 ct-base
（BASE.md §16.24 总纲：跨技能可复用能力一律先落底座，禁止叶子各自维护）。

定位：**审阅元数据字典**，不是计算逻辑。字段供叶子技能把「终点层级 / 多重性 /
假设类型 / 人群口径 / P 值精度 / 不确定性」写入各自的溯源同伴文件（如 MA 的
provenance.semantic_annotations），不进计算数据列。合法值以本模块为执行真源。

域适配纪律：MLDE 面向单篇幻灯叙事，允许「从图估算」；合并计算类技能（meta-analysis
等）零猜测红线要求数值可追溯原文报告值。故 `figure_estimated` 在本字典中仅为
合法标记值，**是否拦截由消费技能自行判定**——MA 在 extraction_guard 里对其硬拦截，
幻灯类技能可放行。字典不替消费技能做策略决定。

接入方式（渐进，§16.24 _OPTIONAL_MISSING_OK）：
  - 发布时由 publish_inject 注入到消费技能 scripts/ 副本，消费方 import 复用；
  - 未携带且零引用的叶子技能静默，不产生 WARN；
  - 携带者须与本真源逐字一致（shared_sync_check._PY_STRICT）。
"""
from typing import Any, Dict, List, Union

# ---------------------------------------------------------------------------
# 语义字段合法值（执行真源）
# kind 说明：allowed=枚举；kind=float_or_nr；multi=True 表示允许多值。
# ---------------------------------------------------------------------------
SEMANTIC_FIELDS: Dict[str, Dict[str, Any]] = {
    "endpoint_tier": {
        "allowed": ["primary", "secondary", "subgroup_interaction", "post_hoc",
                    "exploratory", "unknown"],
        "desc": "效应量所属终点层级；post_hoc/exploratory 不得当预设主要终点合并",
    },
    "multiplicity": {
        "allowed": ["none", "bonferroni", "gatekeeping_hierarchical", "alpha_split",
                    "hochberg", "unknown"],
        "desc": "多重性校正策略；none 且多主要终点 → 警告 I 类错误膨胀",
    },
    "hypothesis_type": {
        "allowed": ["superiority", "non_inferiority", "equivalence", "unknown"],
        "desc": "研究假设类型；non_inferiority/equivalence 须同时给 ni_margin",
    },
    "ni_margin": {
        "kind": "float_or_nr",
        "desc": "非劣效界值 δ（原始尺度，与效应量同单位）；仅 non_inferiority 必填",
    },
    "population": {
        "allowed": ["randomized", "itt", "mitt", "per_protocol", "safety", "unknown"],
        "desc": "数值所属分析人群；跨研究不一致 → 警告口径不可比",
    },
    "p_value_precision": {
        "allowed": ["exact", "threshold", "ns", "not_reported", "unknown"],
        "desc": "P 值精度：exact > threshold(P<) > ns(未达显著) > not_reported",
    },
    "uncertainty_flags": {
        "multi": True,
        "allowed": ["not_reported", "ambiguous", "abstract_only", "figure_estimated"],
        "desc": "不确定性标记；figure_estimated 是否拦截由消费技能策略决定",
    },
    # 2026-12-25：镇痛/脱落敏感领域的方法学语义标注（源自第三方镇痛 Meta 提取表）
    "imputation_method": {
        "allowed": ["bocf", "locf", "wocf", "wlcof", "mi", "complete_case", "none", "unknown"],
        "desc": "缺失值填补方法：bocf/locf/wocf/wlcof(最差结转)/mi(多重插补)/complete_case/none",
    },
    "rescue_medication": {
        "allowed": ["yes", "no", "unknown"],
        "desc": "是否允许救援用药（镇痛试验结局解释关键协变量）",
    },
}

# ---------------------------------------------------------------------------
# 疾病领域 → 推荐基线协变量（供元回归 / 亚组字段提示）
# ---------------------------------------------------------------------------
DOMAIN_BASELINE_COVARIATES: Dict[str, List[str]] = {
    "t2dm": ["age", "sex_male_pct", "hba1c", "fpg", "bmi", "disease_duration"],
    "cardiovascular": ["age", "sex_male_pct", "lvef", "nt_probnp", "prior_mi", "prior_cabg"],
    "oncology": ["age", "sex_male_pct", "ecog_ps", "prior_lines", "pdl1_tps", "met_sites"],
    "respiratory": ["age", "sex_male_pct", "fev1_pct_pred", "exacerbation_history", "ics_laba_use"],
    "autoimmune": ["age", "sex_male_pct", "crp", "das28", "pasi"],
    "infection": ["age", "sex_male_pct", "viral_load", "cd4_count"],
    # 2026-12-25：镇痛/疼痛领域（源自第三方镇痛 Meta 提取表的基线与方法学变量）
    "analgesia": ["age", "sex_male_pct", "baseline_pain_score", "pain_scale",
                  "baseline_pain_criteria", "rescue_medication_allowed",
                  "imputation_method", "route_of_administration"],
}

DOMAIN_ALIASES: Dict[str, str] = {
    "2型糖尿病": "t2dm", "糖尿病": "t2dm", "t2dm": "t2dm", "type 2 diabetes": "t2dm",
    "心血管": "cardiovascular", "cv": "cardiovascular", "cardiovascular": "cardiovascular",
    "肿瘤": "oncology", "癌症": "oncology", "oncology": "oncology",
    "呼吸": "respiratory", "copd": "respiratory", "asthma": "respiratory", "respiratory": "respiratory",
    "自身免疫": "autoimmune", "免疫": "autoimmune", "autoimmune": "autoimmune",
    "感染": "infection", "infectious": "infection", "infection": "infection",
    "镇痛": "analgesia", "疼痛": "analgesia", "术后疼痛": "analgesia",
    "analgesia": "analgesia", "pain": "analgesia", "postoperative pain": "analgesia",
}

# ---------------------------------------------------------------------------
# 终点层级归属陷阱表（源自 MLDE statistical_conventions.md §1.2）
# 供消费技能生成人读提示；不参与自动判定。
# ---------------------------------------------------------------------------
ENDPOINT_TIER_TRAPS = [
    ("The primary endpoint was met", "primary"),
    ("Key secondary endpoint", "secondary"),
    ("P for interaction", "subgroup_interaction（交互 P，非各组 P）"),
    ("In a post-hoc analysis", "post_hoc（禁止当预设主要终点解读）"),
]

# ---------------------------------------------------------------------------
# 通用校验：合法值 + 高危组合
# 返回 (errors, warnings)；消费技能自行决定硬拦 / advisory / 忽略。
# ---------------------------------------------------------------------------
def validate_semantic_annotations(
    sem: Dict[str, Dict[str, Any]],
    multi_sep: str = r"[;,]",
) -> (List[str], List[str], Dict[str, List[str]]):
    """校验语义标注字典。

    Args:
        sem: {study: {field: value}} 语义映射。
        multi_sep: 多值字段的分隔符正则（字符串输入时拆分）。

    Returns:
        (errors, warnings, populations)
        - errors: 非法取值 / 结构错误（调用方通常硬拦）
        - warnings: 高危组合提示（post_hoc / 缺 δ / 人群不一致 / figure_estimated）
        - populations: {population: [studies]} 供调用方做跨研究口径一致性判定
    """
    import re

    errors: List[str] = []
    warnings: List[str] = []
    populations: Dict[str, List[str]] = {}

    if not isinstance(sem, dict):
        return ["semantic_annotations 必须为对象"], warnings, populations

    for study, ann in sem.items():
        if not isinstance(ann, dict):
            errors.append("semantic_annotations[%s] 必须为对象" % study)
            continue
        for field, spec in SEMANTIC_FIELDS.items():
            if field not in ann:
                continue
            val = ann[field]
            if spec.get("multi"):
                if isinstance(val, str):
                    val = [x.strip() for x in re.split(multi_sep, val) if x.strip()]
                if not isinstance(val, (list, tuple)):
                    errors.append("semantic_annotations[%s].%s 须为列表" % (study, field))
                    continue
                bad = [x for x in val if x not in spec["allowed"]]
                if bad:
                    errors.append("semantic_annotations[%s].%s 非法取值 %s（允许 %s）"
                                  % (study, field, bad, spec["allowed"]))
                continue
            if "allowed" in spec and val not in spec["allowed"]:
                errors.append("semantic_annotations[%s].%s=%r 非法（允许 %s）"
                              % (study, field, val, spec["allowed"]))

        tier = ann.get("endpoint_tier")
        if tier in ("post_hoc", "exploratory"):
            warnings.append("研究 [%s] 效应量为 %s，不得当预设主要终点解读" % (study, tier))
        hyp = ann.get("hypothesis_type")
        if hyp in ("non_inferiority", "equivalence") and str(ann.get("ni_margin", "")).strip().lower() in (
                "", "nr", "na", "nan", "none", "n/a", "not reported", "未报告"):
            warnings.append("研究 [%s] 为 %s，但未提供 ni_margin(δ)" % (study, hyp))
        flags = ann.get("uncertainty_flags") or []
        if isinstance(flags, str):
            flags = [x.strip() for x in re.split(multi_sep, flags) if x.strip()]
        if "figure_estimated" in flags:
            warnings.append("研究 [%s] 标记 figure_estimated —— 数值为图示近似，合并类技能应硬拦" % study)
        pop = ann.get("population")
        if pop and pop != "unknown":
            populations.setdefault(pop, []).append(study)

    if len(populations) > 1:
        warnings.append("人群口径跨研究不一致（%s）；合并前须确认口径可比" % "; ".join(
            "%s=%s" % (p, ",".join(v)) for p, v in populations.items()))

    return errors, warnings, populations


def domain_covariates(domain: str) -> Union[List[str], None]:
    """领域别名 → 推荐协变量列表；未知领域返回 None。"""
    key = str(domain or "").strip().lower()
    norm = DOMAIN_ALIASES.get(key)
    return DOMAIN_BASELINE_COVARIATES[norm] if norm else None
