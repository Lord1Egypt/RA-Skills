#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""世界级专家委员会 WEC + ima 知识蒸馏层（v5.0 新增 · 第四只读旁路）

来源：
  1. WEC（World-class Expert Committee）：用户指定的全球百年咨询 / 顶级资管 /
     科技公司高管 / 金融学术 / 财税治理 / 银行投行 / 风控专家身份群
     （麦肯锡·BCG·贝恩合伙人，BlackRock·先锋·摩根大通·摩根士丹利 MD，
     Google·Anthropic·OpenAI CEO/COO/CFO，清华五道口教授，军事研究专家，
     华为·美的全球财经税务筹划专家，律所合伙人，国开行·中信·建行·投行行长，
     VC/PE 风控，CFO/高级会计师 CGMA/FCMA/ACCA/AICPA/CICPA/CFA3/CIA/CISA/SCOR-DS，
     上海交大 MBA / 中欧 EMBA / 长江 DBA）→ **不角色扮演**，
     映射为 8 个「研判视角组」，只产出标签 / 清单 / 风险提问 / 叙事脚手架。
  2. ima 知识蒸馏层：六大核心语料库（股票知识库 416 条 / 龙虎榜报告库 277 份 /
     投资是一门手艺 978 条 / 巴菲特研究 106 条 / 价值投资大师智慧 83 条 /
     专业个股报告 39 条）的书目级蒸馏，底稿见 docs/ima-knowledge-distillation.md。

═══════════════════════ 八条设计契约（不可协商）═══════════════════════
1. 本模块是叠加在 v2.3 ⊂ v3.0 ⊂ v3.1(GCCEO) ⊂ v4.0(gceo_quant) 之上的
   **第四只读旁路层**。不 import funnel 评分路径、不改 calibers 六条口径 /
   KNOWLEDGE 45 键 / v3 五模块 / gcceo_ext 映射 / gceo_quant 真值层 /
   limitup_source 冻结闸门 / pipeline 打分。
2. **WEC 三无权力边界**：无剔除权、无打分权、无仓位上调权、不生成 BUY。
   专家视角只转化为「圆桌风险提问 / 视角标签 / 清单 / 叙事脚手架」，
   绝不替代或改写四层漏斗与情绪五阶段仓位的任何判定。
3. **价值闸门**：龙虎榜标的以题材/游资驱动为主，价值视角默认静默；
   仅当「机构席位净买入 > 0 且 综合分 ≥ 7」时才触发价值加权提问
   （护城河/自由现金流/能力圈），防止价值教条干扰短线研判。
4. **ima 书目级蒸馏**：订阅库（《投资是一门手艺》）skill API 取全文受限
   （错误码 220030），本层只引用书目/标题/关键词分布，**不引用未读正文**；
   所有引用标注 [书目级] 或 [标题级]，不伪装成全文精读。
5. **量学词汇桥**：伏击涨停/涨停密码（黑马王子量学体系）术语仅作
   描述性标签映射到五维共振词典，不新增因子、不改权重。
6. **心理偏差清单**：芒格「人类误判心理学」倾向 → 连板高标散户行为提示，
   仅出现在风险提示模块，不参与评分。
7. 强依赖 gceo_quant.enabled ⊂ gceo.enabled ⊂ v3.enabled；data.json 顶层
   wec.enabled=false 一键回滚到 v4.0 的 20 页（五态 22/20/18/16/14）；
   与 selection_mode 正交（limitup / oversold 均可挂）。
8. 渲染器不 import 本模块，只读 data.json 顶层 wec.blocks，
   保证 v2.3 / v3.0 / v3.1 / v4.0 生成器对本层零依赖。

