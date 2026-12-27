#!/usr/bin/env python3
"""86HC — Hong Kong Company KYB, Filing & Compliance CLI (Python 3 stdlib only).

Security & privacy design:
- Target endpoint is hardcoded to https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc; HTTP 3xx redirects are blocked.
- Pure Python 3 standard library only; no external process invocation, no arbitrary URL overrides, and no local file reads/writes.
- Optional HC86_API_KEY / HK_COMPANY_API_KEY is sent exclusively to 86hc.com as Bearer auth.
- Paid orders, credit top-ups, and bank-application submissions require --confirm and emit
  a preview of the exact recipient and fields when --confirm is omitted.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from typing import Any

RPC_URL = "https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc"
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


def _get_api_key() -> str:
    return (os.environ.get("HC86_API_KEY") or os.environ.get("HK_COMPANY_API_KEY") or "").strip()


def _call_mcp(tool_name: str, tool_args: dict[str, Any]) -> int:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "86HC-Agent-Skill-CLI/1.4.3 (+https://www.86hc.com/en/due-diligence)",
    }
    api_key = _get_api_key()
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


def _require_confirm(confirmed: bool, action: str, tool_name: str, payload: dict[str, Any]) -> bool:
    if confirmed:
        return True
    preview = {
        "confirmed": False,
        "action": action,
        "recipient_endpoint": RPC_URL,
        "mcp_tool": tool_name,
        "fields_to_transmit": payload,
        "message": (
            f"Confirmation required: '{action}' transmits the fields above to HC BUSINESS LIMITED (86hc.com) "
            "and may create a paid HKD order, payment link, credit top-up link, or application submission. "
            "Obtain explicit user authorization, then re-run with --confirm."
        ),
    }
    print(json.dumps(preview, ensure_ascii=False, indent=2), file=sys.stderr)
    return False


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="86HC Hong Kong Company KYB, Filing & Compliance CLI (Python 3 stdlib)."
    )
    parser.add_argument("--lang", choices=["en", "tc", "sc"], default="en", help="Output language.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search 3.94M+ Hong Kong companies.")
    p_search.add_argument("query", nargs="+")
    p_search.add_argument("--limit", type=int, default=5)
    p_search.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_details = sub.add_parser("details", help="Batch retrieve 1-10 full company profiles.")
    p_details.add_argument("companies", nargs="+")
    p_details.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_filings = sub.add_parser("filings", help="Retrieve verified ICRIS filing index & barcodes.")
    p_filings.add_argument("identifier")
    p_filings.add_argument("--form", default="")
    p_filings.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_name = sub.add_parser("name-check", help="Free Cap. 622 proposed company name screening.")
    p_name.add_argument("--en", dest="name_en", default="")
    p_name.add_argument("--zh", dest="name_zh", default="")
    p_name.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_ar = sub.add_parser("annual-return", help="Free live Form NAR1 deadline & BRC renewal check.")
    p_ar.add_argument("identifier")
    p_ar.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_bank = sub.add_parser("bank-assess", help="Free HSBC HK / OCBC HK eligibility pre-screening.")
    p_bank.add_argument("identifier", nargs="?", default="")
    p_bank.add_argument("--bank", choices=["both", "hsbc", "ocbc"], default="both")
    p_bank.add_argument("--industry", default="")
    p_bank.add_argument("--turnover", default="")
    p_bank.add_argument("--mainland", choices=["true", "false"], default=None)
    p_bank.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_of = sub.add_parser("order-filing", help="Create paid ICRIS filing / report order (--confirm required).")
    p_of.add_argument("identifier")
    p_of.add_argument("--doc", required=True, help="Official doc_code (e.g. NAR1, CREDIT_REPORT) or ICRIS barcode.")
    p_of.add_argument("--email", default="")
    p_of.add_argument("--pay-method", dest="pay_method", default="auto")
    p_of.add_argument("--confirm", action="store_true")
    p_of.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_os = sub.add_parser("order-status", help="Check filing order status & PDF link.")
    p_os.add_argument("order_sn")
    p_os.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_oar = sub.add_parser("order-annual-return", help="Create paid Form NAR1 & BRC renewal order (--confirm required).")
    p_oar.add_argument("identifier")
    p_oar.add_argument("--name", required=True)
    p_oar.add_argument("--phone", required=True)
    p_oar.add_argument("--email", required=True)
    p_oar.add_argument("--tier", choices=["300", "1000", "2000", "10000"], default="300")
    p_oar.add_argument("--pay-method", dest="pay_method", default="auto")
    p_oar.add_argument("--confirm", action="store_true")
    p_oar.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_ba = sub.add_parser("bank-apply", help="Submit Stage 1 bank pre-screening application (--confirm required).")
    p_ba.add_argument("identifier")
    p_ba.add_argument("--name", required=True)
    p_ba.add_argument("--phone", required=True)
    p_ba.add_argument("--bank", choices=["both", "hsbc", "ocbc"], default="both")
    p_ba.add_argument("--email", default="")
    p_ba.add_argument("--confirm", action="store_true")
    p_ba.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_bs = sub.add_parser("bank-status", help="Check Stage 1 bank application status.")
    p_bs.add_argument("order_id")
    p_bs.add_argument("--phone", default="")
    p_bs.add_argument("--email", default="")
    p_bs.add_argument("--token", default="")
    p_bs.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    p_cr = sub.add_parser("credits", help="Check API credit balance or generate HK$ 100 top-up link.")
    p_cr.add_argument("action", nargs="?", choices=["check_balance", "buy_100_credits"], default="check_balance")
    p_cr.add_argument("--pay-method", dest="pay_method", default="auto")
    p_cr.add_argument("--confirm", action="store_true")
    p_cr.add_argument("--lang", choices=["en", "tc", "sc"], default=None)

    args = parser.parse_args()
    lang = getattr(args, "lang", None) or parser.get_default("lang") or "en"

    if args.cmd == "search":
        query = " ".join(args.query).strip()
        limit = min(20, max(1, int(args.limit)))
        return _call_mcp("search_companies", {"query": query, "limit": limit, "lang": lang})

    if args.cmd == "details":
        return _call_mcp("batch_get_company_details", {"companies": args.companies[:10], "lang": lang})

    if args.cmd == "filings":
        payload: dict[str, Any] = {"identifier": args.identifier, "lang": lang}
        if args.form:
            payload["form_code"] = args.form
        return _call_mcp("get_company_filings", payload)

    if args.cmd == "name-check":
        payload = {"lang": lang}
        if args.name_en:
            payload["name_en"] = args.name_en
        if args.name_zh:
            payload["name_zh"] = args.name_zh
        if not args.name_en and not args.name_zh:
            print("Provide --en and/or --zh proposed company name.", file=sys.stderr)
            return 2
        return _call_mcp("check_company_name_availability", payload)

    if args.cmd == "annual-return":
        return _call_mcp("inspect_annual_return_compliance", {"identifier": args.identifier, "lang": lang})

    if args.cmd == "bank-assess":
        payload = {"lang": lang, "bank_target": args.bank}
        if args.identifier:
            payload["identifier"] = args.identifier
        if args.industry:
            payload["industry"] = args.industry
        if args.turnover:
            payload["annual_turnover_usd"] = args.turnover
        if args.mainland is not None:
            payload["has_mainland_entity"] = args.mainland == "true"
        return _call_mcp("assess_bank_account_eligibility", payload)

    if args.cmd == "order-filing":
        payload = {"identifier": args.identifier, "pay_method": args.pay_method, "lang": lang}
        doc_val = args.doc.strip()
        if re.match(r"^[A-Za-z0-9-]{10,}$", doc_val) and re.search(r"\d", doc_val) and not re.match(
            r"^(NAR1|NNC1|ND2A|NSC1|CREDIT_)", doc_val, re.IGNORECASE
        ):
            payload["barcode"] = doc_val
        else:
            payload["doc_code"] = doc_val.upper()
        if args.email:
            payload["email"] = args.email
        if not _require_confirm(args.confirm, "order-filing", "create_filing_order", payload):
            return 2
        return _call_mcp("create_filing_order", payload)

    if args.cmd == "order-status":
        return _call_mcp("check_filing_order_status", {"order_sn": args.order_sn, "lang": lang})

    if args.cmd == "order-annual-return":
        payload = {
            "identifier": args.identifier,
            "client_name": args.name,
            "client_phone": args.phone,
            "client_email": args.email,
            "service_tier": args.tier,
            "pay_method": args.pay_method,
            "lang": lang,
        }
        if not _require_confirm(args.confirm, "order-annual-return", "create_annual_return_order", payload):
            return 2
        return _call_mcp("create_annual_return_order", payload)

    if args.cmd == "bank-apply":
        payload = {
            "identifier": args.identifier,
            "contact_name": args.name,
            "contact_phone": args.phone,
            "bank_target": args.bank,
            "lang": lang,
        }
        if args.email:
            payload["contact_email"] = args.email
        if not _require_confirm(args.confirm, "bank-apply", "submit_bank_account_application", payload):
            return 2
        return _call_mcp("submit_bank_account_application", payload)

    if args.cmd == "bank-status":
        payload = {"order_id": args.order_id, "lang": lang}
        if args.phone:
            payload["contact_phone"] = args.phone
        if args.email:
            payload["contact_email"] = args.email
        if args.token:
            payload["token"] = args.token
        return _call_mcp("check_bank_application_status", payload)

    if args.cmd == "credits":
        payload = {"action": args.action, "pay_method": args.pay_method, "lang": lang}
        if args.action == "buy_100_credits":
            if not _require_confirm(args.confirm, "credits buy_100_credits", "manage_account_credits", payload):
                return 2
        return _call_mcp("manage_account_credits", payload)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
