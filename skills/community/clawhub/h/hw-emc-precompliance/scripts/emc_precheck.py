#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EMC 预一致性与整改可量产门禁检查（hw-emc-precompliance，纯标准库）。

原则：
  1. λ/20 是经验量级门槛（缝长/孔径/线缆缝隙长度与波长的关系），不是精确的屏蔽效能公式。
  2. 统计占比与历史有效率摘自总纲案例统计，不等于本板根因概率，也不承诺整改后必过。
  3. 手改样机（飞线、手贴铜箔）没有 SMT/量产可复制工艺替代时，判「不可投产转化」阻断项。
  4. 标准限值与试验等级不凭记忆写死成法定判据，输出核对清单并标 [待确认] 以正式标准文本为准。
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys

C_M_S = 299792458.0

STATISTICAL_CONTEXT = {
    "source": "摘自《硬件技能改进_四轮挖掘总纲_20261228》（1480 例 EMC 案例统计/关联数据与整改有效率）",
    "sample_size_cases": 1480,
    "figures": {
        "RE_largest_share": "RE 占 12.0% 为最大项（总纲未给出该项具体分母口径，不据此推算本板概率）",
        "power_filter_improper": "电源滤波不当 32%",
        "poor_grounding_factor": "接地不良 +40%",
        "enclosure_factor": "外壳相关 27%",
        "software_watchdog_factor": "软件看门狗相关 +35%",
        "environment_misjudgment": "测试环境误判 +18%",
        "filter_remedy_effectiveness": "滤波类整改历史有效率 83.4%",
        "ferrite_remedy_effectiveness": "铁氧体类整改历史有效率 57.6%",
    },
    "disclaimer": "上述百分比是案例统计分布或关联因素比例，分母口径未逐项核验；它们不是本板各根因的概率，也不构成整改通过率承诺。",
}

STANDARD_INFO = {
    "GB/T18268.1-2025": {
        "title": "测量、控制和实验室用的电设备 电磁兼容性要求 第 1 部分：通用要求",
        "iec_relation": "对应 IEC 61326-1:2020 技术体系（具体采标程度与差异条款以标准正式文本前言为准 [待确认]）",
        "aliases": ["gb/t 18268.1-2025", "gb/t18268.1-2025", "gbt18268.1-2025", "gb18268", "iec61326-1", "iec 61326-1"],
    }
}

