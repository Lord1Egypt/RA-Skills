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
are a parent row of type "variable" and one "variation" row per option combination, linked by the parent's SKU.
Published `-1` means draft, `1` published.

## After importing

1. Open each product listed under "Check these variants" in the report and set any prices or stock that differ by
   variant (Etsy's file can't say).
2. Add weights and shipping settings, which no listings CSV carries.
3. Set up redirects or tell customers the new address; reviews and sales history stay on Etsy.
4. Publish (Shopify: set Status to Active; WooCommerce: Publish), or rerun with `--status active` before importing.

## Limits worth knowing

- Shopify products can have at most 3 options. Etsy listings have at most 2 variations, so Etsy files always fit.
- Shopify product titles can be up to 255 characters.
- SKUs must be unique in both stores; the report lists any repeated ones.
