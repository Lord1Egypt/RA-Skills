#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
llm_fallback.py -- 确定性优先 + LLM 受控兜底（K3，源自 PharmaSUG 2026 AI-278 §五）

定位（ct-update 升级项 K3）：
  ct-adam 已是**确定性 Python 引擎**（adam_build.py），全程本地、不联网、可复现。
  本模块把「何时走确定性引擎、何时才需要 LLM/专家判断」显式化为一份**边界清单**，
  并提供唯一受控入口 `request_llm_handoff()`。

核心原则（与 AI-278 §五一致）：
  「确定性优先」——第一条 vertical slice 跑通全程未调用 LLM，用的就是确定性 Generator。
  LLM 只在**确定性引擎覆盖不了**的复杂/非结构化/需外部知识的场景介入，且**必须显式
  由人工或 agent 授权**后才执行。ct-adam 是 B 档涉密技能（network: none），本模块
  **绝不发起任何外部联网调用**；`request_llm_handoff()` 只生成结构化交接请求。

纯标准库、零外部依赖（与 ct-adam B 档红线一致）。

用法：
  python scripts/llm_fallback.py --classify "从 SDTM 派生 ADSL 分析集标志"
  python scripts/llm_fallback.py --classify "根据研究者自由文本叙述定义复合终点"
  python scripts/llm_fallback.py --demo
  python scripts/llm_fallback.py --manifest
