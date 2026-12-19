#!/usr/bin/env python3
"""Generate Schema.org JSON-LD structured data.

Two modes:

  1. --config FILE.json   Build JSON-LD from a config file you control.
  2. --from-url URL       Scrape title/meta/Open Graph/canonical/lang and
                          draft a WebSite + WebPage + Organization skeleton
                          with TODO placeholders for you to fill in.

Config format (one object, or a list of objects). Each object names a
supported "@type" plus its fields, using Schema.org field names:

    {"@type": "Organization", "name": "Acme Studio",
     "url": "https://YOUR-SITE-URL", "logo": "https://YOUR-SITE-URL/logo.png",
     "sameAs": ["https://www.linkedin.com/company/acme"]}

    [{"@type": "FAQPage", "mainEntity": [
        {"question": "Do you ship abroad?", "answer": "Yes, worldwide."}]},
     {"@type": "BreadcrumbList", "items": [
        {"name": "Home", "url": "https://YOUR-SITE-URL/"},
        {"name": "Pricing", "url": "https://YOUR-SITE-URL/pricing"}]}]

(The wrapper form {"type": "...", "data": {...}} is also accepted.)

Supported types: Organization, WebSite, WebPage, Article, FAQPage,
Product, BreadcrumbList, LocalBusiness.

Honesty rules built in:
  - Nothing is invented. No aggregateRating, review, or price is ever
    generated unless YOU supplied it in the config (and then you get a
    warning to double-check it is real and verifiable).
  - Product offers are emitted only when both price and currency are
    supplied.
  - Placeholder values (TODO, TBD, lorem ipsum...) are stripped from
    config output and reported as warnings.
  - Missing required fields are errors (exit code 1, no output);
    missing recommended fields are warnings on stderr.

Output is a <script type="application/ld+json"> block by default;
--raw prints pure JSON. Python 3 standard library only.

Usage:
    python3 generate_schema.py --config schema.json --out schema.html
    python3 generate_schema.py --from-url https://YOUR-SITE-URL
    py -3 generate_schema.py --config schema.json --raw     (Windows)

Always validate the result before deploying, e.g. with Google's Rich
Results Test or the Schema.org validator (external tools you run in
your browser; this script does not contact them).
"""

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

USER_AGENT = "Mozilla/5.0 (compatible; schema-generator/1.0)"
SUPPORTED_TYPES = (
    "Organization", "WebSite", "WebPage", "Article",
    "FAQPage", "Product", "BreadcrumbList", "LocalBusiness",
)

# Required = schema is meaningless without it (error).
# Recommended = search engines look for it (warning only).
REQUIRED = {
    "Organization": ["name"],
    "WebSite": ["name", "url"],
    "WebPage": ["name"],
    "Article": ["headline"],
    "FAQPage": ["mainEntity"],
    "Product": ["name"],
    "BreadcrumbList": ["itemListElement"],
    "LocalBusiness": ["name"],
}
RECOMMENDED = {
    "Organization": ["url", "logo", "sameAs"],
    "WebSite": ["description"],
    "WebPage": ["url", "description", "inLanguage"],
    "Article": ["author", "datePublished", "image", "publisher", "description"],
    "FAQPage": [],
    "Product": ["description", "image", "offers"],
    "BreadcrumbList": [],
    "LocalBusiness": ["address", "telephone", "openingHours", "url"],
}

PLACEHOLDER_RE = re.compile(r"\b(todo|tbd|fixme|lorem ipsum|placeholder)\b", re.IGNORECASE)


def is_placeholder(value):
    return isinstance(value, str) and bool(PLACEHOLDER_RE.search(value))


# --------------------------------------------------------------------------
# Fetching + scraping (for --from-url)
# --------------------------------------------------------------------------

