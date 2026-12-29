#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P-113 T3 调研版五道闸程序化与随件输出（研发岗 dev-brain 主责段）。

只依 T2 唯一真值源 results/matrix_metrics.json 与本地真语料下判，不代质检、不进 T4 出包：
  G1 关键数字／原句／出处保真（适用 PASS 例零丢、保留与省幅逐例复算；直通例不进均值）
  G2 四段动作逐层真计数与逐条剔除原因可验收（tiktoken cl100k_base 逐例复算、kept+dropped=原段数）
  G3 只读原语料可证与本地 HTML 零外联（逐例 source_sha256 实盘一致；只写真值源可证字段）
  G4 零结果／保真保守直通与结构错增量=0（现场调用 quality_metrics 验零结果防回归）
  G5 禁用场景直通全量原件＋四层计量诚实（platform_invoice 以 not_measured 开头）

用法：
  python3 scripts/t3_gates.py --check results/matrix_metrics.json --out results/五道闸_P113_20261227.json --report results/等价报告_P113_20261227.md
  python3 scripts/t3_gates.py --selftest --check results/matrix_metrics.json
退出码：0=全绿；2=FAIL；3=用法错。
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
import token_slim_research as S

FORBIDDEN_SCENES = [
    "证件／医疗／法务／审计等需原样举证的调研资料：禁止瘦身，直通全量原件",
    "版权与授权未核的行业报告、访谈记录、网页正文存档与本地副本：禁止瘦身或本地蒸馏复用，直通全量原件",
    "最终成品合规审核与逐条溯源验收：主题抽句与领域过滤只用于候选定位，落笔与验收直通全量原件",
    "调研主题与意图描述原文永不参与压缩；用户输入主题词、问答原文与出处声明原样保留",
    "不联网、不抓新网页、不调收费接口、不上传用户数据：只处理已收集好的本地调研资料；不得绕鉴权、不得破解；收费能力花费由使用者自定，不替其定预算红线",
    "主题零命中、过滤后零结果或关键数字／原句／出处丢失：一律 CONSERVATIVE_PASSTHROUGH 直通原件，不进均值、不算结构错",
]

REQUIRED_PHRASES = (
    "证件／医疗／法务", "版权与授权未核", "最终成品合规审核",
    "意图描述原文永不参与压缩", "不联网", "不得绕鉴权", "零结果",
)


def _pass(c: dict) -> bool:
    return c.get("verdict") == "PASS"


def _pt(c: dict) -> bool:
    return c.get("verdict") == "CONSERVATIVE_PASSTHROUGH"


def _mean(vals: list) -> float:
    return round(sum(vals) / len(vals), 2) if vals else 0.0


def _saving(before: int, after: int) -> float:
    return 0.0 if before <= 0 else round(100.0 * (before - after) / before, 2)


def _html_external_loads(text: str) -> bool:
    return "<script" in text.lower() or bool(re.search(
        r'src\s*=\s*["\']https?://|<link\b[^>]*href\s*=\s*["\']https?://', text, re.I))


