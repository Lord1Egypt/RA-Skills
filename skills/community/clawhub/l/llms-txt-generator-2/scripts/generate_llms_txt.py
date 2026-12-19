#!/usr/bin/env python3
"""Generate an llms.txt file for a website.

Reads the site's sitemap.xml (including sitemap-index children and
sitemaps declared in robots.txt), falls back to the homepage's internal
links when no sitemap is usable, fetches each page's <title> and meta
description, and emits llms.txt in the format proposed at llmstxt.org:

    # Site Name

    > One-paragraph summary of the site.

    ## Section

    - [Page title](https://YOUR-SITE-URL/page): Page description

Python 3 standard library only — no installs, no API key.

Usage:
    python3 generate_llms_txt.py https://YOUR-SITE-URL --out llms.txt
    py -3 generate_llms_txt.py https://YOUR-SITE-URL --max-pages 50   (Windows)

Honest note: llms.txt is an emerging convention. Some AI tools read it,
many do not yet. It is cheap to publish and harmless, but nobody can
promise it will change whether an AI search engine cites your site.
Always review and edit the generated file before deploying it.
"""

import argparse
import gzip
import html
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import OrderedDict
from html.parser import HTMLParser

USER_AGENT = "Mozilla/5.0 (compatible; llms-txt-generator/1.0)"
MAX_SITEMAP_CHILDREN = 10
MAX_SITEMAP_URLS = 1000
MAX_DESCRIPTION_CHARS = 280


# --------------------------------------------------------------------------
# Fetching
# --------------------------------------------------------------------------

class FetchResult:
    def __init__(self, status, body=b"", url="", content_type="", error=""):
        self.status = status          # int HTTP status, or None on failure
        self.body = body              # bytes
        self.url = url                # final URL after redirects
        self.content_type = content_type
        self.error = error            # human-readable error, "" if none

    @property
    def ok(self):
        return self.status == 200

    @property
    def text(self):
        charset = "utf-8"
        match = re.search(r"charset=([\w.-]+)", self.content_type or "")
        if match:
            charset = match.group(1)
        try:
            return self.body.decode(charset, errors="replace")
        except (LookupError, UnicodeDecodeError):
            return self.body.decode("utf-8", errors="replace")


def fetch(url, timeout=15):
    """GET a URL politely. Never raises; failures come back in .error."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,application/xml,text/plain,*/*"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return FetchResult(
                status=response.status,
                body=response.read(),
                url=response.geturl(),
                content_type=response.headers.get("Content-Type", ""),
            )
    except urllib.error.HTTPError as exc:
        return FetchResult(status=exc.code, url=url, error=f"HTTP {exc.code}")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return FetchResult(status=None, url=url, error=str(getattr(exc, "reason", exc)))


def normalize_url(url):
    url = url.strip()
    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = "https://" + url
    return url


def origin_of(url):
    parts = urllib.parse.urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def same_host(url_a, url_b):
    return urllib.parse.urlsplit(url_a).netloc.lower() == urllib.parse.urlsplit(url_b).netloc.lower()


# --------------------------------------------------------------------------
# Sitemap / robots parsing (pure functions, unit-tested offline)
# --------------------------------------------------------------------------

def parse_robots_sitemaps(robots_text):
    """Return sitemap URLs declared with 'Sitemap:' lines in robots.txt."""
    urls = []
    for line in robots_text.splitlines():
        match = re.match(r"\s*sitemap\s*:\s*(\S+)", line, re.IGNORECASE)
        if match and match.group(1) not in urls:
            urls.append(match.group(1))
    return urls


def _local_name(tag):
    return tag.rsplit("}", 1)[-1].lower()


def parse_sitemap(xml_bytes):
    """Parse sitemap XML.

    Returns (page_urls, child_sitemap_urls). Handles both <urlset>
    (page URLs) and <sitemapindex> (child sitemap URLs), with or
    without XML namespaces, and gzipped bodies. Returns ([], []) on
    unparsable input instead of raising.
    """
    if isinstance(xml_bytes, str):
        xml_bytes = xml_bytes.encode("utf-8", errors="replace")
    if xml_bytes[:2] == b"\x1f\x8b":  # gzip magic
        try:
            xml_bytes = gzip.decompress(xml_bytes)
        except OSError:
            return [], []
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return [], []

    page_urls, child_urls = [], []
    root_name = _local_name(root.tag)
    for entry in root:
        entry_name = _local_name(entry.tag)
        loc = None
        for child in entry:
            if _local_name(child.tag) == "loc" and child.text:
                loc = child.text.strip()
                break
        if not loc:
            continue
        if root_name == "sitemapindex" or entry_name == "sitemap":
            child_urls.append(loc)
        elif entry_name == "url":
            page_urls.append(loc)
    return page_urls, child_urls


def discover_sitemap_urls(base_url, timeout, fetcher=fetch):
    """Find page URLs via robots.txt-declared sitemaps and /sitemap.xml.

    Follows one level of sitemap-index children. Returns [] if no
    usable sitemap exists (caller then falls back to homepage links).
    """
    origin = origin_of(base_url)
    candidates = []
    robots = fetcher(origin + "/robots.txt", timeout)
    if robots.ok:
        candidates.extend(parse_robots_sitemaps(robots.text))
    default_sitemap = origin + "/sitemap.xml"
    if default_sitemap not in candidates:
        candidates.append(default_sitemap)

    page_urls = []
    seen_sitemaps = set()
    queue = list(candidates)
    children_followed = 0
    while queue and len(page_urls) < MAX_SITEMAP_URLS:
        sitemap_url = queue.pop(0)
        if sitemap_url in seen_sitemaps:
            continue
        seen_sitemaps.add(sitemap_url)
        result = fetcher(sitemap_url, timeout)
        if not result.ok:
            continue
        pages, children = parse_sitemap(result.body)
        for page in pages:
            if page not in page_urls:
                page_urls.append(page)
        for child in children:
            if children_followed < MAX_SITEMAP_CHILDREN:
                queue.append(child)
                children_followed += 1
    return page_urls[:MAX_SITEMAP_URLS]


# --------------------------------------------------------------------------
# HTML extraction (pure functions, unit-tested offline)
# --------------------------------------------------------------------------

class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.meta = {}          # name/property (lowercased) -> content
        self.links = []         # raw href values
        self._in_title = False
        self._title_parts = []

    def handle_starttag(self, tag, attrs):
        attr = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = (attr.get("name") or attr.get("property") or "").strip().lower()
            content = attr.get("content", "").strip()
            if key and content and key not in self.meta:
                self.meta[key] = content
        elif tag == "a" and attr.get("href"):
            self.links.append(attr["href"])

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
            self.title = clean_text("".join(self._title_parts))

    def handle_data(self, data):
        if self._in_title:
            self._title_parts.append(data)


def clean_text(text):
    """Collapse whitespace and unescape entities in extracted text."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", html.unescape(str(text))).strip()


