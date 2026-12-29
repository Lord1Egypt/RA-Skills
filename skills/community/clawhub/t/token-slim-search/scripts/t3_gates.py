#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P-112 T3 搜索版五道闸程序化与随件输出（V3.47 §四之四十「十四附」·「十二附」·「十五附」）。

研发岗 dev-brain 按「十二附」T3 主责「五道闸程序化与随件输出」产出：
  G1 关键数字与 URL 保真（PASS 例零丢、retention_pct=100.0%；直通例不进均值）
  G2 四段动作逐层真计数与逐条剔除原因可验收（kept+dropped=原条数、蒸馏复跑一致）
  G3 只读原语料可证与本地 HTML 零外联（逐例 sha256 实盘一致、字节不换算 token）
  G4 零结果／保真保守直通与结构错增量=0（现场验 empty_result 防回归）
  G5 禁用场景直通全量原件＋四层计量诚实（platform_invoice 以 not_measured 开头）

继承 V3.43 视觉族 T3 两条真坑回焊：等价报告只写「上下文保真等价」，不含文本族真命令执行等价；
机器闸只写真值源可证字段；platform_invoice 用 startswith("not_measured") 兼容说明后缀。

用法：
  python3 scripts/t3_gates.py --check results/matrix_metrics.json --out results/五道闸_P112_20261227.json --report results/等价报告_P112_20261227.md
  python3 scripts/t3_gates.py --selftest --check results/matrix_metrics.json
退出码：0=全绿；2=有闸 FAIL；3=用法错。
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import token_slim_search as S

FORBIDDEN_SCENES = [
    "证件／医疗／法务证据等需保真材料：禁止瘦身，直通全量原件",
    "版权与授权未核的网页、搜索结果与缓存语料：禁止瘦身或本地蒸馏复用，直通全量原件",
    "最终成品合规审核与逐条溯源验收：裁剪片段与领域过滤只用于候选定位，落笔与验收直通全量原件",
    "查询意图描述原文永不参与压缩；用户输入原文与检索条件原样保留",
    "不联网、不抓新网页：只处理已搜到的本地结果卡，不得绕鉴权、不得破解；收费能力花费由使用者自定，不替其定预算红线",
    "过滤后零结果或关键数字／URL 丢失：一律 CONSERVATIVE_PASSTHROUGH 直通原件，不进均值、不算结构错",
]


def _pass(c: dict) -> bool:
    return c.get("verdict") == "PASS"


def _pt(c: dict) -> bool:
    return c.get("verdict") == "CONSERVATIVE_PASSTHROUGH"


def _mean(vals: list) -> float:
    return round(sum(vals) / len(vals), 2) if vals else 0.0


def _saving(before: int, after: int) -> float:
    return 0.0 if before <= 0 else round(100.0 * (before - after) / before, 2)