class FetchResult:
    def __init__(self, status, body=b"", url="", content_type="", error=""):
        self.status = status
        self.body = body
        self.url = url
        self.content_type = content_type
        self.error = error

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
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return FetchResult(response.status, response.read(),
                               response.geturl(),
                               response.headers.get("Content-Type", ""))
    except urllib.error.HTTPError as exc:
        return FetchResult(exc.code, url=url, error=f"HTTP {exc.code}")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return FetchResult(None, url=url,
                           error=str(getattr(exc, "reason", exc)))


def normalize_url(url):
    url = url.strip()
    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = "https://" + url
    return url


def clean_text(text):
    if not text:
        return ""
    return re.sub(r"\s+", " ", html.unescape(str(text))).strip()


class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.lang = ""
        self.canonical = ""
        self.meta = {}
        self._in_title = False
        self._title_parts = []

    def handle_starttag(self, tag, attrs):
        attr = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html" and attr.get("lang"):
            self.lang = attr["lang"].strip()
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = (attr.get("name") or attr.get("property") or "").strip().lower()
            content = attr.get("content", "").strip()
            if key and content and key not in self.meta:
                self.meta[key] = content
        elif tag == "link" and attr.get("rel", "").lower() == "canonical":
            self.canonical = attr.get("href", "").strip()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
            self.title = clean_text("".join(self._title_parts))

    def handle_data(self, data):
        if self._in_title:
            self._title_parts.append(data)


def extract_page_info(html_text):
    """Scrape the fields --from-url needs from raw HTML."""
    parser = _PageParser()
    try:
        parser.feed(html_text or "")
    except Exception:
        pass
    meta = parser.meta
    return {
        "title": parser.title or clean_text(meta.get("og:title", "")),
        "description": clean_text(meta.get("description", "")
                                  or meta.get("og:description", "")),
        "og_site_name": clean_text(meta.get("og:site_name", "")),
        "og_image": clean_text(meta.get("og:image", "")),
        "canonical": parser.canonical,
        "lang": parser.lang,
    }


# --------------------------------------------------------------------------
# Builders: config dict -> schema dict. Each returns (schema, warnings).
# Builders never invent data: a field appears only if the config had it.
# --------------------------------------------------------------------------

def _person_or_org(value, default_type):
    if isinstance(value, str):
        return {"@type": default_type, "name": value}
    if isinstance(value, dict):
        result = {"@type": value.get("@type", default_type)}
        result.update({k: v for k, v in value.items() if k != "@type"})
        return result
    return value


def _postal_address(value):
    if isinstance(value, str):
        return {"@type": "PostalAddress", "streetAddress": value}
    if isinstance(value, dict):
        result = {"@type": value.get("@type", "PostalAddress")}
        result.update({k: v for k, v in value.items() if k != "@type"})
        return result
    return value


def _passthrough(data, schema, handled):
    """Copy any extra config fields through untouched (advanced use)."""
    for key, value in data.items():
        if key not in handled and key not in ("@type", "type", "data"):
            schema[key] = value
    return schema


def build_organization(data):
    schema = {"@type": "Organization"}
    for field in ("name", "url", "logo", "description", "email",
                  "telephone", "sameAs", "foundingDate", "slogan"):
        if data.get(field):
            schema[field] = data[field]
    if data.get("address"):
        schema["address"] = _postal_address(data["address"])
    handled = {"name", "url", "logo", "description", "email", "telephone",
               "sameAs", "foundingDate", "slogan", "address"}
    return _passthrough(data, schema, handled), []


def build_website(data):
    schema = {"@type": "WebSite"}
    for field in ("name", "url", "description", "inLanguage"):
        if data.get(field):
            schema[field] = data[field]
    warnings = []
    template = data.get("searchUrlTemplate")
    if template:
        if "{query}" in str(template):
            schema["potentialAction"] = {
                "@type": "SearchAction",
                "target": {"@type": "EntryPoint", "urlTemplate": template},
                "query-input": "required name=query",
            }
        else:
            warnings.append("WebSite: searchUrlTemplate has no {query} "
                            "placeholder; SearchAction omitted.")
    if data.get("publisher"):
        schema["publisher"] = _person_or_org(data["publisher"], "Organization")
    handled = {"name", "url", "description", "inLanguage",
               "searchUrlTemplate", "publisher"}
    return _passthrough(data, schema, handled), warnings


