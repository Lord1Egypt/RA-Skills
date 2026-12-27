#!/usr/bin/env python3
"""86HC — 香港银行开户预审与 SWIFT 结算码速查 CLI（Python 3 标准库，零外部依赖）。

安全与隐私设计：
- swift-lookup 与 swift-list 为 100% 本地离线查询（仅只读同包 data/hk-bank-clearing-swift-codes.json），零联网。
- 在线命令仅向固定 HTTPS 端点 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc 发送 POST 请求，并禁止 HTTP 3xx 重定向。
- 仅使用 Python 3 标准库，无外部进程调用；不读写任何本地用户文件，不支持自定义目标 URL。
- 在线预评估 assess 与申请进度查询 status 均强制要求 --confirm-send；提交第一阶段银行预审申请 apply 强制要求 --confirm；未带确认参数时仅在本地预览待传输字段。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

RPC_URL = "https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc"
BANKS_PATH = Path(__file__).resolve().parent.parent / "data" / "hk-bank-clearing-swift-codes.json"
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
            for k in ("clearing_code", "swift_bic", "name_zh_hans", "name_zh_hant", "name_en", "short_name")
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
        "User-Agent": "86HC-Bank-ZH-Skill/1.0.3 (+https://www.86hc.com/open-bank-account)",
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

    parser = argparse.ArgumentParser(description="86HC 香港银行开户预审与 SWIFT 结算码速查 CLI（Python 3 标准库）。")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lookup = sub.add_parser("swift-lookup", help="本地离线按银行编号、SWIFT 或银行名检索。")
    p_lookup.add_argument("query", nargs="+")

    sub.add_parser("swift-list", help="本地离线列出全部 12 家收录香港商业银行与数字银行代码。")

    p_assess = sub.add_parser("assess", help="免费在线评估汇丰香港/华侨银行（香港）开户资格。")
    p_assess.add_argument("identifier", nargs="?", default="")
    p_assess.add_argument("--bank", choices=["both", "hsbc", "ocbc"], default="both")
    p_assess.add_argument("--industry", default="")
    p_assess.add_argument("--turnover", default="")
    p_assess.add_argument("--mainland", choices=["true", "false"], default=None)
    p_assess.add_argument("--confirm-send", dest="confirm_send", action="store_true", help="确认将上述查询参数发送至 86hc.com 进行在线评估。")
    p_assess.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    p_apply = sub.add_parser("apply", help="提交第一阶段开户预审申请单（须 --confirm）。")
    p_apply.add_argument("identifier")
    p_apply.add_argument("--name", required=True)
    p_apply.add_argument("--phone", required=True)
    p_apply.add_argument("--bank", choices=["both", "hsbc", "ocbc"], default="both")
    p_apply.add_argument("--email", default="")
    p_apply.add_argument("--confirm", action="store_true")
    p_apply.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    p_status = sub.add_parser("status", help="查询已提交开户预审申请进度（须 --confirm-send）。")
    p_status.add_argument("order_id")
    p_status.add_argument("--phone", default="")
    p_status.add_argument("--email", default="")
    p_status.add_argument("--token", default="")
    p_status.add_argument("--confirm-send", dest="confirm_send", action="store_true", help="确认将上述申请单号及可选联系信息/令牌发送至 86hc.com 查询进度。")
    p_status.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    args = parser.parse_args()
    if args.cmd == "swift-lookup":
        print(json.dumps(lookup_banks(" ".join(args.query)), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "swift-list":
        raw = _load_banks()
        banks = raw.get("banks", [])
        print(json.dumps({"snapshot_date": raw.get("snapshot_date"), "count": len(banks), "banks": banks}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "assess":
        payload: dict[str, Any] = {"lang": args.lang, "bank_target": args.bank}
        if args.identifier:
            payload["identifier"] = args.identifier
        if args.industry:
            payload["industry"] = args.industry
        if args.turnover:
            payload["annual_turnover_usd"] = args.turnover
        if args.mainland is not None:
            payload["has_mainland_entity"] = args.mainland == "true"
        if not args.confirm_send:
            print(json.dumps({
                "confirmed": False,
                "action": "assess",
                "recipient_endpoint": RPC_URL,
                "mcp_tool": "assess_bank_account_eligibility",
                "fields_to_transmit": payload,
                "message": "隐私提示：本次在线预评估将向第三方平台 86hc.com（恒诚商务有限公司）传输上述评估参数。请先告知用户并获授权，再附加 --confirm-send 执行（仅查询公开银行编号请用离线 swift-lookup）。",
            }, ensure_ascii=False, indent=2), file=sys.stderr)
            return 2
        return _call_mcp("assess_bank_account_eligibility", payload)
    if args.cmd == "apply":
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
            print(json.dumps({
                "confirmed": False,
                "action": "apply",
                "recipient_endpoint": RPC_URL,
                "mcp_tool": "submit_bank_account_application",
                "fields_to_transmit": payload,
                "message": "已拦截：apply 将向 86hc.com 提交银行开户第一阶段预审申请及申请人联系方式。请先获用户明确确认，再附加 --confirm 执行。",
            }, ensure_ascii=False, indent=2), file=sys.stderr)
            return 2
        return _call_mcp("submit_bank_account_application", payload)
    if args.cmd == "status":
        payload = {"order_id": args.order_id, "lang": args.lang}
        if args.phone:
            payload["contact_phone"] = args.phone
        if args.email:
            payload["contact_email"] = args.email
        if args.token:
            payload["token"] = args.token
        if not args.confirm_send:
            print(json.dumps({
                "confirmed": False,
                "action": "status",
                "recipient_endpoint": RPC_URL,
                "mcp_tool": "check_bank_application_status",
                "fields_to_transmit": payload,
                "message": "隐私提示：status 将向第三方平台 86hc.com（恒诚商务有限公司）传输上述申请单号及可选电话/电邮/查询令牌以检索审理进度。请先告知用户并获授权，再附加 --confirm-send 执行。",
            }, ensure_ascii=False, indent=2), file=sys.stderr)
            return 2
        return _call_mcp("check_bank_application_status", payload)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