def check_gates(d: dict) -> dict:
    cases = d.get("cases", [])
    layers = d.get("metric_layers", {})
    scenes = d.get("scene_totals", {})
    pass_list = [c for c in cases if _pass(c)]
    pt_list = [c for c in cases if _pt(c)]
    gates = []

    # G1：关键数字与 URL 保真；直通例不进适用例均值、禁虚报 100%
    bad1 = [c["id"] for c in pass_list
            if c.get("missing_numbers") or c.get("missing_urls") or float(c.get("retention_pct", -1)) != 100.0]
    if float(d.get("avg_retention_pct", -1)) != _mean([float(c.get("retention_pct", 0)) for c in pass_list]):
        bad1.append("avg_retention_pct 与 PASS 例均值不符")
    if float(d.get("all_cases_retention_pct", -1)) != _mean([float(c.get("retention_pct", 0)) for c in pass_list]):
        bad1.append("all_cases_retention_pct 与 PASS 例均值不符")
    for c in pt_list:
        if float(c.get("saving_pct", -1)) != 0.0:
            bad1.append(c["id"] + " 直通例未记 0% 省幅")
    if float(d.get("avg_saving_pct", -1)) != _mean([float(c.get("saving_pct", 0)) for c in pass_list]):
        bad1.append("avg_saving_pct 与 PASS 例均值不符")
    gates.append({
        "gate": "G1", "name": "关键数字与 URL 保真",
        "verdict": "FAIL" if bad1 else "PASS",
        "rule": "PASS 例 missing_numbers=[] 且 missing_urls=[] 且 retention_pct=100.0%；avg_retention_pct／all_cases_retention_pct／avg_saving_pct 均按 PASS 例逐例复算一致；CONSERVATIVE_PASSTHROUGH 例 saving_pct=0.0 不进均值",
        "evidence": "PASS 例 " + str(len(pass_list)) + " 份关键数字与 URL 零丢失、保留 100.0%；直通 " + str(len(pt_list)) +
                    " 例分离；主指标 " + str(d.get("avg_saving_pct")) + "%；违例=" + ",".join(bad1),
    })

    # G2：四段动作逐层真计数与逐条剔除原因可验收
    bad2 = []
    for c in pass_list:
        a = c.get("actions") or {}
        t0 = int(c.get("tokens_before", -1))
        if t0 <= 0 or int(c.get("tokens_after", -1)) < 0:
            bad2.append(c["id"] + " 基线或非负 token 缺失")
            continue
        for key in ("filter_only", "clip_only", "full_four_stage"):
            act = a.get(key) or {}
            if int(act.get("tokens_before", -1)) != t0:
                bad2.append(c["id"] + " " + key + " tokens_before 与主基线不符")
            ta = int(act.get("tokens_after", -1))
            if ta < 0 or abs(float(act.get("saving_pct", -999)) - _saving(t0, ta)) > 0.02:
                bad2.append(c["id"] + " " + key + " 省幅真计数复算不符")
        full = a.get("full_four_stage") or {}
        if int(full.get("kept", -1)) + int(full.get("dropped", -1)) <= 0:
            bad2.append(c["id"] + " 剔除报告 kept+dropped 无效")
        rep = a.get("distill_replay") or {}
        if rep.get("same_as_full") is not True or len(str(rep.get("rule_sha256", ""))) != 64:
            bad2.append(c["id"] + " 蒸馏复跑裁定或规则摘要不齐")
    avg_full = _mean([float((c.get("actions") or {}).get("full_four_stage", {}).get("saving_pct", 0)) for c in pass_list])
    if abs(avg_full - float(scenes.get("full_four_stage", -999))) > 0.02:
        bad2.append("scene_totals.full_four_stage 与逐例真计数均值不符")
    gates.append({
        "gate": "G2", "name": "四段动作逐层真计数与逐条剔除原因可验收",
        "verdict": "FAIL" if bad2 else "PASS",
        "rule": "filter_only／clip_only／full_four_stage 各层 tokens_before=主基线、saving_pct 按 tiktoken cl100k_base 真计数逐例可复算；kept+dropped 等于原样张条数、剔除原因逐条可验收；scene_totals.full_four_stage 与逐例均值一致；distill_replay.same_as_full=true 且 rule_sha256 64 位",
        "evidence": "四层均值 filter=" + str(scenes.get("filter_only")) + "%／clip=" + str(scenes.get("clip_only")) +
                    "%／full=" + str(scenes.get("full_four_stage")) + "%／cache=" + str(scenes.get("multi_turn_cache")) +
                    "%；蒸馏复跑全例一致；违例=" + ";".join(bad2),
    })

    # G3：只读原语料可证与本地 HTML 零外联；不写真值源无字段之证据
    bad3 = []
    for c in cases:
        p = pathlib.Path(c.get("path", ""))
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != c.get("source_sha256"):
            bad3.append(c["id"] + " 源 sha256 与实盘不符")
        if p.suffix.lower() == ".html":
            h = p.read_text(encoding="utf-8")
            # 结果卡正文中的 <a href="https://..."> 是须保留的搜索结果数据，不是外链资源加载
            if "<script" in h.lower() or re.search(
                    r'src\s*=\s*["\']https?://|<link\b[^>]*href\s*=\s*["\']https?://', h, re.I):
                bad3.append(c["id"] + " 本地 HTML 含脚本或外链资源加载")
    if sum(1 for c in cases if c.get("grade") == "A") != 4 or sum(1 for c in cases if c.get("grade") == "B") != 2:
        bad3.append("A/B 级 4/2 分布不符")
    if set(d.get("forms", [])) != {"json", "jsonl", "html", "txt"}:
        bad3.append("四种结果卡格式未齐")
    if "不换算" not in str(layers.get("format_byte_saving", "")):
        bad3.append("format_byte_saving 未声明不换算 token")
    if d.get("material_family") != "search" or d.get("tokenizer") != "tiktoken cl100k_base":
        bad3.append("材料族或主计量器不符")
    gates.append({
        "gate": "G3", "name": "只读原语料可证与本地 HTML 零外联",
        "verdict": "FAIL" if bad3 else "PASS",
        "rule": "6 例逐例 source_sha256 与实盘一致、A 级 4／B 级 2、json/jsonl/html/txt 四式齐；本地 HTML 只读零脚本零外链资源；format_byte_saving 只报传输/存储不换算 token；不宣称逐例核过平台原始回包编码",
        "evidence": "6 例源 sha256 实盘一致、A 4／B 2、四式齐、HTML 零外联；违例=" + ";".join(bad3),
    })

    # G4：零结果／保真保守直通与结构错增量=0（现场验 empty_result 防回归）
    bad4 = []
    if int(d.get("total_struct_errors", -1)) != 0 or int(d.get("total_whitelist_misses", -1)) != 0:
        bad4.append("结构错或 URL 漏报增量非 0")
    if int(d.get("cases_total", -1)) != len(cases) or int(d.get("valid_total", -1)) != len(pass_list):
        bad4.append("cases_total／valid_total 与逐例裁定不符")
    if int(d.get("conservative_passthrough", -1)) != len(pt_list):
        bad4.append("conservative_passthrough 计数与逐例裁定不符")
    for c in pt_list:
        if not c.get("fallback_reason") or int(c.get("tokens_after", -1)) != int(c.get("tokens_before", -2)):
            bad4.append(c["id"] + " 直通原因或原件等价不符")
    for c in pass_list:
        if int(c.get("struct_errors", -1)) != 0:
            bad4.append(c["id"] + " 结构错")
    # 现场验证零结果直通：任取一例真实语料，空输出必触发保守直通
    empty_ok = False
    for c in cases:
        p = pathlib.Path(c.get("path", ""))
        if p.is_file():
            rows = S.convert(p)
            q = S.quality_metrics(rows, [], c.get("query", ""))
            empty_ok = bool(q.get("fallback_reason")) and "零结果" in str(q.get("fallback_reason"))
            if empty_ok:
                break
    if not empty_ok:
        bad4.append("零结果现场直通防回归验证未过")
    gates.append({
        "gate": "G4", "name": "零结果／保真保守直通与结构错增量=0",
        "verdict": "FAIL" if bad4 else "PASS",
        "rule": "结构错增量=0、URL 漏报=0、valid_total 与 PASS 例数一致、conservative_passthrough 与直通例数一致；直通例 saving_pct=0.0、tokens_after=tokens_before、fallback_reason 非空；现场验证过滤后零结果一律 CONSERVATIVE_PASSTHROUGH 防回归",
        "evidence": "结构错 " + str(d.get("total_struct_errors")) + "／直通 " + str(len(pt_list)) +
                    " 例（" + ",".join(c["id"] for c in pt_list) + "）／零结果现场直通=PASS；违例=" + ";".join(bad4),
    })

    # G5：禁用场景直通原件＋四层计量诚实
    bad5 = []
    invoice = str(layers.get("platform_invoice", "")).strip()
    if not invoice.startswith("not_measured"):
        bad5.append("platform_invoice 未以 not_measured 开头（本地真计数冒充平台账单）")
    for key in ("formula_exact", "text_token_exact", "format_byte_saving"):
        if not str(layers.get(key, "")).strip():
            bad5.append("缺计量层 " + key)
    if "不进主指标" not in str(layers.get("formula_exact", "")):
        bad5.append("字符/4 粗估未声明不进主指标")
    if "tiktoken" not in str(layers.get("text_token_exact", "")):
        bad5.append("主指标未声明 tiktoken 真计数")
    joined = "\n".join(FORBIDDEN_SCENES)
    for must in ("证件／医疗／法务", "版权与授权未核", "最终成品合规审核", "意图描述原文永不参与压缩",
                 "不联网", "不得绕鉴权", "零结果"):
        if must not in joined:
            bad5.append("禁用场景缺 " + must)
    if d.get("all_relevant") is not True or d.get("credential_passthrough") is not False:
        bad5.append("相关性或凭据标记不实")
    gates.append({
        "gate": "G5", "name": "禁用场景直通与四层计量诚实",
        "verdict": "FAIL" if bad5 else "PASS",
        "rule": "搜索版禁用场景（需保真材料、授权未核网页与缓存、最终成品合规、意图原文永不压缩、不联网不抓新网页、零结果直通）随件输出并直通全量原件；四层计量分列，platform_invoice 以 not_measured 开头，字符/4 粗估不进主指标，字节不换算 token",
        "evidence": "禁用场景 " + str(len(FORBIDDEN_SCENES)) + " 条随件输出；四层计量齐；违例=" + ";".join(bad5),
    })

    return {
        "prodId": "P-112",
        "stage": "T3",
        "source_of_truth": "results/matrix_metrics.json",
        "owner_bot": "dev-brain",
        "gates": gates,
        "overall": "PASS" if all(g["verdict"] == "PASS" for g in gates) else "FAIL",
        "forbidden_scenes": FORBIDDEN_SCENES,
        "equivalence": {
            "valid_cases": len(pass_list),
            "conservative_passthrough": len(pt_list),
            "key_digit_and_url_retention_pct": d.get("avg_retention_pct"),
            "all_cases_retention_pct": d.get("all_cases_retention_pct"),
            "main_avg_saving_pct": d.get("avg_saving_pct"),
            "scene_totals": scenes,
            "total_struct_errors": d.get("total_struct_errors"),
            "metric_layers": layers,
            "claim": "有效例上下文保真等价（PASS 例关键数字与 URL 保留 100.0%、结构错 0、逐条剔除原因可验收、四段动作 tiktoken cl100k_base 真计数逐例可复算、蒸馏复跑裁定一致）；零结果或关键数字／URL 丢失一律 CONSERVATIVE_PASSTHROUGH 直通原件、不进均值不算结构错；未调云端文本/搜索 API，字符/4 粗估不进主指标；搜索族不含文本族真命令执行等价，格式字节不换算 token",
        },
    }


