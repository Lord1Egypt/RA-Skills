#!/usr/bin/env python3
"""86HC — 香港公司注册核名与设立费用测算 CLI（Python 3 标准库，零外部依赖）。

安全与隐私设计：
- fee-quote 与 building-check 为 100% 本地离线运算（仅只读同包 data/hk-buildings-top50.json），零联网。
- name-check 仅向固定 HTTPS 端点 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc 发送拟用公司名称，并禁止 HTTP 3xx 重定向。
- 仅使用 Python 3 标准库，无外部进程调用；无付费下单或个人证件上传功能，不读写任何本地用户文件。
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
BUILDINGS_PATH = Path(__file__).resolve().parent.parent / "data" / "hk-buildings-top50.json"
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


SERVICE_TIERS = {
    "self": {"code": "INC_TIER_600", "label": "线上自助办理档（电邮支持）", "service_fee_hkd": 600},
    "standard": {"code": "INC_TIER_2000", "label": "1v1 专属合规顾问档", "service_fee_hkd": 2000},
    "vip": {"code": "INC_TIER_5000", "label": "高级 1v1 顾问全托管档", "service_fee_hkd": 5000},
}


def calc_fee_quote(mode: str = "electronic", tier_key: str = "self") -> dict[str, Any]:
    is_paper = mode.lower() == "paper"
    cr_fee = 1720 if is_paper else 1545
    brc_reg_fee = 2200
    brc_levy = 150
    brc_total = brc_reg_fee + brc_levy
    gov_total = cr_fee + brc_total
    tier = SERVICE_TIERS.get(tier_key.lower(), SERVICE_TIERS["self"])
    return {
        "currency": "HKD",
        "fiscal_period": "2026/27",
        "filing_mode": "paper" if is_paper else "electronic (e-Registry)",
        "government_fees": {
            "cr_nnc1_fee_hkd": cr_fee,
            "brc_1yr_registration_fee_hkd": brc_reg_fee,
            "brc_pwif_levy_hkd": brc_levy,
            "brc_1yr_total_hkd": brc_total,
            "gov_total_hkd": gov_total,
        },
        "selected_service_tier": tier,
        "all_service_tiers": list(SERVICE_TIERS.values()),
        "estimated_total_with_selected_tier_hkd": gov_total + tier["service_fee_hkd"],
        "note": "政府官费依据公司注册处（第 622K 章）与税务局商业登记署（第 310 章）2026/27 年度基准列示；成立后将获发公司注册证明书（CI）及商业登记证（BRC），自 2023-12-27 起新成立公司统一以 8 位商业登记号码（BRN/UBI）识别。",
    }


def check_building(keyword: str) -> dict[str, Any]:
    with BUILDINGS_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    items = raw.get("data", [])
    q = str(keyword or "").strip().lower()
    if q:
        matches = [
            b
            for b in items
            if q in " ".join(
                str(b.get(k, ""))
                for k in ("name_en", "name_zh_hant", "name_zh_hans", "district_en", "district_zh_hans", "building_slug")
            ).lower()
        ]
    else:
        matches = items[:10]
    return {
        "dataset": "Top 50 Hong Kong Commercial Buildings by Registered Corporate Density",
        "snapshot_date": (raw.get("metadata") or {}).get("snapshot_date", "2026-10-28"),
        "query": keyword or "(top 10)",
        "matched_count": len(matches),
        "results": [
            {
                "rank": b.get("rank"),
                "name_zh_hans": b.get("name_zh_hans"),
                "name_zh_hant": b.get("name_zh_hant"),
                "name_en": b.get("name_en"),
                "district": b.get("district_zh_hans"),
                "registered_entities_count": b.get("registered_entities_count"),
                "density_note": (
                    "超高密度注册地址（>=10,000 家法团），部分商业银行开户尽职审查时会要求补充实际经营办公证明。"
                    if int(b.get("registered_entities_count") or 0) >= 10000
                    else "高密度注册商业大厦（位列全港前 50），建议同时备妥真实业务地址与运营佐证材料。"
                ),
                "directory_url": b.get("directory_url_sc"),
            }
            for b in matches
        ],
    }


def call_name_check(name_en: str, name_zh: str, lang: str) -> int:
    args: dict[str, Any] = {"lang": lang}
    if name_en:
        args["name_en"] = name_en
    if name_zh:
        args["name_zh"] = name_zh

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "86HC-Registration-ZH-Skill/1.0.2 (+https://www.86hc.com/company-incorporation)",
    }
    api_key = (os.environ.get("HC86_API_KEY") or os.environ.get("HK_COMPANY_API_KEY") or "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "check_company_name_availability", "arguments": args},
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

    parser = argparse.ArgumentParser(description="86HC 香港公司注册核名与设立费用测算 CLI（Python 3 标准库）。")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_nc = sub.add_parser("name-check", help="免费在线核查拟用中英文香港公司名称（第 622 章）。")
    p_nc.add_argument("--en", dest="name_en", default="")
    p_nc.add_argument("--zh", dest="name_zh", default="")
    p_nc.add_argument("--lang", choices=["sc", "tc", "en"], default="sc")

    p_fq = sub.add_parser("fee-quote", help="本地离线输出 2026/27 年度香港公司设立官费与服务档位明细。")
    p_fq.add_argument("--mode", choices=["electronic", "paper"], default="electronic")
    p_fq.add_argument("--tier", choices=["self", "standard", "vip"], default="self")

    p_bc = sub.add_parser("building-check", help="本地离线核查香港前 50 高密度注册商业大厦。")
    p_bc.add_argument("keyword", nargs="*")

    args = parser.parse_args()
    if args.cmd == "fee-quote":
        print(json.dumps(calc_fee_quote(args.mode, args.tier), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "building-check":
        print(json.dumps(check_building(" ".join(args.keyword)), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "name-check":
        if not args.name_en and not args.name_zh:
            print("请提供 --en 和/或 --zh 拟用公司名称。", file=sys.stderr)
            return 2
        return call_name_check(args.name_en, args.name_zh, args.lang)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