CATEGORIES = {
    "RE": [
        ("确认是真实辐射超标而非测试环境假象", "先查暗室/场地底噪（关掉被测件测本底）、天线与线缆校准系数、极化方向（垂直/水平都测）、测试桌与接地参考板布置；统计中环境误判占 18%，不要一上来就改板。"),
        ("定位超标频点与谐波源", "用近场探头在板子上扫超标频点的最强区域；对照时钟频率倍数关系（如 24/25/27 MHz 晶振、DDR 时钟、DC-DC 开关频率及其倍频），把超标频点钉到具体模块。"),
        ("查共模电流路径（线缆辐射）", "RE 超标最常见天线是引出的电源线/信号线：用电流卡钳测线缆共模电流，断开非必要外接线（只留供电）对比频谱变化，判断辐射主要来自机壳缝隙还是外部线缆。"),
        ("查回流路径与地分割", "高速信号跨分割走线会迫使回流绕路形成大环路；核对时钟/高速线下方参考地平面完整，必要时补缝合电容或过孔。"),
        ("结构缝隙与滤波收敛后复测", "核对 λ/20 缝隙门槛（1 GHz 约 15 mm、6 GHz 约 2.5 mm）；滤波电容就近回流、共模电感方向正确；每次只改一个变量并记录频谱差值。"),
    ],
    "CE": [
        ("先区分电源端传导与信号端口传导", "确认测试端口（交流/直流电源端口 vs 信号线端口）和频段分布（150 kHz 起始段的开关电源噪声 vs 中高频段），核对 LISN 阻抗与接地。"),
        ("按开关频率与谐波归因 DC-DC", "开关电源基波和倍频超标时，先查输入/输出 π 型或 LC 滤波的回路面积（热环路最小化）、续流二极管/同步管振铃（RC 吸收或栅极电阻调整）、共模扼流圈感量与寄生电容。"),
        ("差模与共模分离", "差模噪声靠 X 电容+差模电感，共模靠 Y 电容（注意安规耐压与漏电流限制）与共模电感；盲目加 Y 电容可能把共模噪声引到参考地造成其他频段反弹。"),
    ],
    "ESD": [
        ("复现确认失效模式与放电路径", "记录接触/空气放电电压、极性、具体打点和失效现象（复位/死机/数据错/永久损坏）；统计中环境误判同样适用——先确认试验台、耦合板与接地电阻符合规范。"),
        ("泄放路径与保护器件就近原则", "ESD 能量要先被外壳/泄放路径引走，不能穿过 MCU 地平面；TVS 二极管必须紧靠接口入口，接地引线短而宽（寄生电感每 1 nH 在快上升沿产生显著尖峰），严禁 TVS 后走长支路进芯片。"),
        ("接口滤波与软件容错配合", "按键/复位线加 RC（如 1kΩ + 1nF，结合电平门限核算）或 ESD 器件；软件侧检查窗口看门狗/独立看门狗配置（统计关联软件看门狗 +35%——注意看门狗只能复位恢复，不能阻止复位发生，也不能替代硬件泄放）。"),
    ],
    "EFT": [
        ("区分电源端口注入与信号线耦合", "EFT 是高频重复瞬变群脉冲，重点查耦合钳/耦合网络参数与接地参考面；确认失效是通信误码还是 MCU 跑飞。"),
        ("信号滤波与隔离", "长电缆信号口入口加共模电感 + 对机壳地小电容（射频泄放路径），电源入口查共模扼流圈饱和特性（额定电流下感量跌落）。"),
        ("地弹与复位电路抗扰", "检查复位引脚走线是否紧靠板边/接口（感应尖峰触发复位），复位 RC 滤波靠近芯片引脚，必要时检查 BOR（欠压复位）阈值设置。"),
    ],
    "SURGE": [
        ("核对防雷/浪涌拓扑与泄放级间配合", "大浪涌能量靠压敏电阻 GDT/大功率 TVS 分级泄放，检查前级与后级之间是否有足够的退耦阻抗（电感/电阻），防止前级未动作后级 TVS 先烧毁。"),
        ("接地与绝缘距离", "检查泄放回路是否经过信号地引起大电流抬地；浪涌后绝缘与安规间距是否被碳化击穿破坏。"),
    ],
    "RS": [
        ("判断射频场耦合入口", "射频辐射抗扰超标时区分是线缆感应电流灌入接口，还是孔缝进入后耦合到高阻节点（复位/模拟前端）。"),
        ("敏感节点局部去耦与结构屏蔽", "高阻模拟输入与复位线加小电容到干净地并缩短走线；对悬空未用 IO 不要浮空（防天线效应）。"),
    ],
    "CS": [
        ("核对注入位置与去耦网络", "射频传导抗扰从电缆注入共模电流，检查端口滤波器在 80% AM 调制下的有效接地与电容自谐振频率（高频段普通大容量电解/陶瓷电容可能呈感性）。"),
    ],
    "DIP": [
        ("核对电压跌落/短时中断保持与复位策略", "区分设备应当「保持工作（判据 A）」还是「允许复位但不得损坏或丢配置（判据 B/C）」；检查大容量储能电容容值/ESR、掉电检测（brown-out）阈值与保存现场逻辑。"),
    ],
}

STANDARD_ITEMS = {
    "enclosure": "机壳端口：外壳缝隙、通风孔/显示屏开口、接缝导电连续性（导电衬垫压缩量与腐蚀接触）、静电放电（ESD）与射频辐射抗扰（RS）耦合路径核对",
    "power_ac": "交流电源端口：电源线滤波器（共模/差模）安装位置、滤波电容对保护地的漏电与安规认证、浪涌/EFT/电压跌落端口耐受设计核对",
    "power_dc": "直流电源端口：直流线进入机壳处的共模扼流圈与滤波、长线天线效应评估、电池供电设备的电池线耦合抑制核对",
    "signal_io": "信号/控制端口：按电缆长度分类（短电缆/长电缆，长度界限以正式标准文本 [待确认]）选择滤波与浪涌防护，屏蔽电缆屏蔽层在入口处的 360° 低阻端接核对",
    "performance": "性能判据核对：试验中允许的性能降级等级（判据 A：预期性能内正常工作；判据 B：暂时降低但可自行恢复；判据 C：需操作者干预或系统复位）适用条款与设备分类 [待确认：以 GB/T 18268.1-2025 正式文本及认证机构受理口径为准]",
}

