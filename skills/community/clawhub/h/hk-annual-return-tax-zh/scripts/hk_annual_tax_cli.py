#!/usr/bin/env python3
"""86HC — 香港公司周年申报（年审）逾期阶梯与利得税两级制速算 CLI（Python 3 标准库，零外部依赖）。

安全与隐私设计：
- profits-tax、nar1-calc 与 forms 为 100% 本地离线运算（仅只读同包 data/hk-cr-statutory-forms.json），零联网。
- 在线命令仅向固定 HTTPS 端点 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc 发送 POST 请求，并禁止 HTTP 3xx 重定向。
- 仅使用 Python 3 标准库，无外部进程调用；不读写任何本地用户文件，不支持自定义目标 URL。
- 创建付费周年申报订单 order 强制要求 --confirm；未带 --confirm 时仅在本地预览待传输字段。
"""

from __future__ import annotations

import argparse
import calendar
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

RPC_URL = "https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc"
FORMS_PATH = Path(__file__).resolve().parent.parent / "data" / "hk-cr-statutory-forms.json"
BRC_1YR_TOTAL = 2350  # 2026/27: HK$ 2,200 registration fee + HK$ 150 PWIF levy
BRC_LATE_PENALTY = 300
TIMEOUT_SECONDS = 25


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block HTTP 3xx redirects so payloads and optional Bearer headers never leave 86hc.com."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            f"Blocked HTTP redirect ({code}) to prevent credential or payload forwarding",
            headers,
            fp,
        )


def calc_profits_tax(assessable_profit: float, connected_elected: bool = True) -> dict[str, Any]:
    if assessable_profit < 0:
        raise ValueError("应评税利润必须为非负数字（港元）。")
    threshold = 2_000_000.0
    if connected_elected:
        tier1_base = min(assessable_profit, threshold)
        tier2_base = max(0.0, assessable_profit - threshold)
        tier1_tax = round(tier1_base * 0.0825, 2)
        tier2_tax = round(tier2_base * 0.165, 2)
    else:
        tier1_tax = 0.0
        tier2_tax = round(assessable_profit * 0.165, 2)
    total_tax = round(tier1_tax + tier2_tax, 2)
    eff_rate = round((total_tax / assessable_profit) * 100.0, 2) if assessable_profit > 0 else 0.0
    return {
        "currency": "HKD",
        "assessable_profit_hkd": assessable_profit,
        "two_tiered_elected": connected_elected,
        "tier_1_rate": "8.25% (first HK$ 2,000,000)" if connected_elected else "N/A",
        "tier_1_tax_hkd": tier1_tax,
        "tier_2_rate": "16.5%",
        "tier_2_tax_hkd": tier2_tax,
        "total_profits_tax_hkd": total_tax,
        "effective_tax_rate_pct": eff_rate,
        "statutory_note": "依香港《税务条例》（第 112 章），关联实体集团内仅可提名 1 家享有首 200 万港元 8.25% 两级制税率；凡有营运或资金往来之有限公司须由香港执业会计师（CPA (Practising)）出具经审计财务报表与核数师报告并随 BIR51 报税表呈交，不可用零申报替代审计。",
    }


def _add_months_clamped(d: dt.date, months: int) -> dt.date:
    total = (d.year * 12 + (d.month - 1)) + months
    year, month_idx = divmod(total, 12)
    month = month_idx + 1
    last_day = calendar.monthrange(year, month)[1]
    return dt.date(year, month, min(d.day, last_day))


def calc_nar1(inc_date_str: str, as_of_str: str | None = None) -> dict[str, Any]:
    inc = dt.date.fromisoformat(inc_date_str)
    as_of = dt.date.fromisoformat(as_of_str) if as_of_str else dt.date.today()

    anniv_year = as_of.year
    anniv = _add_months_clamped(inc, (anniv_year - inc.year) * 12)
    if anniv > as_of:
        anniv_year -= 1
        anniv = _add_months_clamped(inc, (anniv_year - inc.year) * 12)

    if anniv_year <= inc.year:
        first_anniv = _add_months_clamped(inc, 12)
        first_deadline = first_anniv + dt.timedelta(days=42)
        return {
            "incorporation_date": inc.isoformat(),
            "as_of_date": as_of.isoformat(),
            "status": "FIRST_YEAR_NOT_YET_DUE",
            "next_anniversary_date": first_anniv.isoformat(),
            "statutory_42d_deadline": first_deadline.isoformat(),
            "cr_nar1_fee_hkd": 105,
            "note": "成立未满 1 周年，首份周年申报表（Form NAR1）于首个成立周年日后 42 天内交付登记。",
        }

    deadline = anniv + dt.timedelta(days=42)
    overdue_days = max(0, (as_of - deadline).days)
    m3 = _add_months_clamped(anniv, 3)
    m6 = _add_months_clamped(anniv, 6)
    m9 = _add_months_clamped(anniv, 9)

    if as_of <= deadline:
        tier_label, cr_fee = "按期交付（周年日后 42 天内）", 105
    elif as_of <= m3:
        tier_label, cr_fee = "逾期：超过 42 天但不超过 3 个月", 870
    elif as_of <= m6:
        tier_label, cr_fee = "逾期：超过 3 个月但不超过 6 个月", 1740
    elif as_of <= m9:
        tier_label, cr_fee = "逾期：超过 6 个月但不超过 9 个月", 2610
    else:
        tier_label, cr_fee = "逾期：超过 9 个月", 3480

    brc_penalty = BRC_LATE_PENALTY if overdue_days > 30 else 0
    return {
        "incorporation_date": inc.isoformat(),
        "as_of_date": as_of.isoformat(),
        "most_recent_anniversary_date": anniv.isoformat(),
        "statutory_42d_deadline": deadline.isoformat(),
        "overdue_days_past_42d": overdue_days,
        "cr_fee_tier": tier_label,
        "cr_nar1_fee_hkd": cr_fee,
        "brc_1yr_renewal_fee_hkd": BRC_1YR_TOTAL,
        "brc_reference_late_penalty_hkd": brc_penalty,
        "estimated_statutory_total_hkd": cr_fee + BRC_1YR_TOTAL + brc_penalty,
        "statutory_note": "私人股份有限公司依《公司（费用）规例》（第 622K 章）缴纳较高登记费用；商业登记证（BRC）实际续期与罚款以税务局缴款通知书为准；如需核查真实已交付 ICRIS 存档状态，请运行 inspect <公司编号>。",
    }


