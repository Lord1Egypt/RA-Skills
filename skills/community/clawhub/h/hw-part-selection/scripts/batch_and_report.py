#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""元器件采购批次一致性核对与「参数—封装—脚序—工艺」四维替代对比报告（纯标准库离线）。

子命令：
  batch  --spec batch.json [--out result.json]   批次 lot/dateCode 追溯、介质材料与铜箔粗糙度一致性核对
  report --ref ref.json --cand a.json [--cand b.json] [--batch batch.json] [--out report.md]
                                                 复用 part_select.compare_parts 生成四维 Markdown 报告
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import part_select as PS  # noqa: E402

LIMITS = [
    "批次一致性只核对输入字段之间的一致性，不替代来料检验 IQC 拆解、X 光或丝印显微实测；字段未填时列入 unverified 不冒充同批。",
    "四维对比报告只是打样对比与人工评审材料，不是量产替换批准（复用 part_select 的 limitsNote 结论口径）。",
    "未给 dateCode 跨度阈值时不做合格/不合格判定，只报告实测最大周跨度；日期码按四位 YYWW 解析（周数须 1–53）。",
]


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _parse_yyww(s):
    st = str(s or "").strip()
    if len(st) != 4 or not st.isdigit():
        return None, "日期码须为四位 YYWW 数字（如 2605）"
    yy, ww = int(st[:2]), int(st[2:])
    if ww < 1 or ww > 53:
        return None, f"日期码周数 {ww} 不在 1–53 合法范围"
    return 2000 + yy, ww


def check_batch(spec: dict) -> dict:
    findings, unverified = [], []
    items = spec.get("items")
    if not isinstance(items, list) or not items:
        return _batch_wrap([{"code": "BATCH-EMPTY", "detail": "spec.items 必须是非空数组"}], [], unverified, {})

    mpns = sorted({str(x.get("mpn") or "").strip() for x in items})
    rules = spec.get("rules") or {}
    if len([m for m in mpns if m]) > 1 and not rules.get("allowMixedMpn", False):
        findings.append({"code": "BATCH-MPN-MIX", "severity": "WARN",
                         "detail": f"同一采购/装配批次声明里混入多个型号 MPN：{mpns}",
                         "action": "若为一个拼板/组合包请在 rules.allowMixedMpn 显式声明，否则按 MPN 分开核对批次"})

    date_codes, bad_dc = [], 0
    missing_trace = []
    for i, it in enumerate(items):
        lot = str(it.get("lotId") or "").strip()
        dc = str(it.get("dateCode") or "").strip()
        if not lot or not dc:
            missing_trace.append(f"items[{i}](mpn={it.get('mpn', '?')})")
            continue
        yr, wk = _parse_yyww(dc)
        if yr is None:
            bad_dc += 1
            findings.append({"code": "BATCH-DATECODE-INVALID", "severity": "ERROR",
                             "detail": f"items[{i}] dateCode={dc!r} 非法：{wk}", "action": "按原厂标签 YYWW 重填日期码"})
        else:
            date_codes.append((yr, wk, dc))

    if missing_trace:
        unverified.append(f"{len(missing_trace)} 个批次条目缺 lotId 或 dateCode（如 {missing_trace[:3]}），批次可追溯性未判定")

    max_span_weeks = None
    if len(date_codes) >= 2 and bad_dc == 0:
        # convert year-week to absolute approximate week index (53 weeks/year conservative grid)
        absw = sorted({yr * 53 + (wk - 1) for yr, wk, _ in date_codes})
        max_span_weeks = absw[-1] - absw[0]
    elif len(date_codes) < 2 and not missing_trace:
        max_span_weeks = 0

    max_span_limit = rules.get("maxDateCodeSpanWeeks")
    if _num(max_span_limit) and max_span_weeks is not None:
        if max_span_weeks > max_span_limit:
            findings.append({"code": "BATCH-DATECODE-SPREAD-OVER-LIMIT", "severity": "ERROR",
                             "detail": f"批次最大日期码周跨度 {max_span_weeks} 周超过设定上限 {max_span_limit} 周",
                             "action": "拆分日期码区间分批管理或确认设计是否允许跨批次混用"})
    elif max_span_weeks is not None and max_span_limit is None:
        unverified.append(f"实测最大日期码跨度约 {max_span_weeks} 周，但未提供 rules.maxDateCodeSpanWeeks 阈值，未做超期判定（不内置行业通用阈值）")

    # 介质材料一致性（MLCC dielectric 或显式 material 字段）
    miss_die = [i for i, it in enumerate(items) if not str(it.get("dielectric") or "").strip()]
    if miss_die:
        unverified.append(f"{len(miss_die)}/{len(items)} 个条目缺 dielectric 字段（如 items[{miss_die[0]}]），介质材料一致性未完整判定")
    dies = sorted({str(it.get("dielectric") or "").strip() for it in items if str(it.get("dielectric") or "").strip()})
    if len(dies) > 1:
        sev = "ERROR" if rules.get("forbidMixedDielectric", True) else "WARN"
        findings.append({"code": "BATCH-DIELECTRIC-MIX", "severity": sev,
                         "detail": f"批次内介质材料/温度特性不一致：{dies}（如 X7R 与 C0G 混料会直接改变容温特性与 DC 偏压曲线）",
                         "action": "按介质材质分批 IQC 拦截；若仅取货备注差异请在 input 中核对是否真不同 dielectric"})

    miss_rough = [i for i, it in enumerate(items) if it.get("copperRoughnessUm") is None]
    if miss_rough:
        unverified.append(f"{len(miss_rough)}/{len(items)} 个条目缺 copperRoughnessUm 字段（如 items[{miss_rough[0]}]），铜箔粗糙度一致性未完整判定")
    roughs = [it.get("copperRoughnessUm") for it in items if it.get("copperRoughnessUm") is not None]
    rough_spread_pct = None
    if len(roughs) >= 2 and all(_num(r) and r >= 0 for r in roughs):
        mn, mx = min(roughs), max(roughs)
        rough_spread_pct = round((mx - mn) / mn * 100.0, 2) if mn > 0 else (0.0 if mx == 0 else 100.0)
        lim = rules.get("maxCopperRoughnessSpreadPct")
        if _num(lim) and rough_spread_pct > lim:
            findings.append({"code": "BATCH-CU-ROUGHNESS-SPREAD-OVER-LIMIT", "severity": "ERROR",
                             "detail": f"铜箔粗糙度最大差异 {rough_spread_pct}%（{mn}–{mx} μm）超过设定阈值 {lim}%",
                             "action": "高频/射频链路须锁定铜箔类型（如 RTF/HVLP）与批次，必要时实测插损与阻抗"})
        elif not _num(lim):
            unverified.append(f"铜箔粗糙度差异 {rough_spread_pct}%（{mn}–{mx} μm）已算出，但未给 maxCopperRoughnessSpreadPct 阈值，未判超限")
    miss_mat = [i for i, it in enumerate(items) if not str(it.get("material") or "").strip()]
    if miss_mat:
        unverified.append(f"{len(miss_mat)}/{len(items)} 个条目缺 material 字段（如 items[{miss_mat[0]}]），工艺材质一致性未完整判定")
    mats = sorted({str(it.get("material") or "").strip() for it in items if str(it.get("material") or "").strip()})
    if len(mats) > 1:
        findings.append({"code": "BATCH-MATERIAL-MIX", "severity": "WARN",
                         "detail": f"批次内 material 工艺材质字段不一致：{mats}（呼应 part_select 材质切换插损风险）",
                         "action": "核对是否切换了铜箔/基材物料代码；28 GHz 外部实测案例中物料切换插损差异达 31% [基线，引自总纲]"})
    return _batch_wrap(findings, [f for f in []], unverified,
                       {"mpns": mpns, "dateCodeMaxSpanWeeks": max_span_weeks, "dielectrics": dies,
                        "copperRoughnessSpreadPct": rough_spread_pct, "materials": mats})