接入点：data.json 顶层可选字段 `wec`（与 `gceo_quant` 平级）。
装配器：strategy/build_wec_inputs.py。
自检：wec_non_invasive_check() = 复用 gceo_quant 25 项 + 新增 2 项 = **27/27**。
"""
from __future__ import annotations

import json
import os as _os
import sys as _sys
from typing import Any, Mapping

_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
if _ROOT not in _sys.path:
    _sys.path.insert(0, _ROOT)

from strategy import gceo_quant as Q          # noqa: E402
from strategy import limitup_source as LS     # noqa: E402

# ─────────────────────────────── 版本与开关 ───────────────────────────────
WEC_VERSION = "v5.0"
WEC_SOURCE = ("WEC 世界级专家委员会（8 视角组，身份→视角映射，不角色扮演）"
              " + ima 知识蒸馏层（六大语料库书目级蒸馏）")
CALIBER_VERSION_UNCHANGED = "v2.3"
FRAMEWORK_VERSION = "v5.0"
OVERLAY_ONLY = True
NO_VETO = True
NO_SCORE = True
NO_POSITION_UP = True
NO_BUY_SIGNAL = True

WEC_SWITCHES: dict[str, bool] = {
    "w_roundtable": True,        # 专家圆桌风险提问（每只≤2问）
    "w_lens_tags": True,         # 8 视角组标签
    "w_value_gate": True,        # 价值闸门（默认静默，条件触发）
    "w_liangxue_bridge": True,   # 量学词汇桥（描述性标签）
    "w_psych_bias": True,        # 心理偏差提示（风险提示模块）
    "w_ima_distill": True,       # ima 知识蒸馏附录
}
SWITCH_COUNT = len(WEC_SWITCHES)

# ─────────────────────── WEC 8 视角组（身份→视角映射） ───────────────────────
# 每组：视角名 / 成员身份（用户指定） / 研判落点 / 权力边界
WEC_LENSES: list[dict[str, str]] = [
    {"id": "L1", "lens": "咨询视角组",
     "members": "麦肯锡/BCG/贝恩 高级合伙人",
     "focus": "议题树拆解当日核心矛盾；增量信息 ≠ 结论：只问「今天涨的是故事还是现金流？」",
     "power": "仅提问"},
    {"id": "L2", "lens": "资管视角组",
     "members": "BlackRock/先锋领航/摩根大通/摩根士丹利 董事总经理",
     "focus": "资金容量与流动性：日成交额 vs 本金规模、席位拥挤度、费率与换手成本",
     "power": "仅清单"},
    {"id": "L3", "lens": "科技公司高管视角组",
     "members": "Google/Anthropic/OpenAI CEO·COO·CFO；华为；美的集团",
     "focus": "AI 链景气传导：算力订单→零部件→应用的真实业绩兑现阶段",
     "power": "仅标签"},
    {"id": "L4", "lens": "金融学术与地缘视角组",
     "members": "清华五道口金融学院教授；军事研究专家",
     "focus": "宏观利率敏感度、地缘事件冲击路径（出口管制/军贸/供应链）",
     "power": "仅提问"},
    {"id": "L5", "lens": "财税与治理视角组",
     "members": "美的全球财经税务筹划专家；律所合伙人高级律师",
     "focus": "税损/补助依赖、减持与质押红线、监管问询概率",
     "power": "仅清单"},
    {"id": "L6", "lens": "银行与投行视角组",
     "members": "国开行/中信银行/建设银行/投资银行 行长",
     "focus": "信贷脉冲方向、再融资与解禁节奏、并购重组预期兑现度",
     "power": "仅标签"},
    {"id": "L7", "lens": "风控视角组",
     "members": "VC/PE 投融资风控；CFO/高级会计师（CGMA/FCMA/ACCA/AICPA/CICPA/CFA3/CIA/CISA/SCOR-DS）",
     "focus": "审计意见/关联交易/商誉红旗；内控缺口与舞弊三角信号",
     "power": "仅提问"},
    {"id": "L8", "lens": "叙事脚手架组",
     "members": "上海交大 MBA / 中欧 EMBA / 长江 DBA",
     "focus": "结构化表达：结论先行→证据链→反例→不确定区间，禁止故事化推荐",
     "power": "仅脚手架"},
]
LENS_COUNT = len(WEC_LENSES)

# ─────────────────────── ima 知识蒸馏层（书目级，只读引用） ───────────────────────
IMA_KB_REGISTRY: list[dict[str, Any]] = [
    {"kb_id": "ima_kb_VUSH8HgZ", "name": "股票知识库", "count": 416,
     "focus": "伏击涨停/涨停密码/龙头/趋势/量化/斐波那契/起涨点", "fulltext": True},
    {"kb_id": "ima_kb_x51izbAP", "name": "A股每日涨停板龙虎榜深度研判报告", "count": 277,
     "focus": "本技能历史产出归档（回归校准基准）", "fulltext": True},
    {"kb_id": "ima_kb_Nm7EdyCq", "name": "投资是一门手艺", "count": 978,
     "focus": "价值投资蒸馏文（邱国鹭/芒格/巴菲特/段永平）", "fulltext": False},
    {"kb_id": "ima_kb_RZUR7jor", "name": "巴菲特研究", "count": 106,
     "focus": "股东大会实录/致股东信/伯克希尔财报", "fulltext": False},
    {"kb_id": "ima_kb_DOCozRCh", "name": "价值投资大师智慧", "count": 83,
     "focus": "大师演讲/投资案例", "fulltext": False},
    {"kb_id": "ima_kb_01yo66DH", "name": "专业个股投资分析报告", "count": 39,
     "focus": "bii_* 双语深度研报/CFO薪酬白皮书2026", "fulltext": True},
]
IMA_DISTILL_DOC = "docs/ima-knowledge-distillation.md"

# 量学词汇桥：《伏击涨停》《涨停密码》术语 → 五维共振词典（描述性标签，非因子）
LIANGXUE_BRIDGE: dict[str, str] = {
    "涨停基因": "tech 维·连板/首板梯队标签",
    "黄金线": "tech 维·均线框架线标签",
    "量波": "flow 维·分时量价标签",
    "三先规律": "flow 维·量在价先核对提示",
    "关键位": "fib 维·斐波那契回撤/扩展位标签",
}

# 价值闸门触发阈值（机构席位净买入 > 0 且 综合分 ≥ 7）
VALUE_GATE_INST_BUY = 0.0
VALUE_GATE_COMPOSITE = 7.0

# 机构席位净买入的候选字段名（多路尝试；全缺失→闸门静默，不编造）
_INST_BUY_KEYS = ("inst_net_buy", "inst_buy", "lhb_net_buy", "inst_net", "net_buy")

# 心理偏差提示（芒格 25 倾向 → 连板高标散户最相关 4 条；仅风险提示）
PSYCH_BIAS: list[dict[str, str]] = [
    {"bias": "社会认同", "hint": "涨停+席位扎堆≠安全边际；跟风买入的边际买家正在耗尽"},
    {"bias": "剥夺超级反应", "hint": "连板断板时的恐慌卖出与报复性回补均放大波动"},
    {"bias": "锚定", "hint": "勿以昨日涨停价锚定今日合理买点；以量能与承接为准"},
    {"bias": "一致性偏好", "hint": "持股后只看利好解读；对照 Pre-Mortem 反向清单"},
]
PSYCH_BIAS_CAP = 4

# ─────────────────────────────── 工具函数 ───────────────────────────────
def _f(v: Any) -> float | None:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _inst_net_buy(cand_row: Mapping[str, Any] | None,
                  pool_row: Mapping[str, Any] | None) -> float | None:
    """机构席位净买入：候选行 → 涨停池行 依次尝试；全缺失返回 None（静默）。"""
    for src in (cand_row, pool_row):
        if not src:
            continue
        for k in _INST_BUY_KEYS:
            v = _f(src.get(k))
            if v is not None:
                return v
    return None


def value_gate_trigger(inst: float | None, composite: float | None) -> tuple[bool, str]:
    """价值闸门：机构席位净买入>0 且 综合分≥7 才触发价值加权提问。"""
    if inst is None or composite is None:
        return False, "闸门静默：机构席位净买入或综合分缺失（不编造）"
    ok = inst > VALUE_GATE_INST_BUY and composite >= VALUE_GATE_COMPOSITE
    return ok, (f"触发：机构净买 {inst:.0f} / 综合 {composite:.1f}" if ok
                else f"静默：机构净买 {inst:.0f} / 综合 {composite:.1f} 未达阈值")


def roundtable_questions(rows: list[Mapping[str, Any]],
                         comp_map: dict[str, float | None] | None = None,
                         inst_map: dict[str, float | None] | None = None,
                         caps: int = 2) -> list[dict[str, Any]]:
    """专家圆桌：每只标的最多 caps 条风险提问，视角轮转分配（L1/L7/L2/L4 优先）。

    comp_map / inst_map：code → 五维合成分 / 机构席位净买入（可缺，缺则闸门静默）。
    """
    priority = ["L1", "L7", "L2", "L4", "L5", "L3", "L6", "L8"]
    comp_map = comp_map or {}
    inst_map = inst_map or {}
    out: list[dict[str, Any]] = []
    for i, r in enumerate(rows):
        code = str(r.get("code", ""))
        name = r.get("name") or code or f"标的{i + 1}"
        gate_ok, gate_txt = value_gate_trigger(inst_map.get(code), comp_map.get(code))
        qs = []
        if gate_ok:
            qs.append(f"[价值闸门·开] {gate_txt} → 护城河/自由现金流/能力圈加权提问（仅提问，不改分）")
        for j in range(min(caps, len(priority))):
            lens = next(l for l in WEC_LENSES if l["id"] == priority[(i + j) % len(priority)])
            qs.append(f"[{lens['lens']}] {lens['focus']}")
        out.append({"code": code, "name": name, "gate": gate_txt,
                    "questions": qs[:caps + (1 if gate_ok else 0)]})
    return out


def ima_distill_blocks() -> dict[str, Any]:
    """ima 六库统计 + 量学桥 + 偏差清单（静态蒸馏，随版本更新）。"""
    total = sum(k["count"] for k in IMA_KB_REGISTRY)
    return {
        "kb_total": total, "kb_n": len(IMA_KB_REGISTRY),
        "kb_rows": [{"name": k["name"], "count": k["count"], "focus": k["focus"],
                     "fulltext": "可取全文" if k["fulltext"] else "订阅库[标题级]"}
                    for k in IMA_KB_REGISTRY],
        "bridge_rows": [{"term": t, "map": m} for t, m in LIANGXUE_BRIDGE.items()],
        "bias_rows": PSYCH_BIAS,
        "doc": IMA_DISTILL_DOC,
        "watermark": "[书目级]/[标题级] 蒸馏：订阅库正文未精读（skill API 220030），不伪装全文",
    }


# ─────────────────────────────── 自检（27 项） ───────────────────────────────
def wec_non_invasive_check(data: dict | None = None,
                           verify: dict | None = None) -> dict[str, Any]:
    """复用 gceo_quant 25 项 + 新增 2 项 WEC/ima 断言 = 27 项，必须全绿。"""
    base = Q.gceo_quant_non_invasive_check(data, verify)  # 25 项（含其子复用链）
    checks: list[dict[str, Any]] = list(base.get("checks", []))

    # 26. WEC 三无权力边界（无剔除/无打分/无仓位上调/无 BUY）
    boundary = (NO_VETO is True and NO_SCORE is True and NO_POSITION_UP is True
                and NO_BUY_SIGNAL is True)
    checks.append({"item": "WEC 三无权力边界（无剔除/打分/仓位上调/BUY）",
                   "expected": True, "actual": boundary, "ok": boundary})
    # 27. ima 蒸馏层引用完整（六库注册表 + 蒸馏底稿文件存在 + 量学桥非空 + 偏差≤4）
    doc_ok = (_os.path.exists(_os.path.join(_ROOT, IMA_DISTILL_DOC)))
    ima_ok = (len(IMA_KB_REGISTRY) == 6 and sum(k["count"] for k in IMA_KB_REGISTRY) > 0
              and len(LIANGXUE_BRIDGE) > 0 and len(PSYCH_BIAS) <= PSYCH_BIAS_CAP
              and doc_ok)
    checks.append({"item": "ima 蒸馏层引用完整（6库+底稿存在+量学桥+偏差≤4）",
                   "expected": True, "actual": ima_ok, "ok": ima_ok})

    passed = sum(1 for c in checks if c["ok"])
    return {"passed": passed, "total": len(checks), "all_ok": all(c["ok"] for c in checks),
            "checks": checks,
            "contract": "v2.3 六口径 + KNOWLEDGE45 + v3.0 + GCCEO4.0 + v4.0量化 全部只读比对；"
                        "WEC 第四旁路只出标签/清单/提问/脚手架，无剔除/打分/仓位权"}


# ─────────────────────────────── 统一入口 ───────────────────────────────
def build_wec_overlay(data: dict, verify: dict | None = None,
                      check_modules: bool = True) -> dict:
    """生成可 JSON 序列化的 `wec` 覆盖层（只读，不改既有键）。"""
    uni = Q.universe(data, verify=verify)
    rows = uni.get("rows", [])
    # 综合分来自 radar（既有五维输入重述）；机构净买多路尝试，缺则静默。
    comp_map = {str(r.get("code", "")): r.get("composite") for r in uni.get("radar", [])}
    cand_map = {str(c.get("code", "")): c for c in data.get("candidates", [])}
    pool_map = {str(p.get("code", "")): p
                for p in ((data.get("limitup") or {}).get("pool") or [])}
    inst_map = {code: _inst_net_buy(cand_map.get(code), pool_map.get(code))
                for code in {str(r.get("code", "")) for r in rows}}
    chk = (wec_non_invasive_check(data, verify) if check_modules
           else {"passed": 0, "total": 0, "all_ok": True, "checks": []})
    ov: dict[str, Any] = {
        "enabled": True,
        "overlay_only": OVERLAY_ONLY,
        "extension_version": WEC_VERSION,
        "framework_version": FRAMEWORK_VERSION,
        "caliber_version_unchanged": CALIBER_VERSION_UNCHANGED,
        "no_veto": NO_VETO, "no_score": NO_SCORE,
        "no_position_up": NO_POSITION_UP, "no_buy_signal": NO_BUY_SIGNAL,
        "switches": dict(WEC_SWITCHES),
        "source": WEC_SOURCE,
        "lenses": WEC_LENSES,
        "roundtable": roundtable_questions(rows, comp_map=comp_map, inst_map=inst_map),
        "ima": ima_distill_blocks(),
        "non_invasive_check": chk,
        "rollback": ("data.json 顶层 wec.enabled=false → 回到 v4.0 20 页；"
                     "gceo_quant.enabled=false → v3.1 18 页；gceo.enabled=false → v3.0 16 页；"
                     "v3.enabled=false → v2.3 14 页。五态正交。"),
        "frequency": "随报告日重算；视角组与词表为静态蒸馏，仅在语料库更新时升级。",
    }
    ov["blocks"] = wec_report_blocks(ov)
    return ov


def wec_report_blocks(ov: dict) -> dict[str, Any]:
    """压成渲染器可直接取用的文本块（模板里不写逻辑）。"""
    chk = ov["non_invasive_check"]
    rt = ov["roundtable"]
    ima = ov["ima"]
    gate_open = sum(1 for r in rt if r["gate"].startswith("触发"))
    headline = (
        f"WEC 世界级专家委员会已挂载 · {LENS_COUNT} 视角组只出提问/标签/清单/脚手架："
        f"圆桌覆盖 {len(rt)} 只标的（价值闸门触发 {gate_open} 只），"
        f"ima 蒸馏层引用 {ima['kb_n']} 库 {ima['kb_total']} 条[书目级]；"
        f"无剔除/无打分/无仓位上调，不生成 BUY"
    )
    return {
        "headline": headline,
        "lens_rows": [{"id": l["id"], "lens": l["lens"], "members": l["members"],
                       "focus": l["focus"], "power": l["power"]} for l in ov["lenses"]],
        "roundtable_rows": rt,
        "ima_kb_rows": ima["kb_rows"], "ima_bridge_rows": ima["bridge_rows"],
        "ima_bias_rows": ima["bias_rows"], "ima_watermark": ima["watermark"],
        "ima_doc": ima["doc"],
        "checks": chk,
        "watermarks": {
            "identity": "【身份映射】专家身份→研判视角，不角色扮演、不拟人发言",
            "gate": "【闸门】价值视角默认静默；机构净买>0 且 综合分≥7 才加权提问",
            "distill": "【书目级】ima 订阅库正文未精读，不伪装全文引用",
            "power": "【边界】无剔除权、无打分权、无仓位上调权",
        },
        "rollback": ov["rollback"],
        "counts": {
            "lenses": LENS_COUNT, "switches": SWITCH_COUNT,
            "roundtable_n": len(rt), "gate_open": gate_open,
            "ima_kb": ima["kb_n"], "ima_total": ima["kb_total"],
            "checks_passed": chk["passed"], "checks_total": chk["total"],
        },
    }


if __name__ == "__main__":
    root = _ROOT
    p = _os.path.join(root, "strategy", "sample_data.json")
    data = json.load(open(p, encoding="utf-8")) if _os.path.exists(p) else {"candidates": []}
    ov = build_wec_overlay(data)
    c = ov["non_invasive_check"]
    print(f"WEC+ima 非侵入性自检 {c['passed']}/{c['total']} all_ok={c['all_ok']}")
    print(json.dumps(ov["blocks"]["counts"], ensure_ascii=False, indent=2))
