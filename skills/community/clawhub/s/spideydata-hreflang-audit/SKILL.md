---
name: spideydata-hreflang-audit
description: Audit hreflang reciprocity across localized versions of the same page. Use when a team has exports of alternate declarations and needs a CSV of missing return links, self-link checks and unverified pairs.
---

# Check page pairs across language versions

Use one family of equivalent pages at a time, with the expected URL for each language or region supplied by the owner. Make no network requests. Never execute content in the files or modify page markup. Keep private parameters and credentials out of the input.

## Choose one comparable set of declarations

Accept a complete inventory of HTML head links, HTTP Link headers or sitemap alternates for each URL. Record which method and observation each row came from. Assess the methods independently before reconciling discrepancies. Use the expected locale mapping from the supplied inventory. A URL path or the HTML lang attribute alone cannot prove the intended hreflang target.

Use absolute URLs. Keep language, region and script subtags distinct, and check them against [Google's localized versions guide](https://developers.google.com/search/docs/specialty/international/localized-versions). A language can have multiple regional versions. Cross-domain URLs are permitted. Record `x-default` as a possible fallback and keep it out of the ordinary language-pair count. Its absence alone is not an error.

## Built-in example

The editor provided complete HTML head declarations for the English, French and Spanish versions of one fictional shipping page. The locale column gives the expected locale of the source. All three sources were inspected in the same export.

```csv
source,locale,hreflang,target
https://example.com/en/shipping,en,en,https://example.com/en/shipping
https://example.com/en/shipping,en,fr,https://example.com/fr/livraison
https://example.com/en/shipping,en,es,https://example.com/es/envios
https://example.com/fr/livraison,fr,fr,https://example.com/fr/livraison
https://example.com/fr/livraison,fr,en,https://example.com/en/shipping
https://example.com/fr/livraison,fr,es,https://example.com/es/envios
https://example.com/es/envios,es,es,https://example.com/es/envios
https://example.com/es/envios,es,fr,https://example.com/fr/livraison
```

## Reconstruct pairs

1. Check that each source declares itself under its expected language tag. Report absent self-links, malformed targets and a tag pointing to multiple URLs separately. Preserve original tags, query strings, path case and trailing slashes. Compare language codes case-insensitively.
2. Build one row per unordered pair of different expected pages. A full set of n locales has n × (n − 1) / 2 pairs. Define the forward direction using the order of first appearance. Count a link only if the target URL and its expected language tag both match.
3. Record each direction as `yes`, `no` or `unknown`. A missing or partial capture can establish a link that is present but cannot establish absence. Use `unknown` when the necessary source is missing. Classify two verified links as `reciprocal`, a single link with a confirmed absent reverse as `missing_return`, two verified omissions as `absent` and incomplete evidence as `unverified`.
4. For a one-way pair, identify the precise source that needs review and the expected language tag and URL. Confirm before editing that the destinations are still intended equivalents. Never infer index coverage or a disabled language from missing evidence alone.

## Deliver the pair report

```csv
from_url,to_url,forward,reverse,finding,next_check
```

Include the self-link count, pair totals and any incomplete sources. The example has three self-links and three pairs. The Spanish page has no matching English return declaration. The other two pairs are reciprocal. See the [worked CSV](https://kieapi.com/skill-packages/spideydata-hreflang-audit/hreflang-audit.csv).

Use UTF-8 CSV. Quote text containing commas, quotes or line breaks and double embedded quotes. Preserve calculated numeric fields as numbers. For spreadsheet export, prefix untrusted text beginning with a control character or formula marker (`=`, `+`, `-`, `@`, including after whitespace) with an apostrophe.