def build_webpage(data):
    schema = {"@type": "WebPage"}
    for field in ("name", "url", "description", "inLanguage",
                  "datePublished", "dateModified"):
        if data.get(field):
            schema[field] = data[field]
    if data.get("isPartOf"):
        schema["isPartOf"] = _person_or_org(data["isPartOf"], "WebSite")
    if data.get("primaryImageOfPage"):
        schema["primaryImageOfPage"] = data["primaryImageOfPage"]
    handled = {"name", "url", "description", "inLanguage", "datePublished",
               "dateModified", "isPartOf", "primaryImageOfPage"}
    return _passthrough(data, schema, handled), []


def build_article(data):
    schema = {"@type": "Article"}
    # Accept "name" as a friendly alias for headline.
    headline = data.get("headline") or data.get("name")
    if headline:
        schema["headline"] = headline
    for field in ("description", "image", "datePublished", "dateModified",
                  "inLanguage", "articleSection"):
        if data.get(field):
            schema[field] = data[field]
    if data.get("author"):
        authors = data["author"] if isinstance(data["author"], list) else [data["author"]]
        built = [_person_or_org(a, "Person") for a in authors]
        schema["author"] = built[0] if len(built) == 1 else built
    if data.get("publisher"):
        schema["publisher"] = _person_or_org(data["publisher"], "Organization")
    if data.get("url"):
        schema["mainEntityOfPage"] = {"@type": "WebPage", "@id": data["url"]}
    handled = {"headline", "name", "description", "image", "datePublished",
               "dateModified", "inLanguage", "articleSection", "author",
               "publisher", "url"}
    return _passthrough(data, schema, handled), []


def build_faqpage(data):
    warnings = []
    raw_items = data.get("mainEntity") or data.get("questions") or data.get("faq") or []
    entities = []
    if isinstance(raw_items, list):
        for index, item in enumerate(raw_items, start=1):
            if not isinstance(item, dict):
                warnings.append(f"FAQPage: item {index} is not an object; skipped.")
                continue
            question = item.get("question") or item.get("name")
            answer = item.get("answer")
            if answer is None and isinstance(item.get("acceptedAnswer"), dict):
                answer = item["acceptedAnswer"].get("text")
            if not question or not answer:
                warnings.append(f"FAQPage: item {index} lacks a question or "
                                "answer; skipped.")
                continue
            entities.append({
                "@type": "Question",
                "name": question,
                "acceptedAnswer": {"@type": "Answer", "text": answer},
            })
    schema = {"@type": "FAQPage"}
    if entities:
        schema["mainEntity"] = entities
    handled = {"mainEntity", "questions", "faq"}
    return _passthrough(data, schema, handled), warnings


def build_product(data):
    warnings = []
    schema = {"@type": "Product"}
    for field in ("name", "description", "image", "sku", "gtin13", "mpn",
                  "category"):
        if data.get(field):
            schema[field] = data[field]
    if data.get("brand"):
        schema["brand"] = _person_or_org(data["brand"], "Brand")

    # Offers only when the user supplied BOTH price and currency.
    # Never invent a price.
    offers_in = data.get("offers") if isinstance(data.get("offers"), dict) else {}
    price = data.get("price", offers_in.get("price"))
    currency = data.get("priceCurrency", offers_in.get("priceCurrency"))
    if price is not None and currency:
        offer = {"@type": "Offer", "price": price, "priceCurrency": currency}
        url = data.get("url") or offers_in.get("url")
        if url:
            offer["url"] = url
        availability = data.get("availability") or offers_in.get("availability")
        if availability:
            availability = str(availability)
            if not availability.startswith("http"):
                availability = "https://schema.org/" + availability
            offer["availability"] = availability
        schema["offers"] = offer
    elif price is not None or currency:
        warnings.append("Product: price and priceCurrency must both be "
                        "supplied; offers omitted (prices are never invented).")
    handled = {"name", "description", "image", "sku", "gtin13", "mpn",
               "category", "brand", "offers", "price", "priceCurrency",
               "availability", "url"}
    return _passthrough(data, schema, handled), warnings