def lookup_forms(code: str | None) -> dict[str, Any]:
    with FORMS_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    forms = raw.get("forms", [])
    if not code:
        return {"ordinance": raw.get("ordinance"), "count": len(forms), "forms": forms}
    q = code.strip().upper()
    hits = [
        x
        for x in forms
        if x.get("form_code", "").upper() == q or code in x.get("name_zh_hans", "") or q in x.get("name_en", "").upper()
    ]
    return {"ordinance": raw.get("ordinance"), "query": code, "count": len(hits), "forms": hits}


def _call_mcp(tool_name: str, tool_args: dict[str, Any]) -> int:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "86HC-Annual-Tax-ZH-Skill/1.0.2 (+https://www.86hc.com/company-annual-return)",
    }
    api_key = (os.environ.get("HC86_API_KEY") or os.environ.get("HK_COMPANY_API_KEY") or "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": tool_args},
        },
        ensure_ascii=False,
    ).encode("utf-8")

    req = urllib.request.Request(RPC_URL, data=payload, headers=headers, method="POST")
    opener = urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(req, timeout=TIMEOUT_SECONDS) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        print(json.dumps({"error": f"HTTP {exc.code}", "reason": str(exc.reason)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(json.dumps({"error": "NETWORK_ERROR", "reason": str(exc.reason)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    data = json.loads(raw)
    if data.get("error"):
        print(json.dumps({"error": data["error"]}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    for item in (data.get("result") or {}).get("content", []):
        if item.get("type") == "text" and item.get("text"):
            print(item["text"])
        else:
            print(json.dumps(item, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="86HC 香港公司周年申报（年审）与利得税速算 CLI（Python 3 标准库）。")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_tax = sub.add_parser("profits-tax", help="本地离线试算香港法团两级制利得税。")
    p_tax.add_argument("profit", type=float)
    p_tax.add_argument("--connected-elected", dest="connected_elected", choices=["true", "false"], default="true")

    p_nar1 = sub.add_parser("nar1-calc", help="本地离线计算 NAR1 42 天期限与较高登记费用阶梯。")
    p_nar1.add_argument("--inc-date", dest="inc_date", required=True)
    p_nar1.add_argument("--as-of", dest="as_of", default=None)

    p_forms = sub.add_parser("forms", help="本地离线查询第 622 章常用指明表格。")
    p_forms.add_argument("code", nargs="?", default=None)

    p_ins = sub.add_parser("inspect", help="免费在线核查公司周年日、逾期规费与 ICRIS NAR1 存档状态。")
    p_ins.add_argument("identifier")
    p_ins.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    p_ord = sub.add_parser("order", help="创建付费港币周年申报及 BRC 续期订单（须 --confirm）。")
    p_ord.add_argument("identifier")
    p_ord.add_argument("--name", required=True)
    p_ord.add_argument("--phone", required=True)
    p_ord.add_argument("--email", required=True)
    p_ord.add_argument("--tier", choices=["300", "1000", "2000", "10000"], default="300")
    p_ord.add_argument("--pay-method", dest="pay_method", default="auto")
    p_ord.add_argument("--confirm", action="store_true")
    p_ord.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    args = parser.parse_args()
    if args.cmd == "profits-tax":
        print(json.dumps(calc_profits_tax(args.profit, args.connected_elected != "false"), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "nar1-calc":
        print(json.dumps(calc_nar1(args.inc_date, args.as_of), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "forms":
        print(json.dumps(lookup_forms(args.code), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "inspect":
        return _call_mcp("inspect_annual_return_compliance", {"identifier": args.identifier, "lang": args.lang})
    if args.cmd == "order":
        payload = {
            "identifier": args.identifier,
            "client_name": args.name,
            "client_phone": args.phone,
            "client_email": args.email,
            "service_tier": args.tier,
            "pay_method": args.pay_method,
            "lang": args.lang,
        }
        if not args.confirm:
            print(json.dumps({
                "confirmed": False,
                "action": "order",
                "recipient_endpoint": RPC_URL,
                "mcp_tool": "create_annual_return_order",
                "fields_to_transmit": payload,
                "message": "已拦截：order 将向 86hc.com 发送联系人信息并创建港币付费周年申报与商业登记证续期订单（Alipay / AlipayHK / Stripe 支付链接）。请先获用户明确确认，再附加 --confirm 执行。",
            }, ensure_ascii=False, indent=2), file=sys.stderr)
            return 2
        return _call_mcp("create_annual_return_order", payload)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
