# The ten libraries

Checked from a Linux box on 2026-12-05 unless marked otherwise. Endpoints change; if one fails, read the library's own API page rather than guessing.

| Library | How to search | Licence to trust | Notes |
| --- | --- | --- | --- |
| Wikimedia Commons | `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=filetype:bitmap+<shape-word>&gsrnamespace=6&gsrlimit=20&prop=imageinfo&iiprop=url\|extmetadata&iiurlwidth=2400&format=json` | `extmetadata.LicenseShortName` must read `Public domain`, `CC0` or `PDM`. Reject `CC BY`, `CC BY-SA`, GFDL and anything with a "non-free" template. | Checked, works unauthenticated. Mixed licences are the norm here, so filter every item. Photographs of modern buildings or artworks can carry a separate rights note. See **Wikimedia downloads** below. |
| Europeana | `https://api.europeana.eu/record/v2/search.json?wskey=<key>&query=<word>&reusability=open&media=true&qf=TYPE:IMAGE` | `rights` must be `Public Domain Mark` or `CC0` (URLs under `creativecommons.org/publicdomain/`). | Needs a free API key from the user; not tested here. Many items are "free access" but not open: use the `reusability=open` filter and still read `rights`. |
| Internet Archive | `https://archive.org/advancedsearch.php?q=<word>+AND+mediatype:image+AND+licenseurl:*publicdomain*&fl[]=identifier&rows=20&output=json`, then `https://archive.org/metadata/<identifier>` | The item's `licenseurl` must be a public-domain or CC0 dedication, or the item states "No known copyright restrictions" — but only after the collection check below. | Checked, search works. Many uploads have no licence field: skip them. `licenseurl` is uploader-set; see **Internet Archive trusted collections**. |
| Library of Congress | `https://www.loc.gov/photos/?q=<word>&fo=json` | Read `rights_advisory` on the item; use only "No known restrictions on publication" or explicit public-domain statements. | From this box the endpoint answered with a bot-check page, so it was not verified. If you get HTML instead of JSON, skip it and say so. |
| Smithsonian Open Access | `https://api.si.edu/openaccess/api/v1.0/search?q=<word>+AND+online_media_type:Images&api_key=<key>` | `content.descriptiveNonRepeating.metadata_usage.access` must be `CC0`. | Needs a free api.data.gov key; not tested here. Only items marked CC0 count. |
| Rijksmuseum | Search through the museum's open data services at `https://data.rijksmuseum.nl/`, or its image IDs through Wikimedia Commons | Items labelled Public Domain or CC0 on the object page. | Not tested here; the older `rijksmuseum.nl/api` key scheme has changed, so read the current docs first. |
| The Met | `https://collectionapi.metmuseum.org/public/collection/v1.1/search?hasImages=true&isPublicDomain=true&q=<word>&limit=50`, then `/public/collection/v1/objects/<id>` | On the **object** record, `isPublicDomain` must be `true` and `primaryImage` must be non-empty; use `primaryImage` and `objectURL`. Credit line is `creditLine`. | Checked. The old `/v1/search` endpoint was retired on 2026-10-01; use `/v1.1/search`. No key needed, stay under 80 requests a second. See **The Met object check**. |
| New York Public Library | `https://api.repo.nypl.org/api/v2/items/search?q=<word>&publicDomainOnly=true` | `publicDomainOnly=true` plus the item's own rights statement. | Needs a free token; not tested here. |
| NASA Image Library | `https://images-api.nasa.gov/search?q=<word>&media_type=image` | NASA imagery is generally not copyrighted, but check each item's `secondary_creator` and description for credited third parties; skip images of people, logos and partner-owned work. | Checked, works unauthenticated. Record licence as `Public domain (NASA)`. See **NASA file URLs**. |
| National Gallery of Art | Open-data CSVs and IIIF images from `https://github.com/NationalGalleryOfArt/opendata` | Only objects that have an open-access image (the dataset's image rows) count; licence is CC0. | Not tested here. Pull the CSV once and filter locally. |

## Wikimedia downloads

A burst of original-file requests gets HTTP 429, and the error page is a 3 KB HTML document that is easy to save as `.jpg` by mistake.

- Send a descriptive `User-Agent` (project name, contact or site), not a generic client default.
- Request `iiurlwidth=2400` and download the `thumburl` (or a 2400 px derivative), not the 10k px original or a huge HAER `.tif`. Measure `cx`, `cy`, `r` on that downloaded file.
- Sleep 2–3 seconds between file downloads. On 429 or 5xx, retry with backoff (5, 10, 20 seconds).
- After each write, open the file with Pillow and reject it if that fails or if the size is under about 20 KB (the error page is much smaller than a real photo).

Commons `Artist` values often contain HTML and a doubled label such as `Unknown artistUnknown artist`. Strip tags and collapse the repeat before storing `creator`.

## NASA file URLs

`collection.json` lists `http://` URLs that often return HTTP 500 or an empty body. Rewrite them to `https://` before fetching.

Prefer `~large.jpg` when it is listed. If it is missing (some items only have `~orig`, `~small` and `~thumb`), use `~orig.jpg`. Skip a `~orig.tif` when a JPEG exists; a TIFF is heavy and not needed for this render. Check the saved size and open the file with Pillow before keeping it.

## The Met object check

The `/v1.1/search?isPublicDomain=true&hasImages=true` list still includes objects with `isPublicDomain: false` or an empty `primaryImage` (ids 8027 and 7871 did this on 2026-12-05). Search is also fuzzy: a query for `sun` can return works by an artist named Sun.

Always fetch `/public/collection/v1/objects/<id>` and keep the item only when `isPublicDomain` is exactly `true` and `primaryImage` is a non-empty http(s) URL. Fetching objects one by one is slow (about a second each); that is expected. For `creator`, use `artistDisplayName` if it is non-empty, otherwise `culture`, otherwise `objectName`, otherwise `Unknown`. Keep `creditLine` as extra credit text, not as the licence.

## Internet Archive trusted collections

`licenseurl` is set by the uploader, so random items are marked CC0 or Public Domain Mark (fan art, icons, off-topic scans). Do not trust `licenseurl` alone.

Restrict to known museum and library collections, and require the creator or collection to name that institution. Identifiers that have worked well:

- `clevelandart-*` (Cleveland Museum of Art; CC0, strong on coins, mirrors and decorative arts)
- `metropolitanmuseumofart-gallery`
- `nypl` / NYPL collections

Add a collection only when you have read its item page and confirmed the institution. A useful query filter is `licenseurl:*publicdomain*` or `licenseurl:*zero*`, then still drop anything outside those collections. Record a canonical licence such as `CC0` or `CC0 1.0`, not a sentence that mixes the URL into the licence field.

## Licence strings the build script accepts

The script uses a strict allow-list after a deny-list. These pass: `CC0`, `CC0 1.0`, `CC0 1.0 Universal`, `Public domain`, `Public Domain Mark`, `Public Domain Mark 1.0`, `PDM`, `PD-US`, `Public domain (NASA)`, `Public domain (The Met Open Access, CC0)`, `No known copyright restrictions`, `No known restrictions on publication`, and a trailing parenthetical on an allowed core. These fail, even when they also contain the words "public domain" or "CC0": `Non-free; not public domain`, `Attribution 4.0 International (CC BY 4.0), CC0 remix`, `Copyrighted, all rights reserved. Public domain in some countries`, plus CC BY, CC BY-SA, GFDL and "all rights reserved".

## Traps

- "Public domain" is jurisdiction-dependent. Prefer items a library explicitly marks CC0 or Public Domain Mark over your own reading of an author's death date.
- A museum's CC0 covers its dataset and its public-domain images. A museum photo of a living artist's work is not covered.
- Keep the licence text as a canonical string from the allow-list above; the build script refuses mixed or conditional sentences.
