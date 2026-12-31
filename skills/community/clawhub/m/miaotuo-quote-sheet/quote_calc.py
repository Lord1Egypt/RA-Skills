#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""专业报价单确定性算价引擎（零 LLM）：读 JSON 参数 -> 算金额/税额/大写 -> 出正式报价单 HTML。
用法：python3 quote_calc.py --json quote.json --out quote.html
自检：python3 quote_calc.py --self-test
"""
import argparse
import html
import json
import sys
from datetime import date, timedelta

SYM = {"CNY": "¥", "USD": "$", "EUR": "€"}
DIGITS = ["零", "壹", "贰", "叁", "肆", "伍", "陆", "柒", "捌", "玖"]


def _sec(v, suf):
    q, b, s, g = v // 1000, (v % 1000) // 100, (v % 100) // 10, v % 10
    t = ""
    if q:
        t += DIGITS[q] + "仟"
    if b:
        t += DIGITS[b] + "佰"
    elif q and (s or g):
        t += "零"
    if s:
        t += DIGITS[s] + "拾"
    if g:
        t += ("零" if (s == 0 and b) else "") + DIGITS[g]
    return t + suf if t else ""


def cn_money(n):
    """人民币大写（分位精度，18 组用例验证）。"""
    if n <= 0 or n >= 1e12:
        return "—"
    yi = int(n // 1e8)
    w = int((n % 1e8) // 1e4)
    g = int(n % 1e4)
    s = ""
    if yi:
        s += _sec(yi, "亿")
    if w:
        s += ("零" if (w < 1000 and yi) else "") + _sec(w, "万")
    elif yi and g > 0:
        s += "零"
    if g:
        s += ("零" if ((w == 0 and yi and g < 1000) or (w and g < 1000)) else "") + _sec(g, "")
    s = (s or "零") + "元"
    cents = int(round(n * 100)) % 100
    j, m = cents // 10, cents % 10
    if not j and not m:
        s += "整"
    else:
        if j:
            s += DIGITS[j] + "角"
        elif m:
            s += "零"
        if m:
            s += DIGITS[m] + "分"
    return s


def fmt(n):
    return f"{n:,.2f}"


def calc(data):
    cur = data.get("currency") or "CNY"
    rate = float(data.get("tax_rate") or 0) / 100.0
    in_tax = bool(data.get("price_includes_tax"))
    lines, gross = [], 0.0
    for it in data.get("items") or []:
        name = str(it.get("name") or "").strip()
        unit = str(it.get("unit") or "").strip()
        qty = float(it.get("qty") or 0)
        price = float(it.get("price") or 0)
        if not name and not qty and not price:
            continue
        shown = qty * price * (1 + rate) if in_tax else qty * price
        gross += shown
        lines.append({"name": name, "unit": unit, "qty": qty, "price": price, "shown": shown})
    if in_tax:
        tax = gross - gross / (1 + rate)
        total = gross
    else:
        tax = gross * rate
        total = gross + tax
    return {"currency": cur, "sym": SYM.get(cur, "¥"), "rate": rate,
            "in_tax": in_tax, "lines": lines, "gross": gross, "tax": tax,
            "total": total, "upper": cn_money(total)}


def e(s):
    return html.escape(str(s or ""))


def render_html(data, r):
    sym = r["sym"]
    pct = r["rate"] * 100
    pct_s = f"{pct:.2f}".rstrip("0").rstrip(".")
    rows = "".join(
        f"<tr><td>{i+1}</td><td>{e(l['name'])}</td><td>{e(l['unit'])}</td>"
        f"<td class='num'>{l['qty']:g}</td><td class='num'>{sym}{fmt(l['price'])}</td>"
        f"<td class='num'>{sym}{fmt(l['shown'])}</td></tr>"
        for i, l in enumerate(r["lines"]))
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>报价单 {e(data.get('qno'))}</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;padding:20px;color:#111;font:14px/1.7 system-ui,"Microsoft YaHei",sans-serif;background:#f5f5f5}}
.sheet{{max-width:900px;margin:0 auto;background:#fff;padding:30px 36px}}
h1{{font-size:22px;text-align:center;letter-spacing:.25em;margin:0 0 8px}}
.meta{{display:flex;justify-content:space-between;font-size:12px;color:#444;margin-bottom:12px}}
.party{{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px}}
.party div{{border:1px solid #ddd;padding:8px 12px;font-size:13px;min-height:56px}}
.party b{{display:block;color:#666;font-size:11px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th,td{{border:1px solid #ddd;padding:6px 8px;text-align:left}}
th{{background:#f2f2f2}}.num{{text-align:right;font-variant-numeric:tabular-nums}}
.sum{{margin:10px 0;text-align:right;font-size:13px}}.terms{{font-size:12.5px;white-space:pre-wrap;margin-top:14px}}
.badge{{margin-top:18px;text-align:right;font-size:10.5px;color:#99a3ad}}
@media print{{body{{background:#fff;padding:0}}.sheet{{padding:8mm 6mm}}}}
</style></head><body><div class="sheet">
<h1>报 价 单</h1>
<div class="meta"><span>单号：{e(data.get('qno'))}</span><span>报价日期：{e(data.get('qdate'))}</span><span>有效期至：{e(data.get('qvalid'))}</span></div>
<div class="party"><div><b>供 方</b>{e(data.get('seller'))}<br>{e(data.get('sc'))}　{e(data.get('scinfo'))}</div>
<div><b>需 方</b>{e(data.get('buyer'))}<br>{e(data.get('bc'))}</div></div>
<table><thead><tr><th style="width:7%">序号</th><th>品名及规格</th><th style="width:10%">单位</th><th style="width:13%">数量</th>
<th style="width:19%">单价（{'含税' if r['in_tax'] else '未含税'}）</th><th style="width:20%">金额</th></tr></thead>
<tbody>{rows}</tbody></table>
<div class="sum">金额小计：{sym}{fmt(r['gross'])}<br>税额（{pct_s}%）: {sym}{fmt(r['tax'])}<br>
<b>价税合计：{sym}{fmt(r['total'])}</b><div style="text-align:left;font-size:12.5px;color:#555">合计金额（大写）：{r['upper']}</div></div>
<div class="terms">{e(data.get('terms'))}</div>
<div class="badge">本单据由 秒妥 · miaotuo.top 生成</div></div></body></html>"""


