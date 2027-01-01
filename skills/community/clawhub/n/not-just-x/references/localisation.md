# Localisation and locale adaptation

Localisation adapts a text for another market, language or locale. It is not only translation: dates, numbers, currency, units, addresses, examples, legal wording, layout and images may all need to change while the facts stay traceable to the source. Use it when the user asks to adapt copy for a country, language or market; a request for a literal translation stays a translation task.

## Read first

- **Target locale.** Language and country together: English for the UK, US or Australia; Indonesian for Indonesia; French for France, Belgium or Canada; Chinese for mainland China, Taiwan or Hong Kong. One language is not one market, and currency, date, spelling, units and register can differ inside it.
- **What stays fixed.** Brand and product names, API and code names, SKUs, legal entity names, existing prices, URLs, canonical links and quotes. Ask before changing any of them.
- **What the user supplies.** Conversion rates, local phone and address, tax or shipping terms, translated legal text, and any approved local claims. If they are not in the source or request, mark `[fill in: local phone number]` instead of inventing them.

## Facts first

- Keep every number, price, date, name, address, postcode, phone number, quote, citation, SKU and link traceable to the source. Change only its locale format when the value is identical: `USD 24.50` becomes `USD 24,50` for Indonesian readers, and `Rp245.000` becomes `IDR 245,000` in English copy, but neither amount is converted into another currency.
- Do not convert currency or units without a rate or factor supplied by the user. If the user supplies one, state it and the rounding ("12 in, about 30 cm at 2.54 cm per inch"), and never round silently or mix the old and new unit by accident.
- Keep ambiguous dates visible as a question, not a guess. `3/4/2026` is 3 April in one locale and 4 March in another: ask or write `[confirm: 3 April or 4 March 2026?]` instead of choosing. Once the date is clear, keep the same day and change the format or month name only.
- Do not invent a local address, office, map pin, phone number, tax ID, bank account, certification (halal, BPOM, CE, FDA), award, customer, review, holiday or delivery promise. Do not add import duty, customs or warranty terms that the source does not state.
- Keep legal, tax, privacy, returns, shipping and warranty wording supplied or confirmed by someone who knows that market. Never copy a source-market clause into another market as if it applied; mark `[fill in: local returns policy]` and flag it for review.

## Locale conventions

| Detail | What to adapt | What stays exact |
|---|---|---|
| Numbers | Decimal and thousands marks by locale: `1,250.5` in English, `1.250,5` in Indonesian, and locale-appropriate punctuation elsewhere | The value, currency code, unit and precision |
| Currency | Code or symbol the target market reads without ambiguity (`USD`, `IDR`, `Rp`, `€`), with local spacing and separators | Amount, currency and any supplied conversion rate; never convert without a rate |
| Dates and times | Month name or agreed numeric order, 24-hour clock where the locale expects it, weekday and time-zone label | The same day, time, duration and deadline; ask when a numeric date is ambiguous |
| Units and sizes | Metric or imperial as the market expects, with a supplied factor and rounding note; keep both when both help | The original measurement and its precision; no silent conversion |
| Addresses and phones | Local order and spacing, country name, postal code position, and international dialling prefix | Street, number, city, postcode, phone digits and recipient; do not invent any missing part |
| Names and examples | Example names, sample products and scenarios only when the user asks for local examples; keep real people's names as written | Real names, roles, quotes and product names; do not rename a person or company |
| Spelling and punctuation | US or UK spelling, Indonesian or Malay spelling, French spaces before `: ; ? !` and `« »`, Chinese or Japanese punctuation | Quotes, code, URLs, identifiers, version numbers and exact product strings |
| Register | Address forms and politeness that fit the market and brand: *Anda* or *kamu*, *vous* or *tu*. See [register.md](language/register.md) | The writer's own level of formality; do not add slang the brand does not use |

## Layout and content

- Translated text can grow or shrink. Check buttons, tabs, menu labels, headings, captions, table cells and character limits after adapting, and cut words rather than shrinking type or breaking a fixed layout.
- Check images, charts, screenshots, colours, gestures, maps, flags, holidays and currencies. A page for another market should not show the old market's flag, map or price sticker. Mark missing assets `[image: local storefront, Jakarta]` rather than reusing an unrelated photo, and write or adapt alt text with [alt-text.md](mediums/ux/alt-text.md).
- Keep charts and data visuals honest when labels are localised: translate axis labels, legends and units, keep the numbers and period exact, and see [charts.md](mediums/data/charts.md).
- Search and landing copy stays local and specific: use the words a reader in that market would type, keep titles and descriptions plain, and follow [seo.md](mediums/product/seo.md). Do not add a local ranking claim or search volume.
- Scripts that run right-to-left, their layouts, CJK line breaking and font coverage for a new script need a layout pass and a reviewer; do not guess a mirror or claim a script is covered when it has not been tested.

## Avoid

- Word-for-word translation that leaves source dates, decimal marks, currency symbols, units, addresses or regulations untouched.
- Inventing a conversion rate, rounding a price, adding local tax or import duty, or turning `Rp245.000` into a foreign price the user never supplied.
- Local phone numbers, offices, maps, certifications, awards, reviews, holiday hours or testimonials that are not in the source.
- Translating brand names, product names, API names, code, commands, SKUs, URLs or legal entity names unless the user says those have an official local name.
- Localising a real person's name or quote, or adding slang, jokes or emoji to sound local.
- Copying a US, EU or Indonesian legal, privacy or returns clause into another market without local confirmation.

## Examples

**Indonesian product note adapted for English-speaking buyers**

> Original: "Botol minum Kemari 750 ml. Harga Rp245.000. Promo berakhir 4 Maret 2026. Dikirim dari Bandung."
>
> Adapted: "Kemari drinking bottle, 750 ml. Price IDR 245,000. Offer ends 4 March 2026. Ships from Bandung."
>
> The amount stays IDR 245,000 with no invented conversion, the date stays 4 March 2026, and no shipping cost, duty or certification is added.

**English page adapted for Indonesian readers**

> Original: "Kenari Coffee, 14 March 2026. Pour-over from USD 2.00. Open 08.00-17.00."
>
> Adapted: "Kenari Coffee, 14 Maret 2026. Pour-over mulai USD 2,00. Buka 08.00-17.00."
>
> The currency stays USD with a decimal comma; it does not become a rupiah price, and the hours stay the same.

**Ambiguous date**

> Original: "Offer ends 3/4/2026."
>
> Adapted: ask `[confirm: 3 April or 4 March 2026?]` before writing the date, rather than guessing the market's order.

## Second pass for this locale

- Can every name, number, price, date, unit and link be traced to the source, with only its locale format changed?
- Is every currency or unit conversion supplied and explained, with no silent rounding or invented rate?
- Are all dates unambiguous in the target locale, with no day and month swapped?
- Did any local address, phone, tax, certification, delivery, holiday or legal claim get invented?
- Are brand names, product names, code, SKUs and URLs unchanged, and are any official local names confirmed?
- Do buttons, labels, headings and table cells still fit after the text length changed?
- Are images, charts, maps, alt text and search copy adapted to the market, with missing assets marked as gaps?
- Is the target language's register consistent and the text free of added slang?
