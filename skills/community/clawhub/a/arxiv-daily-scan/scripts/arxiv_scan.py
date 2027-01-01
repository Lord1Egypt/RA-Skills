#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arxiv_scan: daily triage of fresh arXiv listings into a scored digest.

Fetches the newest N entries in the given categories from the arXiv export
API, scores title+abstract against keyword groups, drops entries already in
a seen-file (one arXiv id per line), and writes a Markdown digest. New ids
are appended to the seen file so the next run dedupes automatically.

Sampling note: entries are sorted by submission date, so --max must cover a
full day of submissions in the chosen categories (busy categories like
cs.AI/cs.CL get 100+ per day — default 200 covers that; a smaller --max on a
daily cadence silently misses older submissions of the same day).

Usage:
  arxiv_scan.py --out digest.md --seen seen.txt [--categories cs.AI,cs.CL]
      (fetch retries up to 3 attempts with backoff on timeouts / HTTP 429)
      [--max 40] [--keywords "agent,harness,eval"] [--exclude "survey,survey"]
      [--snippets 110]

Exit codes: 0 ok, 1 fetch error, 2 usage error.
"""
import argparse
import datetime as dt
import re
import sys
import urllib.request

API = ("http://export.arxiv.org/api/query?search_query={query}"
       "&sortBy=submittedDate&sortOrder=descending&max_results={maxi}&start=0")


def fetch(categories, maxi, attempts=3, proxy=None):
    """Fetch the listing with polite retries: arXiv rate-limits (HTTP 429)
    and the endpoint is occasionally slow to connect, so transient failures
    retry with backoff before giving up. If --proxy is given, later attempts
    route through it — direct and proxied paths fail differently (direct may
    time out where a proxy rate-limits), so alternating channels finds a
    working one when either alone is down."""
    q = "+OR+".join("cat:%s" % c for c in categories)
    url = API.format(query=q, maxi=maxi)
    last = None
    for i in range(attempts):
        if i:
            import time
            wait = 5 * i
            sys.stderr.write("retry %d/%d after %ds (last error: %s)\n"
                             % (i + 1, attempts, wait, last))
            time.sleep(wait)
        # attempt 1 honors the environment; later attempts alternate between
        # direct (no proxy) and the configured proxy, so a channel that is
        # down (timeout) or throttled (429) is not retried on itself
        use_proxy = bool(proxy) and i % 2 == 1
        if use_proxy:
            ph = urllib.request.ProxyHandler({"http": proxy, "https": proxy})
            opener = urllib.request.build_opener(ph)
        else:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(url, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
    sys.stderr.write("fetch failed after %d attempts: %s\n" % (attempts, last))
    sys.exit(1)


def parse(xml):
    out = []
    for e in re.findall(r"<entry>(.*?)</entry>", xml, re.S):
        title = re.sub(r"\s+", " ", re.search(r"<title>(.*?)</title>", e, re.S).group(1)).strip()
        aid = re.search(r"<id>http://arxiv.org/abs/(.*?)</id>", e).group(1)
        date = re.search(r"<published>(.*?)T", e).group(1)
        summ = re.sub(r"\s+", " ", re.search(r"<summary>(.*?)</summary>", e, re.S).group(1)).strip()
        out.append((aid, date, title, summ))
    return out


def load_seen(path):
    if not path or not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        return {l.strip().split("v")[0] for l in f if l.strip()}


import os


def score(title, summ, groups):
    text = (title + " " + summ).lower()
    return sum(1 for g in groups for k in g.split("|") if k.lower() in text)


def main():
    ap = argparse.ArgumentParser(description="score and dedupe fresh arXiv entries")
    ap.add_argument("--out", required=True, help="digest output path (.md)")
    ap.add_argument("--seen", default=None, help="seen-file: one arXiv id per line")
    ap.add_argument("--categories", default="cs.AI,cs.CL")
    ap.add_argument("--max", dest="maxi", type=int, default=200,
                    help="entries to fetch; must cover a full day of "
                         "submissions in the categories (default 200)")
    ap.add_argument("--keywords", default="agent,llm,harness,safety,memory")
    ap.add_argument("--proxy", default=None,
                    help="proxy URL for retry attempts; later attempts "
                         "alternate direct/proxy so a down or throttled "
                         "channel is not retried on itself")
    ap.add_argument("--keywords-file", default=None,
                    help="file with one keyword group per line (comma groups, "
                         "| synonyms); overrides --keywords and persists a "
                         "per-project profile so daily runs share one file")
    ap.add_argument("--exclude", default="")
    ap.add_argument("--snippets", type=int, default=110)
    a = ap.parse_args()

    cats = [c.strip() for c in a.categories.split(",") if c.strip()]
    if not cats:
        sys.stderr.write("empty categories\n")
        sys.exit(2)
    if a.keywords_file:
        with open(a.keywords_file, encoding="utf-8") as f:
            groups = [l.strip() for l in f if l.strip() and not l.startswith("#")]
        if not groups:
            sys.stderr.write("keywords file is empty\n")
            sys.exit(2)
    else:
        groups = [g for g in a.keywords.split(",") if g.strip()]
    excludes = [g for g in a.exclude.split(",") if g.strip()]

    entries = parse(fetch(cats, a.maxi, proxy=a.proxy))
    seen = load_seen(a.seen)
    fresh, skipped = [], 0
    for aid, date, title, summ in entries:
        if aid.split("v")[0] in seen:
            skipped += 1
            continue
        if any(x.lower() in (title + " " + summ).lower() for x in excludes):
            continue
        s = score(title, summ, groups)
        if s <= 0:
            continue
        fresh.append((s, aid, date, title, summ))

    fresh.sort(reverse=True)
    lines = ["# arXiv digest %s\n" % dt.date.today().isoformat(),
             "fetched %d, deduped %d (seen), scored %d\n" % (len(entries), skipped, len(fresh)), ""]
    for s, aid, date, title, summ in fresh:
        lines.append("- **%s** (%s, %s) — %s :: %s" % (title, aid, date, "★" * min(s, 5), summ[: a.snippets]))
    digest = "\n".join(lines) + "\n"
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(digest)
    if a.seen:
        with open(a.seen, "a", encoding="utf-8") as f:
            for _, aid, *_ in [(0, e[0], 0, 0, 0) for e in entries]:
                f.write(aid + "\n")
    print("digest: %s  (fresh scored: %d, deduped: %d)" % (a.out, len(fresh), skipped))
    sys.exit(0)


if __name__ == "__main__":
    main()