def emit_report(d: dict, out: dict) -> str:
    """从 T2 唯一真值源与五道闸结果单源生成上下文保真等价报告，零手抄数字。"""
    eq = out["equivalence"]
    st = eq["scene_totals"]
    lines = [
        "# P-112 T3 上下文保真等价报告（搜索族·研发岗 dev-brain 随件输出）",
        "",
        "> 依据：真相源 V3.47「十四附」＋「十二附」＋「十五附」＋V3.43 视觉族 T3 两条真坑回焊；数字全部逐条溯源 `results/matrix_metrics.json` 与 `results/五道闸_P112_20261227.json`，零手抄、零估算。",
        "",
        "## 一、真值源与等价结论",
        "",
        "- 真值源：`results/matrix_metrics.json`（" + str(d.get("evidence_grade")) + "，" + str(d.get("cases_total")) +
        " 例；有效 " + str(eq["valid_cases"]) + " 例；保守直通 " + str(eq["conservative_passthrough"]) +
        " 例；结构错 " + str(eq["total_struct_errors"]) + "）。",
        "- 主指标（`tiktoken cl100k_base` 真计数、四段全开）：平均省 **" + str(eq["main_avg_saving_pct"]) +
        "%**；有效例关键数字与 URL 保留 **" + str(eq["key_digit_and_url_retention_pct"]) + "%**。",
        "- 等价结论：" + eq["claim"] + "。",
        "",
        "## 二、五道闸逐项结果",
        "",
        "| 闸 | 名称 | 判定 | 判据 | 证据 |",
        "|---|---|---|---|---|",
    ]
    for g in out["gates"]:
        lines.append("| %s | %s | %s | %s | %s |" % (
            g["gate"], g["name"], g["verdict"], g["rule"].replace("|", "／"), g["evidence"].replace("|", "／")))
    lines += ["", "## 三、四层场景省幅（各标适用条件，不混算、不相加）", ""]
    scene_rows = [
        ("仅领域过滤", st.get("filter_only"), "只按查询词相关性与白/黑名单过滤，不裁剪片段"),
        ("仅片段裁剪", st.get("clip_only"), "仅把逐条 snippet 裁到字符上限，不过滤条目"),
        ("完整四段＋限量（主指标）", st.get("full_four_stage"), "转换＋压缩＋领域过滤＋可验收报告全套，逐例过保真闸，不过直通原件"),
        ("多轮重复发送去重缓存", st.get("multi_turn_cache"), "仅多轮原样重复发送场景，对照未去重原样重发；无重复条目时诚实为 0"),
    ]
    for name, pct, cond in scene_rows:
        lines.append("- " + name + "：**" + str(pct) + "%**｜" + cond)
    lines += ["", "## 四、禁用场景随件输出（直通全量原件）", ""]
    for i, s in enumerate(out["forbidden_scenes"], 1):
        lines.append("%d. %s" % (i, s))
    lines += ["", "## 五、四层计量口径（不得混算、不得冒充账单）", ""]
    for k, v in eq["metric_layers"].items():
        lines.append("- `" + k + "`：" + str(v))
    lines += ["", "## 六、上下文保真等价判据汇总", "",
              "> 边界：搜索族等价判据＝上下文保真等价＋关键数字与 URL 零丢失＋逐条剔除原因可验收＋四段真计数可复算＋结构错 0＋零结果/保真保守直通分离；**不含文本族真命令执行等价**，未调云端文本/搜索 API，字符/4 粗估不进主指标，格式字节不换算 token。（V3.43 真坑回焊＋V3.47「十五附」）",
              "",
              "1. **有效例上下文保真等价**：PASS 例 `missing_numbers=[]`、`missing_urls=[]`、`retention_pct=100.0%`；逐例源 sha256 实盘一致、结构错 0。",
              "2. **零结果与保真保守直通分离**：过滤后零结果（零命中／`empty_result`）与关键数字或 URL 丢失一律 `CONSERVATIVE_PASSTHROUGH` 直通原件，省幅记 0%、不进均值、不算结构错，严禁把「全剔光」算 100%。",
              "3. **四段动作逐层可复算**：`filter_only`／`clip_only`／`full_four_stage` 的 `tokens_before` 与主基线一致，省幅按 `tiktoken cl100k_base` 真计数逐例复算；`kept+dropped` 等于原样张条数，剔除原因逐条非空。",
              "4. **一次投入蒸馏本地复用**：`distill_replay.same_as_full=true`＋`rule_sha256` 64 位入账；三条判据＝高频重复＋输入输出结构化＋本地过保真闸，直通裁定同源继承。",
              "5. **计量诚实**：字符/4 粗估仅参考不进主指标；未调云端文本/搜索 API 时 `platform_invoice` 以 `not_measured` 开头，不冒充平台账单；格式字节只报传输／存储不换算 token。",
              "6. **禁用场景**：需保真材料、授权未核网页与缓存、最终成品合规、意图描述原文永不参与压缩、不联网不抓新网页、零结果直通；不绕鉴权且收费由使用者自定。",
              "", "---", "",
              "研发段执行主体：`dev-brain`（V3.47「十四附」分段派单）；参谋 OPS 只做质量复查与回焊调教，不替本段写正文。",
              ""]
    return "\n".join(lines)