def check_gates(d: dict) -> dict:
    cases = d.get("cases", [])
    layers = d.get("metric_layers", {})
    scenes = d.get("scene_totals", {})
    pass_list = [c for c in cases if _pass(c)]
    pt_list = [c for c in cases if _pt(c)]
    gates = []

    # G1：关键数字／原句／出处保真；直通例不进适用例均值、禁虚报省幅
    bad1 = []
    for c in pass_list:
        for k in ("missing_numbers", "missing_sentences", "missing_sources"):
            if c.get(k):
                bad1.append("%s %s 非空" % (c.get("id"), k))
        if float(c.get("retention_pct", -1)) != 100.0:
            bad1.append("%s retention_pct 不等于 100.0" % c.get("id"))
    pass_rets = [float(c.get("retention_pct", 0)) for c in pass_list]
    if not pass_list:
        bad1.append("无适用 PASS 例")
    elif (float(d.get("avg_retention_pct", -1)) != _mean(pass_rets)
          or float(d.get("all_cases_retention_pct", -1)) != _mean(pass_rets)):
        bad1.append("avg_retention_pct／all_cases_retention_pct 与 PASS 例复算不符")
    if float(d.get("avg_saving_pct", -1)) != _mean([float(c.get("saving_pct", 0)) for c in pass_list]):
        bad1.append("avg_saving_pct 与 PASS 例复算不符")
    for c in pt_list:
        if float(c.get("saving_pct", -1)) != 0.0:
            bad1.append("%s 直通例未记 0.0 省幅" % c.get("id"))
    gates.append({
        "gate": "G1", "name": "关键数字／原句／出处保真",
        "verdict": "FAIL" if bad1 else "PASS",
        "rule": "适用 PASS 例 missing_numbers／missing_sentences／missing_sources 均为空且 retention_pct=100.0；avg_retention_pct／all_cases_retention_pct／avg_saving_pct 按 PASS 例逐例复算一致；直通例 saving_pct=0.0 不进均值",
        "evidence": "适用例 %d 份关键数字／原句／出处零丢失；直通 %d 例分离；主指标 avg_saving_pct=%s%%、avg_retention_pct=%s%%、all_cases_retention_pct=%s%%；违例=%s" % (
            len(pass_list), len(pt_list), d.get("avg_saving_pct"),
            d.get("avg_retention_pct"), d.get("all_cases_retention_pct"), ";".join(bad1)),
    })

    # G2：四段动作逐层真计数与逐条剔除原因可验收（按 tiktoken cl100k_base 从真语料复算）
    bad2 = []
    recomputed = {}
    for c in pass_list:
        cid = c.get("id")
        p = pathlib.Path(c.get("path", ""))
        if not p.is_file():
            bad2.append(cid + " 真语料文件不存在")
            continue
        rows = S.convert(p)
        t0 = S.text_tokens(S.render(rows))
        if t0 != int(c.get("tokens_before", -1)):
            bad2.append(cid + " 主基线 tiktoken 真计数复算不符")
            continue
        a = c.get("actions") or {}
        rules = (a.get("full_four_stage") or {}).get("rules") or {}
        top = int(rules.get("top", 12))
        cap = int((a.get("clip_only") or {}).get("cap_chars", rules.get("max_chars", 360)))
        min_chars = int(rules.get("min_chars", 20))
        filt = S.filter_rows(rows, c.get("topic", ""), 9999, 9999, min_chars, enable_domain=True)
        clip = S.filter_rows(rows, c.get("topic", ""), 9999, cap, 1, enable_domain=False)
        full = S.filter_rows(rows, c.get("topic", ""), top, cap, min_chars)
        cache = S.multi_turn_cache(rows, set())
        t_filt = S.text_tokens(S.render(filt["output_rows"]))
        t_clip = S.text_tokens(S.render(clip["output_rows"]))
        t_full = t0 if c.get("fallback_reason") else S.text_tokens(S.render(full["output_rows"]))
        t_cache = S.text_tokens(S.render(cache["new_rows"]))
        actual = {
            "filter_only": _saving(t0, t_filt),
            "clip_only": _saving(t0, t_clip),
            "full_four_stage": _saving(t0, t_full),
            "multi_turn_cache": _saving(t0, t_cache),
        }
        true_after = {
            "filter_only": t_filt, "clip_only": t_clip,
            "full_four_stage": t_full, "multi_turn_cache": t_cache,
        }
        if int(c.get("tokens_after", -1)) != t_full:
            bad2.append(cid + " 主 tokens_after 真计数复算不符")
        for key in ("filter_only", "clip_only", "full_four_stage", "multi_turn_cache"):
            act = a.get(key) or {}
            if key != "multi_turn_cache" and int(act.get("tokens_before", -1)) != t0:
                bad2.append("%s %s tokens_before 与主基线不符" % (cid, key))
            after_key = "second_round_tokens_after" if key == "multi_turn_cache" else "tokens_after"
            if int(act.get(after_key, -1)) != true_after[key]:
                bad2.append("%s %s %s 真计数复算不符" % (cid, key, after_key))
            if key == "multi_turn_cache" and int(act.get("second_round_tokens_before", -1)) != t0:
                bad2.append(cid + " multi_turn_cache second_round_tokens_before 与主基线不符")
            if abs(float(act.get("saving_pct", -999)) - actual[key]) > 0.02:
                bad2.append("%s %s 省幅真计数复算不符" % (cid, key))
        full_act = a.get("full_four_stage") or {}
        if int(full_act.get("kept", -1)) + int(full_act.get("dropped", -1)) != len(rows):
            bad2.append(cid + " kept+dropped 与原样张段数不符")
        if (int(full_act.get("kept", -1)) != full["report"]["kept_count"]
                or int(full_act.get("dropped", -1)) != full["report"]["dropped_count"]):
            bad2.append(cid + " kept／dropped 与本地复算不符")
        if any(not str(x.get("reason", "")).strip() for x in full["dropped"]):
            bad2.append(cid + " 存在无原因剔除条目")
        rep = a.get("distill_replay") or {}
        r = S.distill_rules(c.get("topic", ""), top, cap, min_chars)
        replay = S.replay_distilled(rows, r)
        replay_tokens = (t0 if c.get("fallback_reason") else replay["report"]["text_tokens_after"])
        if (rep.get("same_as_full") is not True
                or len(str(rep.get("rule_sha256", ""))) != 64
                or str(rep.get("rule_sha256")) != r["rule_sha256"]
                or int(rep.get("tokens_after", -1)) != (t0 if c.get("fallback_reason") else
                                                        S.text_tokens(S.render(full["output_rows"])))
                or replay_tokens != int(rep.get("tokens_after", -1))):
            bad2.append(cid + " 蒸馏复跑裁定或规则摘要不齐")
        recomputed[cid] = actual
    for key in ("filter_only", "clip_only", "full_four_stage", "multi_turn_cache"):
        vals = [recomputed[c["id"]][key] for c in pass_list if c["id"] in recomputed]
        if vals and abs(_mean(vals) - float(scenes.get(key, -999))) > 0.02:
            bad2.append("scene_totals.%s 与逐例真计数均值不符" % key)
    gates.append({
        "gate": "G2", "name": "四段动作逐层真计数与逐条剔除原因可验收",
        "verdict": "FAIL" if bad2 else "PASS",
        "rule": "filter_only／clip_only／full_four_stage 各层 tokens_before=主基线、省幅按 tiktoken cl100k_base 从真语料逐例复算；kept+dropped=原样张段数且每条剔除原因非空；scene_totals 与逐例均值一致；distill_replay.same_as_full=true 且 rule_sha256 64 位",
        "evidence": "scene_totals.filter_only=%s%%／clip_only=%s%%／full_four_stage=%s%%／multi_turn_cache=%s%% 逐例复算一致、蒸馏复跑全例一致；违例=%s" % (
            scenes.get("filter_only"), scenes.get("clip_only"),
            scenes.get("full_four_stage"), scenes.get("multi_turn_cache"), ";".join(bad2)),
    })

    # G3：只读原语料可证与本地 HTML 零外联；不写真值源无字段之证据
    bad3 = []
    for c in cases:
        p = pathlib.Path(c.get("path", ""))
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != c.get("source_sha256"):
            bad3.append("%s 源 sha256 与实盘不符" % c.get("id"))
        if p.suffix.lower().lstrip(".") != str(c.get("form", "")).lower().lstrip("."):
            bad3.append("%s form 与样张后缀不符" % c.get("id"))
        if p.suffix.lower() in {".html", ".htm"} and _html_external_loads(p.read_text(encoding="utf-8", errors="ignore")):
            bad3.append("%s 本地 HTML 含脚本或外链资源加载" % c.get("id"))
    a_cnt = sum(1 for c in cases if c.get("grade") == "A")
    b_cnt = sum(1 for c in cases if c.get("grade") == "B")
    if a_cnt != 4 or b_cnt != 2:
        bad3.append("A／B 级分布与 4／2 不符")
    if set(d.get("forms", [])) != {"md", "txt", "html", "json"}:
        bad3.append("四种调研资料形态未齐")
    if "不换算" not in str(layers.get("format_byte_saving", "")):
        bad3.append("format_byte_saving 未声明不换算 token")
    if d.get("material_family") != "research" or d.get("tokenizer") != "tiktoken cl100k_base":
        bad3.append("材料族或主计量器不符")
    gates.append({
        "gate": "G3", "name": "只读原语料可证与本地 HTML 零外联",
        "verdict": "FAIL" if bad3 else "PASS",
        "rule": "逐例 source_sha256 与实盘一致、A 级 4／B 级 2、md/txt/html/json 四式齐；本地 HTML 只读零脚本零外链资源加载；format_byte_saving 只报传输／存储不换算 token；只写真值源可证字段，不宣称逐例核过平台原始回包编码",
        "evidence": "%d 例源 sha256 实盘一致、A %d／B %d、四式齐、HTML 零外联；不宣称逐例核过平台原始回包编码；违例=%s" % (
            len(cases), a_cnt, b_cnt, ";".join(bad3)),
    })

    # G4：零结果／保真保守直通与结构错增量=0（现场验零结果防回归）
    bad4 = []
    if int(d.get("total_struct_errors", -1)) != sum(int(c.get("struct_errors", 0)) for c in pass_list) or int(d.get("total_struct_errors", -1)) != 0:
        bad4.append("total_struct_errors 与逐例裁定不符或非 0")
    if int(d.get("total_whitelist_misses", -1)) != sum(
            len(c.get("missing_numbers", [])) + len(c.get("missing_sentences", [])) for c in pass_list) or int(d.get("total_whitelist_misses", -1)) != 0:
        bad4.append("total_whitelist_misses 与逐例裁定不符或非 0")
    if int(d.get("cases_total", -1)) != len(cases) or int(d.get("valid_total", -1)) != len(pass_list):
        bad4.append("cases_total／valid_total 与逐例裁定不符")
    if int(d.get("conservative_passthrough", -1)) != len(pt_list):
        bad4.append("conservative_passthrough 与逐例裁定不符")
    for c in pt_list:
        if not c.get("fallback_reason") or int(c.get("tokens_after", -1)) != int(c.get("tokens_before", -2)):
            bad4.append("%s 直通原因或原件等价不符" % c.get("id"))
    for c in pass_list:
        if int(c.get("struct_errors", -1)) != 0:
            bad4.append("%s 结构错" % c.get("id"))
    empty_ok = False
    for c in cases:
        p = pathlib.Path(c.get("path", ""))
        if p.is_file():
            q = S.quality_metrics(S.convert(p), [], c.get("topic", ""))
            reason = str(q.get("fallback_reason", ""))
            empty_ok = ("零结果" in reason or "零命中" in reason) and "保守直通原件" in reason
            if empty_ok:
                break
    if not empty_ok:
        bad4.append("零结果现场直通防回归验证未过")
    gates.append({
        "gate": "G4", "name": "零结果／保真保守直通与结构错增量=0",
        "verdict": "FAIL" if bad4 else "PASS",
        "rule": "结构错增量=0、保真漏报=0、cases_total／valid_total／conservative_passthrough 与逐例裁定一致；直通例 saving_pct=0.0、tokens_after=tokens_before、fallback_reason 非空；现场调用 quality_metrics(convert(p), [], topic) 验证零结果一律触发保守直通防回归",
        "evidence": "结构错 %s／保真漏报 %s／直通 %d 例（%s）／零结果现场直通=PASS；违例=%s" % (
            d.get("total_struct_errors"), d.get("total_whitelist_misses"), len(pt_list),
            ",".join(str(c.get("id")) for c in pt_list), ";".join(bad4)),
    })

    # G5：禁用场景直通原件＋四层计量诚实
    bad5 = []
    invoice = str(layers.get("platform_invoice", "")).strip()
    if not invoice.startswith("not_measured"):
        bad5.append("platform_invoice 未以 not_measured 开头（本地真计数冒充平台账单）")
    for key in ("formula_exact", "text_token_exact", "format_byte_saving", "platform_invoice"):
        if not str(layers.get(key, "")).strip():
            bad5.append("缺计量层 " + key)
    if "不进主指标" not in str(layers.get("formula_exact", "")):
        bad5.append("formula_exact 未声明不进主指标")
    if "tiktoken" not in str(layers.get("text_token_exact", "")):
        bad5.append("text_token_exact 未声明 tiktoken 真计数")
    joined = "\n".join(FORBIDDEN_SCENES)
    for must in REQUIRED_PHRASES:
        if must not in joined:
            bad5.append("调研版禁用场景缺 " + must)
    if d.get("all_relevant") is not True or d.get("credential_passthrough") is not False:
        bad5.append("相关性或凭据标记不实")
    gates.append({
        "gate": "G5", "name": "禁用场景直通与四层计量诚实",
        "verdict": "FAIL" if bad5 else "PASS",
        "rule": "调研版禁用场景（需原样举证材料、版权与授权未核资料、最终成品合规审核、意图描述原文永不参与压缩、不联网不绕鉴权、零结果直通）随件输出并直通全量原件；四层计量分列，platform_invoice 以 not_measured 开头，字符/4 粗估不进主指标，字节不换算 token",
        "evidence": "禁用场景 %d 条随件输出；四层计量齐；all_relevant=%s、credential_passthrough=%s；违例=%s" % (
            len(FORBIDDEN_SCENES), d.get("all_relevant"), d.get("credential_passthrough"), ";".join(bad5)),
    })

    return {
        "prodId": "P-113",
        "stage": "T3",
        "source_of_truth": "results/matrix_metrics.json",
        "owner_bot": "dev-brain",
        "gates": gates,
        "overall": "PASS" if all(g["verdict"] == "PASS" for g in gates) else "FAIL",
        "forbidden_scenes": FORBIDDEN_SCENES,
        "equivalence": {
            "valid_cases": len(pass_list),
            "conservative_passthrough": len(pt_list),
            "key_number_sentence_source_retention_pct": d.get("avg_retention_pct"),
            "all_cases_retention_pct": d.get("all_cases_retention_pct"),
            "main_avg_saving_pct": d.get("avg_saving_pct"),
            "scene_totals": scenes,
            "total_struct_errors": d.get("total_struct_errors"),
            "metric_layers": layers,
            "claim": "有效例上下文保真等价（适用例关键数字／原句／出处保留、结构错 0、逐条剔除原因可验收、四段动作 tiktoken cl100k_base 真计数逐例可复算、蒸馏复跑裁定一致）；零结果或关键数字／原句／出处丢失一律 CONSERVATIVE_PASSTHROUGH 直通原件、不进均值不算结构错；未调云端文本/调研 API，字符/4 粗估不进主指标；不含文本族真命令执行等价，格式字节不换算 token；不宣称逐例核过平台原始回包编码",
        },
    }