"""

import argparse
import json
import sys

SCHEMA = "ct-adam-llm-fallback-k3/1.0"

# ---------------------------------------------------------------------------
# 确定性优先边界清单（单一真源，供 classify + 文档共用）
# ---------------------------------------------------------------------------

# 确定性引擎可覆盖的任务（命中即优先走确定性路径）
DETERMINISTIC_SIGNALS = [
    "adsl", "adae", "adlb", "advs", "adrs", "adam",
    "基线", "变化", "较基线", "相对日", "ad y", "adt",
    "分析集", "安全集", "符合方案", "随机化", "完成标志",
    "严重程度", "首次发生", "治疗期", "参数化", "param",
    "访视", "导出", "xpt", "spec", "pseudocode", "伪代码",
    "规格", "映射", "derive", "baseline", "change", "analysis flag",
    "ablfl", "chg", "pchg", "paramcd", "aval", "visit",
]

# 触发 LLM/专家判断的信号（命中即路由到受控兜底，绝不自动执行）
LLM_TRIGGER_SIGNALS = [
    "novel", "bespoke", "custom", "非标准", "新终点", "自定义终点",
    "unstructured", "free-text", "自由文本", "叙述", "narrative",
    "protocol narrative", "歧义", "ambiguous", "interpret", "解释",
    "文献", "literature", "外部知识", "external", "meddra", "医学编码",
    "自然语", "natural language", "not in admig", "复合终点",
    "composite endpoint", "复杂逻辑", "inter-domain", "映射自非cdisc",
    "map from non-cdisc", "判定规则不明", "sap 未定义",
]

# 人类可读的边界清单（写进 SKILL.md / 文档，也供 self-test 校验）
DETERMINISTIC_SCOPE = [
    "从合规 SDTM 派生标准 ADSL/ADAE/ADLB/ADVS/ADRS（已知变量与推导规则）",
    "分析集划分（SAFFL/RANDFL/COMPFL/ITTFL/FASFL/PPSFL）",
    "基线选择、BASE/CHG/PCHG、ABLFL（基线标志唯一性、缺失传播、除零保护）",
    "相对研究日 ADY、分析日期 ADT、访视 AVISIT/AVISITN（确定性兜底归窗）",
    "治疗期发生 TRTEMFL、首次发生 AOCC*FL、主分析记录 ANL01FL",
    "参数化 PARAM/PARAMCD/PARAMN/AVAL/AVALC 与源列映射 colmap",
    "YAML/JSON 规格驱动的声明式派生（spec_drive --derive）",
    "伪代码中间表示导出（spec_drive --emit-pseudocode，K1）",
    "业务规则契约验收（rule_contract.py，K2）",
    "XPT（FDA 递交格式）导出（xport_export.py，纯本地）",
]

LLM_ELIGIBLE = [
    "非标准 / 研究专属推导（ADaMIG 与现有引擎均未覆盖的变量或规则）",
    "非结构化源（自由文本方案、研究者叙述、需解读为 Spec 的语料）",
    "SAP/方案口径歧义或未定义（需统计师/医学判定）",
    "需外部知识或文献交叉（官方核实、MedDRA 编码、法规更新）",
    "跨域复杂逻辑（多数据集联动、复合终点、机构专属定义）",
]


# ---------------------------------------------------------------------------
# 分类与受控入口
# ---------------------------------------------------------------------------

def classify_task(description, context=None):
    """把任务描述分类为 deterministic / llm 路由。

    返回 dict：route / confidence / reason / deterministic_hits / llm_triggers /
               boundary_ref。
    """
    d = (description or '').lower()
    triggers = [kw for kw in LLM_TRIGGER_SIGNALS if kw in d]
    det = [kw for kw in DETERMINISTIC_SIGNALS if kw in d]

    if triggers:
        route = "llm"
        confidence = "medium"
        reason = ("命中 LLM 介入信号，确定性引擎无法覆盖；须显式授权后由人工/专家或 "
                  "受控 LLM 处理：" + "、".join(triggers))
    elif det:
        route = "deterministic"
        confidence = "high"
        reason = "命中确定性引擎能力，直接路由本地引擎：" + "、".join(det)
    else:
        route = "deterministic"
        confidence = "medium"
        reason = ("未命中 LLM 触发信号，按「确定性优先」默认走本地引擎；"
                  "但因未显式命中已知能力，建议人工复核边界后再执行")

    return {
        "schema": SCHEMA,
        "route": route,
        "confidence": confidence,
        "reason": reason,
        "deterministic_hits": det,
        "llm_triggers": triggers,
        "boundary_ref": "SKILL.md §确定性优先边界清单（K3）",
        "context": context,
    }


def run_deterministic(dispatch_fn=None, **engine_kwargs):
    """默认路由：调用确定性引擎（本地、不联网）。

    真实执行由调用方注入 dispatch_fn（如 adam_build.build_*）；本函数只做路由封装，
    不发起任何网络调用。未注入时返回路由元信息（供 dry-run / 审计）。
    """
    if dispatch_fn is not None:
        return {"route": "deterministic", "executed": True,
                "engine": getattr(dispatch_fn, "__name__", "engine"),
                "kwargs": engine_kwargs,
                "result": dispatch_fn(**engine_kwargs)}
    return {"route": "deterministic", "executed": False,
            "note": "本地确定性引擎执行，不联网；未注入 dispatch_fn（dry-run）",
            "kwargs": engine_kwargs}


def request_llm_handoff(task, context=None, purpose=None):
    """受控兜底入口：生成结构化交接请求。

    ⚠️ B 档红线：本函数**不发起任何外部联网调用**，也不自动调用 LLM。它只把任务
    封装为一份交接请求，等待人工或 agent 显式授权后另行执行（例如转交 ct-advisor
    或人工统计师）。违规接线外部 endpoint 即破坏 B 档保密模型。
    """
    return {
        "schema": SCHEMA,
        "route": "llm",
        "action": "HUMAN_OR_AGENT_HANDOFF_REQUIRED",
        "task": task,
        "context": context,
        "purpose": purpose or "需 LLM/专家判断，确定性引擎无法覆盖",
        "guardrail": ("B 档红线：本入口不发起任何外部联网调用；须由人工或受信 agent "
                      "显式授权后方可执行，且涉密数据不得离域"),
        "recommended_steps": [
            "确认任务确属 LLM_ELIGIBLE 范畴（见边界清单）",
            "将需求精炼为可审核的 Spec / 业务规则契约（人审 Spec 而非代码）",
            "在合规环境由人工或受信 agent 执行，结果回写并落库",
            "若产出新推导规则，回填 pseudocode.py / rule_contracts.yaml 形成闭环",
        ],
    }


def boundary_manifest():
    """导出边界清单（供文档与 self-test 校验）。"""
    return {
        "schema": SCHEMA,
        "principle": "确定性优先：本地引擎覆盖全部已知标准推导；LLM 仅作受控兜底",
        "deterministic_scope": DETERMINISTIC_SCOPE,
        "llm_eligible": LLM_ELIGIBLE,
        "llm_triggers": LLM_TRIGGER_SIGNALS,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _demo():
    samples = [
        "从合规 SDTM 派生 ADSL 的安全集与分析集标志",
        "计算 ADLB 的基线、较基线变化 CHG 与百分比变化 PCHG",
        "根据研究者自由文本叙述定义一个新的复合终点并判定应答",
        "SAP 未定义本研究的符合方案集偏离标准，请判定 PPS 入组",
        "用 YAML 规格驱动导出 ADVS 伪代码中间表示供统计师审阅",
    ]
    for s in samples:
        print(json.dumps(classify_task(s), ensure_ascii=False, indent=2))
        print("-" * 60)


def main():
    ap = argparse.ArgumentParser(description="确定性优先 + LLM 受控兜底（K3）")
    ap.add_argument("--classify", help="对任务描述做确定性/LLM 路由分类")
    ap.add_argument("--demo", action="store_true", help="运行分类示例")
    ap.add_argument("--manifest", action="store_true", help="打印边界清单")
    args = ap.parse_args()

    if args.manifest:
        print(json.dumps(boundary_manifest(), ensure_ascii=False, indent=2))
    elif args.demo:
        _demo()
    elif args.classify:
        print(json.dumps(classify_task(args.classify), ensure_ascii=False, indent=2))
    else:
        ap.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