def build_breadcrumb(data):
    warnings = []
    raw_items = data.get("items") or data.get("itemListElement") or []
    elements = []
    if isinstance(raw_items, list):
        for index, item in enumerate(raw_items, start=1):
            if not isinstance(item, dict):
                warnings.append(f"BreadcrumbList: item {index} is not an "
                                "object; skipped.")
                continue
            name = item.get("name")
            url = item.get("url") or item.get("item")
            if isinstance(url, dict):  # schema-style {"@id": ...}
                url = url.get("@id")
            if not name:
                warnings.append(f"BreadcrumbList: item {index} has no name; skipped.")
                continue
            element = {"@type": "ListItem", "position": len(elements) + 1,
                       "name": name}
            if url:
                element["item"] = url
            elements.append(element)
    schema = {"@type": "BreadcrumbList"}
    if elements:
        schema["itemListElement"] = elements
    handled = {"items", "itemListElement"}
    return _passthrough(data, schema, handled), warnings


def build_local_business(data):
    schema = {"@type": "LocalBusiness"}
    for field in ("name", "url", "description", "image", "telephone",
                  "email", "priceRange", "openingHours", "sameAs"):
        if data.get(field):
            schema[field] = data[field]
    if data.get("address"):
        schema["address"] = _postal_address(data["address"])
    geo = data.get("geo")
    if isinstance(geo, dict) and geo.get("latitude") is not None \
            and geo.get("longitude") is not None:
        schema["geo"] = {"@type": "GeoCoordinates",
                         "latitude": geo["latitude"],
                         "longitude": geo["longitude"]}
    handled = {"name", "url", "description", "image", "telephone", "email",
               "priceRange", "openingHours", "sameAs", "address", "geo"}
    return _passthrough(data, schema, handled), []


BUILDERS = {
    "Organization": build_organization,
    "WebSite": build_website,
    "WebPage": build_webpage,
    "Article": build_article,
    "FAQPage": build_faqpage,
    "Product": build_product,
    "BreadcrumbList": build_breadcrumb,
    "LocalBusiness": build_local_business,
}


# --------------------------------------------------------------------------
# Placeholder stripping + validation
# --------------------------------------------------------------------------

def strip_placeholders(value, path, warnings):
    """Remove TODO-style placeholder values; record a warning per field."""
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if is_placeholder(item):
                warnings.append(f"{path}.{key}: placeholder value removed "
                                f"({item!r}) — fill in real data.")
                continue
            value = strip_placeholders(item, f"{path}.{key}", warnings)
            if value == [] or value == {}:
                continue  # field held only placeholders; drop it entirely
            cleaned[key] = value
        return cleaned
    if isinstance(value, list):
        cleaned = []
        for index, item in enumerate(value):
            if is_placeholder(item):
                warnings.append(f"{path}[{index}]: placeholder value removed "
                                f"({item!r}) — fill in real data.")
                continue
            cleaned.append(strip_placeholders(item, f"{path}[{index}]", warnings))
        return cleaned
    return value


def find_placeholders(value, path, warnings):
    """Flag (but keep) placeholders — used for --from-url drafts."""
    if is_placeholder(value):
        warnings.append(f"{path}: placeholder to fill in ({value!r}).")
    elif isinstance(value, dict):
        for key, item in value.items():
            if is_placeholder(item):
                warnings.append(f"{path}.{key}: placeholder to fill in ({item!r}).")
            else:
                find_placeholders(item, f"{path}.{key}", warnings)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            find_placeholders(item, f"{path}[{index}]", warnings)


