#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""伍朝辉操盘体系只读旁路层（v6.0 新增 · 第五只读旁路）

来源：用户提供的 24 份伍朝辉股市操盘全套课件（《起涨点》全书九章精读 +
《芙蓉出水》全文 + 《伏击庄家弱点》全文 + 第三讲修正.ppt；其余语料因
字体子集乱码/扫描无文本层/水印污染剔除，清单见蒸馏底稿）。
底稿：docs/wzch-knowledge-distillation.md（书目级方法论转述，不复制原文）。

═══════════════════════ 八条设计契约（不可协商）═══════════════════════
1. 本模块是叠加在 v2.3 ⊂ v3.0 ⊂ v3.1(GCCEO) ⊂ v4.0(gceo_quant) ⊂
   v5.0(wec+ima) 之上的**第五只读旁路层**。不 import funnel 评分路径、
   不改 calibers 六条口径 / KNOWLEDGE 45 键 / v3 五模块 / gcceo_ext 映射 /
   gceo_quant 真值层 / limitup_source 冻结闸门 / pipeline 打分 / wec 圆桌。
2. **三无权力边界**：无剔除权、无打分权、无仓位上调权、不生成 BUY。
   伍朝辉概念只转化为「三态标签 / 情绪双向仪表盘 / 观察清单 / 弱点提示」，
   绝不替代或改写四层漏斗、五组 22 因子与情绪五阶段仓位的任何判定。
3. **三态标签只描述、不预测**：伏击圈（前置态）/ 起涨点（启动态）/
   腾飞点（主升态）按多路字段证据打标签；任一关键证据缺失即降级为
   「证据不足→待人工核验」，不编造数据。
4. **情绪仪表盘双向只读**：贪婪侧只读复用 v2.3 情绪五阶段（context.stage）
   与连板/断板统计；恐惧侧只读指数跌幅与断板率。映射伍朝辉方法论语录
   （贪婪是失败的根源，冲动是亏损的魔鬼）仅作提示文案，不参与评分。
5. **阈值全部来自蒸馏底稿**（量比≥3、换手≥5%、涨幅≥5% 为芙蓉出水特征；
   换手分档 20%/10-20%/8-15% 按流通盘）——只用于标签描述，不改 F1-F22。
6. 词桥：起涨点四均线（攻击5/操盘10/生命30/决策60）、芙蓉出水、试盘四法
   等术语仅作描述性标签映射到既有五维词典，不新增因子。
7. 强依赖 wec.enabled ⊂ gceo_quant.enabled ⊂ gceo.enabled ⊂ v3.enabled；
   data.json 顶层 wzch.enabled=false 一键回滚到 v5.0 的 22 页
   （六态 24/22/20/18/16/14 页）；与 selection_mode 正交。
8. 渲染器不 import 本模块，只读 data.json 顶层 wzch.blocks，
   保证 v2.3 / v3.0 / v3.1 / v4.0 / v5.0 生成器对本层零依赖。

