---
name: backlink-check
description: Check whether backlinks are still live, followed and on pages open to Google. Takes one page or a CSV of pages and writes a CSV with status, anchor text, rel value and noindex. Use when somebody wants to verify placed links, build a link building report, find lost links, or check what an agency or publisher delivered.
license: MIT
compatibility: Needs Python 3.8 or newer and internet access. No packages.
metadata:
  author: Enis Azemi
  homepage: https://enisazemi.me/articles/why-i-did-not-disavow-1863-spam-domains/
  version: "1.0.0"
---

# Check a list of backlinks

The script opens each page once, looks for links to your domain (subdomains included) and writes one line per page.

## Steps

1. You need two things: the domain that should be linked, and the pages that should link to it. A file can hold one address per line, or be a CSV export with a column named `url`, `page`, `source` or `Referring page URL`.
2. Run the script:

   ```bash
   python3 scripts/link_check.py example.com links.csv > result.csv
   ```

   It waits one second between two pages. Keep that for long lists. For a single page, give the address instead of the file.
3. Sum up the column `result`:

   | Result | Meaning |
   |---|---|
   | live, followed | The link is there, without nofollow, ugc or sponsored |
   | live, not followed | The link is there, but the link or the whole page is marked |
   | link not found | The page loads, the link is not in the HTML |
   | page gone | 404 or 410 |
   | could not check | The website refused the request or did not answer |

4. Open every page with "link not found" and "could not check" by hand before you call the link lost. Some websites add links with JavaScript, and some answer scripts with 403.
5. Look at the column `indexable`. A followed link on a noindex page is close to worthless.

## Report

For a client, show: number of links that should be live, number that are live and followed, the lost ones with page and date, and what happens next for each. Do not delete lost links from the list, mark them.

- Paid links should carry `sponsored` or `nofollow`. Google counts links that are bought for rankings as spam: https://developers.google.com/search/docs/essentials/spam-policies#link-spam
- A nofollow link is not a mistake. It can bring visitors.
- Do not use this list to disavow links. When that makes sense and when not: [why I did not disavow 1,863 spam domains](https://enisazemi.me/articles/why-i-did-not-disavow-1863-spam-domains/)