def _batch_wrap(findings, warnings_extra, unverified, extra):
    # normalize internal findings into common errors/warnings lists
    errors, warns = [], list(warnings_extra)
    for f in findings:
        if f.get("severity") == "ERROR":
            errors.append({"code": f["code"], "detail": f["detail"], "action": f.get("action", "")})
        else:
            warns.append({"code": f["code"], "detail": f["detail"], "action": f.get("action", "")})
    out = {
        "command": "batch",
        "summary": {"errors": len(errors), "warnings": len(warns), "unverifiedItems": len(unverified)},
        "errors": errors, "warnings": warns, "unverified": unverified,
        "limitations": list(LIMITS),
        "riskLabel": "Read-Only / Headless",
    }
    out.update(extra)
    return out


def _group_for_finding(f: dict) -> str:
    code = str(f.get("code", ""))
    detail = str(f.get("detail", ""))
    if "PKG" in code or "封装" in detail:
        return "封装"
    if "PIN" in code or "引脚" in detail or "脚序" in detail:
        return "脚序"
    if any(k in code.upper() for k in ("MATERIAL", "PROCESS", "STOCK", "BATCH")) or "材质" in detail or "工艺" in detail or "库存" in detail:
        return "工艺"
    return "参数"


def render_four_dim_report(ref: dict, results: list[dict], batch_out: dict | None = None) -> str:
    lines = [
        f"# 元器件替代四维对比报告（参考料：{ref.get('mpn', '未填型号')}）",
        "",
        "> 本报告复用 `part_select.compare_parts` 确定性核对结果自动汇总；只作为打样对比与评审材料，**不是量产替换批准**。",
        "",
    ]
    for r in results:
        lines.append(f"## 候选料：{r['candidate']}（判定状态：`{r['selectionStatus']}`）")
        lines.append("")
        for section, title in (("参数", "1. 参数对比"), ("封装", "2. 封装对比"), ("脚序", "3. 脚序（功能脚序映射）对比"), ("工艺", "4. 工艺 / 物料 / 库存对比")):
            lines.append(f"### {title}")
            lines.append("")
            if section == "参数" and r.get("paramResults"):
                lines.append("| 参数 | 对比结果 |")
                lines.append("|---|---|")
                for k, v in sorted(r["paramResults"].items()):
                    lines.append(f"| {k} | {v} |")
                lines.append("")
            fs = [f for f in r.get("findings", []) if _group_for_finding(f) == section]
            if not fs and section != "参数":
                lines.append("- 无该维度规则命中 ERROR/WARN（仍须核对下方未判定与人工核查项）。")
            elif not fs and section == "参数":
                lines.append("- 参数规则无 ERROR/WARN 命中。")
            else:
                for f in fs:
                    sev = f.get("severity", "INFO")
                    code = f.get("code", "")
                    detail = f.get("detail", f.get("message", ""))
                    lines.append(f"- **[{sev}] {code}**：{detail}")
            lines.append("")
        lines.append("### 未判定与人工核查（unverified / manualChecks）")
        for u in r.get("unverified", []):
            lines.append(f"- [未判定] {u}")
        for mc in r.get("manualChecks", []):
            lines.append(f"- [人工核查] {mc}")
        lines.append(f"- 证据边界：{r.get('limitsNote', '')}")
        lines.append("")
    lines.append("## 批次一致性核对（batch）")
    if batch_out is None:
        lines.append("- 未提供批次 JSON：本报告未覆盖来料批次一致性维度（列入未判定，不冒充批次已核）。")
    else:
        s = batch_out["summary"]
        lines.append(f"- 批次核对汇总：errors={s['errors']}，warnings={s['warnings']}，unverified={s['unverifiedItems']}。")
        for e in batch_out["errors"]:
            lines.append(f"  - [ERROR] {e['code']}：{e['detail']}")
        for w in batch_out["warnings"]:
            lines.append(f"  - [WARN] {w['code']}：{w['detail']}")
        for u in batch_out["unverified"]:
            lines.append(f"  - [未判定] {u}")
    lines.append("")
    lines.append("## 总结与放行边界")
    lines.append("- 本报告只做脚本确定性比对汇总，器件替换量产放行须经过样品实测、高低温/寿命验证与质量负责人签核。")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="元器件批次一致性核对与四维替代对比报告生成")
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("batch")
    b.add_argument("--spec", required=True)
    b.add_argument("--out", default=None)
    b.add_argument("--strict", action="store_true", help="严格门禁模式（P0-1）：除 ERROR 外，WARN 或 unverifiedItems>0 也返回退出码 1")
    r = sub.add_parser("report")
    r.add_argument("--ref", required=True)
    r.add_argument("--cand", action="append", required=True, help="候选料 JSON，可重复传多个")
    r.add_argument("--batch", default=None, help="可选批次核对 JSON（与 batch --spec 同格式）")
    r.add_argument("--out", default=None)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        ok = check_batch({"items": [{"mpn": "A", "lotId": "L1", "dateCode": "2601", "dielectric": "X7R"}]})
        assert ok["summary"]["errors"] == 0
        print("selftest OK (batch_and_report)")
        return 0
    try:
        if args.cmd == "batch":
            out = check_batch(json.load(io.open(args.spec, encoding="utf-8-sig")))
            out["riskLabel"] = "Local-File-Write" if args.out else "Read-Only / Headless"
            if args.out:
                io.open(args.out, "w", encoding="utf-8", newline="\n").write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
                rb = json.load(io.open(args.out, encoding="utf-8"))
                assert rb["summary"]["errors"] == out["summary"]["errors"]
                out["readBackVerified"] = True
            print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))
            if out["summary"]["errors"]:
                return 1
            if args.strict and (out["summary"]["warnings"] or out["summary"]["unverifiedItems"]):
                return 1
            return 0
        if args.cmd == "report":
            ref = PS.load_json(args.ref)
            results = [PS.compare_parts(ref, PS.load_json(cp)) for cp in args.cand]
            b_out = check_batch(json.load(io.open(args.batch, encoding="utf-8-sig"))) if args.batch else None
            md = render_four_dim_report(ref, results, b_out)
            required_heads = ["### 1. 参数对比", "### 2. 封装对比", "### 3. 脚序（功能脚序映射）对比", "### 4. 工艺 / 物料 / 库存对比"]
            for h in required_heads:
                assert h in md, f"报告缺少四维标题: {h}"
            if args.out:
                io.open(args.out, "w", encoding="utf-8", newline="\n").write(md)
                rb_txt = io.open(args.out, encoding="utf-8").read()
                assert all(h in rb_txt for h in required_heads), "A1 回读报告标题缺失"
                out = {"ok": True, "reportFile": args.out, "candidateCount": len(results), "readBackHeadersVerified": True,
                       "riskLabel": "Local-File-Write"}
                print(json.dumps(out, ensure_ascii=False, indent=2))
            else:
                print(md)
            return 0
        ap.print_help()
        return 2
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e), "riskLabel": "Read-Only / Headless"}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