HAND_METHOD_TYPES = {"flywire", "copper_tape", "hand_wound_ferrite", "manual_shield_patch", "wire_bridge", "hand_tape"}
MANUAL_WORDS = ("手工", "手动贴", "手贴", "飞线", "铜箔胶带", "手焊", "手缠", "临时剪")


def slit_check(lengths_mm, freqs_mhz=None):
    if not lengths_mm:
        raise ValueError("至少提供一个缝隙长度 length_mm")
    for x in lengths_mm:
        if x <= 0:
            raise ValueError("缝隙长度必须为正数")
    freqs = freqs_mhz or [1000.0, 6000.0]
    rows = []
    for f in freqs:
        if f <= 0:
            raise ValueError("频率必须为正数")
        lam_mm = C_M_S / (f * 1e6) * 1000.0
        limit_mm = lam_mm / 20.0
        for L in lengths_mm:
            rows.append({
                "freqMHz": f, "wavelengthMm": round(lam_mm, 4), "lambda20LimitMm": round(limit_mm, 4),
                "slitLengthMm": L, "ratioOfLimit": round(L / limit_mm, 3),
                "exceedsLambda20": L > limit_mm,
            })
    exceed = sorted({r["slitLengthMm"] for r in rows if r["exceedsLambda20"]})
    return {
        "metric": "λ/20 经验缝隙尺度门槛（λ = c/f，c = 299792458 m/s）",
        "allSlitLengthsMm": lengths_mm,
        "checks": rows,
        "summaryNote": ("存在超过最高核查频率对应 λ/20 门槛的缝隙/开口长度：" + ", ".join(f"{x}mm" for x in exceed) if exceed else "给定缝隙长度未超核查频率的 λ/20 门槛（仍不代表整机屏蔽效能合格）"),
        "limitations": [
            "λ/20 只是缝隙尺度经验参考线：屏蔽效能还取决于缝隙深度/波导截止、接缝导电接触电阻、内部激励场强与馈线电缆天线效应。",
            "最高核查频率由实际电路最高谐波/边沿能量与产品标准测试上限共同决定；若只看 1 GHz 但时钟谐波到 4 GHz，应按更高频率核算。",
        ],
    }


def triage(category):
    cat = (category or "").upper()
    if cat not in CATEGORIES:
        raise ValueError(f"不支持的 EMC 测试类别 {category!r}，可选：{', '.join(sorted(CATEGORIES))}")
    steps = [{"order": i + 1, "focus": s[0], "action": s[1]} for i, s in enumerate(CATEGORIES[cat])]
    return {
        "category": cat,
        "orderedSteps": steps,
        "statisticalContext": STATISTICAL_CONTEXT,
        "readingRule": "按顺序先排环境与耦合路径、再定位频源/注入点、最后改电路；统计百分比只用于提示别忽略常见因素，不能据此跳过本板测量直接断言根因。",
    }


