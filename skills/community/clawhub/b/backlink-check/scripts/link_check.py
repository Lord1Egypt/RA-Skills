#!/usr/bin/env python3
"""Check whether backlinks are still live, followed and open to Google.
Python 3.8 or newer, no packages needed.

Usage:
  python3 link_check.py example.com links.csv > result.csv
  python3 link_check.py example.com https://blog.example.org/article/

links.csv: one page address per line, or a CSV with a column named url, page or source.
"""
import argparse
import csv
import os
import re
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

UA = "Mozilla/5.0 (compatible; backlink-check/1.0)"
FIELDS = ["page", "status", "result", "links", "target", "anchor", "rel", "indexable", "note"]


def host(url):
    name = (urlsplit(url).hostname or "").lower()
    return name[4:] if name.startswith("www.") else name


class Links(HTMLParser):
    def __init__(self, base, domain):
        super().__init__(convert_charrefs=True)
        self.base, self.domain = base, domain
        self.found, self.robots, self._open = [], [], None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "base" and a.get("href"):
            self.base = urljoin(self.base, a["href"])
        elif tag == "meta" and a.get("name", "").lower() in ("robots", "googlebot"):
            self.robots.append(a.get("content", "").lower())
        elif tag == "a" and a.get("href"):
            self._open = None
            try:
                target = urljoin(self.base, a["href"].strip())
                name = host(target)
            except ValueError:
                return
            if name == self.domain or name.endswith("." + self.domain):
                self._open = {"target": target, "rel": a.get("rel", "").lower(), "anchor": ""}
                self.found.append(self._open)
        elif tag == "img" and self._open is not None:
            self._open["anchor"] += f"[image: {a.get('alt', '')}]"

    def handle_endtag(self, tag):
        if tag == "a":
            self._open = None

    def handle_data(self, data):
        if self._open is not None:
            self._open["anchor"] += data


def check(page, domain, timeout):
    row = dict.fromkeys(FIELDS, "")
    row["page"] = page
    req = urllib.request.Request(page, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            status, headers, final = res.status, res.headers, res.geturl()
            text = res.read(5_000_000).decode(headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as err:
        row["status"] = err.code
        gone = err.code in (404, 410)
        row["result"] = "page gone" if gone else "could not check"
        row["note"] = "" if gone else "the website refused the request, open the page by hand"
        return row
    except (OSError, ValueError, LookupError) as err:
        row.update(result="could not check", note=str(err)[:120])
        return row
    row["status"] = status
    p = Links(final, domain)
    p.feed(text)
    notes = []
    if final.split("#")[0].rstrip("/") != page.split("#")[0].rstrip("/"):
        notes.append(f"redirects to {final}")
    directives = " ".join(p.robots + [h.lower() for h in headers.get_all("X-Robots-Tag") or []])
    row["indexable"] = "no" if re.search(r"\b(noindex|none)\b", directives) else "yes"
    page_nofollow = re.search(r"\b(nofollow|none)\b", directives)
    row["links"] = len(p.found)
    if not p.found:
        row["result"] = "link not found"
        notes.append("the link may be added by JavaScript, look at the page before you write to anybody")
    else:
        def plain(link):
            return not re.search(r"nofollow|ugc|sponsored", link["rel"])
        best = next((x for x in p.found if plain(x)), p.found[0])
        row.update(target=best["target"], anchor=re.sub(r"\s+", " ", best["anchor"]).strip()[:120], rel=best["rel"])
        row["result"] = "live, followed" if plain(best) and not page_nofollow else "live, not followed"
        if page_nofollow:
            notes.append("nofollow for the whole page")
    row["note"] = "; ".join(notes)
    return row


def read_pages(source):
    if re.match(r"https?://", source, re.I):
        return [source]
    if not os.path.isfile(source):
        sys.exit(f"File not found: {source}")
    with open(source, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    if not rows:
        return []
    head = [c.strip().lower() for c in rows[0]]
    col = next((head.index(n) for n in ("url", "page", "source", "source url", "referring page url") if n in head), None)
    if col is None:
        col = next((i for i, c in enumerate(rows[0]) if re.match(r"https?://", c.strip(), re.I)), 0)
    pages = [r[col].strip() for r in rows if len(r) > col and re.match(r"https?://", r[col].strip(), re.I)]
    return list(dict.fromkeys(pages))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("domain", help="the website that should be linked, for example example.com")
    ap.add_argument("source", help="a page address or a file with addresses")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between two requests (default 1)")
    ap.add_argument("--timeout", type=float, default=20.0)
    args = ap.parse_args()
    domain = host(args.domain if "//" in args.domain else "//" + args.domain)
    pages = read_pages(args.source)
    out = csv.DictWriter(sys.stdout, FIELDS, lineterminator="\n")
    out.writeheader()
    count = {}
    for i, page in enumerate(pages):
        if i:
            time.sleep(args.delay)
        row = check(page, domain, args.timeout)
        count[row["result"]] = count.get(row["result"], 0) + 1
        out.writerow(row)
        sys.stdout.flush()
    print(f"{len(pages)} pages: " + ", ".join(f"{v} {k}" for k, v in count.items()), file=sys.stderr)


if __name__ == "__main__":
    main()
