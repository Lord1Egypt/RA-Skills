#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
derivation_rule_template.py — ct-adam 推导规则模板（DERIVATION_RULES 新增条目）

用途：向 scripts/pseudocode.py 的 DERIVATION_RULES 注册表新增一条 (dataset, variable) 推导规则时套用。
真源：scripts/pseudocode.py::_rule / DERIVATION_RULES（K1 结构化伪代码中间层）
配套 SOP：ct-base/references/specs/CT-ct-adam-证据生成实施SOP_2026-12-04.md §2 / §7

纪律：
  - 推导语义必须与 scripts/adam_build.py 当前实现严格一致（避免伪代码与引擎脱节）；
  - 精确章节号未核实处标 ⚠️ 官方核实，不编造引用；
  - 新增规则只登记不改既有条目；改引擎须用户授权并重跑 tests/run_sop_poc.py。

kind 取值：passthrough | flag | derived | timing | param-mapped
"""

# ---------------------------------------------------------------------------
# 模板函数：复制本函数的返回值结构到 DERIVATION_RULES（键为 (dataset, variable)）
# ---------------------------------------------------------------------------
def template_rule():
    """复制以下 _rule(...) 调用，替换 <...> 占位符。"""
    return {
        "dataset": "<ADSL|ADAE|ADLB|ADVS|ADTTE>",   # 目标 ADaM 数据集
        "variable": "<VARNAME>",                    # 目标输出变量名
        "title": "<一句话规则标题>",
        "kind": "<passthrough|flag|derived|timing|param-mapped>",
        "source_domain": "<dm|ex|ae|lb|vs|dm,ex>",  # 源 SDTM 域（可多域逗号分隔）
        "inputs": ["<SOURCE_VAR1>", "<SOURCE_VAR2>"],          # 直接输入列
        "dependencies": ["<UPSTREAM_VAR1>", "<UPSTREAM_VAR2>"],  # 依赖的上游派生变量
        "parameters": [                              # 可为空列表；阈值/切点/窗口参数
            {"name": "<PARAM>", "value": "<VALUE>", "note": "<口径说明>"}
        ],
        "derivation": [                              # 逐步伪代码（中英文，人可读）
            "STEP1: <从源列取值 / 过滤条件>",
            "STEP2: <派生/判定逻辑，含无值时的缺失处理>",
            "STEP3: <输出赋值>",
        ],
        "baseline_rule": "<如涉及基线：给药前末次 / VISIT1 / DTYPE，写清 SAP 口径；否则 None>",
        "date_window": "<如涉及时间窗：TRTSDT±N / 治疗期定义；否则 None>",
        "missing": "<缺失传播规则：源缺失→输出空；数值/字符差异写明>",
        "reference": "ADaMIG v1.1 §<章节>（⚠️ 官方核实：精确条款以 ADaMIG 原文为准）",
    }


# ---------------------------------------------------------------------------
# 已落地示例（ADSL.AGEGR1，摘自 pseudocode.py；供对照，勿重复登记）
# ---------------------------------------------------------------------------
EXAMPLE_AGEGR1 = {
    "dataset": "ADSL",
    "variable": "AGEGR1",
    "title": "年龄分组（ADaMIG 推荐切点）",
    "kind": "derived",
    "source_domain": "dm",
    "inputs": ["AGE"],
    "dependencies": [],
    "parameters": [
        {"name": "cutpoints", "value": "<18|18-64|65-74|>=75", "note": "ADaMIG 推荐；SAP 切点可能不同，⚠️ 官方核实"}
    ],
    "derivation": [
        "AGE 非数值→空",
        "AGE<18→'<18'；18-64→'18-64'；65-74→'65-74'；>=75→'>=75'",
    ],
    "baseline_rule": None,
    "date_window": None,
    "missing": "年龄缺失或非法→输出空",
    "reference": "ADaMIG v1.1（⚠️ 官方核实：分组切点以 SAP 为准）",
}

if __name__ == "__main__":
    # 自检：模板结构字段齐全（不实际注册，不触碰生产注册表）
    required = {"dataset", "variable", "title", "kind", "source_domain", "inputs",
                "dependencies", "parameters", "derivation", "baseline_rule",
                "date_window", "missing", "reference"}
    sample = template_rule()
    missing = required - set(sample)
    assert not missing, "模板字段缺失: %s" % sorted(missing)
    print("[模板自检] 字段齐全 %d 项；示例字段 %d 项" % (len(required), len(EXAMPLE_AGEGR1)))
