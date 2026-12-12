#!/usr/bin/env python3
"""Look at who already answers an App Store search, before you build for it.

Usage:
  niche_scan.py "habit tracker" --country us
  niche_scan.py "habit tracker" --country us --feature widget --feature "apple watch"

Reads Apple's public iTunes Search API (first 50 results). No dependencies, no key.
Prints JSON: how many apps start their name with the search, how ratings are
spread, how many apps entered in the last 12 months and how many of those got
past 100 ratings, and which apps already mention each --feature word.
"""
import argparse
import datetime as dt
import json
import re
import statistics
import sys
import unicodedata
import urllib.parse
import urllib.request

API = "https://itunes.apple.com/search"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s)).strip()


def fetch(term: str, country: str, limit: int) -> list:
    q = urllib.parse.urlencode(
        {"term": term, "country": country, "media": "software", "entity": "software", "limit": limit}
    )
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "niche-scan/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r).get("results", [])


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("term")
    p.add_argument("--country", default="us")
    p.add_argument("--feature", action="append", default=[], help="word to look for in descriptions; repeatable")
    p.add_argument("--limit", type=int, default=50)
    a = p.parse_args()

    try:
        apps = fetch(a.term, a.country, a.limit)
    except Exception as e:  # network, rate limit
        print(json.dumps({"error": str(e)}))
        return 1

    t = norm(a.term)
    now = dt.datetime.now(dt.timezone.utc)
    rows, new_apps = [], []
    for i, x in enumerate(apps, 1):
        name = x.get("trackName", "")
        n = norm(name)
        rel = x.get("releaseDate")
        age_days = None
        if rel:
            try:
                age_days = (now - dt.datetime.fromisoformat(rel.replace("Z", "+00:00"))).days
            except ValueError:
                pass
        ratings = x.get("userRatingCount", 0) or 0
        row = {
            "place": i,
            "name": name,
            "ratings": ratings,
            "released": (rel or "")[:10],
            "starts_with_search": n.startswith(t),
            "search_mid_name": (t in n) and not n.startswith(t),
        }
        desc = norm(x.get("description", ""))
        row["features"] = [f for f in a.feature if norm(f) in desc or norm(f) in n]
        rows.append(row)
        if age_days is not None and age_days <= 365:
            new_apps.append(row)

    top10 = rows[:10]
    med = statistics.median([r["ratings"] for r in top10]) if top10 else None
    out = {
        "search": a.term,
        "country": a.country,
        "results": len(rows),
        "starts_with_search_top25": sum(r["starts_with_search"] for r in rows[:25]),
        "mid_name_top25": sum(r["search_mid_name"] for r in rows[:25]),
        "top10_median_ratings": med,
        "entered_last_12_months": len(new_apps),
        "of_them_over_100_ratings": sum(r["ratings"] >= 100 for r in new_apps),
        "of_them_in_top10": sum(r["place"] <= 10 for r in new_apps),
        "feature_counts": {f: sum(f in r["features"] for r in rows) for f in a.feature},
        "apps": rows[:25],
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
