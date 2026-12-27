#!/usr/bin/env python3
"""86HC — 香港公司查册与商业登记核验 CLI（Python 3 标准库，零外部依赖）。

安全与隐私设计：
- validate-id 为 100% 本地离线校验，零联网。
- 在线命令仅向固定 HTTPS 端点 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc 发送 POST 请求，并禁止 HTTP 3xx 重定向。
- 仅使用 Python 3 标准库，无外部进程调用；不读写任何本地用户文件，不支持自定义目标 URL。
- 付费调档下单 order-filing 强制要求 --confirm；未带 --confirm 时仅在本地打印预览 JSON。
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
            "note": "商业登记证（BRC）前 8 位即唯一业务识别码（UBI/BRN）；填报美国 IRS Form W-8BEN-E 第 I 部分第 9b 栏时应填写前 8 位数字（不含分行码）。",
        }
    if re.match(r"^\d{8}$", compact):
        return {
            "input": text,
            "kind": "HK_BRN_UBI",
            "valid_format": True,
            "brn_8digit": compact,
            "w8bene_line_9b_tin": compact,
            "note": "符合香港 8 位商业登记号码（BRN/UBI）格式。2023-12-27 起新成立公司仅持有 8 位 BRN，旧制 7 位 CR No. 留空属法定正常情况。",
        }
    if re.match(r"^F\d{7}$", compact):
        return {
            "input": text,
            "kind": "NON_HK_COMPANY_CR",
            "valid_format": True,
            "cr_no": compact,
            "note": "符合《公司条例》（第 622 章）第 16 部注册非香港公司编号格式（F + 7 位数字）。如填报 W-8BEN-E，仍须另行核验 8 位商业登记号码（BRN）。",
        }
    if re.match(r"^C\d{1,7}$", compact):
        return {
            "input": text,
            "kind": "TEMP_UNREGISTERED_BRN_REF",
            "valid_format": False,
            "note": "属尚未申领商业登记证的历史法团临时索引号（C + 公司编号），并非正式商业登记号码，不可用作税务识别号。",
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
                "note": f"符合旧制 7 位香港公司编号（CR No.，范围 0000001–{MAX_LEGACY_CR}，已于 2023-12-26 停发）。切勿将 CR No. 当作税务识别号填报 W-8BEN-E；请调用 search 或 details 获取对应 8 位 BRN。",
            }
        return {
            "input": text,
            "kind": "INVALID_POST_UBI_CR",
            "valid_format": False,
            "note": f"编号 {num} 超出旧制 CR No. 停发上限（{MAX_LEGACY_CR}）。2023-12-27 起香港不再签发 7 位 CR No.，新成立公司请改查 8 位商业登记号码（BRN/UBI）。",
        }
    return {
        "input": text,
        "kind": "UNKNOWN_OR_COMPANY_NAME",
        "valid_format": False,
        "note": '未识别为标准香港法定编号，如为公司中英文名称，请直接运行 search "<公司名称>" 实时检索。',
    }


def _call_mcp(tool_name: str, tool_args: dict[str, Any]) -> int:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "86HC-Search-ZH-Skill/1.0.2 (+https://www.86hc.com/company-search)",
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

    parser = argparse.ArgumentParser(description="86HC 香港公司查册与商业登记核验 CLI（Python 3 标准库）。")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate-id", help="本地离线校验 8 位 BRN/UBI 与旧制 7 位 CR No.。")
    p_val.add_argument("value")

    p_search = sub.add_parser("search", help="实时检索 394.3 万+ 香港法团。")
    p_search.add_argument("query", nargs="+")
    p_search.add_argument("--limit", type=int, default=5)
    p_search.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    p_details = sub.add_parser("details", help="批量查询 1–10 家香港公司法定档案。")
    p_details.add_argument("companies", nargs="+")
    p_details.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    p_filings = sub.add_parser("filings", help="查阅真实 ICRIS 存档文件索引与条形码。")
    p_filings.add_argument("identifier")
    p_filings.add_argument("--form", default="")
    p_filings.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    p_of = sub.add_parser("order-filing", help="创建付费港币官方文件/信用报告调阅订单（须 --confirm）。")
    p_of.add_argument("identifier")
    p_of.add_argument("--doc", required=True, help="官方文件代码（如 NAR1、CREDIT_REPORT）或真实 ICRIS 条形码。")
    p_of.add_argument("--email", default="")
    p_of.add_argument("--pay-method", dest="pay_method", default="auto")
    p_of.add_argument("--confirm", action="store_true")
    p_of.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    p_os = sub.add_parser("order-status", help="查询官方文件调阅订单状态。")
    p_os.add_argument("order_sn")
    p_os.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    args = parser.parse_args()
    if args.cmd == "validate-id":
        print(json.dumps(validate_id_offline(args.value), ensure_ascii=False, indent=2))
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
                "message": "已拦截：order-filing 会向 86hc.com 发起港币付费调阅订单并生成支付链接（Alipay / AlipayHK / Stripe）。请先告知用户文件详情与金额并获明确确认，再附加 --confirm 执行。",
            }, ensure_ascii=False, indent=2), file=sys.stderr)
            return 2
        return _call_mcp("create_filing_order", payload)
    if args.cmd == "order-status":
        return _call_mcp("check_filing_order_status", {"order_sn": args.order_sn, "lang": args.lang})
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
