#!/usr/bin/env python3
"""AI Visibility Audit — GEO + SEO checker.

Deterministic, standard-library-only website audit focused on how visible a
site is to search engines and AI answer engines (ChatGPT Search, Claude,
Perplexity, Google AI Overviews, etc.).

Usage:
    python3 audit.py <url> [--max-pages N] [--out report.json] [--md report.md]

No API key required. The script only fetches public pages of the target site:
homepage, /robots.txt, /sitemap.xml, /llms.txt, plus up to N same-domain
pages discovered via the sitemap and internal links. It identifies itself
with a polite User-Agent and never crawls aggressively.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

VERSION = "1.0.2"
USER_AGENT = (
    f"AIVisibilityAudit/{VERSION} (+https://example.invalid/ai-visibility-audit; "
    "polite one-off audit requested by site owner or their consultant)"
)
MAX_BYTES = 2_000_000

# AI-related crawlers checked in robots.txt.
# role: "search"  -> blocking hurts AI-search visibility directly
#       "user"    -> fetches pages on behalf of a user asking a question
#       "training"-> collects data for model training; blocking is a policy
#                    choice, reported but not heavily penalised
AI_BOTS = {
    "GPTBot": "training",
    "OAI-SearchBot": "search",
    "ChatGPT-User": "user",
    "ClaudeBot": "training",
    "Claude-User": "user",
    "PerplexityBot": "search",
    "Google-Extended": "training",
    "CCBot": "training",
    "Bytespider": "training",
}

CATEGORIES = [
    "Crawlability & AI access",
    "On-page SEO",
    "Structured data & entity",
    "Content extractability",
    "Technical basics",
]


# --------------------------------------------------------------------------
# Fetching
# --------------------------------------------------------------------------

def fetch(url: str, timeout: float = 15.0) -> dict:
    """Fetch a URL. Never raises; errors are reported in the result dict."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                "Accept": "text/html,*/*"})
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(MAX_BYTES)
            charset = resp.headers.get_content_charset() or "utf-8"
            text = raw.decode(charset, errors="replace")
            return {
                "url": url,
                "final_url": resp.geturl(),
                "status": resp.status,
                "elapsed_ms": round((time.monotonic() - started) * 1000),
                "content_type": resp.headers.get("Content-Type", ""),
                "text": text,
                "bytes": len(raw),
                "error": None,
            }
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read(MAX_BYTES)
            text = raw.decode("utf-8", errors="replace")
        except Exception:
            text = ""
        return {"url": url, "final_url": url, "status": exc.code,
                "elapsed_ms": round((time.monotonic() - started) * 1000),
                "content_type": "", "text": text, "bytes": len(text),
                "error": f"HTTP {exc.code}"}
    except Exception as exc:  # DNS, TLS, timeout, connection reset, ...
        return {"url": url, "final_url": url, "status": None,
                "elapsed_ms": round((time.monotonic() - started) * 1000),
                "content_type": "", "text": "", "bytes": 0,
                "error": f"{type(exc).__name__}: {exc}"}


def normalize_url(raw: str) -> str:
    raw = raw.strip()
    if not re.match(r"^https?://", raw, re.I):
        raw = "https://" + raw
    parts = urllib.parse.urlsplit(raw)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc,
                                    parts.path or "/", parts.query, ""))


def origin_of(url: str) -> str:
    p = urllib.parse.urlsplit(url)
    return f"{p.scheme}://{p.netloc}"


def same_domain(a: str, b: str) -> bool:
    return (urllib.parse.urlsplit(a).netloc.lower()
            == urllib.parse.urlsplit(b).netloc.lower())


# --------------------------------------------------------------------------
# robots.txt parsing
# --------------------------------------------------------------------------

def parse_robots(text: str) -> list[dict]:
    """Parse robots.txt into groups: [{agents: [...], rules: [(kind, path)]}]."""
    groups: list[dict] = []
    current: dict | None = None
    seen_rule = False
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        field, _, value = line.partition(":")
        field, value = field.strip().lower(), value.strip()
        if field == "user-agent":
            if current is None or seen_rule:
                current = {"agents": [], "rules": []}
                groups.append(current)
                seen_rule = False
            current["agents"].append(value.lower())
        elif field in ("allow", "disallow") and current is not None:
            current["rules"].append((field, value))
            seen_rule = True
    return groups


def _rule_applies_to_root(kind: str, path: str) -> bool:
    """Does this rule match the path '/'? (simplified prefix matching)"""
    if path == "":
        return False
    pattern = path.rstrip("*")
    if pattern.endswith("$"):
        pattern = pattern[:-1]
        return pattern == "/"
    return "/".startswith(pattern) or pattern == "/"


def bot_access(groups: list[dict], bot: str) -> str:
    """Return 'allowed', 'blocked', 'partial' or 'unspecified' for a bot."""
    bot = bot.lower()
    specific = [g for g in groups if bot in g["agents"]]
    wildcard = [g for g in groups if "*" in g["agents"]]
    chosen = specific or wildcard
    if not chosen:
        return "unspecified"
    rules = [r for g in chosen for r in g["rules"]]
    if not rules:
        return "allowed"
    # Longest matching rule for "/" wins (standard robots semantics).
    root_rules = [(len(p), k) for k, p in rules if _rule_applies_to_root(k, p)]
    if root_rules:
        root_rules.sort()
        return "blocked" if root_rules[-1][1] == "disallow" else "allowed"
    if any(k == "disallow" and p not in ("",) for k, p in rules):
        return "partial"
    return "allowed"


def robots_sitemaps(text: str) -> list[str]:
    return [line.split(":", 1)[1].strip()
            for line in text.splitlines()
            if line.strip().lower().startswith("sitemap:")]


# --------------------------------------------------------------------------
# HTML parsing
# --------------------------------------------------------------------------

class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self._in_title = False
        self._skip_depth = 0  # inside script/style
        self.lang = None
        self.meta: dict[str, str] = {}
        self.og: dict[str, str] = {}
        self.canonical = None
        self.h1: list[str] = []
        self.h2_count = 0
        self.h3_count = 0
        self._heading: str | None = None
        self._heading_parts: list[str] = []
        self.jsonld_blocks: list[str] = []
        self._in_jsonld = False
        self._jsonld_parts: list[str] = []
        self.images = 0
        self.images_missing_alt = 0
        self.links: list[str] = []
        self.text_parts: list[str] = []
        self.list_count = 0
        self.table_count = 0
        self.time_elements = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "title":
            self._in_title = True
        elif tag in ("script", "style"):
            self._skip_depth += 1
            if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
                self._in_jsonld = True
                self._jsonld_parts = []
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            content = a.get("content") or ""
            if key.startswith("og:"):
                self.og[key] = content
            elif key:
                self.meta[key] = content
        elif tag == "link":
            if (a.get("rel") or "").lower() == "canonical":
                self.canonical = a.get("href")
        elif tag in ("h1", "h2", "h3"):
            self._heading = tag
            self._heading_parts = []
            if tag == "h2":
                self.h2_count += 1
            elif tag == "h3":
                self.h3_count += 1
        elif tag == "img":
            self.images += 1
            if not (a.get("alt") or "").strip():
                self.images_missing_alt += 1
        elif tag == "a":
            if a.get("href"):
                self.links.append(a["href"])
        elif tag in ("ul", "ol"):
            self.list_count += 1
        elif tag == "table":
            self.table_count += 1
        elif tag == "time":
            self.time_elements += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag in ("script", "style"):
            self._skip_depth = max(0, self._skip_depth - 1)
            if tag == "script" and self._in_jsonld:
                self.jsonld_blocks.append("".join(self._jsonld_parts))
                self._in_jsonld = False
        elif tag in ("h1", "h2", "h3") and self._heading == tag:
            if tag == "h1":
                self.h1.append(" ".join(self._heading_parts).strip())
            self._heading = None

    def handle_data(self, data):
        if self._in_jsonld:
            self._jsonld_parts.append(data)
            return
        if self._in_title:
            self.title_parts.append(data)
        if self._heading:
            self._heading_parts.append(data)
        if self._skip_depth == 0:
            stripped = data.strip()
            if stripped:
                self.text_parts.append(stripped)


def jsonld_types(blocks: list[str]) -> list[str]:
    types: list[str] = []

    def walk(node):
        if isinstance(node, dict):
            t = node.get("@type")
            if isinstance(t, str):
                types.append(t)
            elif isinstance(t, list):
                types.extend(x for x in t if isinstance(x, str))
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for block in blocks:
        try:
            walk(json.loads(block))
        except (ValueError, TypeError):
            continue
    return sorted(set(types))


def parse_html(html: str, url: str) -> dict:
    parser = PageParser()
    try:
        parser.feed(html)
    except Exception:
        pass  # malformed HTML: report whatever was collected
    text = " ".join(parser.text_parts)
    words = len(re.findall(r"\S+", text))
    # CJK text has few spaces; count CJK characters as a word proxy too.
    cjk = len(re.findall(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", text))
    internal, external = [], []
    for href in parser.links:
        absolute = urllib.parse.urljoin(url, href)
        if not absolute.startswith(("http://", "https://")):
            continue
        (internal if same_domain(absolute, url) else external).append(absolute)
    title = " ".join("".join(parser.title_parts).split())
    description = parser.meta.get("description", "").strip()
    return {
        "url": url,
        "title": title,
        "title_length": len(title),
        "meta_description": description,
        "meta_description_length": len(description),
        "h1_count": len(parser.h1),
        "h1_texts": parser.h1[:5],
        "h2_count": parser.h2_count,
        "h3_count": parser.h3_count,
        "canonical": parser.canonical,
        "lang": parser.lang,
        "viewport": bool(parser.meta.get("viewport")),
        "robots_meta": parser.meta.get("robots", ""),
        "og_title": bool(parser.og.get("og:title")),
        "og_description": bool(parser.og.get("og:description")),
        "og_image": bool(parser.og.get("og:image")),
        "jsonld_types": jsonld_types(parser.jsonld_blocks),
        "images": parser.images,
        "images_missing_alt": parser.images_missing_alt,
        "word_count": words,
        "cjk_chars": cjk,
        "effective_words": max(words, cjk // 2),
        "text_bytes": len(text.encode("utf-8", errors="ignore")),
        "html_bytes": len(html.encode("utf-8", errors="ignore")),
        "internal_links": len(internal),
        "external_links": len(external),
        "internal_link_urls": sorted(set(internal)),
        "lists": parser.list_count,
        "tables": parser.table_count,
        "author_signal": bool(parser.meta.get("author")
                              or parser.meta.get("article:author")),
        "date_signal": bool(parser.meta.get("article:published_time")
                            or parser.meta.get("article:modified_time")
                            or parser.time_elements),
    }


# --------------------------------------------------------------------------
# Sitemap / llms.txt
# --------------------------------------------------------------------------

def parse_sitemap(xml_text: str) -> list[str]:
    return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml_text)


def analyse_llms(text: str) -> dict:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return {
        "present": bool(lines),
        "bytes": len(text.encode("utf-8", errors="ignore")),
        "lines": len(lines),
        "has_h1": any(ln.startswith("# ") for ln in lines),
        "has_blockquote_summary": any(ln.startswith(">") for ln in lines),
        "sections": sum(1 for ln in lines if ln.startswith("## ")),
        "links": len(re.findall(r"\[[^\]]+\]\([^)]+\)", text)),
    }


# --------------------------------------------------------------------------
# Scoring — transparent deductions, every point lost is explained
# --------------------------------------------------------------------------

def score_site(site: dict, pages: list[dict]) -> tuple[dict, list[dict]]:
    findings: list[dict] = []
    scores = {c: 100 for c in CATEGORIES}

    def deduct(category, severity, title, evidence, fix, points):
        points = max(0, points)
        scores[category] = max(0, scores[category] - points)
        findings.append({
            "category": category, "severity": severity, "title": title,
            "evidence": evidence, "fix": fix, "deduction": points,
        })

    def note(category, severity, title, evidence, fix):
        findings.append({
            "category": category, "severity": severity, "title": title,
            "evidence": evidence, "fix": fix, "deduction": 0,
        })

    n = max(1, len(pages))
    ok_pages = [p for p in pages if p.get("status") == 200] or pages

    # --- Crawlability & AI access -------------------------------------
    cat = "Crawlability & AI access"
    if not site["https"]:
        deduct(cat, "critical", "Site is not served over HTTPS",
               f"Homepage URL scheme is not https: {site['url']}",
               "Install a TLS certificate and redirect http:// to https://.", 25)
    if not site["robots"]["present"]:
        deduct(cat, "minor", "No robots.txt found",
               "GET /robots.txt did not return 200.",
               "Add a robots.txt that explicitly allows AI search/user bots "
               "and points to your sitemap.", 5)
    for bot, access in site["robots"]["ai_bots"].items():
        role = AI_BOTS[bot]
        if access == "blocked" and role in ("search", "user"):
            deduct(cat, "critical", f"{bot} is blocked in robots.txt",
                   f"robots.txt disallows {bot} ({role} crawler) from /.",
                   f"Allow {bot} if you want to appear in that AI product's "
                   "answers; blocking it removes you from its citations.", 10)
        elif access == "blocked" and role == "training":
            note(cat, "info", f"{bot} (training crawler) is blocked",
                 "This is a policy choice; it does not directly remove you "
                 "from AI search answers.",
                 "Keep blocked if you do not want your content used for "
                 "training; allow if you want maximum model familiarity.")
        elif access == "unspecified" and role in ("search", "user"):
            deduct(cat, "minor", f"{bot} access is unspecified",
                   f"No robots.txt rule mentions {bot} or a wildcard group.",
                   f"Add an explicit Allow group for {bot} so access does "
                   "not depend on defaults.", 2)
    if not site["sitemap"]["present"]:
        deduct(cat, "major", "No sitemap.xml found",
               "GET /sitemap.xml did not return a usable sitemap.",
               "Publish /sitemap.xml listing canonical URLs and reference "
               "it from robots.txt.", 10)
    elif site["sitemap"]["url_count"] == 0:
        deduct(cat, "major", "Sitemap contains no URLs",
               "sitemap.xml returned 200 but no <loc> entries were parsed.",
               "Regenerate the sitemap with absolute canonical URLs.", 10)
    llms = site["llms"]
    if not llms["present"]:
        deduct(cat, "major", "No llms.txt found",
               "GET /llms.txt did not return 200.",
               "Add /llms.txt: H1 site name, one-line blockquote summary, "
               "then sections linking your most important pages.", 10)
    elif not (llms["has_h1"] and llms["links"] >= 3):
        deduct(cat, "minor", "llms.txt exists but is thin",
               f"llms.txt: {llms['lines']} lines, H1={llms['has_h1']}, "
               f"{llms['links']} links.",
               "Give llms.txt an H1, a blockquote summary and curated links "
               "to key pages with short descriptions.", 5)

    # --- On-page SEO ----------------------------------------------------
    cat = "On-page SEO"

    def share(pred):
        return sum(1 for p in ok_pages if pred(p)) / max(1, len(ok_pages))

    checks = [
        (lambda p: not p["title"], "Pages missing a <title>",
         "Add a unique, descriptive title (roughly 30-60 characters).", 20),
        (lambda p: p["title"] and not (15 <= p["title_length"] <= 65),
         "Titles outside the 15-65 character range",
         "Rewrite titles to be descriptive but not truncated in results.", 8),
        (lambda p: not p["meta_description"], "Pages missing meta description",
         "Write a 70-160 character summary per page; AI answers often "
         "reuse it as the snippet.", 15),
        (lambda p: p["meta_description"] and not (50 <= p["meta_description_length"] <= 170),
         "Meta descriptions outside the 50-170 character range",
         "Tighten descriptions to one or two complete sentences.", 6),
        (lambda p: p["h1_count"] == 0, "Pages with no H1",
         "Add exactly one H1 that states the page topic in plain words.", 12),
        (lambda p: p["h1_count"] > 1, "Pages with multiple H1s",
         "Keep one H1; demote the rest to H2.", 6),
        (lambda p: not p["canonical"], "Pages missing canonical link",
         "Add <link rel=\"canonical\"> pointing to the preferred URL.", 8),
        (lambda p: not p["lang"], "Pages missing <html lang>",
         "Set lang (e.g. en, zh-TW, zh-CN) so engines know the language.", 5),
        (lambda p: not (p["og_title"] and p["og_description"] and p["og_image"]),
         "Incomplete Open Graph tags",
         "Add og:title, og:description and og:image for rich previews.", 8),
        (lambda p: "noindex" in (p["robots_meta"] or "").lower(),
         "Pages marked noindex",
         "Remove noindex from pages you want found; keep it only where "
         "intentional.", 15),
    ]
    for pred, title, fix, max_points in checks:
        frac = share(pred)
        if frac > 0:
            bad = [p["url"] for p in ok_pages if pred(p)][:5]
            deduct(cat, "major" if frac >= 0.5 else "minor", title,
                   f"{int(frac * len(ok_pages))}/{len(ok_pages)} audited pages. "
                   f"Examples: {', '.join(bad)}",
                   fix, round(max_points * frac) or 1)

    # --- Structured data & entity --------------------------------------
    cat = "Structured data & entity"
    all_types = sorted({t for p in ok_pages for t in p["jsonld_types"]})
    if not all_types:
        deduct(cat, "critical", "No JSON-LD structured data anywhere",
               "No application/ld+json blocks found on audited pages.",
               "Add Organization/WebSite schema site-wide and Article, "
               "Product or FAQPage schema where relevant.", 30)
    else:
        if not ({"Organization", "LocalBusiness", "Person"} & set(all_types)):
            deduct(cat, "major", "No Organization/Person entity schema",
                   f"Types found: {', '.join(all_types)}.",
                   "Add Organization schema with name, url, logo and sameAs "
                   "profiles so AI systems can resolve who you are.", 12)
        if "WebSite" not in all_types:
            deduct(cat, "minor", "No WebSite schema",
                   f"Types found: {', '.join(all_types)}.",
                   "Add WebSite schema on the homepage.", 5)
        if not ({"FAQPage", "QAPage"} & set(all_types)):
            deduct(cat, "minor", "No FAQ/Q&A schema",
                   "No FAQPage schema on audited pages.",
                   "Where pages answer real questions, mark them up with "
                   "FAQPage schema; Q&A is highly extractable by AI.", 6)
        if not ({"Article", "BlogPosting", "NewsArticle", "Product",
                 "SoftwareApplication", "Service"} & set(all_types)):
            deduct(cat, "minor", "No Article/Product/Service schema",
                   f"Types found: {', '.join(all_types)}.",
                   "Mark up your main content type so engines know what "
                   "each page offers.", 6)
    if not any(p["author_signal"] for p in ok_pages):
        deduct(cat, "minor", "No author signals",
               "No author meta tags found on audited pages.",
               "Add visible bylines plus author schema; named authors "
               "support E-E-A-T and AI citation trust.", 6)
    if not any(p["date_signal"] for p in ok_pages):
        deduct(cat, "minor", "No publish/update date signals",
               "No article:published_time meta or <time> elements found.",
               "Show and mark up publish/update dates; freshness matters "
               "for AI answers.", 6)

    # --- Content extractability ----------------------------------------
    cat = "Content extractability"
    avg_words = sum(p["effective_words"] for p in ok_pages) / max(1, len(ok_pages))
    if avg_words < 150:
        deduct(cat, "major", "Very little extractable text per page",
               f"Average effective word count: {avg_words:.0f}.",
               "Add substantive, self-contained explanatory text; AI "
               "answers quote pages that state facts plainly.", 20)
    elif avg_words < 300:
        deduct(cat, "minor", "Thin text content per page",
               f"Average effective word count: {avg_words:.0f}.",
               "Expand key pages with definitions, steps and specifics "
               "an AI can lift verbatim.", 10)
    ratios = [p["text_bytes"] / p["html_bytes"] for p in ok_pages if p["html_bytes"]]
    if ratios and sum(ratios) / len(ratios) < 0.05:
        deduct(cat, "minor", "Low text-to-HTML ratio",
               f"Average text/HTML ratio: {sum(ratios)/len(ratios):.1%}.",
               "Heavy markup with little text (often JS-rendered shells) "
               "is hard for crawlers; server-render main content.", 10)
    total_imgs = sum(p["images"] for p in ok_pages)
    missing_alt = sum(p["images_missing_alt"] for p in ok_pages)
    if total_imgs and missing_alt / total_imgs > 0.3:
        deduct(cat, "minor", "Many images missing alt text",
               f"{missing_alt}/{total_imgs} images have empty alt.",
               "Write descriptive alt text; it is the only way AI systems "
               "'see' your images.", round(10 * missing_alt / total_imgs))
    if share(lambda p: p["h2_count"] == 0) >= 0.5 and avg_words >= 300:
        deduct(cat, "minor", "Long pages without H2 structure",
               "Most audited pages have no H2 headings.",
               "Break content into H2 sections with question-style "
               "headings; structure aids extraction and citation.", 8)
    if not any(p["lists"] or p["tables"] for p in ok_pages):
        deduct(cat, "minor", "No lists or tables found",
               "Audited pages contain no <ul>/<ol>/<table>.",
               "Use lists/tables for steps, specs and comparisons — "
               "AI answers preferentially extract structured facts.", 6)

    # --- Technical basics ----------------------------------------------
    cat = "Technical basics"
    errors = [p for p in pages if p.get("status") != 200]
    if errors:
        deduct(cat, "major", "Audited URLs returning non-200",
               "; ".join(f"{p['url']} -> {p.get('status') or p.get('error')}"
                         for p in errors[:5]),
               "Fix or redirect broken URLs; remove them from the sitemap.",
               min(25, 8 * len(errors)))
    slow = [p for p in ok_pages if (p.get("elapsed_ms") or 0) > 2500]
    if slow:
        deduct(cat, "minor", "Slow page responses (>2.5s)",
               "; ".join(f"{p['url']} {p['elapsed_ms']}ms" for p in slow[:5]),
               "Speed up server response; slow pages get crawled less "
               "and cited less.", min(12, 4 * len(slow)))
    if share(lambda p: not p["viewport"]) > 0:
        deduct(cat, "minor", "Pages missing viewport meta",
               "Some audited pages lack <meta name=\"viewport\">.",
               "Add viewport meta for mobile rendering.", 6)
    if share(lambda p: p["internal_links"] == 0) >= 0.5:
        deduct(cat, "major", "Weak internal linking",
               "Most audited pages link to no other page on the site.",
               "Link related pages together with descriptive anchor text "
               "so crawlers and AI can map your topic coverage.", 12)

    weights = {"Crawlability & AI access": 0.30, "On-page SEO": 0.25,
               "Structured data & entity": 0.20,
               "Content extractability": 0.15, "Technical basics": 0.10}
    overall = round(sum(scores[c] * weights[c] for c in CATEGORIES))
    severity_rank = {"critical": 0, "major": 1, "minor": 2, "info": 3}
    findings.sort(key=lambda f: (severity_rank[f["severity"]], -f["deduction"]))
    return {"overall": overall, "categories": scores, "weights": weights}, findings


# --------------------------------------------------------------------------
# Crawl orchestration
# --------------------------------------------------------------------------

def audit(start_url: str, max_pages: int = 10, timeout: float = 15.0) -> dict:
    start_url = normalize_url(start_url)
    origin = origin_of(start_url)

    home = fetch(start_url, timeout)
    # If https fails outright, try http once so the report can still say so.
    if home["status"] is None and start_url.startswith("https://"):
        fallback = fetch("http://" + start_url[len("https://"):], timeout)
        if fallback["status"] is not None:
            home, start_url, origin = fallback, fallback["url"], origin_of(fallback["url"])

    robots_resp = fetch(origin + "/robots.txt", timeout)
    robots_text = robots_resp["text"] if robots_resp["status"] == 200 else ""
    groups = parse_robots(robots_text) if robots_text else []

    sitemap_urls: list[str] = []
    sitemap_resp = fetch(origin + "/sitemap.xml", timeout)
    if sitemap_resp["status"] == 200:
        locs = parse_sitemap(sitemap_resp["text"])
        child_maps = [u for u in locs if u.endswith(".xml")][:3]
        sitemap_urls = [u for u in locs if not u.endswith(".xml")]
        for child in child_maps:
            child_resp = fetch(child, timeout)
            if child_resp["status"] == 200:
                sitemap_urls.extend(parse_sitemap(child_resp["text"]))
    for extra in robots_sitemaps(robots_text):
        if not sitemap_urls and extra.endswith(".xml"):
            resp = fetch(extra, timeout)
            if resp["status"] == 200:
                sitemap_urls = [u for u in parse_sitemap(resp["text"])
                                if not u.endswith(".xml")]

    llms_resp = fetch(origin + "/llms.txt", timeout)
    llms = analyse_llms(llms_resp["text"] if llms_resp["status"] == 200 else "")

    # Page selection: homepage first, then sitemap, then internal links.
    queue: list[str] = []
    seen: set[str] = set()

    def enqueue(url: str):
        clean = urllib.parse.urldefrag(url)[0]
        if clean and clean not in seen and same_domain(clean, start_url):
            seen.add(clean)
            queue.append(clean)

    enqueue(home["final_url"] or start_url)
    for u in sitemap_urls:
        enqueue(u)

    pages: list[dict] = []
    home_parsed = parse_html(home["text"], home["final_url"] or start_url)
    pages.append({**home_parsed, "status": home["status"],
                  "elapsed_ms": home["elapsed_ms"], "error": home["error"]})
    for link in home_parsed["internal_link_urls"]:
        enqueue(link)

    for url in queue[1:]:
        if len(pages) >= max_pages:
            break
        resp = fetch(url, timeout)
        if "html" not in (resp["content_type"] or "html").lower() and resp["status"] == 200:
            continue
        parsed = parse_html(resp["text"], resp["final_url"] or url)
        pages.append({**parsed, "status": resp["status"],
                      "elapsed_ms": resp["elapsed_ms"], "error": resp["error"]})

    site = {
        "url": start_url,
        "origin": origin,
        "https": (home["final_url"] or start_url).startswith("https://"),
        "homepage_status": home["status"],
        "robots": {
            "present": robots_resp["status"] == 200,
            "ai_bots": {bot: bot_access(groups, bot) for bot in AI_BOTS},
        },
        "sitemap": {"present": sitemap_resp["status"] == 200,
                    "url_count": len(sitemap_urls),
                    "sample_urls": sitemap_urls[:10]},
        "llms": llms,
        "pages_audited": len(pages),
    }
    scores, findings = score_site(site, pages)
    for p in pages:
        p.pop("internal_link_urls", None)
    return {
        "tool": "AI Visibility Audit", "version": VERSION,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "site": site, "scores": scores, "findings": findings, "pages": pages,
        "limits": [
            "Checks public HTML/robots/sitemap/llms.txt only; no ranking, "
            "traffic or keyword data is measured or implied.",
            "JavaScript-rendered content may be under-counted.",
            "Scores are a transparent heuristic, not a search-engine metric.",
        ],
    }


# --------------------------------------------------------------------------
# Markdown report
# --------------------------------------------------------------------------

def render_markdown(report: dict) -> str:
    site, scores = report["site"], report["scores"]
    lines = [
        f"# AI Visibility Audit — {site['origin']}",
        "",
        f"Generated {report['generated_at']} · Pages audited: "
        f"{site['pages_audited']} · Tool v{report['version']}",
        "",
        f"## Overall score: {scores['overall']}/100",
        "",
        "> Scope: this overall score measures technical AI-visibility "
        "readiness of the audited pages (crawler access, on-page SEO, "
        "structured data, content extractability signals, technical "
        "health). It is not a content-quality grade, a brand-entity "
        "completeness score, or a ranking/citation measurement, so it "
        "can differ from the content extractability score and the "
        "entity check on the same site.",
        "",
        "| Category | Score | Weight |",
        "|---|---|---|",
    ]
    for cat in CATEGORIES:
        lines.append(f"| {cat} | {scores['categories'][cat]}/100 | "
                     f"{int(scores['weights'][cat] * 100)}% |")
    lines += ["", "## AI crawler access (robots.txt)", "",
              "| Crawler | Role | Access |", "|---|---|---|"]
    for bot, access in site["robots"]["ai_bots"].items():
        lines.append(f"| {bot} | {AI_BOTS[bot]} | {access} |")
    lines += ["",
              f"- robots.txt: {'present' if site['robots']['present'] else 'missing'}",
              f"- sitemap.xml: {'present' if site['sitemap']['present'] else 'missing'}"
              f" ({site['sitemap']['url_count']} URLs)",
              f"- llms.txt: {'present' if site['llms']['present'] else 'missing'}"
              f" ({site['llms']['links']} links, {site['llms']['sections']} sections)",
              "", "## Findings (most severe first)", ""]
    if not report["findings"]:
        lines.append("No issues found by the automated checks.")
    for f in report["findings"]:
        lines += [f"### [{f['severity'].upper()}] {f['title']} "
                  f"(-{f['deduction']} pts, {f['category']})",
                  f"- Evidence: {f['evidence']}",
                  f"- Fix: {f['fix']}", ""]
    lines += ["## Audited pages", "",
              "| URL | Status | Title | Words | JSON-LD types |",
              "|---|---|---|---|---|"]
    for p in report["pages"]:
        title = (p["title"] or "(none)").replace("|", "/")[:60]
        lines.append(f"| {p['url']} | {p.get('status')} | {title} | "
                     f"{p['effective_words']} | "
                     f"{', '.join(p['jsonld_types']) or '-'} |")
    lines += ["", "## Limits", ""] + [f"- {x}" for x in report["limits"]]
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Audit a website's SEO + GEO (AI-search) visibility. "
                    "Stdlib only, no API key.")
    ap.add_argument("url", help="Site URL to check, e.g. https://YOUR-SITE-URL (replace YOUR-SITE-URL with the site you want to check)")
    ap.add_argument("--max-pages", type=int, default=10,
                    help="Max same-domain pages to audit (default 10)")
    ap.add_argument("--out", help="Write JSON report to this path")
    ap.add_argument("--md", help="Write Markdown report to this path")
    ap.add_argument("--timeout", type=float, default=15.0,
                    help="Per-request timeout in seconds (default 15)")
    args = ap.parse_args(argv)

    report = audit(args.url, max_pages=max(1, args.max_pages),
                   timeout=args.timeout)
    if report["site"]["homepage_status"] is None:
        print(f"WARNING: homepage could not be fetched "
              f"({report['pages'][0].get('error')}). "
              "Report reflects that failure.", file=sys.stderr)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
    md = render_markdown(report)
    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(md)
    if not args.out and not args.md:
        print(md)
    else:
        print(f"Overall {report['scores']['overall']}/100 · "
              f"{len(report['findings'])} findings · "
              f"{report['site']['pages_audited']} pages audited")
        if args.out:
            print(f"JSON: {args.out}")
        if args.md:
            print(f"Markdown: {args.md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
