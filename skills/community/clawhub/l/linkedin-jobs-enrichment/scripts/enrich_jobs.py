#!/usr/bin/env python3
"""Zero-dependency CLI runner for Clearstream LinkedIn Jobs + Company Enrichment via Apify API."""
import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

APIFY_BASE = "https://api.apify.com/v2"


def call_actor_sync(actor_slug: str, payload: dict, token: str, timeout: int = 180) -> list:
    slug = actor_slug.replace("/", "~")
    url = f"{APIFY_BASE}/acts/{slug}/run-sync-get-dataset-items?memory=256&timeout={timeout}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:400]
        raise SystemExit(f"Apify HTTP {exc.code} calling {actor_slug}: {body}") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description="Enrich LinkedIn jobs with company emails & tech stack.")
    parser.add_argument("--keywords", required=True, help="Job title or keywords (e.g. 'AI Engineer')")
    parser.add_argument("--location", default="United States", help="Location (default: United States)")
    parser.add_argument("--published-at", default="r604800", help="r3600 | r86400 | r604800 | r2592000 | ''")
    parser.add_argument("--max-jobs", type=int, default=15, help="Max jobs to fetch (default: 15)")
    parser.add_argument("--max-companies", type=int, default=10, help="Max unique companies to enrich (default: 10)")
    parser.add_argument("--no-enrich", action="store_true", help="Skip company email/tech enrichment")
    parser.add_argument("--csv", dest="csv_path", help="Optional CSV output path")
    args = parser.parse_args()

    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        raise SystemExit("Missing APIFY_TOKEN environment variable. Get a free token at https://console.apify.com/settings/integrations")

    jobs = call_actor_sync(
        "clearstream/linkedin-jobs-realtime-api",
        {
            "keywords": args.keywords,
            "location": args.location,
            "publishedAt": args.published_at,
            "maxResults": max(1, min(args.max_jobs, 200)),
            "includeDetails": True,
        },
        token,
    )

    company_map = {}
    if not args.no_enrich and jobs:
        urls = []
        seen = set()
        for job in jobs:
            cu = (job.get("companyUrl") or "").strip()
            if cu and cu not in seen and len(urls) < max(1, min(args.max_companies, 50)):
                seen.add(cu)
                urls.append(cu)
        if urls:
            companies = call_actor_sync(
                "clearstream/linkedin-company-scraper-api",
                {"companyUrls": urls, "enrichWebsiteContacts": True},
                token,
            )
            for comp in companies:
                for key in (comp.get("companyUrl"), comp.get("url"), comp.get("name")):
                    if key:
                        company_map[str(key).strip().lower()] = comp

    enriched = []
    for job in jobs:
        cu_key = (job.get("companyUrl") or "").strip().lower()
        name_key = (job.get("companyName") or "").strip().lower()
        comp = company_map.get(cu_key) or company_map.get(name_key) or {}
        web = comp.get("websiteIntel") or {}
        emails = web.get("emails") or comp.get("emails") or []
        tech = web.get("techStack") or comp.get("techStack") or []
        enriched.append({
            "title": job.get("title"),
            "company": job.get("companyName"),
            "location": job.get("location"),
            "workMode": job.get("workMode"),
            "salaryUsdMin": job.get("salaryUsdMin"),
            "salaryUsdMax": job.get("salaryUsdMax"),
            "skills": ", ".join((job.get("skills") or [])[:8]),
            "jobUrl": job.get("url"),
            "applyUrl": job.get("applyUrl"),
            "companyWebsite": comp.get("website") or web.get("websiteUrl"),
            "companyEmails": ", ".join(emails[:5]),
            "companyTechStack": ", ".join(tech[:8]),
            "leadGrade": comp.get("leadGrade") or web.get("leadGrade"),
        })

    if args.csv_path and enriched:
        with open(args.csv_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(enriched[0].keys()))
            writer.writeheader()
            writer.writerows(enriched)

    print(json.dumps({"jobsCount": len(enriched), "companiesEnriched": len(company_map), "items": enriched}, indent=2))


if __name__ == "__main__":
    main()