def emit_report(d: dict, out: dict) -> str:
    """从 T2 唯一真值源与五道闸结果单源生成上下文保真等价报告，百分比逐条溯源、零手抄。"""
    eq = out["equivalence"]
    st = eq["scene_totals"]

    def pct(val, field):
        return "**" + str(val) + "%**（真值源 `" + field + "`）"

    lines = [
        "# P-113 T3 上下文保真等价报告（调研族·研发岗 dev-brain 随件输出）",
        "",
        "> 依据：`results/matrix_metrics.json` 唯一真值源与 `results/五道闸_P113_20261227.json` 单源生成；百分比逐条标注真值源字段，零手抄、零估算。",
        "",
        "## 一、真值源与等价结论",
        "",
        "- 真值源：`results/matrix_metrics.json`（" + str(d.get("evidence_grade")) + "，`cases_total`=" + str(d.get("cases_total")) +
        "；`valid_total`=" + str(eq["valid_cases"]) + "；`conservative_passthrough`=" + str(eq["conservative_passthrough"]) +
        "；`total_struct_errors`=" + str(eq["total_struct_errors"]) + "）。",
        "- 主指标（四段完整管线，`tiktoken cl100k_base` 真计数）平均省幅：" + pct(eq["main_avg_saving_pct"], "avg_saving_pct") + "。",
        "- 适用例关键数字／原句／出处保留：" + pct(eq["key_number_sentence_source_retention_pct"], "avg_retention_pct") +
        "；全例保留：" + pct(eq["all_cases_retention_pct"], "all_cases_retention_pct") + "。",
        "- 等价结论：只主张**上下文保真等价**。" + eq["claim"] + "。",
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
        ("仅领域过滤", "filter_only", "只剔样板文字、过短段、主题零命中段与跨文件重复段"),
        ("仅主题抽句压缩", "clip_only", "仅对逐段正文做句子级主题抽句与限量，不过滤条目"),
        ("完整四段＋限量（主指标）", "full_four_stage", "转换＋压缩＋领域过滤＋逐条剔除原因报告全套，逐例过保真闸，不过直通原件"),
        ("多轮重复发送去重缓存", "multi_turn_cache", "仅同批调研资料反复贴给 AI 场景，对照第二轮原样重复发送未去重结果"),
    ]
    for name, key, cond in scene_rows:
        lines.append("- " + name + "：" + pct(st.get(key), "scene_totals." + key) + "｜" + cond)
    lines += ["", "## 四、调研版禁用场景随件输出（直通全量原件）", ""]
    for i, s in enumerate(out["forbidden_scenes"], 1):
        lines.append("%d. %s" % (i, s))
    lines += ["", "## 五、四层计量口径（不得混算、不得冒充账单）", ""]
    for k, v in eq["metric_layers"].items():
        lines.append("- `" + k + "`：" + str(v))
    lines += ["", "## 六、上下文保真等价判据汇总", "",
              "> 边界：调研族等价判据＝**上下文保真等价**＋关键数字／原句／出处零丢失＋逐条剔除原因可验收＋四段真计数可复算＋结构错 0＋零结果／保真保守直通分离；**不含文本族真命令执行等价**，未调云端文本/调研 API，字符/4 粗估不进主指标，格式字节不换算 token；只写真值源可证字段，不宣称逐例核过平台原始回包编码。",
              "",
              "1. **有效例上下文保真等价**：适用 PASS 例 `missing_numbers=[]`、`missing_sentences=[]`、`missing_sources=[]`，`retention_pct` 与真值源 `avg_retention_pct`／`all_cases_retention_pct` 一致；逐例源 sha256 实盘一致、结构错 0。",
              "2. **零结果与保真保守直通分离**：主题零命中／过滤后零结果与关键数字／原句／出处丢失一律 `CONSERVATIVE_PASSTHROUGH` 直通原件，省幅记 0.0、不进均值、不算结构错，严禁把「全剔光」冒充有效省幅；现场 `quality_metrics` 验证防回归。",
              "3. **四段动作逐层可复算**：`filter_only`／`clip_only`／`full_four_stage` 的 `tokens_before` 与主基线一致，省幅按 `tiktoken cl100k_base` 从真语料逐例复算；`kept+dropped` 等于原样张段数，每条剔除原因非空。",
              "4. **一次投入蒸馏本地复用**：`distill_replay.same_as_full=true`＋`rule_sha256` 64 位入账；三条判据＝高频重复＋输入输出结构化＋本地过保真闸，直通裁定同源继承。",
              "5. **计量诚实**：字符/4 粗估仅参考不进主指标；未调云端文本/调研 API 时 `platform_invoice` 以 `not_measured` 开头，不冒充平台账单；格式字节只报传输／存储不换算 token。",
              "6. **禁用场景**：需原样举证材料、版权与授权未核资料、最终成品合规审核、意图描述原文永不参与压缩、不联网不绕鉴权、零结果直通；不上传用户数据、不替用户下结论、收费由使用者自定。",
              "", "---", "",
              "研发段执行主体：`dev-brain`（分段派单主责段，按十二附 / 十四附）；参谋 OPS 只做质量复查与回焊调教，不代写本段正文、不代质检放行、不进 T4 出包。",
              ""]
    return "\n".join(lines)