def validate_schema(schema):
    """Return (errors, warnings) for one built schema object."""
    errors, warnings = [], []
    type_name = schema.get("@type", "?")
    for field in REQUIRED.get(type_name, []):
        value = schema.get(field)
        if value is None or value == "" or value == []:
            errors.append(f"{type_name}: missing required field '{field}'.")
    for field in RECOMMENDED.get(type_name, []):
        if not schema.get(field):
            warnings.append(f"{type_name}: recommended field '{field}' is "
                            "missing (search engines look for it).")
    # Honesty checks: user-supplied ratings/reviews pass through, but
    # must be real. We never generate them ourselves.
    if "aggregateRating" in schema or "review" in schema:
        warnings.append(f"{type_name}: aggregateRating/review came from your "
                        "config. Only publish ratings and reviews that are "
                        "real and verifiable — fake ones can get rich "
                        "results removed and violate search-engine policy.")
    return errors, warnings


def normalize_config_entry(entry):
    """Accept {"@type": ..., ...fields} or {"type": ..., "data": {...}}.

    Returns (type_name, data_dict) or (None, error_message).
    """
    if not isinstance(entry, dict):
        return None, "config entries must be JSON objects"
    if entry.get("@type"):
        return entry["@type"], {k: v for k, v in entry.items() if k != "@type"}
    if entry.get("type") and isinstance(entry.get("data"), dict):
        return entry["type"], dict(entry["data"])
    return None, ('each config object needs "@type" plus fields, '
                  'or {"type": ..., "data": {...}}')


def build_from_config(config):
    """Config (object or list) -> (schemas, errors, warnings)."""
    entries = config if isinstance(config, list) else [config]
    if not entries:
        return [], ["config is empty"], []
    schemas, errors, warnings = [], [], []
    for entry in entries:
        type_name, data = normalize_config_entry(entry)
        if type_name is None:
            errors.append(data)
            continue
        if type_name not in BUILDERS:
            errors.append(f"unsupported @type {type_name!r}. Supported: "
                          + ", ".join(SUPPORTED_TYPES))
            continue
        schema, build_warnings = BUILDERS[type_name](data)
        warnings.extend(build_warnings)
        schema = strip_placeholders(schema, type_name, warnings)
        schema_errors, schema_warnings = validate_schema(schema)
        errors.extend(schema_errors)
        warnings.extend(schema_warnings)
        schemas.append(schema)
    return schemas, errors, warnings


# --------------------------------------------------------------------------
# --from-url draft
# --------------------------------------------------------------------------

def draft_from_page(info, page_url):
    """Build a WebSite + WebPage + Organization skeleton from scraped data.

    Unknown values become TODO placeholders (kept, and flagged by the
    caller) so the user sees exactly what still needs real data.
    """
    parts = urllib.parse.urlsplit(page_url)
    origin = f"{parts.scheme}://{parts.netloc}"
    canonical = info.get("canonical") or page_url
    if canonical.startswith("/"):
        canonical = origin + canonical
    site_name = info.get("og_site_name") or info.get("title") \
        or "TODO: your site name"
    org_name = info.get("og_site_name") or "TODO: your organization name"

    organization = {
        "@type": "Organization",
        "@id": origin + "/#organization",
        "name": org_name,
        "url": origin + "/",
        "logo": "TODO: https://your-site.example/logo.png",
        "sameAs": ["TODO: https://www.linkedin.com/company/your-company"],
    }
    website = {
        "@type": "WebSite",
        "@id": origin + "/#website",
        "name": site_name,
        "url": origin + "/",
        "publisher": {"@id": origin + "/#organization"},
    }
    if info.get("description"):
        website["description"] = info["description"]
    if info.get("lang"):
        website["inLanguage"] = info["lang"]

    webpage = {
        "@type": "WebPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": info.get("title") or "TODO: page title",
        "isPartOf": {"@id": origin + "/#website"},
    }
    if info.get("description"):
        webpage["description"] = info["description"]
    if info.get("lang"):
        webpage["inLanguage"] = info["lang"]
    if info.get("og_image"):
        webpage["primaryImageOfPage"] = info["og_image"]

    return [organization, website, webpage]


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def to_jsonld(schemas):
    """One schema -> object with @context; several -> @graph document."""
    if len(schemas) == 1:
        document = {"@context": "https://schema.org"}
        document.update(schemas[0])
        return document
    return {"@context": "https://schema.org", "@graph": schemas}


