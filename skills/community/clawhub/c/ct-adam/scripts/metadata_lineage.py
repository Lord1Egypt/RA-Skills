#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
metadata_lineage.py -- ADaM 元数据血缘 + 变更影响传播（K4，源自 PharmaSUG 2026 AI-278 §八）

定位（ct-update 升级项 K4，合并原 [D] 可追溯性元数据 P2 → 升 P1）：
  ct-adam 此前只有引擎输出的运行时可追溯 `TRACE` 列（[D] 可追溯性元数据的起点），
  缺少「变量级血缘图 + 变更影响传播」这一可计算、可查询的层。本模块补齐：

  1) 从 pseudocode.py 的 DERIVATION_RULES（单一真源）构建**有向依赖图**：
       - SDTM 源列   → ADaM 变量（派生来源）
       - ADaM 变量   → ADaM 变量（内部依赖）
       - ADaM 变量   → TFL（下游消费，见 ADAM_TFL_CONSUMERS）
  2) 两类查询：
       - 上游血缘 upstream：某 ADaM 变量由哪些 SDTM 源列 / 中间 ADaM 变量推导
         （对应 [D] 可追溯性元数据，可对接引擎输出的 TRACE 列）。
       - 变更影响 impact：若某 SDTM 源列 / ADaM 变量 / 数据集发生变更，
         哪些 ADaM 变量（及下游 TFL）会受影响（传递闭包）。

  ── P2-2（本轮优化新增）── 变量节点挂接 Pinnacle 21 ADaM 规则索引：
       - 每个 ADaM 变量节点附带 `p21_rules`（域级适用规则 code 列表）与
         `p21_var_rules`（规则 message 文本显式出现该变量名的精确子集）。
       - 规则来源为 references/rule_registry.json（P2-1 生成；只读快照），
         缺失时回退到 references/pinnacle21_validation_rules/ADaM.json。
       - 域级匹配：数据集 → 适用 scope token（ADSL→ADSL；ADAE→ADAE；
         ADLB/ADVS/ADRS→BDS/MDBDS；全部 → ALL）。变量级匹配为 message 文本
         启发式（命中变量名），仅供溯源参考，**非 P21 官方变量级声明**。

  与 [D] 的关系：TRACE 列是「运行时逐行溯源」；本血缘图是「静态、可计算的变量级
  依赖网络」，二者互补——TRACE 回答「这一行怎么来的」，本图回答「改 X 会影响谁」。

  纯标准库（可选 PyYAML 仅用于读取 spec 解析 colmap 别名）；不联网、零外部依赖
  （与 ct-adam B 档红线一致）。