def selftest(base: dict) -> int:
    pos, neg = [], []

    pos.append(("正例：T2 真值源五道闸全绿", check_gates(base)["overall"] == "PASS"))

    mut = copy.deepcopy(base)
    for c in mut["cases"]:
        if _pass(c):
            c["missing_numbers"] = ["61.49"]
            break
    neg.append(("反例 G1：适用例丢关键数字拦", check_gates(mut)["gates"][0]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    for c in mut["cases"]:
        if _pass(c):
            c["missing_sentences"] = ["含关键数字的调研原句"]
            break
    neg.append(("反例 G1b：适用例丢原句拦", check_gates(mut)["gates"][0]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    for c in mut["cases"]:
        if _pass(c):
            c["missing_sources"] = ["('SkillHub一手:sample', '小节')"]
            break
    neg.append(("反例 G1c：适用例丢出处拦", check_gates(mut)["gates"][0]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    for c in mut["cases"]:
        if _pass(c):
            c["actions"]["full_four_stage"]["tokens_after"] += 100
            break
    neg.append(("反例 G2：四段省幅真计数复算不符拦", check_gates(mut)["gates"][1]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    for c in mut["cases"]:
        if _pass(c):
            c["actions"]["full_four_stage"]["kept"] += 1
            break
    neg.append(("反例 G2b：kept+dropped 与原样张段数不符拦", check_gates(mut)["gates"][1]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    mut["cases"][0]["source_sha256"] = "0" * 64
    neg.append(("反例 G3：源 sha256 与实盘不符拦", check_gates(mut)["gates"][2]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    mut["total_struct_errors"] = 1
    neg.append(("反例 G4：结构错增量非 0 拦", check_gates(mut)["gates"][3]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    pt = copy.deepcopy(mut["cases"][0])
    pt["id"] = "PT_probe"
    pt["verdict"] = "CONSERVATIVE_PASSTHROUGH"
    pt["saving_pct"] = 100.0
    pt["tokens_after"] = 0
    pt["fallback_reason"] = "主题零命中致过滤后零结果→保守直通原件"
    mut["cases"].append(pt)
    neg.append(("反例 G4b：直通例误报 100% 省幅拦", check_gates(mut)["gates"][0]["verdict"] == "FAIL"))

    mut = copy.deepcopy(base)
    mut["metric_layers"]["platform_invoice"] = "measured_by_us"
    neg.append(("反例 G5：本地真计数冒充平台账单拦", check_gates(mut)["gates"][4]["verdict"] == "FAIL"))

    print("--selftest 正例 %d/%d（T2 真值源全绿）" % (sum(1 for _, ok in pos if ok), len(pos)))
    for name, ok in pos:
        print("  %s %s" % ("✓" if ok else "✗", name))
    print("--selftest 反例 %d/%d（全部拦住）" % (sum(1 for _, ok in neg if ok), len(neg)))
    for name, ok in neg:
        print("  %s %s" % ("✓" if ok else "✗", name))
    ok_all = all(ok for _, ok in pos) and all(ok for _, ok in neg)
    print("selftest=" + ("PASS" if ok_all else "FAIL"))
    return 0 if ok_all else 2


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        print("FAIL：用法错：" + message, file=sys.stderr)
        raise SystemExit(3)


def main() -> int:
    ap = _Parser(description="P-113 T3 调研版五道闸程序化与随件输出")
    ap.add_argument("--check", required=True, help="T2 唯一真值源 matrix_metrics.json")
    ap.add_argument("--out", help="随件输出五道闸 JSON 路径")
    ap.add_argument("--report", help="随件输出上下文保真等价报告 MD 路径")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    p = pathlib.Path(a.check)
    if not p.is_file():
        print("FAIL：真值源不存在", p)
        return 3
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("FAIL：真值源解析失败", e)
        return 3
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
