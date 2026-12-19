# Schema Types Reference

Supported types for `scripts/generate_schema.py`, their required and
recommended fields, and config examples. "Required" = the script
errors without it. "Recommended" = the script warns; search engines
look for these fields for rich-result eligibility. Field names follow
Schema.org. Extra Schema.org fields in the config pass through
untouched, so advanced properties remain available.

## Config format

One JSON object, or a list of objects. Each object names a supported
`@type` plus its fields:

```json
{"@type": "Organization", "name": "Acme Studio", "url": "https://YOUR-SITE-URL"}
```

The wrapper form `{"type": "Organization", "data": {"name": "..."}}`
is also accepted. Multiple objects are emitted as one `@graph`
document. Placeholder values (`TODO`, `TBD`, lorem ipsum…) are
stripped with a warning. Ratings, reviews and prices are **never**
generated unless present in your config — and then only publish them
if they are real and verifiable.

All example businesses below are fictional and labeled as examples;
replace every value with real, confirmed data.

## Fields per type

| Type | Required | Recommended | Notes |
| --- | --- | --- | --- |
| Organization | `name` | `url`, `logo`, `sameAs` | Also: `description`, `email`, `telephone`, `address`, `foundingDate`. `sameAs` = official profile URLs (LinkedIn, Facebook…). |
| WebSite | `name`, `url` | `description` | `searchUrlTemplate` with a `{query}` placeholder adds a `SearchAction`; `publisher` accepts a name or object. |
| WebPage | `name` | `url`, `description`, `inLanguage` | `isPartOf` accepts a name or object (built as WebSite). |
| Article | `headline` (`name` accepted as alias) | `author`, `datePublished`, `image`, `publisher`, `description` | `author` string → Person; list → multiple authors. `url` becomes `mainEntityOfPage`. Dates in ISO 8601 (`2026-01-15`). |
| FAQPage | `mainEntity` (non-empty) | — | Items as `{"question": ..., "answer": ...}` (schema-style `name`/`acceptedAnswer.text` also accepted). Q&A must match visible page content. |
| Product | `name` | `description`, `image`, `offers` | `offers` is emitted **only** when both `price` and `priceCurrency` are supplied. `brand` string → Brand. `availability`: `InStock` / `OutOfStock` / full schema.org URL, only if true. |
| BreadcrumbList | `items` (non-empty) | — | Items as `{"name": ..., "url": ...}`; positions are assigned 1..n in order. Last item may omit `url`. |
| LocalBusiness | `name` | `address`, `telephone`, `openingHours`, `url` | `address` string → PostalAddress `streetAddress`, or pass a full address object. `geo`: `{"latitude": ..., "longitude": ...}`. `openingHours`: e.g. `"Mo-Fr 09:00-18:00"`. `priceRange`: e.g. `"$$"`. |

## Config examples

### Organization + WebSite (site-wide)

```json
[
  {"@type": "Organization",
   "name": "Acme Studio (fictional example)",
   "url": "https://YOUR-SITE-URL",
   "logo": "https://YOUR-SITE-URL/logo.png",
   "sameAs": ["https://www.linkedin.com/company/acme-example"],
   "email": "hello@your-domain.example"},
  {"@type": "WebSite",
   "name": "Acme Studio",
   "url": "https://YOUR-SITE-URL",
   "description": "Booking websites for small clinics.",
   "searchUrlTemplate": "https://YOUR-SITE-URL/search?q={query}"}
]
```

### Article

```json
{"@type": "Article",
 "headline": "How online booking reduces no-shows",
 "description": "What 120 clinics learned after adding LINE reminders.",
 "image": "https://YOUR-SITE-URL/images/booking.jpg",
 "author": "Jane Chen",
 "publisher": {"@type": "Organization", "name": "Acme Studio",
               "logo": {"@type": "ImageObject",
                        "url": "https://YOUR-SITE-URL/logo.png"}},
 "datePublished": "2026-01-15",
 "url": "https://YOUR-SITE-URL/blog/booking-no-shows"}
```

### FAQPage

```json
{"@type": "FAQPage",
 "mainEntity": [
   {"question": "How long does a website take?",
    "answer": "Most clinic sites launch in four to six weeks."},
   {"question": "Do you offer maintenance?",
    "answer": "Yes — monthly updates, backups and security checks."}
 ]}
```

### Product (offers only with real price + currency)

```json
{"@type": "Product",
 "name": "Clinic Booking Package",
 "description": "Website with online appointment booking and reminders.",
 "image": "https://YOUR-SITE-URL/images/package.jpg",
 "brand": "Acme Studio",
 "price": 48000,
 "priceCurrency": "TWD",
 "availability": "InStock",
 "url": "https://YOUR-SITE-URL/pricing"}
```

Omit `price`/`priceCurrency` entirely if the price is not public or
not fixed — the script will warn and leave `offers` out rather than
invent one.

### BreadcrumbList

```json
{"@type": "BreadcrumbList",
 "items": [
   {"name": "Home", "url": "https://YOUR-SITE-URL/"},
   {"name": "Services", "url": "https://YOUR-SITE-URL/services"},
   {"name": "Booking websites", "url": "https://YOUR-SITE-URL/services/booking"}
 ]}
```

### LocalBusiness

```json
{"@type": "LocalBusiness",
 "name": "Acme Studio (fictional example)",
 "url": "https://YOUR-SITE-URL",
 "telephone": "+886-2-0000-0000",
 "priceRange": "$$",
 "address": {"streetAddress": "1 Example Road",
             "addressLocality": "Taipei",
             "postalCode": "100",
             "addressCountry": "TW"},
 "geo": {"latitude": 25.033, "longitude": 121.565},
 "openingHours": ["Mo-Fr 09:00-18:00"]}
```

## Validation

The script validates structure (required fields, placeholders,
price/currency pairing). It does not check Google's rich-result rules.
Before deploying, run the snippet or live URL through Google's Rich
Results Test (<https://search.google.com/test/rich-results>) and/or
the Schema.org validator (<https://validator.schema.org/>) — external
tools you run in your browser.