def remedy_check(plan):
    findings, unverified = [], []
    items = plan.get("items")
    if not isinstance(items, list) or not items:
        return {"verdict": "invalid_plan", "findings": [{"id": "R-PLAN-EMPTY", "severity": "ERROR", "detail": "plan.items 必须是非空数组"}],
                "summary": {"errors": 1, "warnings": 0}, "unverified": unverified}

    for idx, it in enumerate(items, 1):
        tag = f"#{idx} {str(it.get('fix', ''))[:40]}"
        mtype = str(it.get("method_type", "")).strip().lower()
        proto_only = bool(it.get("prototype_only", False)) or mtype in HAND_METHOD_TYPES
        smt_alt = str(it.get("smt_alternative", "") or "").strip()
        alt_has_manual_word = any(w in smt_alt for w in MANUAL_WORDS)

        if proto_only and (not smt_alt or alt_has_manual_word):
            why = "标记为手改样机手段" if proto_only else f"替代工艺描述仍含手工做法关键词"
            findings.append({
                "id": "EMC-REMEDY-NOT-PRODUCIBLE", "severity": "ERROR", "item": tag,
                "detail": f"{why}，但没有给出 SMT/量产可自动复制的替代工艺（当前 smt_alternative={smt_alt!r}）。样机飞线或随手贴的铜箔形状，回流焊产线与装配线复制不出来。",
                "action": "转化为量产方案：如改用贴片共模电感/π 型滤波阵列回流焊、模切导电衬垫/屏蔽罩固定结构、增加过孔缝合阵列、在 PCB 层叠固定屏蔽地平面，再重新验证效果。",
            })
        if it.get("smt_alternative") and it.get("smt_alternative_verified") is False:
            findings.append({
                "id": "EMC-SMT-ALT-UNVERIFIED", "severity": "WARN", "item": tag,
                "detail": "已提出 SMT 量产替代方案，但尚未验证量产工艺版本本身的整改效果（手改 2 cm 铜箔有效不等于换成 1 nH 封装寄生电感的贴片件后同样有效）。",
                "action": "用真实量产 PCB 和 SMT 贴装件做整改复测，不能只测手改样机。",
            })
        if it.get("verified_a_b") is not True:
            findings.append({
                "id": "EMC-REMEDY-AB-NOT-ISOLATED", "severity": "WARN", "item": tag,
                "detail": "未确认是否做了单变量 A/B 对照（一次同时改多处或测试环境漂移时，无法归因是哪项整改真正压下超标点）。",
                "action": "记录每次整改前后同一频点的峰值/准峰值差值（dB），控制线缆位置、天线极化与温升一致。",
            })
        if "ferrite" in mtype:
            unverified.append(f"{tag}：铁氧体类整改总纲统计有效率 57.6%（并非万能），且铁氧体在额定电流偏磁下阻抗下降、高频自谐振变化须实测。")
        if "filter" in mtype or "capacitor" in mtype:
            unverified.append(f"{tag}：滤波类整改总纲统计有效率 83.4%（历史统计非本板承诺）；电容安装回路寄生电感与回流接地点决定高频滤波效果。")

    errs = sum(1 for f in findings if f["severity"] == "ERROR")
    warns = sum(1 for f in findings if f["severity"] == "WARN")
    unverified.extend([
        "整改后的可量产验证必须基于正式 PCB 版本、SMT 工艺与正式结构件，手改飞线/铜箔验证通过不得作为量产放行证据。",
        "安规联动：把 Y 电容、跨接电容、屏蔽层接机壳地等改动带入量产前，必须重新核对耐压、爬电距离与漏电流安规要求。",
    ])
    return {
        "verdict": "blocked_not_producible" if errs else ("pass_with_unverified" if (warns or unverified) else "checked_no_issues"),
        "summary": {"errors": errs, "warnings": warns},
        "findings": findings,
        "unverified": unverified,
        "statisticalContext": STATISTICAL_CONTEXT,
        "productionGateNote": "EMC 整改闭环 = 找到物理耦合路径 → 样机验证机理 → 转成 SMT/结构量产设计 → 正式样机复测确认。缺第三步就是手改样机陷阱。",
    }


def standard_check(part="GB/T18268.1-2025", scope="all"):
    key_norm = (part or "").lower().replace(" ", "").replace("/", "")
    matched_key = None
    for k, info in STANDARD_INFO.items():
        if key_norm == k.lower().replace(" ", "").replace("/", "") or any(a.replace(" ", "").replace("/", "") in key_norm for a in info["aliases"]):
            matched_key = k
            break
    if matched_key is None:
        return {"error": f"内置标准目录未收录 {part!r}，目前收录：GB/T18268.1-2025（对应 IEC 61326-1:2020 体系）。其他产品标准须查正式文本。", "supported": list(STANDARD_INFO)}
    info = STANDARD_INFO[matched_key]
    selected = list(STANDARD_ITEMS) if scope == "all" else [scope]
    bad_scope = [s for s in selected if s not in STANDARD_ITEMS]
    if bad_scope:
        return {"error": f"未知 scope: {bad_scope}", "supportedScopes": ["all"] + list(STANDARD_ITEMS)}
    return {
        "standard": matched_key,
        "title": info["title"],
        "iecRelation": info["iec_relation"],
        "scope": scope,
        "checklist": [{"item": s, "focus": STANDARD_ITEMS[s], "status": "CHECKLIST_ONLY"} for s in selected],
        "officialTextMustConfirm": [
            "具体端口适用试验项目与严酷等级（如接触/空气放电电压等级、射频场强 V/m 或 V、测试频率范围）",
            "限值线（dBµV/m 或 dBµV）与频段分段、准峰值/峰值/平均值检波器选择",
            "性能判据 A/B/C 在本产品类别下的具体应用与豁免条件",
        ],
        "disclaimer": "本输出是核对清单不是限值表：脚本故意不凭记忆内置法定限值与严酷等级数字，具体数值 [待确认：一律以现行正式标准文本及认证机构受理口径为准]。预一致性测试通过也不等于正式认证通过。",
    }


