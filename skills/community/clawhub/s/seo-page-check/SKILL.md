---
name: seo-page-check
description: Check the SEO basics of one web page from the command line, with 16 points from status code, redirects and noindex to title, canonical, structured data, robots.txt and sitemap. Use when somebody asks why a page is not in Google, wants an SEO check of a URL, or wants to verify a page after a release or a redesign.
license: MIT
compatibility: Needs Python 3.8 or newer and internet access. No packages.
metadata:
  author: Enis Azemi
  homepage: https://enisazemi.me/tools/website-check/
  version: "1.0.0"
---

# SEO check of one page

The script reads one page the way a crawler first gets it, without JavaScript, and prints 16 points as PASS, WARN or FAIL.

## Steps

1. Ask for the full address of the page if it is missing. Check the page that matters, not automatically the homepage.
2. Run the script:

   ```bash
   python3 scripts/page_check.py https://example.com/page/
   ```

   Add `--json` when you want to work with the result.
3. Read the FAIL lines first, in this order:
   1. Status, Indexing allowed, robots.txt: the page cannot show up in Google.
   2. Canonical that names another page: Google is told to show that page instead.
   3. Title, H1, meta description: how the page is understood and shown.
   4. Everything else.
4. Open the page or its source for every FAIL and WARN before you call it a problem. A canonical to another page or a noindex can be intended.
5. Answer with a short list: what is wrong, where it is, the exact change, and how to check it afterwards. Leave out what passed unless somebody asks.

## How to read the result

- The lengths for title (15 to 60 characters) and meta description (70 to 160) are rules of thumb. Google has no fixed limit and cuts by width.
- Response time is measured from this computer. It says little about visitors in another country.
- WARN at structured data only means that there is no JSON-LD. Many good pages have none.
- A page that builds its content with JavaScript can fail here and still be fine in Google. Say so, and check the rendered page.
- A 403 or 503 can be a protection against bots. Open the page in a browser before you report it.

## What it cannot show

The script does not know whether the page is in the index, for which searches it ranks, or whether the text is good. For the index, use URL Inspection in Google Search Console.

The same check without a terminal: [free SEO check for one page](https://enisazemi.me/tools/website-check/)
