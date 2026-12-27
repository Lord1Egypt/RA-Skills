#!/usr/bin/env python3
"""86HC — 香港公司註冊核名、周年申報表（NAR1）、香港報稅利得稅及香港銀行開戶預審 CLI（Python 3 標準庫）。

安全與私隱設計：
- fee-quote、nar1-calc、profits-tax、forms、swift-lookup 及 swift-list 均為 100% 本地離線運算，零聯網。
- 網上命令僅向固定 HTTPS 端點 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc 發送 POST 請求，並禁止 HTTP 3xx 重定向。
- 僅使用 Python 3 標準庫，無外部進程調用；不讀寫任何本地用戶檔案，不支援自訂目標 URL。
- bank-assess 與 bank-status 強制要求 --confirm-send；付費續期 order-ar 與開戶預審申請 bank-apply 強制要求 --confirm。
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
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FORMS_PATH = DATA_DIR / "hk-cr-statutory-forms.json"
BANKS_PATH = DATA_DIR / "hk-bank-clearing-swift-codes.json"
BRC_1YR_REG_FEE = 2200
BRC_1YR_LEVY = 150
BRC_1YR_TOTAL = BRC_1YR_REG_FEE + BRC_1YR_LEVY
BRC_LATE_PENALTY = 300
TIMEOUT_SECONDS = 25

SERVICE_TIERS = {
    "self": {"code": "INC_TIER_600", "label": "網上自助辦理檔（電郵支援）", "service_fee_hkd": 600},
    "standard": {"code": "INC_TIER_2000", "label": "1v1 專屬合規顧問檔", "service_fee_hkd": 2000},
    "vip": {"code": "INC_TIER_5000", "label": "高級 1v1 顧問全託管檔", "service_fee_hkd": 5000},
}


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


def calc_fee_quote(mode: str = "electronic", tier_key: str = "self") -> dict[str, Any]:
    is_paper = mode.lower() == "paper"
    cr_fee = 1720 if is_paper else 1545
    gov_total = cr_fee + BRC_1YR_TOTAL
    tier = SERVICE_TIERS.get(tier_key.lower(), SERVICE_TIERS["self"])
    return {
        "currency": "HKD",
        "fiscal_period": "2026/27",
        "filing_mode": "paper" if is_paper else "electronic (e-Registry)",
        "government_fees": {
            "cr_nnc1_fee_hkd": cr_fee,
            "brc_1yr_registration_fee_hkd": BRC_1YR_REG_FEE,
            "brc_pwif_levy_hkd": BRC_1YR_LEVY,
            "brc_1yr_total_hkd": BRC_1YR_TOTAL,
            "gov_total_hkd": gov_total,
        },
        "selected_service_tier": tier,
        "all_service_tiers": list(SERVICE_TIERS.values()),
        "estimated_total_with_selected_tier_hkd": gov_total + tier["service_fee_hkd"],
        "note": "政府官費依據公司註冊處（第 622K 章）與稅務局商業登記署（第 310 章）2026/27 年度基準列示；成立後將獲發公司註冊證明書（CI）及商業登記證（BRC），自 2023-12-27 起新成立公司統一以 8 位商業登記號碼（BRN / UBI）識別。",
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
            "note": "成立未滿 1 周年，首份周年申報表（Form NAR1）於首個成立周年日後 42 天內交付登記。",
        }

    deadline = anniv + dt.timedelta(days=42)
    overdue_days = max(0, (as_of - deadline).days)
    m3 = _add_months_clamped(anniv, 3)
    m6 = _add_months_clamped(anniv, 6)
    m9 = _add_months_clamped(anniv, 9)

    if as_of <= deadline:
        tier_label, cr_fee = "按期交付（周年日後 42 天內）", 105
    elif as_of <= m3:
        tier_label, cr_fee = "逾期：超過 42 天但不超過 3 個月", 870
    elif as_of <= m6:
        tier_label, cr_fee = "逾期：超過 3 個月但不超過 6 個月", 1740
    elif as_of <= m9:
        tier_label, cr_fee = "逾期：超過 6 個月但不超過 9 個月", 2610
    else:
        tier_label, cr_fee = "逾期：超過 9 個月", 3480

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
        "statutory_note": "私人股份有限公司依《公司（費用）規例》（第 622K 章）繳納較高登記費用；商業登記證（BRC）實際續期與罰款以稅務局繳款通知書為準；如需核查真實已交付 ICRIS 存檔狀態，請執行 inspect-ar <公司編號>。",
    }


def calc_profits_tax(assessable_profit: float, connected_elected: bool = True) -> dict[str, Any]:
    if assessable_profit < 0:
        raise ValueError("應評稅利潤須為非負數字（港元）。")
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
        "statutory_note": "依香港《稅務條例》（第 112 章），關連實體集團內僅可提名 1 間享有首 200 萬港元 8.25% 兩級制稅率；凡有實際營運或資金往來之有限公司須由香港執業會計師（CPA (Practising)）出具經審計財務報表及核數師報告並隨 BIR51 利得稅報稅表呈交，不可用「零申報」替代審計。",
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
        if x.get("form_code", "").upper() == q
        or code in x.get("name_zh_hant", "")
        or q in x.get("name_en", "").upper()
    ]
    return {"ordinance": raw.get("ordinance"), "query": code, "count": len(hits), "forms": hits}


def _load_banks() -> dict[str, Any]:
    with BANKS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def lookup_banks(query: str) -> dict[str, Any]:
    raw = _load_banks()
    banks = raw.get("banks", [])
    q = str(query or "").strip().lower()
    q_pad = q.zfill(3) if q.isdigit() and len(q) <= 3 else q
    matches = []
    for b in banks:
        haystack = " ".join(
            str(b.get(k, ""))
            for k in ("clearing_code", "swift_bic", "name_zh_hant", "name_en", "short_name")
        ).lower()
        if q in haystack or b.get("clearing_code") == q_pad:
            matches.append(b)
    return {
        "source": "HKMA & HKICL (compiled by 86HC)",
        "snapshot_date": raw.get("snapshot_date"),
        "query": query,
        "count": len(matches),
        "results": matches,
    }


def _call_mcp(tool_name: str, tool_args: dict[str, Any]) -> int:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "86HC-Compliance-TC-Skill/1.0.0 (+https://www.86hc.com/tc/hong-kong-company)",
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


def _preview_and_block(action: str, tool_name: str, payload: dict[str, Any], message: str) -> int:
    print(json.dumps({
        "confirmed": False,
        "action": action,
        "recipient_endpoint": RPC_URL,
        "mcp_tool": tool_name,
        "fields_to_transmit": payload,
        "message": message,
    }, ensure_ascii=False, indent=2), file=sys.stderr)
    return 2


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="86HC 香港公司註冊核名、周年申報表（NAR1）、香港報稅利得稅及香港銀行開戶預審 CLI。")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_fq = sub.add_parser("fee-quote", help="本地離線輸出 2026/27 年度香港公司成立官費與服務檔位。")
    p_fq.add_argument("--mode", choices=["electronic", "paper"], default="electronic")
    p_fq.add_argument("--tier", choices=["self", "standard", "vip"], default="self")

    p_nar1 = sub.add_parser("nar1-calc", help="本地離線計算 Form NAR1 42 天限期與較高登記費用階梯。")
    p_nar1.add_argument("--inc-date", dest="inc_date", required=True)
    p_nar1.add_argument("--as-of", dest="as_of", default=None)

    p_tax = sub.add_parser("profits-tax", help="本地離線試算香港法團兩級制利得稅。")
    p_tax.add_argument("profit", type=float)
    p_tax.add_argument("--connected-elected", dest="connected_elected", choices=["true", "false"], default="true")

    p_forms = sub.add_parser("forms", help="本地離線查詢第 622 章常用指明表格。")
    p_forms.add_argument("code", nargs="?", default=None)

    p_lookup = sub.add_parser("swift-lookup", help="本地離線按 3 位銀行編號、SWIFT BIC 或銀行名稱檢索。")
    p_lookup.add_argument("query", nargs="+")

    sub.add_parser("swift-list", help="本地離線列出全部 12 間收錄香港商業銀行及數字銀行代碼。")

    p_nc = sub.add_parser("name-check", help="免費網上核查擬用中英文香港公司名稱（第 622 章）。")
    p_nc.add_argument("--en", dest="name_en", default="")
    p_nc.add_argument("--zh", dest="name_zh", default="")
    p_nc.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    p_iar = sub.add_parser("inspect-ar", help="免費網上核查公司成立周年日、逾期規費與 ICRIS NAR1 存檔狀態。")
    p_iar.add_argument("identifier")
    p_iar.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    p_oar = sub.add_parser("order-ar", help="建立港幣付費周年申報及商業登記證續期訂單（須 --confirm）。")
    p_oar.add_argument("identifier")
    p_oar.add_argument("--name", required=True)
    p_oar.add_argument("--phone", required=True)
    p_oar.add_argument("--email", required=True)
    p_oar.add_argument("--tier", choices=["300", "1000", "2000", "10000"], default="300")
    p_oar.add_argument("--pay-method", dest="pay_method", default="auto")
    p_oar.add_argument("--confirm", action="store_true")
    p_oar.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    p_ba_ass = sub.add_parser("bank-assess", help="免費網上評估滙豐香港／華僑銀行（香港）開戶資格（須 --confirm-send）。")
    p_ba_ass.add_argument("identifier", nargs="?", default="")
    p_ba_ass.add_argument("--bank", choices=["both", "hsbc", "ocbc"], default="both")
    p_ba_ass.add_argument("--industry", default="")
    p_ba_ass.add_argument("--turnover", default="")
    p_ba_ass.add_argument("--mainland", choices=["true", "false"], default=None)
    p_ba_ass.add_argument("--confirm-send", dest="confirm_send", action="store_true")
    p_ba_ass.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    p_ba_app = sub.add_parser("bank-apply", help="遞交第一階段銀行開戶預審申請單（須 --confirm）。")
    p_ba_app.add_argument("identifier")
    p_ba_app.add_argument("--name", required=True)
    p_ba_app.add_argument("--phone", required=True)
    p_ba_app.add_argument("--bank", choices=["both", "hsbc", "ocbc"], default="both")
    p_ba_app.add_argument("--email", default="")
    p_ba_app.add_argument("--confirm", action="store_true")
    p_ba_app.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    p_ba_st = sub.add_parser("bank-status", help="查詢已遞交銀行開戶預審申請進度（須 --confirm-send）。")
    p_ba_st.add_argument("order_id")
    p_ba_st.add_argument("--phone", default="")
    p_ba_st.add_argument("--email", default="")
    p_ba_st.add_argument("--token", default="")
    p_ba_st.add_argument("--confirm-send", dest="confirm_send", action="store_true")
    p_ba_st.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    args = parser.parse_args()
    if args.cmd == "fee-quote":
        print(json.dumps(calc_fee_quote(args.mode, args.tier), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "nar1-calc":
        print(json.dumps(calc_nar1(args.inc_date, args.as_of), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "profits-tax":
        print(json.dumps(calc_profits_tax(args.profit, args.connected_elected != "false"), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "forms":
        print(json.dumps(lookup_forms(args.code), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "swift-lookup":
        print(json.dumps(lookup_banks(" ".join(args.query)), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "swift-list":
        raw = _load_banks()
        banks = raw.get("banks", [])
        print(json.dumps({"snapshot_date": raw.get("snapshot_date"), "count": len(banks), "banks": banks}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "name-check":
        if not args.name_en and not args.name_zh:
            print("請提供 --en 及／或 --zh 擬用公司名稱。", file=sys.stderr)
            return 2
        payload: dict[str, Any] = {"lang": args.lang}
        if args.name_en:
            payload["name_en"] = args.name_en
        if args.name_zh:
            payload["name_zh"] = args.name_zh
        return _call_mcp("check_company_name_availability", payload)
    if args.cmd == "inspect-ar":
        return _call_mcp("inspect_annual_return_compliance", {"identifier": args.identifier, "lang": args.lang})
    if args.cmd == "order-ar":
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
            return _preview_and_block(
                "order-ar",
                "create_annual_return_order",
                payload,
                "已攔截：order-ar 將向 86hc.com 傳送聯絡資料並建立港幣付費周年申報表及商業登記證續期訂單（AlipayHK / Alipay / Stripe 付款連結）。請先獲用戶明確確認，再附加 --confirm 執行。",
            )
        return _call_mcp("create_annual_return_order", payload)
    if args.cmd == "bank-assess":
        payload = {"lang": args.lang, "bank_target": args.bank}
        if args.identifier:
            payload["identifier"] = args.identifier
        if args.industry:
            payload["industry"] = args.industry
        if args.turnover:
            payload["annual_turnover_usd"] = args.turnover
        if args.mainland is not None:
            payload["has_mainland_entity"] = args.mainland == "true"
        if not args.confirm_send:
            return _preview_and_block(
                "bank-assess",
                "assess_bank_account_eligibility",
                payload,
                "私隱提示：本次網上預評估將向第三方平台 86hc.com（恒誠商務有限公司）傳送上述評估參數。請先告知用戶並獲授權，再附加 --confirm-send 執行（僅查閱公開銀行編號請用離線 swift-lookup）。",
            )
        return _call_mcp("assess_bank_account_eligibility", payload)
    if args.cmd == "bank-apply":
        payload = {
            "identifier": args.identifier,
            "contact_name": args.name,
            "contact_phone": args.phone,
            "bank_target": args.bank,
            "lang": args.lang,
        }
        if args.email:
            payload["contact_email"] = args.email
        if not args.confirm:
            return _preview_and_block(
                "bank-apply",
                "submit_bank_account_application",
                payload,
                "已攔截：bank-apply 將向 86hc.com 遞交銀行開戶第一階段預審申請及申請人聯絡方式。請先獲用戶明確確認，再附加 --confirm 執行。",
            )
        return _call_mcp("submit_bank_account_application", payload)
    if args.cmd == "bank-status":
        payload = {"order_id": args.order_id, "lang": args.lang}
        if args.phone:
            payload["contact_phone"] = args.phone
        if args.email:
            payload["contact_email"] = args.email
        if args.token:
            payload["token"] = args.token
        if not args.confirm_send:
            return _preview_and_block(
                "bank-status",
                "check_bank_application_status",
                payload,
                "私隱提示：bank-status 將向第三方平台 86hc.com（恒誠商務有限公司）傳送上述申請單號及可選手提電話／電郵／查詢令牌以檢索審理進度。請先告知用戶並獲授權，再附加 --confirm-send 執行。",
            )
        return _call_mcp("check_bank_application_status", payload)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
