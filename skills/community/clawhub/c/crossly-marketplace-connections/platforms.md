# Crossly platform reference

Every platform id the Crossly API accepts, in Crossly's display order, with what the code enforces. Every cell comes from the rules Crossly's API enforces (which collection lists it, required fields, weight rules, title limits, the photos each integration sends, the capability matrix). A `—` means the code holds no value for it: don't assume one. Availability changes (a marketplace moves from `own_app` to `connect`), so read it live from `GET /v1/platforms`.

Columns:

- **Listed in**: `connections` = shows in `GET /v1/connections`; `accounts` = shows in `GET /v1/accounts`. Either way the seller connects it in the Crossly app (https://crossly.net).
- **Images**: the most photos the adapter sends; extra ones are dropped from the end.
- **Title**: the longest title Crossly sends (characters); longer titles are cut.
- **Required**: what must be filled (as a per-platform override key or the master field) before a publish. Keys in `code` are `overrides[platform]` keys; see **crossly-listing-overrides**.
- **Weight**: when a package weight (`weightLb` / `weightOz`) is needed. A missing one puts the platform in `skipped` with `details.code: "weight_required"`.
- **Offers**: Crossly can answer buyer offers there. **Likers**: Crossly can send an offer to everyone who liked or watched a listing. "not yet" = the marketplace has it but Crossly has not wired it.

| id | Name | Listed in | Images | Title | Required | Weight | Offers | Likers |
|---|---|---|---|---|---|---|---|---|
| `ebay` | eBay | connections | 24 (12 per variation) | 80 | `categoryId`, brand, condition (`conditionId` or master), price | on a calculated shipping policy | yes (counter too) | yes (interested buyers) |
| `etsy` | Etsy | connections | — | 140 | `taxonomyId`, price, `whoMadeIt`, `whenMadeIt` | never | yes | no |
| `shopify` | Shopify | connections | 250 | 255 | `productType`, price | never | yes | no |
| `woocommerce` | WooCommerce | connections | — | — | — | never | no | no |
| `stockx` | StockX | connections | — | — | `productId`, `variantId` (catalog product + size) | never | no | no |
| `tiktok_shop` | TikTok Shop | connections | 9 | — | `categoryId` (leaf category) | never | no | no |
| `instagram_shop` | Instagram Shop | connections | — | — | — | never | no | no |
| `google_shopping` | Google Shopping | connections | 11 (1 main + 10 additional) | — | — | never | no | no |
| `reverb` | Reverb | connections | — | — | — | never | not yet | not yet |
| `bonanza` | Bonanza | connections | — | — | — | never | no | no |
| `bigcommerce` | BigCommerce | connections | — | — | — | never | no | no |
| `wix` | Wix Stores | connections | — | — | — | never | no | no |
| `discogs` | Discogs | connections | — | — | `releaseId` | never | no | no |
| `tcgplayer` | TCGplayer | connections | — | — | `categoryId` (game), `skuId` | never | no | no |
| `manapool` | Mana Pool | connections | — | — | none (card comes from the TCGplayer pick) | never | no | no |
| `cardmarket` | Cardmarket | connections | — | — | — | never | no | no |
| `bricklink` | BrickLink | connections | — | — | — | never | no | no |
| `onbuy` | OnBuy | connections | 12 | — | — | never | no | no |
| `allegro` | Allegro | connections | — | — | — | never | no | no |
| `trademe` | Trade Me | connections | — | — | — | never | no | yes |
| `kaufland` | Kaufland | connections | — | — | — | never | no | no |
| `brickowl` | Brick Owl | connections | — | — | — | never | no | no |
| `square` | Square | connections | — | — | — | never | no | no |
| `godaddy` | GoDaddy | connections | — | — | — | never | no | no |
| `squarespace` | Squarespace Commerce | connections | — | — | — | never | no | no |
| `amazon` | Amazon | connections | 4 (1 main + 3 others) | — | `productType`, condition, price | never | no | no |
| `walmart` | Walmart Marketplace | connections | — | — | `productCategory`, `productIdType`, price | never | no | no |
| `poshmark` | Poshmark | accounts | — | 80 | `department`, `category`, `subcategory` (when a category is set), size, brand, condition, price | never (flat 5 lb label) | yes (counter too) | yes |
| `mercari` | Mercari | accounts | — | 80 | `categoryId`, condition, price, `shippingPayerId` | for its prepaid label, unless `shippingClass` is set (`soyo` = ship on your own) | yes (accept only) | not yet |
| `facebook` | Facebook Marketplace | accounts | — | 100 | `categoryId`, condition, price | never | no | no |
| `depop` | Depop | accounts | — | 80 | `productType`, condition, price | for its prepaid label, unless `parcelSize` or own `shippingMethods` is set | yes | not yet |
| `grailed` | Grailed | accounts | — | 70 | `department`, `categoryPath`, `designerId`, condition, size, price | never | yes | not yet |
| `vinted` | Vinted | accounts | — | 100 | `catalogId`, `brandId` (unless brandless), `status` (condition), `sizeId` (when the catalog has sizes), price | always, unless `packageSizeId` is set | yes | not yet |
| `whatnot` | Whatnot | accounts | — | 200 | `categoryId`, condition, price | always, unless `shippingProfileId` is set | no | no |
| `vestiaire` | Vestiaire Collective | accounts | — | 200 | `category`, brand, condition, `material`, `color`, price | never | yes | not yet |
| `offerup` | OfferUp | accounts | — | — | condition, price | never | yes | not yet |
| `curtsy` | Curtsy | accounts | — | — | `department`, `category`, size, brand, condition, price | never | not yet | not yet |
| `poizon` | POIZON | connections | — | — | `skuId` (one size of a catalog product); `preAging` for pre-sale | never | no | no |
| `alias` | Alias (GOAT & Stadium Goods) | connections | — | — | `catalogId`, size | never | no | no |
| `crossly` | Crossly (the seller's own store) | connections | — | — | price; package weight and dimensions on calculated shipping | on a calculated shipping policy | yes | yes |
| `ebid` | eBid | connections | 15 | — | — | never | yes (counter too) | no |
| `cardnexus` | CardNexus | connections | — | — | none (card usually comes from the TCGplayer or Cardmarket pick) | never | yes (counter too) | no |
| `lightspeed_r` | Lightspeed Retail (R-Series) | connections | — | — | — | never | no | no |
| `lightspeed_x` | Lightspeed Retail (X-Series) | connections | — | — | — | never | no | no |
| `sellstream` | Sellstream | connections | 50 | — | — | never | — | — |
| `linkyhub` | Linky Hub | connections | — | — | — | never | — | — |

Curtsy is `coming_soon`: it cannot be connected yet. `crossly` is built in: it is the seller's own Crossly store, not a connection, and takes one account.

## Accounts per platform

Every platform except `crossly` takes several accounts (`multiAccount: true` in `GET /v1/platforms`). Accounts listed by `GET /v1/accounts` are capped at 20 per platform (`409 hard_cap_reached`), and a second account on the same platform needs its own connection address (`402 overage_consent_required` past the plan's included count). Each account has an `accountSlot`.

## Categories and item specifics

| Platform | Category key | Look it up with |
|---|---|---|
| eBay | `categoryId` + item specifics (aspects) | `GET /v1/taxonomy/ebay/suggest?q=`, `GET /v1/taxonomy/ebay/categories` (`?parent=`), `GET /v1/taxonomy/ebay/categories/{id}/aspects` |
| Etsy | `taxonomyId` + properties | `GET /v1/taxonomy/etsy/categories`, `GET /v1/taxonomy/etsy/categories/{id}/aspects` |
| Marketplaces listed by `GET /v1/accounts` | each platform's own key (`categoryId`, `productType`, `catalogId`, `category`, …) | `GET /v1/taxonomy/{platform}/categories`, `GET /v1/taxonomy/{platform}/suggest`, `GET /v1/taxonomy/{platform}/required-fields` |
| Any platform | a canonical Crossly `categoryId` mapped to each marketplace | `GET /v1/categories/search`, `GET /v1/categories/{id}` (the per-marketplace mapping), `GET /v1/categories/{id}/aspects` |

Sending a canonical `categoryId` plus `itemSpecifics` on `POST /v1/listings` fills each marketplace's category and aspects for you; a missing required aspect comes back as the `aspect_required_missing` warning (or a 422 with `strictItemSpecifics: true`). Details, and the full list of override keys per platform: **crossly-listing-overrides**.

## Category bans and dropshipping

- Fashion-only marketplaces refuse non-fashion categories: such a platform is `skipped` with a reason and no job is queued.
- Dropshipped items: `ebay` only from a wholesale supplier; `shopify`, `woocommerce`, `crossly` and the other stores that allow it from any supplier; `etsy`, `amazon`, `walmart`, `poshmark`, `mercari`, `facebook`, `depop`, `grailed` refuse them, as does any platform Crossly hasn't reviewed for dropshipping (`skipped` with `dropship_not_allowed_on_platform`).