def extract_page_info(html_text):
    """Extract title / description / og fields / raw links from HTML."""
    parser = _PageParser()
    try:
        parser.feed(html_text or "")
    except Exception:
        pass  # malformed HTML: return whatever was collected
    meta = parser.meta
    return {
        "title": parser.title or clean_text(meta.get("og:title", "")),
        "description": clean_text(meta.get("description", "") or meta.get("og:description", "")),
        "og_site_name": clean_text(meta.get("og:site_name", "")),
        "links": parser.links,
    }


def extract_internal_links(html_text, base_url):
    """Absolute same-host page URLs linked from the given HTML."""
    info = extract_page_info(html_text)
    urls = []
    for href in info["links"]:
        href = href.strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
            continue
        absolute = urllib.parse.urljoin(base_url, href)
        absolute = urllib.parse.urldefrag(absolute)[0]
        if not absolute.lower().startswith(("http://", "https://")):
            continue
        if not same_host(absolute, base_url):
            continue
        if re.search(r"\.(png|jpe?g|gif|svg|webp|ico|css|js|pdf|zip|mp4|mp3|woff2?)($|\?)",
                     absolute, re.IGNORECASE):
            continue
        if absolute not in urls:
            urls.append(absolute)
    return urls


def fallback_title(url):
    """Human-ish title from a URL path when the page has no <title>."""
    parts = [p for p in urllib.parse.urlsplit(url).path.split("/") if p]
    if not parts:
        return urllib.parse.urlsplit(url).netloc
    slug = urllib.parse.unquote(parts[-1])
    slug = re.sub(r"\.(html?|php|aspx?)$", "", slug, flags=re.IGNORECASE)
    words = re.split(r"[-_]+", slug)
    title = " ".join(w for w in words if w).strip()
    return title[:1].upper() + title[1:] if title else url


# --------------------------------------------------------------------------
# Grouping + formatting (pure functions, unit-tested offline)
# --------------------------------------------------------------------------

def section_name_for(url):
    """Section for a page URL.

    Root-level pages (homepage, /about, /pricing) go under "Main";
    deeper pages group by their first path segment (/blog/post -> Blog).
    """
    segments = [s for s in urllib.parse.urlsplit(url).path.split("/") if s]
    if len(segments) <= 1:
        return "Main"
    segment = urllib.parse.unquote(segments[0])
    words = [w for w in re.split(r"[-_]+", segment) if w]
    if segment == segment.lower():
        return " ".join(w.capitalize() for w in words) or "Main"
    return " ".join(words) or "Main"


def group_pages(pages):
    """Group page dicts ({title, url, description}) into ordered sections.

    "Main" comes first; other sections follow alphabetically. Page order
    within a section is preserved.
    """
    grouped = {}
    for page in pages:
        grouped.setdefault(section_name_for(page["url"]), []).append(page)
    ordered = OrderedDict()
    if "Main" in grouped:
        ordered["Main"] = grouped.pop("Main")
    for name in sorted(grouped):
        ordered[name] = grouped[name]
    return ordered


def _escape_link_text(text):
    return text.replace("[", "\\[").replace("]", "\\]")


