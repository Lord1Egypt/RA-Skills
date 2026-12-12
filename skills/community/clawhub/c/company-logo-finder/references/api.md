# Proofscene logo API: `GET /api/v1/logo`

The fields below come from the Proofscene OpenAPI file, https://proofscene.com/developers/openapi.json (API 1.1.0).
The developer guide: https://proofscene.com/developers/?ref=skill-logo-finder

## Request

```
GET https://proofscene.com/api/v1/logo?site=<website or host>
Authorization: Bearer <PROOFSCENE_API_KEY>
```

- `site` (required): a website address or host name, such as `harborhotel.com`.
- The key goes in the `Authorization` header only, never in the address. Make one under Settings > API keys
  (owners and admins of a workspace). Keep it in `.env` and out of version control.

It is the same finder as the Proofscene Logo Finder page, with the same day's cache. Every plan includes logo
lookups every day; a lookup that finds nothing is not counted.

## Answer 200: `LogoResult`

| Field | Type | Meaning |
|---|---|---|
| `site` | string | The page the logos were found on |
| `name` | string | The company name |
| `candidates` | array of `LogoCandidate` | Every logo found, best first |
| `quota` | `LogoQuota` | `limit`, `used` and `left` for today |
| `warnings` | array | Notes about the lookup, when there are any |

### `LogoCandidate`

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Stable id of this candidate |
| `url` | string (URI) | Where the file lives on the company's site. An inline SVG has a `#inline-svg-N` address and comes in `data_url` |
| `kind` | string | File type: `svg`, `png`, `jpg`, `webp`, `ico`, `gif` or `avif` |
| `source` | string | Where on the site it was found (below) |
| `width`, `height` | integer | Size in pixels (or the SVG's drawing size), when known |
| `score` | number | The finder's ranking; higher is better |
| `data_url` | string | The file itself as a `data:` URL, for inline SVGs and small pictures |
| `light` | boolean | Drawn for a dark background (white or near white) |
| `alpha` | boolean | A picture with a transparent background |

Values of `source`:

| `source` | Found in |
|---|---|
| `inline-svg` | The SVG drawn in the page header's code |
| `header-img` | The logo picture in the page header |
| `jsonld` | The logo named in the page's structured data (schema.org `logo`) |
| `mask-icon` | The pinned-tab icon |
| `wikidata` | The logo file on Wikimedia Commons, through Wikidata |
| `manifest` | The web app manifest's icons |
| `apple-touch-icon` | The home-screen icon |
| `icon` | The favicon |
| `og-image` | The social share picture (often a photo, rarely the logo itself) |

### `LogoQuota`

`limit` (integer), `used` (integer), `left` (integer): today's lookups, counted per UTC day.

## Errors

Every error is JSON with an `error` code.

| Status | `error` | Meaning |
|---|---|---|
| 400 | `bad_site` | Not a website address |
| 400 | `blocked_site` | An address Proofscene does not fetch (local, private, IP) |
| 401 | `auth_required` / `bad_key` | No key, or a key that is not (or no longer) valid |
| 429 | `rate_limited` | Over 120 lookups in 10 minutes (`LogoLimit`, with `quota`) |
| 429 | `quota` | Today's logo allowance is used (`LogoLimit`, with `quota`) |
| 502 | `site_unreachable` | The website did not answer |
| 504 | `site_timeout` | The website took too long |

The same key on the proof routes can also answer 403 `verify_required` (the key's owner has not verified their email
address); `find_logo.py` gives that a plain message too.

## Example

```bash
curl -s "https://proofscene.com/api/v1/logo?site=stripe.com" -H "Authorization: Bearer $PROOFSCENE_API_KEY"
```

`scripts/find_logo.py` makes this call, saves the files, checks them and maps every error to a plain message.