def render_output(schemas, raw=False):
    json_text = json.dumps(to_jsonld(schemas), indent=2, ensure_ascii=False)
    if raw:
        return json_text + "\n"
    # Prevent a stray "</script>" inside a string from breaking the page.
    json_text = json_text.replace("</", "<\\/")
    return '<script type="application/ld+json">\n' + json_text + "\n</script>\n"


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate Schema.org JSON-LD structured data. "
                    "Standard library only; nothing is invented — no "
                    "ratings, reviews or prices unless you supply them.",
        epilog='Config format: a JSON object or list of objects, each '
               '{"@type": "Organization", "name": "...", ...} '
               '(or {"type": "...", "data": {...}}). Supported types: '
               + ", ".join(SUPPORTED_TYPES)
               + ". Windows: py -3 generate_schema.py ...",
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--config", metavar="FILE.json",
                        help="JSON config file (object or list of objects)")
    source.add_argument("--from-url", metavar="URL",
                        help="Draft a WebSite+WebPage+Organization skeleton "
                             "from a live page, with TODO placeholders")
    parser.add_argument("--raw", action="store_true",
                        help="Output pure JSON instead of a "
                             "<script type=\"application/ld+json\"> block")
    parser.add_argument("--out", metavar="FILE",
                        help="Write to FILE instead of stdout")
    parser.add_argument("--timeout", type=float, default=15,
                        help="Timeout in seconds for --from-url (default: 15)")
    args = parser.parse_args(argv)

    errors, warnings = [], []
    if args.config:
        try:
            with open(args.config, "r", encoding="utf-8") as handle:
                config = json.load(handle)
        except OSError as exc:
            print(f"Error: cannot read config file: {exc}", file=sys.stderr)
            return 1
        except json.JSONDecodeError as exc:
            print(f"Error: config is not valid JSON: {exc}", file=sys.stderr)
            return 1
        schemas, errors, warnings = build_from_config(config)
    else:
        url = normalize_url(args.from_url)
        result = fetch(url, timeout=args.timeout)
        if not result.ok:
            detail = result.error or f"HTTP {result.status}"
            print(f"Error: could not fetch {url} ({detail}). "
                  "Check the URL and your connection, then retry.",
                  file=sys.stderr)
            return 1
        info = extract_page_info(result.text)
        schemas = draft_from_page(info, result.url or url)
        for schema in schemas:
            find_placeholders(schema, schema["@type"], warnings)
            _, schema_warnings = validate_schema(schema)
            warnings.extend(schema_warnings)
        warnings.append("Draft only: replace every TODO with real data, "
                        "delete fields that do not apply, then validate "
                        "before deploying.")

    for warning in warnings:
        print(f"Warning: {warning}", file=sys.stderr)
    if errors:
        for error in errors:
            print(f"Error: {error}", file=sys.stderr)
        print("No output written. Fix the errors above and re-run.",
              file=sys.stderr)
        return 1

    output = render_output(schemas, raw=args.raw)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(output)
        print(f"Wrote {args.out} — validate it (Google Rich Results Test / "
              "Schema.org validator) before deploying.", file=sys.stderr)
    else:
        sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