def run_offline_selftest():
    checks = 0
    s = slit_check([15.0], [1000.0, 6000.0])
    r1g = [x for x in s["checks"] if x["freqMHz"] == 1000.0][0]
    r6g = [x for x in s["checks"] if x["freqMHz"] == 6000.0][0]
    assert abs(r1g["lambda20LimitMm"] - 14.9896) < 1e-3 and abs(r6g["lambda20LimitMm"] - 2.4983) < 1e-3, s
    assert r1g["exceedsLambda20"] is True and r6g["exceedsLambda20"] is True
    checks += 1

    t = triage("RE")
    assert len(t["orderedSteps"]) >= 5 and "分母口径" in t["statisticalContext"]["disclaimer"]
    checks += 1

    p_bad = remedy_check({"items": [{"issue": "RE", "fix": "贴铜箔", "method_type": "copper_tape", "prototype_only": True}]})
    assert p_bad["summary"]["errors"] == 1 and p_bad["findings"][0]["id"] == "EMC-REMEDY-NOT-PRODUCIBLE"
    p_ok = remedy_check({"items": [{"issue": "RE", "fix": "贴铜箔", "method_type": "copper_tape", "prototype_only": True,
                                     "smt_alternative": "模切导电泡棉衬垫+结构压紧回流外装配", "smt_alternative_verified": True, "verified_a_b": True}]})
    assert p_ok["summary"]["errors"] == 0 and p_ok["summary"]["warnings"] == 0, p_ok
    # 假 SMT 替代（仍写手工做法）要拦下
    p_fake = remedy_check({"items": [{"issue": "RE", "fix": "飞线", "method_type": "flywire", "smt_alternative": "产线工人手工焊一根细线"}]})
    assert p_fake["summary"]["errors"] == 1, p_fake
    checks += 1

    st = standard_check("GB/T 18268.1-2025", "all")
    assert st["standard"] == "GB/T18268.1-2025" and "[待确认" in st["disclaimer"] and "dBµV" in st["officialTextMustConfirm"][1]
    checks += 1
    print(f"selftest OK ({checks} checks passed)")
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description="EMC 预一致性：缝隙 λ/20 核算、失效排查顺序、整改量产可复制门禁与标准清单")
    ap.add_argument("--selftest", action="store_true", help="离线自测并返回退出码 0")
    sub = ap.add_subparsers(dest="cmd")

    sl = sub.add_parser("slit", help="缝隙/孔径长度对 λ/20 门槛核算")
    sl.add_argument("--length-mm", type=float, nargs="+", required=True, help="缝隙/开口长度 mm（可多个）")
    sl.add_argument("--freq-mhz", type=float, nargs="+", default=None, help="最高关注频率 MHz（可多个，默认 1000 与 6000）")

    tr = sub.add_parser("triage", help="按测试类别给出排查优先顺序与统计背景说明")
    tr.add_argument("--category", required=True, choices=["RE", "CE", "ESD", "EFT", "SURGE", "RS", "CS", "DIP"], help="EMC 测试类别")

    rc = sub.add_parser("remedy-check", help="核对整改方案是否可从手改样机转为 SMT/量产工艺")
    rc.add_argument("--plan", required=True, help="整改方案 JSON 路径")

    st = sub.add_parser("standard", help="GB/T 18268.1-2025 标准核对清单（不内置法定限值数字）")
    st.add_argument("--part", default="GB/T18268.1-2025", help="标准号")
    st.add_argument("--scope", default="all", help="all 或 enclosure/power_ac/power_dc/signal_io/performance")
    return ap



