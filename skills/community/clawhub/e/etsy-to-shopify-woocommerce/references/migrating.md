# Moving products between Etsy, Shopify and WooCommerce

Menu names change between versions; these are the usual routes.

## Downloading

**Etsy**: You, Shop Manager, Settings, Options, **Download Data** tab, "Currently for Sale Listings", **Download CSV**.
The file is `EtsyListingsDownload.csv`. It holds active listings only (no drafts, sold-out or expired listings) and
these columns: TITLE, DESCRIPTION, PRICE, CURRENCY_CODE, QUANTITY, TAGS, MATERIALS, IMAGE1 to IMAGE10, VARIATION 1
and 2 (TYPE, NAME, VALUES), SKU. It has no per-variant prices, quantities or SKUs, no weights, no shipping profiles
and no personalisation settings.

**Shopify**: Products, **Export**, "All products", "CSV for Excel, Numbers, or other spreadsheet programs".

## Importing

**Shopify**: Products, **Import**, add `shopify-products.csv`, preview, **Import products**. Rows that share a URL
handle are one product: the first row holds the product, the rest add variants and images. Shopify fetches each
image from its web address during the import.

**WooCommerce**: Products, **Import**, choose `woocommerce-products.csv`. The column mapping screen should match every
column on its own (Type, SKU, Name, Published, Regular price, Images, Parent, Attribute 1 name...). Variable products
are a parent row of type "variable" and one "variation" row per option combination, linked by the parent's SKU
(Parent column). Every SKU in the file must be different, so the parent gets the listing's own SKU, or the product's
URL handle when it has none (`tee` with variations TEE-S and TEE-M; `tee-parent` if another product already uses
`tee` as a SKU). Simple products without a SKU are left blank. Published `-1` means draft, `1` published.

**Digital products**: WooCommerce reads "virtual" and "downloadable" from the Type column (`simple, virtual,
downloadable`; variations `variation, virtual, downloadable`). Shopify uses Requires shipping FALSE; inventory is not
tracked for these. No CSV carries the download files: attach them to each product after importing (on Shopify that is
done through a digital-downloads app).

## After importing

1. Open each product listed under "Check these variants" in the report and set any prices or stock that differ by
   variant (Etsy's file can't say).
2. Add weights and shipping settings, which no listings CSV carries.
3. Set up redirects or tell customers the new address; reviews and sales history stay on Etsy.
4. Publish (Shopify: set Status to Active; WooCommerce: Publish), or rerun with `--status active` before importing.

## Limits worth knowing

- Shopify products can have at most 3 options. Etsy listings have at most 2 variations, so Etsy files always fit.
- Shopify product titles can be up to 255 characters.
- SKUs must be unique in both stores; the report lists every SKU that appears more than once. SKUs this tool makes
  for Etsy variants are kept unique by adding `-2`, `-3`; SKUs from your file are never changed.
- Etsy's download can contain HTML-encoded text (`Mother&#39;s Day`); it is decoded before handles and descriptions
  are built. Accented letters in handles are spelt plainly (crème brûlée to creme-brulee); letters with no plain
  spelling (Cyrillic, Japanese and so on) are dropped, and a title with none left gets the handle `product`.