"""

import os
import sys
import json
import re
import argparse
import hashlib
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import pseudocode as P  # DERIVATION_RULES 单一真源

SCHEMA = "ct-adam-lineage-k4/1.1"  # P2-2: 升级 1.0 → 1.1（新增 p21 规则索引）

# ---------------------------------------------------------------------------
# 域与变量索引
# ---------------------------------------------------------------------------

SDTM_DOMAINS = {"DM", "EX", "AE", "LB", "VS", "RS", "CM", "MH", "DS", "EG"}
ADAM_DATASETS = {"ADSL", "ADAE", "ADLB", "ADVS", "ADRS"}

# 常见 SDTM 列名（用于把裸 token 解析为 SDTM 源列；不在其中的裸 token 一律跳过，
# 避免常量/中文描述产生噪声边）。
SDTM_COLUMNS = {
    "AGE", "AGES", "SEX", "RACE", "ETHNIC", "ARM", "ARMCD", "RANDDT", "TRTSDT",
    "TRTEDT", "TRT01P", "TRT01A", "USUBJID", "SUBJID", "SITEID", "STUDYID",
    "AEDECOD", "AEBODSYS", "AESEV", "AESER", "AEREL", "AEACN", "AESTDTC",
    "AEENDTC", "AETERM", "STRESN", "STRESC", "ORRES", "NRIND", "VISIT",
    "VISITNUM", "DTC", "SEQ", "BLFL", "LOBXFL", "TRT", "DOSE", "STDTC",
}

# ADaM 变量 → 所在数据集列表（由注册表构建）
ADAM_VAR_INDEX = {}
for (_ds, _v) in P.DERIVATION_RULES:
    ADAM_VAR_INDEX.setdefault(_v, []).append(_ds)

# 下游 TFL 消费映射（概念性、可编辑；对接 ct-tlf）。使变更影响可一路追到 TFL。
# 键为 "ADAM:<ds>.<var>"，值为 TFL 标识列表。
ADAM_TFL_CONSUMERS = {
    "ADAM:ADVS.AVAL": ["TFL:疗效-均值变化(EFF-01)", "TFL:应答率(EFF-02)"],
    "ADAM:ADLB.AVAL": ["TFL:实验室-均值变化(LAB-01)", "TFL:实验室-异常值(LAB-02)"],
    "ADAM:ADLB.CHG": ["TFL:实验室-较基线变化(LAB-03)"],
    "ADAM:ADLB.PCHG": ["TFL:实验室-较基线变化%(LAB-04)"],
    "ADAM:ADLB.BASE": ["TFL:实验室-基线值(LAB-05)"],
    "ADAM:ADSL.SAFFL": ["TFL:安全性人群汇总(SAF-01)"],
    "ADAM:ADSL.ITTFL": ["TFL:ITT人群汇总(ANA-01)"],
    "ADAM:ADSL.FASFL": ["TFL:FAS人群汇总(ANA-02)"],
    "ADAM:ADSL.PPSFL": ["TFL:PPS人群汇总(ANA-03)"],
    "ADAM:ADAE.AVAL": ["TFL:不良事件发生率(AE-01)"],
    "ADAM:ADAE.AOCCFL": ["TFL:不良事件首发(AE-02)"],
}

# ── 外置 TFL 消费清单（跨技能血缘契约 v1.0）──────────────────────────────────
# 上面 11 条是**静态回退**（凭经验写死，与 ct-tlf 实际产出脱节）。契约要求由
# ct-tlf 的 `tlf_lineage.py --ard` 从 ARD 产物反推真实消费关系，此处加载后覆盖。
# 详见 ct-base/references/lineage_contract.md。
_EXTERNAL_TFL_CONSUMERS = None
_TFL_SOURCE = "builtin"
_SAFE_PATH_RE = re.compile(r'^[A-Za-z0-9_./:\\$\-~]+$')


def load_external_tfl_consumers(path, strict=True):
    """加载 ct-tlf 产出的 lineage bundle，返回 {ADAM 节点: [TFL 节点]}。

    strict=True 时 schema 不符即报错；False 宽容解析（仅告警）。
    """
    global _EXTERNAL_TFL_CONSUMERS, _TFL_SOURCE
    if not _SAFE_PATH_RE.match(path):
        raise ValueError("unsafe path: %s" % path)
    with open(path, 'r', encoding='utf-8') as fh:
        bundle = json.load(fh)
    schema = bundle.get('schema')
    if schema != 'ct-lineage-bundle/1.0':
        msg = "bundle schema 不符：期望 ct-lineage-bundle/1.0，实际 %r" % schema
        if strict:
            raise ValueError(msg)
        print("[警告] " + msg)
    mapping = {}
    for e in bundle.get('edges', []):
        src, dst = e.get('src'), e.get('dst')
        if not src or not dst:
            continue
        if src.startswith('ADAM:') and dst.startswith('TFL:'):
            mapping.setdefault(src, [])
            if dst not in mapping[src]:
                mapping[src].append(dst)
    _EXTERNAL_TFL_CONSUMERS = mapping
    _TFL_SOURCE = "%s (%s)" % (bundle.get('producer', 'unknown'), os.path.basename(path))
    return mapping


def active_tfl_consumers():
    """当前生效的 TFL 消费映射：外置优先，否则回退内置静态表。"""
    return _EXTERNAL_TFL_CONSUMERS if _EXTERNAL_TFL_CONSUMERS else ADAM_TFL_CONSUMERS

_TOKEN_RE = re.compile(r'[A-Z][A-Z0-9]*(?:\.[A-Z][A-Z0-9]*)*')


def _resolve_sdtm_domain(source_domain, dataset):
    """把规则的 source_domain 解析为一个 SDTM 域（用于裸列名归域）。"""
    sd = (source_domain or "").strip()
    if not sd or sd in ("引擎", "内部"):
        return None
    if "/" in sd:
        # 如 "LB/VS"：BDS 规则按所属数据集选 LB 或 VS
        if dataset == "ADLB":
            return "LB"
        if dataset == "ADVS":
            return "VS"
        return sd.split("/")[0]
    return sd


def _dataset_of_adam_var(var, preferred):
    """解析一个裸 ADaM 变量名所属数据集（优先用当前规则所在数据集）。"""
    if preferred and (preferred, var) in P.DERIVATION_RULES:
        return preferred
    return ADAM_VAR_INDEX.get(var, [None])[0]


def _edges_for_rule(rule):
    """返回该规则（其自身节点为 dst）的全部上游边 (src_node, dst_node)。"""
    ds = rule["dataset"].upper()
    var = rule["variable"].upper()
    dst = f"ADAM:{ds}.{var}"
    src_dom = rule.get("source_domain", "")
    edges = []

    def _add_src(node):
        if node and node != dst:
            edges.append((node, dst))

    # --- (a) 显式 DOMAIN.COLUMN / 裸 token（来自 inputs）---
    raw = " ".join(rule.get("inputs", []))
    # 常量 / 中文描述整段跳过，避免噪声
    if "常量" in raw or "源值透传" in raw:
        # 仍允许其中的 DOMAIN.COLUMN 显式引用（如常量参数化前的真实源），但跳过整段常量
        pass
    for tok in _TOKEN_RE.findall(raw):
        if len(tok) < 2:
            continue
        if "." in tok:
            dom, col = tok.split(".", 1)
            if dom in ADAM_DATASETS:
                _add_src(f"ADAM:{dom}.{col}")
            elif dom in SDTM_DOMAINS:
                _add_src(f"SDTM:{dom}.{col}")
            # 其他（如 "BASE 记录的 AVALC" 拆出的片段）忽略
            continue
        # 裸 token
        if tok in ADAM_VAR_INDEX:
            dsT = _dataset_of_adam_var(tok, ds)
            if dsT:
                ruleT = P.DERIVATION_RULES[(dsT, tok)]
                if ruleT["kind"] == "passthrough":
                    # 透传变量直接源自 SDTM（其真正的源在自身规则里表达）
                    dom = _resolve_sdtm_domain(ruleT.get("source_domain", ""), dsT)
                    if dom and dom in SDTM_DOMAINS:
                        _add_src(f"SDTM:{dom}.{tok}")
                else:
                    _add_src(f"ADAM:{dsT}.{tok}")
        elif tok in SDTM_COLUMNS:
            dom = _resolve_sdtm_domain(src_dom, ds)
            if dom and dom in SDTM_DOMAINS:
                _add_src(f"SDTM:{dom}.{tok}")
        # 其他（内部标志 is_base / post / 常量值等）忽略

    # --- (b) 显式 dependencies（ADaM 内部依赖，已人工校订）---
    for dep in rule.get("dependencies", []) or []:
        dep_u = str(dep).strip().upper()
        if "." in dep_u:
            dom, col = dep_u.split(".", 1)
            if dom in ADAM_DATASETS:
                _add_src(f"ADAM:{dom}.{col}")
            continue
        dsT = _dataset_of_adam_var(dep_u, ds)
        if dsT:
            _add_src(f"ADAM:{dsT}.{dep_u}")

    return edges


# ---------------------------------------------------------------------------
# P2-2: Pinnacle 21 规则索引（静态匹配到变量节点）
# ---------------------------------------------------------------------------
# 数据集 → 适用 P21 scope token 集合。
#   - ADSL / ADAE 为具名域；
#   - ADLB / ADVS / ADRS 属 BDS / MDBDS 结构类（P21 以 BDS/MDBDS 统括）；
#   - ALL 适用于所有 ADaM 数据集。
_DATASET_SCOPE_TOKENS = {
    "ADSL": {"ADSL", "ALL"},
    "ADAE": {"ADAE", "ALL"},
    "ADLB": {"BDS", "MDBDS", "ALL"},
    "ADVS": {"BDS", "MDBDS", "ALL"},
    "ADRS": {"BDS", "MDBDS", "ALL"},
}

_P21_INDEX_CACHE = None


def load_p21_rule_index():
    """构建 P21 规则索引（域级 + 变量名级），供变量节点挂接。

    返回 dict：
      {
        "by_scope": {scope_token: [code, ...]},      # 域/类级 → 规则 code
        "by_var":   {VARNAME:   [code, ...]},        # message 文本命中的变量名 → 规则 code
        "total": int,                                # 规则总数
        "source": str,                               # 来源文件标识
      }
    优先读 references/rule_registry.json（P2-1 生成，结构化、含 scope），
    缺失/损坏时回退 references/pinnacle21_validation_rules/ADaM.json。
    """
    global _P21_INDEX_CACHE
    if _P21_INDEX_CACHE is not None:
        return _P21_INDEX_CACHE

    index = {"by_scope": {}, "by_var": {}, "total": 0, "source": None}
    rules = []
    reg_path = os.path.join(HERE, "..", "references", "rule_registry.json")
    adj_path = os.path.join(HERE, "..", "references",
                            "pinnacle21_validation_rules", "ADaM.json")

    if os.path.exists(reg_path):
        try:
            with open(reg_path, encoding="utf-8") as fh:
                reg = json.load(fh)
            rules = reg.get("p21_rules", [])
            if rules:
                index["source"] = "rule_registry.json"
        except Exception:
            rules = []
    if not rules and os.path.exists(adj_path):
        try:
            data = json.load(open(adj_path, encoding="utf-8"))["data"]
            rules = [{"id": r.get("code"), "scope": r.get("domains"),
                      "message": r.get("message")} for r in data]
            index["source"] = "ADaM.json"
        except Exception:
            rules = []

    for r in rules:
        code = r.get("id") or r.get("code")
        if not code:
            continue
        scope = r.get("scope") or r.get("domains") or ""
        msg = r.get("message") or ""
        for tok in [t.strip() for t in str(scope).split(",") if t.strip()]:
            index["by_scope"].setdefault(tok, []).append(code)
        # 变量名级：message 文本中的裸大写 token（≥2 字符，不含域前缀）
        for vt in _TOKEN_RE.findall(msg):
            if "." in vt:
                continue
            index["by_var"].setdefault(vt, []).append(code)

    index["total"] = len(rules)
    _P21_INDEX_CACHE = index
    return index


def _p21_rules_for(ds, var):
    """返回 (scope_rules, var_rules) 两个排序后的 code 列表。

    - scope_rules: 域级适用（数据集 scope token 命中的全部 P21 code）。
    - var_rules:   精确子集——P21 message 文本显式出现该变量名、且属域级适用的规则。
    二者均为启发式/静态匹配，非 P21 官方变量级声明；仅用于溯源提示。
    """
    idx = load_p21_rule_index()
    scope_toks = _DATASET_SCOPE_TOKENS.get(ds.upper(), {"ALL"})
    scope_rules = set()
    for tok in scope_toks:
        for c in idx["by_scope"].get(tok, ()):
            scope_rules.add(c)
    var_rules = set(idx["by_var"].get(var.upper(), ())) & scope_rules
    return sorted(scope_rules), sorted(var_rules)


def _dataset_scope_tokens(ds):
    """导出给测试/外部使用的 scope token 查询。"""
    return set(_DATASET_SCOPE_TOKENS.get(ds.upper(), {"ALL"}))


# ---------------------------------------------------------------------------
# 图构建
# ---------------------------------------------------------------------------

def build_graph():
    """构建有向依赖图（前向：src 喂养 dst；反向：dst 依赖 src）。

    返回 (nodes, forward, reverse)：
      nodes   : set(str)
      forward : dict[node, set[node]]   # 沿"下游/受影响"方向
      reverse : dict[node, set[node]]   # 沿"上游/来源"方向
    """
    nodes = set()
    forward = {}
    reverse = {}

    def _link(a, b):
        nodes.add(a)
        nodes.add(b)
        forward.setdefault(a, set()).add(b)
        reverse.setdefault(b, set()).add(a)

    for key, rule in P.DERIVATION_RULES.items():
        ds, var = key
        dst = f"ADAM:{ds}.{var}"
        nodes.add(dst)
        for src, _ in _edges_for_rule(rule):
            _link(src, dst)

    # 下游 TFL 消费边（外置 bundle 优先，否则内置静态表；契约见 ct-base lineage_contract.md）
    for adam_node, tfls in active_tfl_consumers().items():
        for t in tfls:
            _link(adam_node, t)
            nodes.add(t)

    return nodes, forward, reverse


def _bfs(start, adj):
    seen = set()
    stack = [start]
    while stack:
        n = stack.pop()
        for m in adj.get(n, ()):
            if m not in seen:
                seen.add(m)
                stack.append(m)
    seen.discard(start)
    return seen


def _norm_entity(arg):
    """解析 CLI 实体字符串为图节点。

    - "LB.STRESN" / "VS.STRESN"     → SDTM:LB.STRESN
    - "ADLB.AVAL" / "ADAE.AVAL"     → ADAM:ADLB.AVAL
    - "EX"                          → SDTM:EX（域存在性）
    无法识别则返回 None。
    """
    a = (arg or "").strip().upper()
    if not a:
        return None
    if "." in a:
        dom, col = a.split(".", 1)
        if dom in ADAM_DATASETS:
            return f"ADAM:{a}"
        if dom in SDTM_DOMAINS:
            return f"SDTM:{a}"
        return None
    # 裸 token：域 or 数据集
    if a in SDTM_DOMAINS:
        return f"SDTM:{a}"
    if a in ADAM_DATASETS:
        return f"ADAM:{a}"  # 数据集级（影响分析时展开其全部变量）
    if a in ADAM_VAR_INDEX:
        ds = ADAM_VAR_INDEX[a][0]
        return f"ADAM:{ds}.{a}"
    return None


def impact_analysis(entity, nodes, forward):
    """变更影响传播：返回受 entity 影响的全部下游节点（传递闭包）。"""
    node = _norm_entity(entity)
    if node is None:
        return None, f"无法识别实体: {entity!r}（示例: LB.STRESN / ADLB.AVAL / EX）"
    # 数据集级（无点号，如 ADAM:ADLB）：展开为其全部 ADaM 变量，
    # 且这些变量本身也属"受影响"（数据集变更必然波及其全部变量 + 下游）
    is_dataset_level = node.startswith("ADAM:") and node.count(".") == 0
    if is_dataset_level:
        ds = node.split(":", 1)[1]
        seeds = [n for n in nodes if n.startswith(f"ADAM:{ds}.")]
    else:
        seeds = [node]
    impacted = set(seeds) if is_dataset_level else set()
    for s in seeds:
        impacted |= _bfs(s, forward)
    return impacted, None


def upstream_trace(entity, nodes, reverse):
    """上游血缘：返回推导出 entity 的全部上游节点（传递闭包）。"""
    node = _norm_entity(entity)
    if node is None:
        return None, f"无法识别实体: {entity!r}（示例: ADLB.AVAL / ADSL.PPSFL）"
    if node.startswith("ADAM:") and node.count(".") == 0:
        ds = node.split(":", 1)[1]
        seeds = [n for n in nodes if n.startswith(f"ADAM:{ds}.")]
    else:
        seeds = [node]
    ups = set()
    for s in seeds:
        ups |= _bfs(s, reverse)
    return ups, None


# ---------------------------------------------------------------------------
# 结构化中间表示（emit）
# ---------------------------------------------------------------------------

def emit_lineage():
    """构建变量级血缘中间表示（JSON 友好），并挂接 P21 规则索引（P2-2）。"""
    nodes, forward, reverse = build_graph()
    datasets = {}
    for (ds, var), rule in P.DERIVATION_RULES.items():
        ds = ds.upper()
        var = var.upper()
        node = f"ADAM:{ds}.{var}"
        sdtm_src = sorted(n for n in reverse.get(node, ()) if n.startswith("SDTM:"))
        adam_dep = sorted(n for n in reverse.get(node, ()) if n.startswith("ADAM:"))
        tfl_down = sorted(n for n in forward.get(node, ()) if n.startswith("TFL:"))
        scope_rules, var_rules = _p21_rules_for(ds, var)
        datasets.setdefault(ds, {"variables": []})["variables"].append({
            "variable": var,
            "title": rule.get("title", ""),
            "kind": rule.get("kind", ""),
            "sdtm_sources": sdtm_src,
            "adam_deps": adam_dep,
            "downstream_tfl": tfl_down,
            "p21_rules": scope_rules,        # 域级适用 P21 code（含 ALL / 类 / 具名域）
            "p21_var_rules": var_rules,      # 精确子集：message 显式命中本变量名
            "reference": rule.get("reference", ""),
        })
    # 每个数据集变量按名称排序
    for ds in datasets:
        datasets[ds]["variables"].sort(key=lambda x: x["variable"])
        datasets[ds]["count"] = len(datasets[ds]["variables"])
    idx = load_p21_rule_index()
    n_with_var = sum(1 for d in datasets.values()
                     for v in d["variables"] if v["p21_var_rules"])
    return {
        "schema": SCHEMA,
        "generated_at": datetime.date.today().isoformat(),
        "note": ("本血缘图从 pseudocode.py 的 DERIVATION_RULES（单一真源）构建；"
                 "SDTM 源列来自规则 inputs，ADaM 内部依赖来自 dependencies + inputs 中的 ADaM 变量，"
                 "下游 TFL 来自 ADAM_TFL_CONSUMERS。对应 [D] 可追溯性元数据的可计算层，"
                 "与引擎运行时 TRACE 列互补。口径以 ADaMIG v1.1 / SAP 官方原文为准（⚠️ 官方核实）。"
                 "P2-2：每个变量节点挂接 Pinnacle 21 ADaM 规则索引——p21_rules 为域级适用规则 "
                 f"（来源 {idx['source'] or 'N/A'}，共 {idx['total']} 条），p21_var_rules 为规则 "
                 "message 文本显式出现该变量名的精确子集。变量级匹配为文本启发式，仅供溯源参考，"
                 "非 P21 官方变量级声明。"),
        "counts": {
            "adam_variables": sum(len(v["variables"]) for v in datasets.values()),
            "datasets": len(datasets),
            "tfl_consumers": len(active_tfl_consumers()),
            "p21_total": idx["total"],
            "variables_with_p21_var_match": n_with_var,
        },
        "tfl_source": _TFL_SOURCE,
        "datasets": datasets,
    }


# ---------------------------------------------------------------------------
# Markdown 渲染
# ---------------------------------------------------------------------------

def _fmt_codes(cs):
    return ", ".join(cs) if cs else "（无）"


def render_markdown(lineage):
    lines = []
    lines.append("# ADaM 元数据血缘图（K4 · Metadata Lineage）")
    lines.append("")
    lines.append(f"- **schema**: `{lineage['schema']}`")
    c = lineage["counts"]
    lines.append(f"- **规模**: {c['adam_variables']} 个 ADaM 变量 / {c['datasets']} 个数据集 / "
                 f"{c['tfl_consumers']} 个 TFL 消费映射")
    lines.append(f"- **P21 规则索引（P2-2）**: 来源 {c.get('p21_total', 0)} 条规则；"
                 f"其中 {c.get('variables_with_p21_var_match', 0)} 个变量存在变量级 message 命中")
    lines.append("")
    lines.append("> " + lineage["note"])
    lines.append("")
    for ds, info in lineage["datasets"].items():
        lines.append(f"## {ds}（{info['count']} 个变量）")
        lines.append("")
        for v in info["variables"]:
            lines.append(f"### {v['variable']} — {v['title']}")
            lines.append(f"- **类型**: `{v['kind']}`")
            lines.append(f"- **SDTM 来源**: {_fmt_nodes(v['sdtm_sources'])}")
            lines.append(f"- **ADaM 依赖**: {_fmt_nodes(v['adam_deps'])}")
            lines.append(f"- **下游 TFL**: {_fmt_nodes(v['downstream_tfl'])}")
            if v["p21_var_rules"]:
                lines.append(f"- **P21 规则（变量级命中）**: {_fmt_codes(v['p21_var_rules'])}")
                lines.append(f"  - （域级适用共 {len(v['p21_rules'])} 条："
                             f"{_fmt_codes(v['p21_rules'][:12])}"
                             f"{' …' if len(v['p21_rules']) > 12 else ''}）")
            else:
                lines.append(f"- **P21 适用规则（域级）**: {len(v['p21_rules'])} 条"
                             f"（无变量名级 message 命中）")
            if v["reference"]:
                lines.append(f"- **溯源**: {v['reference']}")
            lines.append("")
    return "\n".join(lines)


def _fmt_nodes(ns):
    return ", ".join(sorted(ns)) if ns else "（无）"


def render_impact_md(entity, impacted):
    lines = []
    lines.append(f"# 变更影响分析（K4 · Change Impact）")
    lines.append("")
    lines.append(f"- **变更实体**: `{entity}`")
    lines.append(f"- **受影响节点数**: {len(impacted)}")
    sdtm = sorted(n for n in impacted if n.startswith("SDTM:"))
    adam = sorted(n for n in impacted if n.startswith("ADAM:"))
    tfl = sorted(n for n in impacted if n.startswith("TFL:"))
    lines.append("")
    lines.append(f"**受影响 ADaM 变量（{len(adam)}）**: {_fmt_nodes(adam) if adam else '（无）'}")
    lines.append("")
    lines.append(f"**受影响 TFL（{len(tfl)}）**: {_fmt_nodes(tfl) if tfl else '（无）'}")
    lines.append("")
    lines.append(f"**上游 SDTM 源（{len(sdtm)}）**: {_fmt_nodes(sdtm) if sdtm else '（无）'}")
    lines.append("")
    return "\n".join(lines)


def render_upstream_md(entity, ups):
    lines = []
    lines.append(f"# 上游血缘追溯（K4 · Upstream Lineage）")
    lines.append("")
    lines.append(f"- **目标实体**: `{entity}`")
    lines.append(f"- **上游节点数**: {len(ups)}")
    sdtm = sorted(n for n in ups if n.startswith("SDTM:"))
    adam = sorted(n for n in ups if n.startswith("ADAM:"))
    lines.append("")
    lines.append(f"**直接/间接 SDTM 源（{len(sdtm)}）**: {_fmt_nodes(sdtm) if sdtm else '（无）'}")
    lines.append("")
    lines.append(f"**中间 ADaM 变量（{len(adam)}）**: {_fmt_nodes(adam) if adam else '（无）'}")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 快照 + 变更检测（K6 · AI-278 §八 Detection / Notification 的离线等价物）
# ---------------------------------------------------------------------------

SNAPSHOT_SCHEMA = "ct-adam-lineage-snapshot/1.0"
DIFF_SCHEMA = "ct-adam-lineage-diff/1.0"

# 严重度：决定人工审核优先级（AI-278 的 risk-based escalation 的本地化形态）
_SEVERITY = {
    "removed_source": "high",      # SDTM 源消失 → 下游变量失去来源
    "removed_variable": "high",    # ADaM 变量消失 → 下游 TFL 直接失效
    "removed_tfl": "medium",       # TFL 消费边消失 → 输出清单需更新
    "changed_sources": "high",     # 变量来源集合变化 → 派生口径需复核
    "added_source": "medium",
    "added_variable": "low",
    "added_tfl": "low",
}


def _graph_hash(edges):
    """按边集合内容计算图哈希（内容即真源，不信任文件里声明的 hash 字段）。"""
    payload = json.dumps([list(e) for e in sorted(edges)], ensure_ascii=False, sort_keys=True)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_snapshot():
    """构建血缘快照：节点 + 边 + 图哈希（用于跨次比对）。"""
    nodes, forward, reverse = build_graph()
    edges = sorted((a, b) for a, dsts in forward.items() for b in dsts)
    gh = _graph_hash(edges)
    return {
        "schema": SNAPSHOT_SCHEMA,
        "snapshot_id": datetime.datetime.now().strftime("%Y%m%dT%H%M%S"),
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "graph_hash": "sha256:" + gh,
        "counts": {
            "nodes": len(nodes),
            "edges": len(edges),
            "sdtm": sum(1 for n in nodes if n.startswith("SDTM:")),
            "adam": sum(1 for n in nodes if n.startswith("ADAM:")),
            "tfl": sum(1 for n in nodes if n.startswith("TFL:")),
        },
        "nodes": sorted(nodes),
        "edges": [{"src": a, "dst": b} for a, b in edges],
    }


def append_txn_log(log_path, action, snapshot=None, note=None):
    """append-only 事务日志（对齐 AI-278 versioning infrastructure：
    timestamped transaction logs + history snapshots；本地文件形态，不联网）。"""
    rec = {
        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        "action": action,
        "note": note,
    }
    if snapshot:
        rec.update({
            "snapshot_id": snapshot.get("snapshot_id"),
            "graph_hash": snapshot.get("graph_hash"),
            "counts": snapshot.get("counts"),
        })
    d = os.path.dirname(os.path.abspath(log_path))
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def _entity_of_node(node):
    """图节点 → impact_analysis 可识别的实体串（去除层前缀）。"""
    for pre in ("SDTM:", "ADAM:", "TFL:"):
        if node.startswith(pre):
            return node[len(pre):]
    return node


def _src_map(edges):
    m = {}
    for a, b in edges:
        m.setdefault(b, set()).add(a)
    return m


def diff_snapshots(old, new):
    """两快照比对 → 变更清单 + 影响传播 + 待办（Notification 的离线等价物）。"""
    o_edges = {(e["src"], e["dst"]) for e in old.get("edges", [])}
    n_edges = {(e["src"], e["dst"]) for e in new.get("edges", [])}
    o_nodes = set(old.get("nodes", []))
    n_nodes = set(new.get("nodes", []))

    added_edges = n_edges - o_edges
    removed_edges = o_edges - n_edges
    added_nodes = n_nodes - o_nodes
    removed_nodes = o_nodes - n_nodes

    # ⚠️ 哈希一律按内容重算：文件里声明的 graph_hash 可能被手改/伪造，
    #    若信声明值则「改了内容但没改 hash」会被判为无变化（实测绕过）。
    old_calc = _graph_hash(o_edges)
    new_calc = _graph_hash(n_edges)
    mismatch = []
    if old.get("graph_hash") and old.get("graph_hash") != old_calc:
        mismatch.append("old")
    if new.get("graph_hash") and new.get("graph_hash") != new_calc:
        mismatch.append("new")

    o_src, n_src = _src_map(o_edges), _src_map(n_edges)
    changed_sources = []
    for node in sorted(o_nodes & n_nodes):
        if not node.startswith("ADAM:"):
            continue
        ro = {a for a in o_src.get(node, ()) if a.startswith("SDTM:")}
        rn = {a for a in n_src.get(node, ()) if a.startswith("SDTM:")}
        if ro != rn:
            changed_sources.append({
                "variable": node,
                "removed_sources": sorted(ro - rn),
                "added_sources": sorted(rn - ro),
            })

    # 影响传播（以当前图为基准，传递闭包）
    nodes_g, forward, _ = build_graph()
    entities = [n for n in sorted(removed_nodes | added_nodes) if not n.startswith("TFL:")]
    entities += [c["variable"] for c in changed_sources]
    impacted = {}
    for ent in entities:
        imp, err = impact_analysis(_entity_of_node(ent), nodes_g, forward)
        if not err:
            impacted[ent] = sorted(imp)

    items = []
    seq = 0

    def _add(kind, entity):
        nonlocal seq
        seq += 1
        imp = impacted.get(entity, [])
        items.append({
            "id": "CI-%03d" % seq,
            "kind": kind,
            "severity": _SEVERITY.get(kind, "medium"),
            "entity": entity,
            "impacted_adam": [n for n in imp if n.startswith("ADAM:")],
            "impacted_tfl": [n for n in imp if n.startswith("TFL:")],
            "owner": None,                # 待分配（人工）
            "status": "PENDING",          # 🔴 只产清单，不代判
        })

    for n in sorted(removed_nodes):
        _add("removed_source" if n.startswith("SDTM:") else
             "removed_variable" if n.startswith("ADAM:") else "removed_tfl", n)
    for c in changed_sources:
        _add("changed_sources", c["variable"])
    for n in sorted(added_nodes):
        _add("added_source" if n.startswith("SDTM:") else
             "added_variable" if n.startswith("ADAM:") else "added_tfl", n)

    sev_order = {"high": 0, "medium": 1, "low": 2}
    items.sort(key=lambda x: (sev_order.get(x["severity"], 3), x["id"]))

    return {
        "schema": DIFF_SCHEMA,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "old": {"snapshot_id": old.get("snapshot_id"), "graph_hash": old_calc,
                "declared_hash": old.get("graph_hash"),
                "generated_at": old.get("generated_at")},
        "new": {"snapshot_id": new.get("snapshot_id"), "graph_hash": new_calc,
                "declared_hash": new.get("graph_hash"),
                "generated_at": new.get("generated_at")},
        "unchanged": old_calc == new_calc,
        "hash_mismatch": mismatch,
        "summary": {
            "added_nodes": sorted(added_nodes),
            "removed_nodes": sorted(removed_nodes),
            "added_edges": [list(e) for e in sorted(added_edges)],
            "removed_edges": [list(e) for e in sorted(removed_edges)],
            "changed_sources": changed_sources,
            "changed": bool(added_edges or removed_edges or changed_sources),
        },
        "action_items": items,
        "note": ("Detection/Notification 的**离线等价物**：论文为企业平台的常驻监控+定向告警，"
                 "本技能无 daemon 形态，改为「两次快照比对 → 自动生成影响报告与待办清单」。"
                 "待办 owner 由人工分配，status 恒为 PENDING（禁止自动判定）。"),
    }


def render_diff_md(diff):
    lines = ["# 血缘变更影响报告（两次快照比对）", "",
             "- 基线快照: `%s` @ %s" % (diff["old"]["snapshot_id"], diff["old"]["generated_at"]),
             "- 当前快照: `%s` @ %s" % (diff["new"]["snapshot_id"], diff["new"]["generated_at"]),
             "- 图哈希（按内容重算）一致: **%s**" % ("是（无变化）" if diff["unchanged"] else "否")]
    if diff.get("hash_mismatch"):
        lines.append("- ⚠️ 文件声明哈希与内容重算不符（%s）——以内容为准，声明值不可信"
                     % ", ".join(diff["hash_mismatch"]))
    lines.append("")
    if diff["unchanged"]:
        lines.append("✅ 血缘图无变化，无需变更影响评估。")
        return "\n".join(lines)
    s = diff["summary"]
    lines.append("## 变更概览")
    lines.append("")
    lines.append("| 类别 | 数量 | 明细 |")
    lines.append("|---|---|---|")
    lines.append("| 新增节点 | %d | %s |" % (len(s["added_nodes"]),
                                            ", ".join(s["added_nodes"]) or "—"))
    lines.append("| 删除节点 | %d | %s |" % (len(s["removed_nodes"]),
                                            ", ".join(s["removed_nodes"]) or "—"))
    lines.append("| 新增边 | %d | %s |" % (len(s["added_edges"]), "见 JSON"))
    lines.append("| 删除边 | %d | %s |" % (len(s["removed_edges"]), "见 JSON"))
    lines.append("| 来源变化变量 | %d | %s |" % (
        len(s["changed_sources"]),
        ", ".join(c["variable"] for c in s["changed_sources"]) or "—"))
    lines += ["", "## 待办（按严重度排序 · owner 待分配 · 状态 PENDING）", "",
              "| ID | 严重度 | 类别 | 实体 | 受影响 ADaM | 受影响 TFL |",
              "|---|---|---|---|---|---|"]
    for it in diff["action_items"]:
        lines.append("| %s | %s | %s | %s | %d | %d |" % (
            it["id"], it["severity"], it["kind"], it["entity"].replace('|', '/'),
            len(it["impacted_adam"]), len(it["impacted_tfl"])))
    lines += ["", "> %s" % diff["note"]]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="ADaM 元数据血缘 + 变更影响传播（K4）")
    ap.add_argument("--emit", action="store_true", help="导出血缘中间表示（默认 JSON）")
    ap.add_argument("--impact", help="变更影响分析：实体（LB.STRESN / ADLB.AVAL / EX）")
    ap.add_argument("--impact-dataset", help="变更影响分析：整个数据集（ADLB / ADVS / ...）")
    ap.add_argument("--upstream", help="上游血缘追溯：ADaM 变量（ADLB.AVAL / ADSL.PPSFL）")
    ap.add_argument("--snapshot", action="store_true",
                    help="血缘快照（K6）：节点+边+图哈希，供跨次比对")
    ap.add_argument("--txn-log", help="事务日志（append-only JSONL），记录每次快照/比对")
    ap.add_argument("--diff", nargs=2, metavar=("OLD", "NEW"),
                    help="两次快照比对 → 变更影响报告 + 待办清单（离线 Detection/Notification）")
    ap.add_argument("--fail-on-change", action="store_true",
                    help="比对发现变更时退出码 2（CI 门禁用）")
    ap.add_argument("--audit", metavar="AUDIT_TRAIL_JSON",
                    help="可选：ct-datacheck 的 audit_trail.json（B 档本地产物）。"
                         "读取其中 lineageDigest 写入 diff 报告的 dataQualityAudit 字段，"
                         "供「数据变→哪些 DC 规则需重跑」人工交叉查看；不携真实值、不联网")
    ap.add_argument("--tfl-consumers", metavar="BUNDLE",
                    help="加载 ct-tlf 产出的 lineage bundle（真实 TFL 消费清单），"
                         "覆盖内置静态表 ADAM_TFL_CONSUMERS；契约见 ct-base lineage_contract.md")
    ap.add_argument("--tfl-lenient", action="store_true",
                    help="bundle schema 不符时仅告警不报错")
    ap.add_argument("--tfl-template-map", metavar="JSON",
                    help="可选：非标准参数名→标准 TFL 模板的只读映射（契约 §3.1）。"
                         "仅声明槽位，不修改 ADaM 数据集；随 --emit 写入 bundle")
    ap.add_argument("--out", help="导出路径；以 .md 结尾输出 Markdown")
    args = ap.parse_args()

    if args.tfl_consumers:
        try:
            load_external_tfl_consumers(args.tfl_consumers, strict=not args.tfl_lenient)
        except Exception as exc:                      # noqa: BLE001
            print("[错误] TFL 消费清单加载失败: %s" % exc)
            sys.exit(2)
        print("[血缘] 已加载外置 TFL 消费清单: %s（%d 条映射）" % (
            _TFL_SOURCE, len(_EXTERNAL_TFL_CONSUMERS or {})))

    nodes, forward, reverse = build_graph()
    out_text = None
    out_obj = None

    def _writelines(md):
        nonlocal out_text
        out_text = md

    if args.diff:
        old_p, new_p = args.diff
        try:
            with open(old_p, encoding="utf-8") as fh:
                old = json.load(fh)
            with open(new_p, encoding="utf-8") as fh:
                new = json.load(fh)
        except Exception as exc:                      # noqa: BLE001
            print("[错误] 快照读取失败: %s" % exc)
            sys.exit(2)
        diff = diff_snapshots(old, new)
        if args.txn_log:
            append_txn_log(args.txn_log, "diff",
                           note="%s → %s changed=%s" % (
                               old.get("snapshot_id"), new.get("snapshot_id"),
                               diff["summary"]["changed"]))
        out_obj = diff
        # C2：可选交叉引用 ct-datacheck 的 audit_trail.json（仅 digest，不携真实值）
        if getattr(args, "audit", None):
            try:
                with open(args.audit, encoding="utf-8") as fh:
                    _events = json.load(fh)
                _digests = [e.get("lineageDigest") for e in _events
                            if isinstance(e, dict) and e.get("lineageDigest")]
                out_obj = dict(diff)
                out_obj["dataQualityAudit"] = {
                    "source": os.path.basename(args.audit),
                    "lineageDigests": _digests,
                    "note": "与 ct-datacheck lineage.json 的 lineageDigest 交叉查看；"
                            "仅元数据摘要，不含受试者真实值。需重跑的 DC 规则由人工对照判定。",
                }
                print("[血缘] 已挂载 %d 条 dataQualityAudit digest（仅元数据）" % len(_digests))
            except (OSError, ValueError) as e:
                print("[错误] audit_trail.json 读取失败：%r" % e)
                sys.exit(2)
        _writelines(render_diff_md(diff))
        if args.out:
            if args.out.endswith(".md"):
                with open(args.out, "w", encoding="utf-8") as fh:
                    fh.write(out_text)
            else:
                with open(args.out, "w", encoding="utf-8") as fh:
                    json.dump(out_obj, fh, ensure_ascii=False, indent=2)
            print("[血缘] 变更影响报告已写入 %s" % args.out)
        else:
            print(out_text)
        if diff["summary"]["changed"] and args.fail_on_change:
            sys.exit(2)
        sys.exit(0)

    if args.snapshot:
        snap = build_snapshot()
        out_obj = snap
        _writelines(json.dumps(snap, ensure_ascii=False, indent=2))
        if args.txn_log:
            append_txn_log(args.txn_log, "snapshot", snapshot=snap)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                json.dump(out_obj, fh, ensure_ascii=False, indent=2)
            print("[血缘] 快照已写入 %s（graph_hash=%s）" % (args.out, snap["graph_hash"][:16]))
        else:
            print(json.dumps(snap, ensure_ascii=False, indent=2))
        sys.exit(0)

    if args.impact or args.impact_dataset:
        ent = args.impact or args.impact_dataset
        impacted, err = impact_analysis(ent, nodes, forward)
        if err:
            print("[错误] " + err)
            sys.exit(2)
        out_obj = {"entity": ent, "impacted": sorted(impacted),
                   "counts": {"adam": sum(1 for n in impacted if n.startswith('ADAM:')),
                              "tfl": sum(1 for n in impacted if n.startswith('TFL:')),
                              "sdtm": sum(1 for n in impacted if n.startswith('SDTM:'))}}
        _writelines(render_impact_md(ent, impacted))

    elif args.upstream:
        ups, err = upstream_trace(args.upstream, nodes, reverse)
        if err:
            print("[错误] " + err)
            sys.exit(2)
        out_obj = {"entity": args.upstream, "upstream": sorted(ups),
                   "counts": {"adam": sum(1 for n in ups if n.startswith('ADAM:')),
                              "sdtm": sum(1 for n in ups if n.startswith('SDTM:'))}}
        _writelines(render_upstream_md(args.upstream, ups))

    else:
        # 默认：emit 血缘（含 P2-2 P21 规则索引）
        lineage = emit_lineage()
        out_obj = lineage
        # B5：可选 tfl_template_map（只读映射，不改源数据）
        if getattr(args, "tfl_template_map", None):
            try:
                with open(args.tfl_template_map, encoding="utf-8") as _f:
                    _map = json.load(_f)
                _entries = _map.get("tfl_template_map", _map) if isinstance(_map, dict) else _map
                if not isinstance(_entries, list):
                    raise ValueError("tfl_template_map 须为数组或含该键的对象")
                out_obj = dict(lineage)
                out_obj["tfl_template_map"] = _entries
                print(f"[血缘] 已挂载 tfl_template_map {len(_entries)} 条（只读映射，不改数据集）")
            except (OSError, ValueError) as e:
                print(f"[错误] tfl_template_map 加载失败：{e!r}")
                sys.exit(2)
        _writelines(render_markdown(lineage))

    if args.out:
        if args.out.endswith(".md"):
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(out_text)
            print(f"[血缘] Markdown 已写入 {args.out}")
        else:
            with open(args.out, "w", encoding="utf-8") as f:
                json.dump(out_obj, f, ensure_ascii=False, indent=2)
            print(f"[血缘] JSON 已写入 {args.out}")
    else:
        print(out_text)


if __name__ == "__main__":
    main()