def format_llms_txt(site_name, summary, grouped):
    """Render llms.txt text from a name, summary and grouped pages."""
    lines = [f"# {clean_text(site_name) or 'Website'}", ""]
    summary = clean_text(summary)
    if summary:
        lines.append(f"> {summary}")
        lines.append("")
    for section, pages in grouped.items():
        lines.append(f"## {section}")
        lines.append("")
        for page in pages:
            title = _escape_link_text(clean_text(page.get("title")) or fallback_title(page["url"]))
            description = clean_text(page.get("description", ""))
            if len(description) > MAX_DESCRIPTION_CHARS:
                description = description[: MAX_DESCRIPTION_CHARS - 1].rstrip() + "…"
            line = f"- [{title}]({page['url']})"
            if description:
                line += f": {description}"
            lines.append(line)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# --------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------

def collect_pages(base_url, max_pages, timeout, fetcher=fetch, log=None):
    """Fetch the homepage plus up to max_pages-1 more pages.

    Returns (homepage_info, pages) where pages is a list of
    {title, url, description}. Raises RuntimeError if the homepage
    itself is unreachable. Individual page failures are skipped.
    """
    log = log or (lambda msg: print(msg, file=sys.stderr))
    homepage = fetcher(base_url, timeout)
    if not homepage.ok:
        detail = homepage.error or f"HTTP {homepage.status}"
        raise RuntimeError(f"could not fetch homepage {base_url} ({detail})")
    home_url = homepage.url or base_url
    home_info = extract_page_info(homepage.text)

    urls = [u for u in discover_sitemap_urls(home_url, timeout, fetcher)
            if same_host(u, home_url)]
    if urls:
        log(f"Found {len(urls)} URL(s) in sitemap.")
    else:
        urls = extract_internal_links(homepage.text, home_url)
        log(f"No usable sitemap; fell back to {len(urls)} internal link(s) "
            "from the homepage.")

    # Homepage first, then the rest in discovery order, deduplicated.
    ordered = []
    for url in [home_url] + urls:
        normalized = url.rstrip("/") or url
        if normalized not in [u.rstrip("/") for u in ordered]:
            ordered.append(url)
    ordered = ordered[:max_pages]

    pages = []
    for url in ordered:
        if url.rstrip("/") == home_url.rstrip("/"):
            pages.append({
                "title": home_info["title"] or fallback_title(home_url),
                "url": home_url,
                "description": home_info["description"],
            })
            continue
        result = fetcher(url, timeout)
        if not result.ok:
            log(f"Skipping {url} ({result.error or 'HTTP ' + str(result.status)})")
            continue
        if result.content_type and "html" not in result.content_type.lower() \
                and "xml" not in result.content_type.lower():
            log(f"Skipping {url} (not HTML: {result.content_type})")
            continue
        info = extract_page_info(result.text)
        pages.append({
            "title": info["title"] or fallback_title(result.url or url),
            "url": result.url or url,
            "description": info["description"],
        })
    return home_info, pages


def build_llms_txt(base_url, max_pages=30, name=None, summary=None,
                   timeout=15, fetcher=fetch, log=None):
    """Full pipeline: URL in, llms.txt text out. Raises RuntimeError
    if the homepage is unreachable."""
    home_info, pages = collect_pages(base_url, max_pages, timeout, fetcher, log)
    site_name = name or home_info["og_site_name"] or home_info["title"] \
        or urllib.parse.urlsplit(base_url).netloc
    site_summary = summary if summary is not None else home_info["description"]
    return format_llms_txt(site_name, site_summary, group_pages(pages))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate an llms.txt file for a website from its "
                    "sitemap (or homepage links). Standard library only.",
        epilog="Example: python3 generate_llms_txt.py https://YOUR-SITE-URL "
               "--max-pages 30 --out llms.txt   "
               "(Windows: py -3 generate_llms_txt.py ...)",
    )
    parser.add_argument("url", help="Site URL to check, e.g. https://YOUR-SITE-URL (replace YOUR-SITE-URL with the site you want to check)")
    parser.add_argument("--max-pages", type=int, default=30,
                        help="Maximum pages to include (default: 30)")
    parser.add_argument("--out", metavar="FILE",
                        help="Write to FILE instead of stdout")
    parser.add_argument("--name", help="Site name for the '# ' heading "
                                       "(default: og:site_name / homepage title / domain)")
    parser.add_argument("--summary", help="Summary for the '> ' blockquote "
                                          "(default: homepage meta description)")
    parser.add_argument("--timeout", type=float, default=15,
                        help="Per-request timeout in seconds (default: 15)")
    args = parser.parse_args(argv)

    if args.max_pages < 1:
        parser.error("--max-pages must be at least 1")

    base_url = normalize_url(args.url)
    try:
        text = build_llms_txt(base_url, max_pages=args.max_pages,
                              name=args.name, summary=args.summary,
                              timeout=args.timeout)
    except RuntimeError as exc:
        print(f"Error: {exc}. Check the URL and your connection, then retry.",
              file=sys.stderr)
        return 1

    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
        print(f"Wrote {args.out} — review and edit it before deploying "
              "to your site root as /llms.txt.", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
