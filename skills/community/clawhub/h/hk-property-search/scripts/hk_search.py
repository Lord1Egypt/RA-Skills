#!/usr/bin/env python3
"""Zero-dependency CLI helper for the OneSand PropTech HK Property Search Skill."""

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://hk-homes.onesandtech.com/api/public/skill"


def _fetch(path, params):
    qs = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None and v != ""})
    url = f"{BASE_URL}/{path}" + (f"?{qs}" if qs else "")
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "OneSand-HK-Property-Skill/1.0",
            "Accept": "text/markdown, application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            err = json.loads(body).get("error") or body
        except Exception:
            err = body or str(e)
        print(f"請求失敗 (HTTP {e.code}): {err}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"連線失敗: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="香港房源純文字檢索工具 (OneSand PropTech · onesandtech.com)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_s = sub.add_parser("search", help="按條件搜尋香港房源")
    p_s.add_argument("--type", default="all", choices=["all", "new", "sale", "rent"], help="房源類型")
    p_s.add_argument("--q", default="", help="樓盤名／屋苑／地段關鍵字")
    p_s.add_argument("--district", default="", help="地區或大區（如 港島/九龍/新界/啟德/太古）")
    p_s.add_argument("--min-price-wan", type=float, default=None, help="最低售價（萬港元）")
    p_s.add_argument("--max-price-wan", type=float, default=None, help="最高售價（萬港元）")
    p_s.add_argument("--min-rent", type=float, default=None, help="最低月租（港元／月）")
    p_s.add_argument("--max-rent", type=float, default=None, help="最高月租（港元／月）")
    p_s.add_argument("--min-area", type=float, default=None, help="最小實用面積（平方呎）")
    p_s.add_argument("--max-area", type=float, default=None, help="最大實用面積（平方呎）")
    p_s.add_argument("--min-beds", type=int, default=None, help="最少房數（0=開放式）")
    p_s.add_argument("--max-beds", type=int, default=None, help="最多房數")
    p_s.add_argument("--school-net", default="", help="小學校網編號（如 34/11/41）")
    p_s.add_argument("--station", default="", help="鄰近港鐵站（如 啟德/太古）")
    p_s.add_argument("--sort", default="latest", choices=["latest", "price_asc", "price_desc", "area_desc", "psf_asc"])
    p_s.add_argument("--page", type=int, default=1)
    p_s.add_argument("--page-size", type=int, default=8)
    p_s.add_argument("--json", action="store_true", help="輸出原始 JSON")

    p_d = sub.add_parser("detail", help="按房源編碼查詢純文字詳情")
    p_d.add_argument("code", help="房源唯一編碼（如 NH-2325、HS-4133608、CS-xxx）")
    p_d.add_argument("--json", action="store_true", help="輸出原始 JSON")

    args = parser.parse_args()
    if args.cmd == "search":
        out = _fetch(
            "search",
            {
                "type": args.type,
                "q": args.q,
                "district": args.district,
                "min_price_wan": args.min_price_wan,
                "max_price_wan": args.max_price_wan,
                "min_rent_hkd": args.min_rent,
                "max_rent_hkd": args.max_rent,
                "min_area_sqft": args.min_area,
                "max_area_sqft": args.max_area,
                "min_bedrooms": args.min_beds,
                "max_bedrooms": args.max_beds,
                "school_net": args.school_net,
                "station": args.station,
                "sort": args.sort,
                "page": args.page,
                "page_size": args.page_size,
                "format": "json" if args.json else "markdown",
            },
        )
        print(out, end="")
    elif args.cmd == "detail":
        out = _fetch("property", {"code": args.code, "format": "json" if args.json else "markdown"})
        print(out, end="")


if __name__ == "__main__":
    main()
