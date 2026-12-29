#!/usr/bin/env python3
"""Free weather-x402 sample fetch (no payment, stdlib only).

Usage:
  python3 weather.py "London"
  python3 weather.py --lat 51.5074 --lon -0.1278
  python3 weather.py "Tokyo" --json
"""
import argparse, json, sys, urllib.parse, urllib.request, urllib.error

BASE = "https://weather-x402.x402-crypto-price.workers.dev"

def main():
    ap = argparse.ArgumentParser(description="Fetch a free weather-x402 sample")
    ap.add_argument("city", nargs="?")
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.lat is not None and args.lon is not None:
        q = urllib.parse.urlencode({"lat": args.lat, "lon": args.lon})
    elif args.city:
        q = urllib.parse.urlencode({"city": args.city})
    else:
        ap.error("pass a city name or --lat/--lon")
    url = f"{BASE}/sample?{q}"
    req = urllib.request.Request(url, headers={"user-agent": "weather-x402-skill/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        print(f"HTTP {e.code}: {body}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    loc = data.get("location") or {}
    cur = data.get("current") or {}
    print(f"{loc.get('display_name') or loc.get('name') or args.city or 'location'}")
    print(f"now: {cur.get('temp_c')} C, wind {cur.get('wind_ms')} m/s, humidity {cur.get('humidity_pct')}%, {cur.get('symbol')}")
    print("daily:")
    for d in (data.get("daily") or [])[:7]:
        print(f"  {d.get('date')}: {d.get('temp_min_c')}..{d.get('temp_max_c')} C, precip {d.get('precip_mm')} mm, {d.get('symbol')}")
    print("note:", data.get("note", ""))
    print(data.get("attribution", ""))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
