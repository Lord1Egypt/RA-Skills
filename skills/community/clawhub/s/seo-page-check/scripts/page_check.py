#!/usr/bin/env python3
"""Check 16 SEO basics of one web page. Python 3.8 or newer, no packages needed.

Usage: python3 page_check.py https://example.com/page/ [--json]
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

UA = "Mozilla/5.0 (compatible; seo-page-check/1.0)"
LIMIT = 3_000_000


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def get(url, timeout=15):
    """Return (status, headers, text, milliseconds) without following redirects."""
    opener = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.8"})
    start = time.time()
    try:
        res = opener.open(req, timeout=timeout)
    except urllib.error.HTTPError as err:
        res = err
    ms = int((time.time() - start) * 1000)
    raw = res.read(LIMIT)
    charset = res.headers.get_content_charset() or "utf-8"
    try:
        text = raw.decode(charset, "replace")
    except LookupError:
        text = raw.decode("utf-8", "replace")
    return res.getcode(), res.headers, text, ms


def follow(url, steps=10):
    """Follow redirects by hand, so that every step is visible."""
    chain = []
    while True:
        status, headers, text, ms = get(url)
        chain.append((status, url))
        target = headers.get("Location")
        if status in (301, 302, 303, 307, 308) and target and len(chain) <= steps:
            url = urljoin(url, target)
            continue
        return url, status, headers, text, ms, chain


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.h1, self.meta, self.links = "", [], {}, []
        self.lang, self.images, self.no_alt, self.jsonld = "", 0, 0, []
        self._in, self._svg = None, 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "svg":
            self._svg += 1
        elif tag == "html":
            self.lang = a.get("lang", "")
        elif tag == "title" and not self._svg and not self.title:
            self._in = "title"
        elif tag == "h1":
            self._in = "h1"
            self.h1.append("")
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key and key not in self.meta:
                self.meta[key] = a.get("content", "").strip()
        elif tag == "link":
            self.links.append((a.get("rel", "").lower().split(), a.get("href", "").strip()))
        elif tag == "img":
            self.images += 1
            self.no_alt += "alt" not in a
        elif tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self._in = "jsonld"
            self.jsonld.append("")

    def handle_startendtag(self, tag, attrs):
        if tag != "svg":
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "svg" and self._svg:
            self._svg -= 1
        elif (tag, self._in) in (("title", "title"), ("h1", "h1"), ("script", "jsonld")):
            self._in = None

    def handle_data(self, data):
        if self._in == "title":
            self.title += data
        elif self._in == "h1":
            self.h1[-1] += data
        elif self._in == "jsonld":
            self.jsonld[-1] += data


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def robots_blocks(text, path):
    """Very small robots.txt reader: does "User-agent: *" or Googlebot disallow this path?"""
    groups, agents, rules, last = [], [], [], None
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (x.strip() for x in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if last != "user-agent" and agents:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
        elif key in ("allow", "disallow"):
            rules.append((key, value))
        last = key
    if agents:
        groups.append((agents, rules))
    own = [r for a, r in groups if "googlebot" in a] or [r for a, r in groups if "*" in a]
    best = ("allow", "")
    for rules in own:
        for key, value in rules:
            if not value:
                continue
            pattern = re.escape(value).replace(r"\*", ".*")
            pattern = pattern[:-2] + "$" if pattern.endswith(r"\$") else pattern
            if re.match(pattern, path):
                if len(value) > len(best[1]) or (len(value) == len(best[1]) and key == "allow"):
                    best = (key, value)
    return best[1] if best[0] == "disallow" else ""


def check(url):
    if not re.match(r"https?://", url, re.I):
        url = "https://" + url
    final, status, headers, text, ms, chain = follow(url)
    page = Page()
    page.feed(text)
    out = []

    def add(name, result, detail):
        out.append({"check": name, "result": result, "detail": detail})

    add("Status", "pass" if status == 200 else "fail", f"HTTP {status} at {final}")
    hops = len(chain) - 1
    add("Redirects", "pass" if hops <= 1 else "warn",
        "none" if not hops else " -> ".join(f"{s} {u}" for s, u in chain))
    add("HTTPS", "pass" if final.startswith("https:") else "fail", urlsplit(final).scheme)
    add("Response time", "pass" if ms < 800 else "warn" if ms < 2000 else "fail", f"{ms} ms from this computer")

    robots_meta = " ".join(v for k, v in page.meta.items() if k in ("robots", "googlebot"))
    header = " ".join(headers.get_all("X-Robots-Tag") or [])
    noindex = re.search(r"\b(noindex|none)\b", f"{robots_meta} {header}", re.I)
    add("Indexing allowed", "fail" if noindex else "pass",
        f"meta: {robots_meta or 'none'}; header: {header or 'none'}")

    title = clean(page.title)
    add("Title", "fail" if not title else "pass" if 15 <= len(title) <= 60 else "warn",
        f"{len(title)} characters: {title[:100]}" if title else "missing")
    desc = clean(page.meta.get("description", ""))
    add("Meta description", "fail" if not desc else "pass" if 70 <= len(desc) <= 160 else "warn",
        f"{len(desc)} characters" if desc else "missing")
    h1 = [clean(h) for h in page.h1 if clean(h)]
    add("H1", "pass" if len(h1) == 1 else "warn" if h1 else "fail", " | ".join(h1)[:160] or "missing")

    canon = [urljoin(final, h) for rel, h in page.links if "canonical" in rel and h]
    same = canon and canon[0].rstrip("/") == final.split("#")[0].rstrip("/")
    add("Canonical", "pass" if len(set(canon)) == 1 and same else "warn",
        "missing" if not canon else ", ".join(dict.fromkeys(canon)) + ("" if same else " (not this address)"))
    add("Language", "pass" if page.lang else "warn", page.lang or "no lang attribute")
    add("Mobile viewport", "pass" if page.meta.get("viewport") else "fail", page.meta.get("viewport") or "missing")
    add("Image alt", "pass" if not page.no_alt else "warn",
        f"{page.images - page.no_alt} of {page.images} images have an alt attribute")

    bad = 0
    kinds = []
    for block in page.jsonld:
        try:
            data = json.loads(block)
        except ValueError:
            bad += 1
            continue
        for item in data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []:
            kind = item.get("@type") if isinstance(item, dict) else None
            if kind:
                kinds.append("/".join(kind) if isinstance(kind, list) else str(kind))
    add("Structured data", "fail" if bad else "pass" if kinds else "warn",
        (f"{bad} block(s) with broken JSON; " if bad else "") + (", ".join(kinds) or "none found"))
    share = [k for k in ("og:title", "og:image") if page.meta.get(k)]
    add("Share preview", "pass" if len(share) == 2 else "warn", ", ".join(share) or "no og:title and og:image")

    parts = urlsplit(final)
    origin = f"{parts.scheme}://{parts.netloc}"
    path = parts.path + (f"?{parts.query}" if parts.query else "") or "/"
    robots = ""
    try:
        _, r_status, r_headers, r_text, _, _ = follow(origin + "/robots.txt")
        if r_status == 200 and "html" not in (r_headers.get("Content-Type") or ""):
            robots = r_text
    except (OSError, ValueError):
        pass
    rule = robots_blocks(robots, path)
    add("robots.txt", "fail" if rule else "pass" if robots else "warn",
        f"blocks this page: Disallow: {rule}" if rule else "found, page is allowed" if robots else "not found")
    maps = re.findall(r"^\s*sitemap:\s*(\S+)", robots, re.I | re.M)
    if not maps:
        for name in ("/sitemap.xml", "/sitemap_index.xml", "/sitemap-index.xml"):
            try:
                _, s_status, s_headers, s_text, _, _ = follow(origin + name)
            except (OSError, ValueError):
                continue
            if s_status == 200 and re.search(r"<(urlset|sitemapindex)\b", s_text[:2000]):
                maps = [origin + name]
                break
    add("Sitemap", "pass" if maps else "warn", ", ".join(maps[:3]) or "not in robots.txt and not at the usual addresses")
    return {"url": url, "final_url": final, "checks": out}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = ap.parse_args()
    try:
        report = check(args.url)
    except (OSError, ValueError) as err:
        sys.exit(f"The page could not be read: {err}")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    print(report["final_url"])
    for c in report["checks"]:
        print(f"{c['result'].upper():5} {c['check']:17} {c['detail']}")
    n = {k: sum(c["result"] == k for c in report["checks"]) for k in ("pass", "warn", "fail")}
    print(f"\n{n['pass']} passed, {n['warn']} to look at, {n['fail']} failed")


if __name__ == "__main__":
    main()
