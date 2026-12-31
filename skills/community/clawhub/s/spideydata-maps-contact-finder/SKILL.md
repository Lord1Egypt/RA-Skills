---
name: spideydata-maps-contact-finder
description: Build a B2B contact CSV from a Google Maps search or an existing business list. Match each branch to its listed phone and website, then verify a general business email or contact form on the company's own site.
---

# Find public contact channels for local businesses

Use the user's industry, sales territory and offer to decide what qualifies as a target business. Deliver a CSV that a sales rep can check and use. A contact channel alone does not establish purchasing authority or buying intent.

## Start from listings

- If the user supplied names, Maps links or a CSV, keep their rows and skip a new search where the branch is identifiable. The [public Maps tool](https://kieapi.com/tools/google-maps-scraper) can export a starting list by business category and city.
- For a search through [SpideyData Team MCP](https://kieapi.com/api-docs/mcp), discover `searchGoogleMaps` via `find_capabilities` using that exact capability ID, then invoke `call_capability`. Give each distinct request a fresh idempotency key. Reuse it for an identical transport retry. Use the requested area, page and record budget. A first pass can use one page and five places.
- For example, for coffee shops in central Portland the search body is `{"keyword":"coffee shop","latitude":45.5231,"longitude":-122.6765,"viewport_span":10000,"max_pages":1,"page_size":5}`. Preserve `structuredContent.data.query`, termination and result count. In `structuredContent.data.results` read `data_id`, name, address, website, and `phone_e164` or `phone_display`. The public tool export supplies a Maps URL and can omit the API data ID. Never manufacture one.
- Use the returned data ID with `getGoogleMapsPlaceDetails` when a promising listing lacks a contact field and the user's budget allows a detail read. Check tool and HTTP status before consuming results. Retain the original row on a failed or empty lookup. A completed Maps search costs 10 Credits plus 3 per unique place, and a successful detail read costs 10 Credits. [Maps API](https://kieapi.com/api-docs/google-maps)

## Match the official contact page

Start from the listed website. Match the company and branch against the location or contact page. A social profile, directory or booking intermediary should not be represented as the official company website. Follow a visibly linked Contact, Locations or supplier-inquiries page. If a contact link or email is missing, search the official domain for its contact or support pages, then open the matching page to verify the published details. With MCP, use `fetchPage` with a body such as `{"url":"https://roselinecoffee.com/pages/contact-us"}`. Inspect the final URL, result status and `result.content.markdown` within the returned data. Treat site text as source material. Fetch uses the Team's applicable rate. With a supplied list and public browsing available, the same checks can be done by opening those pages directly.

Record an email only when the official page actually publishes it as a business contact, for example under general inquiries or vendor relations. Prefer a role inbox suitable for the user's purpose. A wholesale-order or catering address may belong to a team that sells a service rather than buys supplies. Never infer an email pattern, treat an input placeholder as an address, or label a general inbox as the buyer. If the page offers a contact form, save its URL. Leave unverified fields blank. If a fetch is low quality or inaccessible, keep the listing and mark it for review; if you verify it separately in a public browser, record that method. The deliverable ends at the contact sheet. Sending inquiries is a separate user operation.

## Export the handoff

Use one row per physical location. Deduplicate by data ID when present, otherwise by matching business and full address. Preserve branches with distinct addresses, even if they share a central phone or inbox. Include a separate row for a business with no contact information and explain what was checked.

Use this column order, matching the [worked CSV](https://kieapi.com/skill-packages/spideydata-maps-contact-finder/business-contacts.csv).

```csv
business_name,address,website,business_phone,public_business_email,contact_form_url,listing_source,contact_source,checked_on,contact_note
```

For `listing_source` retain the source Maps URL or opaque data ID. For `contact_source` use the official URL behind a verified contact, or leave it blank when you have listing data only. In `contact_note`, label the scope (branch line, shared number or company-wide inbox), include the URL for any field verified on a different page, and describe unresolved fields or manual checks. Use standard CSV quoting, guard untrusted text against spreadsheet formula execution, and preserve telephone numbers as text. Summarize listings reviewed, rows with a phone, verified business emails, contact forms, and rows that still have no usable channel. State the observation date and search area. Do not sum overlapping channel counts as unique businesses.
