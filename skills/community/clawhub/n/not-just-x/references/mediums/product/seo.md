# SEO titles, meta descriptions and search copy

Use when: SEO titles, meta descriptions, URL slugs, search snippets, heading outlines, internal link text and local search copy.

A search result is read out of context, often cut off at the end. Write for the person scanning results, not for a crawler: say what the page has, use the words a reader would type, and keep every product fact exact.

## Specific checks
- Title tag: lead with the page's specific promise and include the main phrase once. Around 50 to 60 characters is a useful target because engines often cut longer titles; put the brand at the end only if it fits. One page, one title; no pipe-separated keyword lists.
- Meta description: one or two plain sentences of about 140 to 160 characters that say what the reader gets and give one concrete fact from the page (price, count, date, place, compatibility). It is a pitch for the page, not a place to repeat the title word for word. Write real sentences, not five short fragments with a full stop after each; join related facts with commas or "and" so one sentence carries the price, hours or location without sounding like a list.
- Keep every fact exact: product and brand names, prices, currencies, sizes, dates, hours, stock status, versions, licence names, locations, review counts and star averages only when the source gives them. Do not invent a rating, award, customer count, delivery promise, guarantee or "limited time" offer. Use `[fill in: delivery time]` when the missing fact matters.
- Use search terms a reader would actually type, once in the title, description or H1 and naturally in the first paragraph. No keyword stuffing, hidden text, doorway pages that repeat one page for every district, or trending words that do not fit the page.
- Headings: one H1 that names the page, then H2/H3 in reading order. Make headings specific ("Pour-over beans roasted in Bandung") rather than generic ("Why choose us?", "Our features"). Do not repeat near-identical headings.
- URL slugs: lowercase, hyphen-separated and short, built from the page name without dates, tracking parameters or stopwords. Never invent or silently change an existing URL, canonical link or redirect; keep the links and paths already in the source exact.
- Internal links: anchor text names the destination ("see the 750 ml bottle price"), not "click here" or "learn more" repeated on every line. Link only to URLs present in the source or supplied by the user; do not invent paths.
- Local or service pages: keep the business name, address, map area, phone, hours and service list exactly as supplied, and use the same spelling everywhere. Do not add a location, certification or review the source does not have.
- Category and product variants: say what makes this page different from its siblings; do not fill every category with the same "wide range of high-quality products at competitive prices" copy.
- Image alt text and image SEO follow [alt-text.md](../ux/alt-text.md); hero and landing-page copy follow [landing.md](landing.md).
- Do not promise a ranking, traffic number or search-volume figure, and do not invent keyword research numbers. Say what the page is; rankings are not facts the copy can promise.
- With Node, `node scripts/seo.mjs page.html` checks an HTML page's title, meta description and H1 for missing or long fields, keyword stuffing, ranking claims and stock phrases (`--json`, `--redact`, `--fail`). It reports suggestions from the HTML alone; confirm any award or ranking claim with the page owner.

## Avoid
- "Best coffee shop in Bandung | No.1 Coffee | Order Now!", "Look no further!", "Your one-stop shop", "Elevate your brand", "Unlock your potential", "Game-changer", "In today's digital world".
- Keyword strings ("coffee, best coffee, coffee shop Bandung, coffee near me") and the same title with one word swapped across every location.
- Fake urgency ("limited time only", "last chance"), unverified "#1", "award-winning", "100% guaranteed" or invented five-star reviews.
- "Click here", "learn more" and "read more" as every internal-link label.
- Promising a position on a search page or adding search-volume numbers that the notes do not contain.

## Examples

**Shop page, English**

> Before: Title "Best Coffee Shop in Bandung | Kenari Coffee | No.1 Coffee". Description "Looking for the best coffee in Bandung? Look no further! Kenari Coffee serves single-origin beans roasted in Bandung, pour-over from Rp32,000, open 08.00-17.00 at Jalan Braga 14. Order now!"
>
> After: Title "Kenari Coffee: pour-over from Rp32,000 in Bandung". Description "Single-origin beans roasted in Bandung. Pour-over from Rp32,000, open 08.00-17.00 at Jalan Braga 14."

**Service page, Indonesian**

> Before: Title "Jasa Servis AC Terbaik di Bekasi | No.1 | Hubungi Kami Sekarang!". Description "Butuh jasa servis AC? Klik di sini! Cuci AC mulai Rp75.000 per unit, minimal 2 unit gratis ongkos datang, buka Senin sampai Sabtu."
>
> After: Title "Servis AC di Bekasi, cuci AC mulai Rp75.000". Description "Cuci AC mulai Rp75.000 per unit, minimal 2 unit gratis ongkos datang. Buka Senin sampai Sabtu. [isi: jam operasional dan nomor telepon]"

**Category copy, English**

> Before: "Our wide range of high-quality 500 ml and 1 litre stainless steel water bottles with replaceable lids at competitive prices, starting at $24. Shop the best deals today!"
>
> After: "Stainless steel water bottles in 500 ml and 1 litre sizes, with replaceable lids. Prices start at $24."

## Second pass for this medium
- Does the title say what this page specifically offers, with the main phrase once and no keyword list?
- Does the description add a concrete fact and a reason to open the page, within about 140 to 160 characters?
- Are every name, price, unit, date, hour, place and count from the notes exact, with no invented rating, review, award, delivery or urgency?
- Are headings specific and in order, with one clear H1?
- Are slugs, canonical links, internal link targets and anchor text exact and descriptive, with no invented URLs?
- Does any sentence promise a ranking or quote a search volume the source never gave?