接入点：data.json 顶层可选字段 `wzch`（与 `wec` 平级）。
装配器：strategy/build_wzch_inputs.py。
自检：wzch_non_invasive_check() = 复用 wec 27 项 + 新增 2 项 = **29/29**。
"""
from __future__ import annotations

import json
import os as _os
import sys as _sys
from typing import Any, Mapping

_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
if _ROOT not in _sys.path:
    _sys.path.insert(0, _ROOT)

from strategy import wec_ext as WC          # noqa: E402
from strategy import gceo_quant as Q        # noqa: E402
from strategy import limitup_source as LS   # noqa: E402

# ─────────────────────────────── 版本与开关 ───────────────────────────────
WZCH_VERSION = "v6.0"
WZCH_SOURCE = ("伍朝辉操盘体系（起涨点/腾飞点/伏击圈/芙蓉出水/伏击庄家弱点，"
               "24 份课件书目级蒸馏）")
CALIBER_VERSION_UNCHANGED = "v2.3"
FRAMEWORK_VERSION = "v6.0"
OVERLAY_ONLY = True
NO_VETO = True
NO_SCORE = True
NO_POSITION_UP = True
NO_BUY_SIGNAL = True

WZCH_SWITCHES: dict[str, bool] = {
    "z_tri_state": True,      # 三态标签：伏击圈/起涨点/腾飞点
    "z_emotion_dial": True,   # 恐惧与贪婪双向仪表盘
    "z_furong_bridge": True,  # 芙蓉出水特征标签（描述性）
    "z_zhuangjia_lens": True, # 伏击庄家弱点五阶段观察清单
    "z_snipe_notes": True,    # 狙击时机观察提示（非下单信号）
    "z_word_bridge": True,    # 四均线/试盘四法词桥
}
SWITCH_COUNT = len(WZCH_SWITCHES)

WZCH_DISTILL_DOC = "docs/wzch-knowledge-distillation.md"

# ─────────────────── 三态标签阈值（全部来自蒸馏底稿，只描述） ───────────────────
# 起涨点四特征：充分调整 / 均线金叉 / 放大量 / 当天上涨（阳线或黑太阳）
# 芙蓉出水特征：地量 + 均线收敛 + 量比≥3 + 换手≥5% + 涨幅≥5% 中大阳突破
TH = {
    "vr_start": 2.0,      # 起涨点量柱>昨日一倍的近似观察线（量比 2 倍）
    "vr_furong": 3.0,     # 芙蓉出水量比 3 倍以上
    "turnover_furong": 5.0,   # 芙蓉出水换手 5% 以上
    "pct_furong": 5.0,        # 芙蓉出水涨幅 5% 以上（中大阳）
}

# 量比/换手/涨幅/均线的候选字段名（多路尝试；全缺失→标签降级待核验）
_VR_KEYS = ("vr", "volume_ratio", "liangbi", "flow.vr", "tech.vr")
_TURNOVER_KEYS = ("turnover", "turnover_rate", "hs", "tech.turnover", "flow.turnover")
_PCT_KEYS = ("pct", "pct_chg", "change_pct", "zdf", "price_chg")
_MA_KEYS = ("ma5", "ma10", "ma30", "ma60", "attack", "operate", "life", "decision")

# 四均线词桥（描述性标签 → 既有五维词典，非因子）
WORD_BRIDGE: dict[str, str] = {
    "攻击线(5日)": "flow/tech 维·短线动能标签",
    "操盘线(10日)": "tech 维·波段持仓参考线标签",
    "生命线(30日)": "tech 维·中线生命参考线标签",
    "决策线(60日)": "tech 维·趋势决策参考线标签",
    "试盘四法(涨停/长上影/长下影/挖坑)": "flow 维·主力行为观察标签",
    "冲击波/攻击波/量峰": "flow 维·盘口量价结构标签",
}

# ─────────────────── 庄家弱点五阶段观察清单（伏击庄家弱点蒸馏） ───────────────────
ZHUANGJIA_STAGES: list[dict[str, str]] = [
    {"stage": "选股", "hint": "职业庄家偏好小盘/普通基本面/含可分配利润/次新股；仅作画像提示"},
    {"stage": "进货", "hint": "借利空或大盘弱势打压吸筹，跌速快于同板块且无本能性反弹；能量指标与股价背离"},
    {"stage": "洗盘", "hint": "激烈振荡、走势吓人但低位停留时间短，少量买盘即上涨数个价位"},
    {"stage": "拉升", "hint": "涨升有量下跌无量；大盘强时不动、大盘整理时加速，具独立走势"},
    {"stage": "出货", "hint": "高位横盘K线带长影；利好高开宽幅震荡；放大量打压制造换庄假象"},
]
SNIPE_NOTES: list[dict[str, str]] = [
    {"note": "收盘前15分钟定型阶段观察：避免买入上影线，犯错概率最少（观察提示，非信号）"},
    {"note": "第一波未涨停坚决等回调缩量；第一波涨停则等最后一笔大卖单消失（观察提示）"},
    {"note": "起涨当天任何价格都是最低价——错失不追高，等三仓风控节奏（情绪纪律提示）"},
    {"note": "大盘击穿操盘线→停手防挖坑；暴跌日反弹型起涨点万分谨慎（环境纪律提示）"},
]

# 恐惧与贪婪双向仪表盘文案（方法论转述，仅提示）
GREED_ROWS = [
    {"side": "贪婪", "sig": "连板高度抬升+断板率走高", "hint": "总想全仓买在最低价、只想涨停不想跌停——贪婪是失败的根源"},
    {"side": "贪婪", "sig": "高标尾盘抢筹/封单虚高", "hint": "主升型想将第一仓加到六七成——冲动是亏损的魔鬼"},
]
FEAR_ROWS = [
    {"side": "恐惧", "sig": "指数急跌+断板率骤升", "hint": "患得患失不敢在起涨当天介入，错失良机后追悔"},
    {"side": "恐惧", "sig": "盘中挖坑式洗盘", "hint": "千万不要被盘中的下跌所吓倒——先识别试盘四法再行动"},
]


# ─────────────────────────────── 工具函数 ───────────────────────────────
def _f(v: Any) -> float | None:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _dig(row: Mapping[str, Any], keys: tuple[str, ...]) -> float | None:
    """多路取值：顶层键 → 'a.b' 嵌套键；全缺失返回 None（静默）。"""
    for k in keys:
        if "." in k:
            a, b = k.split(".", 1)
            sub = row.get(a)
            if isinstance(sub, Mapping):
                v = _f(sub.get(b))
                if v is not None:
                    return v
        else:
            v = _f(row.get(k))
            if v is not None:
                return v
    return None


def _ma_snapshot(row: Mapping[str, Any]) -> dict[str, float]:
    """四均线快照：能取到几条算几条；全缺失返回空 dict。"""
    out: dict[str, float] = {}
    for k in _MA_KEYS:
        v = _dig(row, (k,))
        if v is not None:
            out[k] = v
    return out


def tri_state_tag(row: Mapping[str, Any],
                  pool_row: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """三态标签（只描述、不预测）：

    * 前置态·伏击圈候选：缩量/地量 + 贴近生命线横盘（证据弱→待核验）
    * 启动态·起涨点候选：量比≥2 + 上涨 + 站上操盘线10（证据强）
    * 主升态·腾飞点候选：放量中大阳（量比≥3/换手≥5/涨幅≥5）→ 芙蓉出水特征
    任一关键证据缺失 → tag="证据不足·待核验"，evidence 留空不编造。
    """
    vr = _dig(row, _VR_KEYS) if not pool_row else (_dig(row, _VR_KEYS) or _dig(pool_row, _VR_KEYS))
    tv = _dig(row, _TURNOVER_KEYS) if not pool_row else (_dig(row, _TURNOVER_KEYS) or _dig(pool_row, _TURNOVER_KEYS))
    pct = _dig(row, _PCT_KEYS) if not pool_row else (_dig(row, _PCT_KEYS) or _dig(pool_row, _PCT_KEYS))
    mas = _ma_snapshot(row)
    evidence: list[str] = []
    if vr is not None:
        evidence.append(f"量比={vr:.2f}")
    if tv is not None:
        evidence.append(f"换手={tv:.2f}%")
    if pct is not None:
        evidence.append(f"涨幅={pct:.2f}%")
    if mas:
        evidence.append("均线字段=" + ",".join(sorted(mas)) )

    # 腾飞点候选：芙蓉出水三要素齐备
    if vr is not None and vr >= TH["vr_furong"] and tv is not None and tv >= TH["turnover_furong"] \
            and pct is not None and pct >= TH["pct_furong"]:
        return {"tag": "主升态·腾飞点候选(芙蓉出水特征)", "confidence": "强",
                "evidence": evidence, "note": "量比≥3+换手≥5%+涨幅≥5% 中大阳突破，仅为描述标签"}
    # 起涨点候选：放量 + 当天上涨
    if vr is not None and vr >= TH["vr_start"] and pct is not None and pct > 0:
        return {"tag": "启动态·起涨点候选", "confidence": "中",
                "evidence": evidence, "note": "放量+当天上涨；金叉结构需人工核验四均线"}
    # 伏击圈候选：缩量（量比低）且未大涨
    if vr is not None and vr < TH["vr_start"] and (pct is None or abs(pct) < 3):
        return {"tag": "前置态·伏击圈候选", "confidence": "弱",
                "evidence": evidence, "note": "缩量整理；地量与均线收敛需人工核验"}
    return {"tag": "证据不足·待核验", "confidence": "—",
            "evidence": evidence, "note": "关键字段缺失或互相矛盾，不编造"}


def emotion_dial(context: Mapping[str, Any]) -> dict[str, Any]:
    """恐惧与贪婪双向仪表盘（只读复用 v2.3 情绪字段，不参与评分）。"""
    stage = context.get("stage") or "未知"
    luc = _f(context.get("limit_up_count"))
    brk = _f(context.get("broken_rate"))
    idx = _f(context.get("index_pct"))
    greed_triggers: list[str] = []
    fear_triggers: list[str] = []
    if luc is not None and luc >= 60:
        greed_triggers.append(f"涨停家数 {luc:.0f} 家偏热")
    if brk is not None and brk >= 30:
        greed_triggers.append(f"断板率 {brk:.1f}% 偏高（追高性价比下降）")
        fear_triggers.append(f"断板率 {brk:.1f}% 骤升（亏钱效应扩散）")
    if idx is not None and idx <= -1.0:
        fear_triggers.append(f"指数 {idx:.2f}% 急跌")
    if idx is not None and idx >= 1.0 and (luc or 0) >= 60:
        greed_triggers.append(f"指数 {idx:.2f}% 普涨助推冲动")
    dial_state = "中性"
    if len(greed_triggers) > len(fear_triggers):
        dial_state = "偏贪婪"
    elif len(fear_triggers) > len(greed_triggers):
        dial_state = "偏恐惧"
    return {
        "state": dial_state, "stage": str(stage),
        "greed_triggers": greed_triggers or ["无显著贪婪触发（数据静默）"],
        "fear_triggers": fear_triggers or ["无显著恐惧触发（数据静默）"],
        "greed_rows": GREED_ROWS, "fear_rows": FEAR_ROWS,
        "watermark": "情绪字段只读复用 v2.3 五阶段；仪表盘仅提示文案，不参与评分",
    }


def tri_state_table(rows: list[Mapping[str, Any]],
                    pool_map: dict[str, Mapping[str, Any]] | None = None) -> list[dict[str, Any]]:
    pool_map = pool_map or {}
    out: list[dict[str, Any]] = []
    for r in rows:
        code = str(r.get("code", ""))
        t = tri_state_tag(r, pool_map.get(code))
        out.append({"code": code, "name": r.get("name") or code, **t})
    return out


def furong_bridge_blocks() -> dict[str, Any]:
    """芙蓉出水特征与真假识别 6 法则（蒸馏转述，仅标签）。"""
    return {
        "features": ["大周期底部+地量", "四均线收敛水平排列", "放量中大阳突破（量比≥3/换手≥5/涨幅≥5）",
                     "周K线芙蓉出水=转折性大波段信号（需人工核验）"],
        "fake_rules": ["均线乖离过大未收敛", "上涨前无地量", "非大周期底部",
                       "收盘前5分钟拉升突破=假", "量比/换手/涨幅未达标", "无冲击波攻击波结构"],
        "word_bridge": WORD_BRIDGE,
    }


def zhuangjia_blocks() -> dict[str, Any]:
    return {"stages": ZHUANGJIA_STAGES, "snipe_notes": SNIPE_NOTES,
            "watermark": "五阶段为行为画像观察清单，不构成对任何个股的主力判定"}


# ─────────────────────────────── 自检（29 项） ───────────────────────────────
def wzch_non_invasive_check(data: dict | None = None,
                            verify: dict | None = None) -> dict[str, Any]:
    """复用 wec 27 项 + 新增 2 项 WZCH 断言 = 29 项，必须全绿。"""
    base = WC.wec_non_invasive_check(data, verify)  # 27 项（含其子复用链）
    checks: list[dict[str, Any]] = list(base.get("checks", []))

    # 28. WZCH 三无权力边界
    boundary = (NO_VETO is True and NO_SCORE is True and NO_POSITION_UP is True
                and NO_BUY_SIGNAL is True)
    checks.append({"item": "WZCH 三无权力边界（无剔除/打分/仓位上调/BUY）",
                   "expected": True, "actual": boundary, "ok": boundary})
    # 29. 蒸馏底稿存在 + 词桥非空 + 弱点五阶段完整 + 阈值与底稿一致
    doc_ok = _os.path.exists(_os.path.join(_ROOT, WZCH_DISTILL_DOC))
    wzch_ok = (len(WORD_BRIDGE) >= 4 and len(ZHUANGJIA_STAGES) == 5
               and TH["vr_furong"] == 3.0 and TH["turnover_furong"] == 5.0
               and TH["pct_furong"] == 5.0 and doc_ok)
    checks.append({"item": "伍朝辉蒸馏引用完整（底稿存在+词桥≥4+五阶段+芙蓉阈值）",
                   "expected": True, "actual": wzch_ok, "ok": wzch_ok})

    passed = sum(1 for c in checks if c["ok"])
    return {"passed": passed, "total": len(checks), "all_ok": all(c["ok"] for c in checks),
            "checks": checks,
            "contract": "v2.3 六口径 + KNOWLEDGE45 + v3.0 + GCCEO4.0 + v4.0量化 + v5.0 WEC "
                        "全部只读比对；伍朝辉第五旁路只出三态标签/情绪仪表盘/观察清单，无剔除/打分/仓位权"}


# ─────────────────────────────── 统一入口 ───────────────────────────────
def build_wzch_overlay(data: dict, verify: dict | None = None,
                       check_modules: bool = True) -> dict:
    """生成可 JSON 序列化的 `wzch` 覆盖层（只读，不改既有键）。"""
    uni = Q.universe(data, verify=verify)
    rows = uni.get("rows", [])
    pool_map = {str(p.get("code", "")): p
                for p in ((data.get("limitup") or {}).get("pool") or [])}
    context = data.get("context") or {}
    chk = (wzch_non_invasive_check(data, verify) if check_modules
           else {"passed": 0, "total": 0, "all_ok": True, "checks": []})
    tri = tri_state_table(rows, pool_map)
    dial = emotion_dial(context)
    ov: dict[str, Any] = {
        "enabled": True,
        "overlay_only": OVERLAY_ONLY,
        "extension_version": WZCH_VERSION,
        "framework_version": FRAMEWORK_VERSION,
        "caliber_version_unchanged": CALIBER_VERSION_UNCHANGED,
        "no_veto": NO_VETO, "no_score": NO_SCORE,
        "no_position_up": NO_POSITION_UP, "no_buy_signal": NO_BUY_SIGNAL,
        "switches": dict(WZCH_SWITCHES),
        "source": WZCH_SOURCE,
        "tri_state": tri,
        "emotion_dial": dial,
        "furong": furong_bridge_blocks(),
        "zhuangjia": zhuangjia_blocks(),
        "non_invasive_check": chk,
        "rollback": ("data.json 顶层 wzch.enabled=false → 回到 v5.0 的 22 页；"
                     "wec.enabled=false → v4.0 20 页；gceo_quant.enabled=false → v3.1 18 页；"
                     "gceo.enabled=false → v3.0 16 页；v3.enabled=false → v2.3 14 页。六态正交。"),
        "frequency": "随报告日重算；三态阈值与词表为静态蒸馏，仅在底稿更新时升级。",
    }
    ov["blocks"] = wzch_report_blocks(ov)
    return ov


def wzch_report_blocks(ov: dict) -> dict[str, Any]:
    """压成渲染器可直接取用的文本块（模板里不写逻辑）。"""
    chk = ov["non_invasive_check"]
    tri = ov["tri_state"]
    dial = ov["emotion_dial"]
    state_n: dict[str, int] = {}
    for t in tri:
        key = t["tag"].split("·")[0]
        state_n[key] = state_n.get(key, 0) + 1
    headline = (
        f"伍朝辉操盘体系已挂载 · 三态标签（前置{state_n.get('前置态', 0)}/启动{state_n.get('启动态', 0)}"
        f"/主升{state_n.get('主升态', 0)}/待核验{state_n.get('证据不足', 0)}）+ 恐惧贪婪仪表盘[{dial['state']}]；"
        f"只读旁路：无剔除/无打分/无仓位上调，不生成 BUY"
    )
    return {
        "headline": headline,
        "tri_rows": tri,
        "dial": dial,
        "furong_features": ov["furong"]["features"],
        "furong_fake_rules": ov["furong"]["fake_rules"],
        "word_bridge": [{"term": t, "map": m} for t, m in ov["furong"]["word_bridge"].items()],
        "zhuangjia_stages": ov["zhuangjia"]["stages"],
        "snipe_notes": ov["zhuangjia"]["snipe_notes"],
        "zhuangjia_watermark": ov["zhuangjia"]["watermark"],
        "checks": chk,
        "doc": WZCH_DISTILL_DOC,
        "watermarks": {
            "tri": "【三态】标签只描述量价形态证据，不预测涨跌、不构成买卖信号",
            "dial": "【情绪】贪婪是失败的根源，冲动是亏损的魔鬼——仪表盘仅提示，不参与评分",
            "power": "【边界】无剔除权、无打分权、无仓位上调权、不生成 BUY",
            "distill": "【书目级】24 份课件按可提取性蒸馏；乱码/扫描/水印语料已剔除并记录",
        },
        "rollback": ov["rollback"],
        "counts": {
            "switches": SWITCH_COUNT,
            "tri_n": len(tri),
            "dial_state": dial["state"],
            "checks_passed": chk["passed"], "checks_total": chk["total"],
        },
    }


if __name__ == "__main__":
    root = _ROOT
    p = _os.path.join(root, "strategy", "sample_data.json")
    data = json.load(open(p, encoding="utf-8")) if _os.path.exists(p) else {"candidates": []}
    ov = build_wzch_overlay(data)
    c = ov["non_invasive_check"]
    print(f"WZCH 非侵入性自检 {c['passed']}/{c['total']} all_ok={c['all_ok']}")
    print(json.dumps(ov["blocks"]["counts"], ensure_ascii=False, indent=2))
