#!/usr/bin/env python3
"""
ChipInsight (芯数洞察) public read-only lookup script for WorkBuddy Skill.
Zero third-party dependencies (Python 3 standard library only).
Only communicates with https://chip.suntaim.com/api/public/*.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://chip.suntaim.com"
USER_AGENT = "ChipInsight-WorkBuddy-Skill/1.0.0"
TIMEOUT_SEC = 15

SIGNAL_LABELS = {
    "lock_in": "供需偏紧（询价升+库存降，或急涨伴随去库）",
    "watch_pullback": "价格处于近 12 个月显著高位",
    "cost_down": "存在显著在产国产 Pin-to-Pin 价差",
    "normal_buy": "行情与库存相对平稳",
}

BOM_LEVEL_LABELS = {
    "red": "供需偏紧",
    "yellow": "高位/可替",
    "green": "行情平稳",
    "unknown": "未收录",
}


def _http_json(url: str, payload: dict | None = None) -> dict:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="ignore")
        except Exception:
            pass
        if e.code == 404:
            return {"_error": "not_found", "status": 404, "message": "库内暂未收录该精确料号"}
        return {"_error": "http_error", "status": e.code, "message": body or str(e)}
    except Exception as e:
        return {"_error": "network_error", "message": str(e)}


def _fmt_pct(val) -> str:
    if val is None:
        return "—"
    v = float(val)
    return f"{'+' if v > 0 else ''}{v:.2f}%"


def _fmt_price(val) -> str:
    if val is None:
        return "—"
    v = float(val)
    return f"~¥{v:.2f}" if v >= 1 else f"~¥{v:.3f}"


def cmd_part(code: str, as_json: bool) -> int:
    clean_code = code.strip()
    if not clean_code:
        print("Error: part code is required.", file=sys.stderr)
        return 1

    encoded = urllib.parse.quote(clean_code, safe="")
    url = f"{BASE_URL}/api/public/parts/{encoded}"
    data = _http_json(url)
    if data.get("_error"):
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0 if data.get("_error") == "not_found" else 1

    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    snap = data.get("snapshot") or {}
    p12 = data.get("price12mStats") or {}
    sig = data.get("procurementSignal") or "normal_buy"
    reps = data.get("topReplacements") or []

    print(f"## {data.get('code')} 行情与国产替代速查（数据截至 {data.get('asOfDay')}）")
    print(f"- **主品牌 / 品类**：{data.get('primaryBrand') or '—'} / {data.get('category') or '未分类'}")
    print(f"- **当前行情状态**：{SIGNAL_LABELS.get(sig, sig)}")
    print(f"- **估算参考价**：{_fmt_price(snap.get('latestPriceIdx'))}（7日变化 {_fmt_pct(snap.get('priceChange7dPct'))}）")
    if p12.get("monthsCount", 0) > 0:
        print(
            f"- **近 12 个月价格水位**：{_fmt_price(p12.get('minPrice12m'))} ~ {_fmt_price(p12.get('maxPrice12m'))}"
            f"（当前处 **{p12.get('percentile12m')}%** 分位，12M 振幅 {p12.get('amplitude12mPct')}%，覆盖 {p12.get('monthsCount')} 个月）"
        )
    print(
        f"- **近 7 日热度与库存**：热度均分 {snap.get('avgIdx7d') or '—'} / 100，"
        f"7日询价累计 {snap.get('inquire7dSum') if snap.get('inquire7dSum') is not None else '—'}"
        f"（环比 {_fmt_pct(snap.get('inquireGrowth7dPct'))}），"
        f"7日库存变化 {_fmt_pct(snap.get('stockChange7dPct'))}"
    )
    print(
        f"- **替代库覆盖**：共收录 {snap.get('totalReplacementCount', 0)} 个替代参考"
        f"（其中 Pin-to-Pin 原位替代 {snap.get('p2pCount', 0)} 个）"
    )

    if reps:
        print("\n### 推荐替代参考（优先 Pin-to-Pin 与中国品牌）")
        print("| 替代料号 | 品牌 | 产地 | 替代等级 | 封装 | 估算参考价 | 预估价差 |")
        print("|---|---|---|---|---|---:|---:|")
        for r in reps[:8]:
            sav = f"-{r['estSavingsPct']}%" if r.get("estSavingsPct") is not None else "—"
            print(
                f"| {r.get('replacement_model') or '—'} | {r.get('brand') or '—'} | "
                f"{r.get('brand_location') or '—'} | {r.get('replace_level') or '—'} | "
                f"{r.get('package') or '—'} | {_fmt_price(r.get('altPriceIdx'))} | {sav} |"
            )

    print(f"\n- 12 个月可视化走势与完整替代清单：{BASE_URL}/part/{encoded}")
    print("- 提示：估算参考价与行情指标仅供市场研究与选型初筛，电气参数请以原厂 Datasheet 为准。")
    return 0


def cmd_bom(codes: list[str], as_json: bool) -> int:
    cleaned: list[str] = []
    seen = set()
    for raw in codes:
        for part in raw.replace(",", " ").replace("，", " ").replace(";", " ").split():
            p = part.strip()
            if len(p) >= 3 and p.upper() not in seen:
                seen.add(p.upper())
                cleaned.append(p)

    if not cleaned:
        print("Error: please provide at least one part number.", file=sys.stderr)
        return 1

    total_input = len(cleaned)
    query_codes = cleaned[:5]
    url = f"{BASE_URL}/api/public/bom-check"
    data = _http_json(url, payload={"codes": query_codes})
    if data.get("_error"):
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 1

    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    summary = data.get("summary") or {}
    items = data.get("items") or []
    print(f"## BOM 行情速查结果（数据截至 {data.get('asOfDay')}）")
    print(
        f"- 匹配：{summary.get('matchedCount', 0)} / {summary.get('totalInput', 0)} 颗 ｜ "
        f"供需偏紧：**{summary.get('redCount', 0)}** ｜ "
        f"高位/可替：**{summary.get('yellowCount', 0)}** ｜ "
        f"行情平稳：**{summary.get('greenCount', 0)}**"
    )
    if total_input > 5:
        print(
            f"- 注：免费速查单次展示前 5 颗（本次共输入 {total_input} 颗），"
            f"完整 100 颗整单扫描与 CSV 导出请前往 {BASE_URL}/bom"
        )

    print("\n| 料号 | 行情状态 | 主品牌 | 估算参考价 | 价格7日 | 12M分位 | 首选在产国产替代 | 触发依据 |")
    print("|---|---|---|---:|---:|---:|---|---|")
    for it in items:
        lvl = BOM_LEVEL_LABELS.get(it.get("riskLevel", "unknown"), "未收录")
        p12 = f"{it['pricePercentile12m']}%" if it.get("pricePercentile12m") is not None else "—"
        if it.get("bestP2pModel"):
            sav_txt = f" (价差-{it['estSavingsPct']}%)" if it.get("estSavingsPct") else ""
            alt_txt = f"{it['bestP2pModel']} [{it.get('bestP2pBrand') or ''}]{sav_txt}"
        else:
            alt_txt = "—"
        print(
            f"| {it.get('matchedCode') or it.get('inputCode')} | {lvl} | {it.get('brand') or '—'} | "
            f"{_fmt_price(it.get('latestPriceIdx'))} | {_fmt_pct(it.get('priceChange7dPct'))} | "
            f"{p12} | {alt_txt} | {it.get('riskReason') or '—'} |"
        )

    print(f"\n- 整单 100 颗批量扫描与 CSV 导出：{BASE_URL}/bom")
    print("- 提示：估算参考价与行情指标仅供市场研究参考，具体电气规格请以原厂 Datasheet 为准。")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="ChipInsight public part & BOM lookup")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_part = sub.add_parser("part", help="Query a single IC part number")
    p_part.add_argument("code", help="Exact IC part number, e.g. STM32F103RCT6")
    p_part.add_argument("--json", action="store_true", help="Output raw JSON")

    p_bom = sub.add_parser("bom", help="Batch check up to 5 BOM part numbers")
    p_bom.add_argument("codes", nargs="+", help="Part numbers (up to 5)")
    p_bom.add_argument("--json", action="store_true", help="Output raw JSON")

    args = parser.parse_args()
    if args.cmd == "part":
        return cmd_part(args.code, args.json)
    return cmd_bom(args.codes, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