def _a7_all_actions(parser):
    stack, seen, out = [parser], set(), []
    while stack:
        p = stack.pop()
        for a in p._actions:
            if id(a) in seen:
                continue
            seen.add(id(a))
            if a.__class__.__name__ == "_SubParsersAction":
                stack.extend(a.choices.values())
            else:
                out.append(a)
    return out


def _a7_register(parser):
    """注册 opt-in A7/A15 参数；子解析器用 SUPPRESS 默认值避免覆盖主解析器已传值。"""
    parser.add_argument("--input-spec", default=None, metavar="FILE",
                        help="参数来源 JSON：{参数名: {value, unit, source}}，键名为选项 dest（- 换下划线）")
    parser.add_argument("--strict-input", action="store_true", default=False,
                        help="A7 严格档：拒绝一切未经 --input-spec 提供来源的裸数字 CLI 参数（退出码 2）")
    parser.add_argument("--risk-label", action="store_true", default=False,
                        help="A15 可选：在输出 JSON 附加 riskLabel（Read-Only / Local-File-Write）")
    for sub in list(parser._actions):
        if sub.__class__.__name__ == "_SubParsersAction":
            for sp in sub.choices.values():
                if any(a.dest == "input_spec" for a in sp._actions):
                    continue
                sp.add_argument("--input-spec", default=argparse.SUPPRESS, metavar="FILE")
                sp.add_argument("--strict-input", action="store_true", default=argparse.SUPPRESS)
                sp.add_argument("--risk-label", action="store_true", default=argparse.SUPPRESS)


def _a7_err(msg):
    return {"error": msg, "code": "E_INPUT_SOURCE"}


def _a7_bad_const(tok):
    raise ValueError("input-spec 禁止非有限常量 %s（NaN/Infinity）" % tok)


def _a7_nonfinite_ns(ns):
    for k, v in vars(ns).items():
        if isinstance(v, float) and not math.isfinite(v):
            return k
        if isinstance(v, (list, tuple)) and any(
                isinstance(x, float) and not math.isfinite(x) for x in v):
            return k
    return None


def _a7_result_nonfinite(obj):
    if isinstance(obj, float):
        return not math.isfinite(obj)
    if isinstance(obj, dict):
        return any(_a7_result_nonfinite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_a7_result_nonfinite(v) for v in obj)
    return False


