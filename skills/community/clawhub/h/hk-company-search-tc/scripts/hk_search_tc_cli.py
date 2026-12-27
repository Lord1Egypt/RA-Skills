#!/usr/bin/env python3
"""86HC — 香港公司查冊、商業登記證核驗與監管牌照名冊 CLI（Python 3 標準庫，零外部依賴）。

安全與私隱設計：
- validate-id 與 regulator 為 100% 本地離線運算（後者僅只讀同包 data/hk-regulatory-authorities.json），零聯網。
- 網上命令僅向固定 HTTPS 端點 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc 發送 POST 請求，並禁止 HTTP 3xx 重定向。
- 僅使用 Python 3 標準庫，無外部進程調用；不讀寫任何本地用戶檔案，不支援自訂目標 URL。
- 付費調閱命令 order-filing 強制要求 --confirm；未附 --confirm 時僅於本地打印預覽 JSON。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

RPC_URL = "https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc"
REGULATORS_PATH = Path(__file__).resolve().parent.parent / "data" / "hk-regulatory-authorities.json"
MAX_LEGACY_CR = 3352767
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


def validate_id_offline(raw: str) -> dict[str, Any]:
    text = str(raw or "").strip()
    upper = text.upper()
    branch_match = re.match(r"^(\d{8})-(\d{3})$", upper)
    compact = re.sub(r"[\s-]", "", upper)

    if branch_match:
        brn, branch = branch_match.group(1), branch_match.group(2)
        return {
            "input": text,
            "kind": "HK_BRN_WITH_BRANCH",
            "valid_format": True,
            "brn_8digit": brn,
            "branch_code": branch,
            "w8bene_line_9b_tin": brn,
            "note": "商業登記證（BRC）前 8 位即唯一業務識別碼（UBI / BRN）；填報美國 IRS Form W-8BEN-E 第 I 部分第 9b 欄時應填寫前 8 位數字（不含分行碼）。",
        }
    if re.match(r"^\d{8}$", compact):
        return {
            "input": text,
            "kind": "HK_BRN_UBI",
            "valid_format": True,
            "brn_8digit": compact,
            "w8bene_line_9b_tin": compact,
            "note": "符合香港 8 位商業登記號碼（BRN / UBI）格式。自 2023-12-27 起新成立公司僅持有 8 位 BRN，舊制 7 位 CR No. 留空屬法定正常情況。",
        }
    if re.match(r"^F\d{7}$", compact):
        return {
            "input": text,
            "kind": "NON_HK_COMPANY_CR",
            "valid_format": True,
            "cr_no": compact,
            "note": "符合《公司條例》（第 622 章）第 16 部註冊非香港公司編號格式（F + 7 位數字）。如填報 W-8BEN-E，仍須另行核驗 8 位商業登記號碼（BRN）。",
        }
    if re.match(r"^C\d{1,7}$", compact):
        return {
            "input": text,
            "kind": "TEMP_UNREGISTERED_BRN_REF",
            "valid_format": False,
            "note": "屬尚未申領商業登記證的歷史法團臨時索引號（C + 公司編號），並非正式商業登記號碼，不可用作稅務識別號。",
        }
    if re.match(r"^\d{1,7}$", compact):
        num = int(compact)
        if 1 <= num <= MAX_LEGACY_CR:
            return {
                "input": text,
                "kind": "LEGACY_HK_CR_NO",
                "valid_format": True,
                "cr_no_padded": compact.zfill(7),
                "w8bene_usable": False,
                "note": f"符合舊制 7 位香港公司編號（CR No.，範圍 0000001–{MAX_LEGACY_CR}，已於 2023-12-26 停發）。切勿將 CR No. 當作稅務識別號填報 W-8BEN-E；請調用 search 或 details 取得對應 8 位 BRN。",
            }
        return {
            "input": text,
            "kind": "INVALID_POST_UBI_CR",
            "valid_format": False,
            "note": f"編號 {num} 超出舊制 CR No. 停發上限（{MAX_LEGACY_CR}）。自 2023-12-27 起香港不再簽發 7 位 CR No.，新成立公司請改查 8 位商業登記號碼（BRN / UBI）。",
        }
    return {
        "input": text,
        "kind": "UNKNOWN_OR_COMPANY_NAME",
        "valid_format": False,
        "note": '未識別為標準香港法定編號；如屬公司中英文名稱，請直接執行 search "<公司名稱>" 實時檢索。',
    }


def lookup_regulators(keyword: str | None) -> dict[str, Any]:
    with REGULATORS_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    regs = raw.get("registries", [])
    q = str(keyword or "").strip().lower()
    if q:
        hits = [
            r
            for r in regs
            if q in " ".join(
                str(r.get(k, "")) for k in ("slug", "name_zh_hant", "name_en", "ordinance")
            ).lower()
        ]
    else:
        hits = regs
    return {
        "dataset": raw.get("dataset"),
        "snapshot_date": raw.get("snapshot_date"),
        "hub_url_tc": "https://www.86hc.com/tc/regulator",
        "query": keyword or "(全部)",
        "count": len(hits),
        "registries": [
            {
                "slug": r.get("slug"),
                "name_zh_hant": r.get("name_zh_hant"),
                "name_en": r.get("name_en"),
                "ordinance": r.get("ordinance"),
                "directory_url_tc": r.get("directory_url_tc"),
            }
            for r in hits
        ],
    }


def _call_mcp(tool_name: str, tool_args: dict[str, Any]) -> int:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "86HC-Search-TC-Skill/1.0.0 (+https://www.86hc.com/tc/company-search)",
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


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="86HC 香港公司查冊、商業登記證核驗與監管牌照名冊 CLI（Python 3 標準庫）。")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate-id", help="本地離線校驗 8 位 BRN / UBI 與舊制 7 位 CR No.。")
    p_val.add_argument("value")

    p_reg = sub.add_parser("regulator", help="本地離線查詢香港法定監管機構及持牌名冊目錄。")
    p_reg.add_argument("keyword", nargs="*")

    p_search = sub.add_parser("search", help="實時檢索 394.3 萬+ 間香港法團。")
    p_search.add_argument("query", nargs="+")
    p_search.add_argument("--limit", type=int, default=5)
    p_search.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    p_details = sub.add_parser("details", help="批量查詢 1–10 間香港公司法定檔案。")
    p_details.add_argument("companies", nargs="+")
    p_details.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    p_filings = sub.add_parser("filings", help="查閱真實 ICRIS 存檔文件索引與條形碼。")
    p_filings.add_argument("identifier")
    p_filings.add_argument("--form", default="")
    p_filings.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    p_of = sub.add_parser("order-filing", help="建立港幣付費官方文件／信用報告調閱訂單（須 --confirm）。")
    p_of.add_argument("identifier")
    p_of.add_argument("--doc", required=True, help="官方文件代碼（例如 NAR1、CREDIT_REPORT）或真實 ICRIS 條形碼。")
    p_of.add_argument("--email", default="")
    p_of.add_argument("--pay-method", dest="pay_method", default="auto")
    p_of.add_argument("--confirm", action="store_true")
    p_of.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    p_os = sub.add_parser("order-status", help="查詢官方文件調閱訂單進度。")
    p_os.add_argument("order_sn")
    p_os.add_argument("--lang", choices=["tc", "sc", "en"], default="tc")

    args = parser.parse_args()
    if args.cmd == "validate-id":
        print(json.dumps(validate_id_offline(args.value), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "regulator":
        print(json.dumps(lookup_regulators(" ".join(args.keyword)), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "search":
        return _call_mcp("search_companies", {"query": " ".join(args.query).strip(), "limit": min(20, max(1, int(args.limit))), "lang": args.lang})
    if args.cmd == "details":
        return _call_mcp("batch_get_company_details", {"companies": args.companies[:10], "lang": args.lang})
    if args.cmd == "filings":
        payload: dict[str, Any] = {"identifier": args.identifier, "lang": args.lang}
        if args.form:
            payload["form_code"] = args.form
        return _call_mcp("get_company_filings", payload)
    if args.cmd == "order-filing":
        payload = {"identifier": args.identifier, "pay_method": args.pay_method, "lang": args.lang}
        doc_val = args.doc.strip()
        if re.match(r"^[A-Za-z0-9-]{10,}$", doc_val) and re.search(r"\d", doc_val) and not re.match(
            r"^(NAR1|NNC1|ND2A|NSC1|CREDIT_)", doc_val, re.IGNORECASE
        ):
            payload["barcode"] = doc_val
        else:
            payload["doc_code"] = doc_val.upper()
        if args.email:
            payload["email"] = args.email
        if not args.confirm:
            print(json.dumps({
                "confirmed": False,
                "action": "order-filing",
                "recipient_endpoint": RPC_URL,
                "mcp_tool": "create_filing_order",
                "fields_to_transmit": payload,
                "message": "已攔截：order-filing 會向 86hc.com 建立港幣付費調閱訂單並產生付款連結（AlipayHK / Alipay / Stripe）。請先告知用戶文件詳情與港幣金額並獲明確確認，再附加 --confirm 執行。",
            }, ensure_ascii=False, indent=2), file=sys.stderr)
            return 2
        return _call_mcp("create_filing_order", payload)
    if args.cmd == "order-status":
        return _call_mcp("check_filing_order_status", {"order_sn": args.order_sn, "lang": args.lang})
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