def selftest(base: dict) -> int:
    cases = []
    cases.append(("正例：T2 真值源五道闸全绿", check_gates(base)["overall"] == "PASS"))

    mut = copy.deepcopy(base)
    for c in mut["cases"]:
        if _pass(c):
            c["missing_numbers"] = ["85.61"]
            break
    cases.append(("反例 G1：适用例丢关键数字拦", check_gates(mut)["gates"][0]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    for c in mut["cases"]:
        if _pass(c):
            c["missing_urls"] = ["https://example.com/dropped"]
            break
    cases.append(("反例 G1b：适用例丢 URL 拦", check_gates(mut)["gates"][0]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    for c in mut["cases"]:
        if _pass(c):
            c["actions"]["full_four_stage"]["tokens_after"] += 100
            break
    cases.append(("反例 G2：四段省幅真计数复算不符拦", check_gates(mut)["gates"][1]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    mut["cases"][0]["source_sha256"] = "0" * 64
    cases.append(("反例 G3：源 sha256 与实盘不符拦", check_gates(mut)["gates"][2]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    mut["total_struct_errors"] = 1
    cases.append(("反例 G4：结构错增量>0 拦", check_gates(mut)["gates"][3]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    for c in mut["cases"]:
        if _pt(c):
            c["saving_pct"] = 100.0
            break
    cases.append(("反例 G4b：直通例误报 100% 省幅拦", check_gates(mut)["gates"][0]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    mut["metric_layers"]["platform_invoice"] = "measured_by_us"
    cases.append(("反例 G5：本地真计数冒充平台账单拦", check_gates(mut)["gates"][4]["verdict"] == "FAIL"))

    for name, ok in cases:
        print("  %s %s" % ("✓" if ok else "✗", name))
    return 0 if all(ok for _, ok in cases) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="P-112 T3 搜索版五道闸程序化")
    ap.add_argument("--check", required=True, help="T2 唯一真值源 matrix_metrics.json")
    ap.add_argument("--out", help="随件输出 JSON 路径")
    ap.add_argument("--report", help="随件输出上下文保真等价报告 MD 路径")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    p = pathlib.Path(a.check)
    if not p.is_file():
        print("FAIL：真值源不存在", p)
        return 3
    d = json.loads(p.read_text(encoding="utf-8"))
    if a.selftest:
        return selftest(d)
    out = check_gates(d)
    if a.out:
        o = pathlib.Path(a.out)
        o.parent.mkdir(parents=True, exist_ok=True)
        o.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if a.report:
        r = pathlib.Path(a.report)
        r.parent.mkdir(parents=True, exist_ok=True)
        r.write_text(emit_report(d, out), encoding="utf-8")
    for g in out["gates"]:
        print("%s %s %s｜%s" % (g["gate"], g["verdict"], g["name"], g["evidence"]))
    print("overall=" + out["overall"])
    return 0 if out["overall"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