def _a7_apply(parser, ns, argv=None):
    spec_path = getattr(ns, "input_spec", None)
    strict = bool(getattr(ns, "strict_input", False))
    inputs_used = {}
    if spec_path or strict:
        spec = {}
        if spec_path:
            try:
                with open(spec_path, encoding="utf-8") as fh:
                    spec = json.load(fh, parse_constant=_a7_bad_const)
            except Exception as exc:
                return _a7_err("--input-spec 读取失败：%s" % exc), {}
            if not isinstance(spec, dict):
                return _a7_err("--input-spec 顶层必须是对象"), {}
        actions = {a.dest: a for a in _a7_all_actions(parser) if a.dest != "help"}
        for raw_k, entry in spec.items():
            k = str(raw_k).lstrip("-").replace("-", "_")
            if not isinstance(entry, dict):
                return _a7_err("参数 %s 必须是 {value,unit,source} 对象" % raw_k), {}
            v = entry.get("value")
            valid_num = (isinstance(v, (int, float)) and not isinstance(v, bool)
                         and math.isfinite(v))
            valid_list = (isinstance(v, list) and len(v) > 0 and all(
                isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
                for x in v))
            if not (valid_num or valid_list):
                return _a7_err("参数 %s 的 value 必须是有限数值或数值数组（拒布尔与 NaN/Infinity）" % raw_k), {}
            if not str(entry.get("unit") or "").strip() or not str(entry.get("source") or "").strip():
                return _a7_err("参数 %s 的 unit 与 source 不能为空" % raw_k), {}
            if k not in actions or not hasattr(ns, k):
                return _a7_err("未知参数名 %s（须对应已声明的 CLI 选项 dest）" % raw_k), {}
            if isinstance(v, list) and not (actions[k].nargs in ("+", "*") or
                                            (isinstance(actions[k].nargs, int) and actions[k].nargs > 1)):
                return _a7_err("参数 %s 是单值参数，不能传数组 value" % raw_k), {}
            setattr(ns, k, v)
            inputs_used[k] = {"value": v, "unit": str(entry["unit"]).strip(),
                              "source": str(entry["source"]).strip()}
        if strict:
            num_acts = {}
            for _a in _a7_all_actions(parser):
                if _a.type in (int, float):
                    for _o in _a.option_strings:
                        num_acts[_o] = _a
            toks = list(argv) if argv is not None else sys.argv[1:]
            _i = 0
            while _i < len(toks):
                _opt = toks[_i].split("=", 1)[0]
                if _opt in num_acts:
                    _act = num_acts[_opt]
                    _dest = _act.dest
                    if not _act.required or _dest not in inputs_used:
                        return _a7_err("严格模式拒绝裸数字参数 %s，请用 --input-spec 提供 {value,unit,source}" % _opt), {}
                    _vals = []
                    if "=" in toks[_i]:
                        _vals = [toks[_i].split("=", 1)[1]]
                    else:
                        _j = _i + 1
                        while _j < len(toks) and not toks[_j].startswith("--"):
                            _vals.append(toks[_j])
                            _j += 1
                    _spec_val = inputs_used[_dest]["value"]
                    try:
                        if isinstance(_spec_val, list):
                            _same = [float(x) for x in _vals] == [float(x) for x in _spec_val]
                        else:
                            _same = (len(_vals) == 1 and float(_vals[0]) == float(_spec_val))
                    except Exception:
                        _same = False
                    if not _same:
                        return _a7_err("严格模式参数 %s 的 CLI 占位值与 --input-spec 不一致，禁止静默忽略输入" % _opt), {}
                _i += 1
    _nf_key = _a7_nonfinite_ns(ns)
    if _nf_key is not None:
        return _a7_err("参数 %s 含非有限数值（NaN/Infinity），请输入有限实数" % _nf_key), {}
    return None, inputs_used


def _a7_risk_label(ns):
    for attr in ("out", "output", "json_out", "out_file", "report_path", "html_out"):
        if getattr(ns, attr, None):
            return "Local-File-Write"
    return "Read-Only / Headless"


def _a7_echo_stderr(ns, inputs_used):
    import sys as _s
    payload = {}
    if inputs_used:
        payload["inputsWithSource"] = inputs_used
    if getattr(ns, "risk_label", False):
        payload["riskLabel"] = _a7_risk_label(ns)
    if payload:
        _s.stderr.write(json.dumps({"a7Provenance": payload}, ensure_ascii=False) + "\n")


def main(argv=None):
    try:
        p = build_parser()
        _a7_register(p)
        args = p.parse_args(sys.argv[1:] if argv is None else list(argv))
    except SystemExit as e:
        return int(e.code or 0)
    if args.selftest:
        return run_offline_selftest()
    _a7_err_obj, _a7_inputs = _a7_apply(p, args, list(argv) if argv is not None else sys.argv[1:])
    if _a7_err_obj is not None:
        print(json.dumps(_a7_err_obj, ensure_ascii=False))
        return 2
    try:
        if args.cmd == "slit":
            out, rc = slit_check(args.length_mm, args.freq_mhz), 0
        elif args.cmd == "triage":
            out, rc = triage(args.category), 0
        elif args.cmd == "remedy-check":
            plan = json.load(io.open(args.plan, encoding="utf-8-sig"))
            out = remedy_check(plan)
            rc = 1 if out["summary"]["errors"] > 0 else 0
        elif args.cmd == "standard":
            out = standard_check(args.part, args.scope)
            rc = 1 if "error" in out else 0
        else:
            build_parser().print_help()
            return 2
        if isinstance(out, dict):
            if _a7_inputs:
                out["inputsWithSource"] = _a7_inputs
            if getattr(args, "risk_label", False):
                out["riskLabel"] = _a7_risk_label(args)
        if _a7_result_nonfinite(out):
            print(json.dumps({"error": "计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON",
                              "code": "E_NONFINITE_RESULT"}, ensure_ascii=False, allow_nan=False))
            return 2
        print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))
        return rc
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