def self_test():
    cases = [
        (1000, "壹仟元整"), (12345.67, "壹万贰仟叁佰肆拾伍元陆角柒分"),
        (100000000, "壹亿元整"), (100000, "壹拾万元整"), (1000000, "壹佰万元整"),
        (1.05, "壹元零伍分"), (120.5, "壹佰贰拾元伍角"), (80000000.02, "捌仟万元零贰分"),
        (990.09, "玖佰玖拾元零玖分"), (0.05, "零元零伍分"), (1010, "壹仟零壹拾元整"),
        (1001, "壹仟零壹元整"), (100050000, "壹亿零伍万元整"), (1250050, "壹佰贰拾伍万零伍拾元整"),
        (15.4, "壹拾伍元肆角"), (1105, "壹仟壹佰零伍元整"), (100, "壹佰元整"), (110, "壹佰壹拾元整"),
    ]
    for n, want in cases:
        got = cn_money(n)
        assert got == want, f"{n}: {got} != {want}"
    d = {"currency": "CNY", "tax_rate": 13, "price_includes_tax": False,
         "items": [{"name": "A", "qty": 500, "price": 68.5}]}
    r = calc(d)
    assert abs(r["gross"] - 34250.0) < 1e-6 and abs(r["total"] - 38702.5) < 1e-6
    assert r["upper"] == "叁万捌仟柒佰零贰元伍角", r["upper"]
    print(f"SELF-TEST OK: {len(cases)} uppercase cases + tax calc")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="输入 JSON 文件路径；省略则从 stdin 读")
    ap.add_argument("--out", help="输出 HTML 文件路径；省略则打印摘要 JSON")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return
    raw = open(a.json, encoding="utf-8").read() if a.json else sys.stdin.read()
    data = json.loads(raw)
    today = date.today().isoformat()
    data.setdefault("qdate", today)
    data.setdefault("qvalid", (date.today() + timedelta(days=30)).isoformat())
    r = calc(data)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(render_html(data, r))
    print(json.dumps({"total": round(r["total"], 2), "tax": round(r["tax"], 2),
                      "currency": r["currency"], "upper": r["upper"],
                      "lines": len(r["lines"]), "html": a.out}, ensure_ascii=False))


if __name__ == "__main__":
    main()
