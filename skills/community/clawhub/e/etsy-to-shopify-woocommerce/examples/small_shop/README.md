# Example: a two-listing Etsy shop

`EtsyListingsDownload.csv` is an invented Etsy listings download: a mug (no variations, two photos) and a tote bag
with two variations (Colour: Oat, Sage; Size: Small, Large).

    python scripts/store_convert.py examples/small_shop/EtsyListingsDownload.csv --out examples/small_shop/output --vendor "Fern and Fox"

## What it writes

`shopify-products.csv`, some of its columns (the mug's second row adds its second photo; the tote becomes four
variants):

```
URL handle,Title,Option1 value,Option2 value,SKU,Price,Inventory quantity,Image position
hand-thrown-speckled-mug,Hand-thrown speckled mug,,,MUG-01,28.00,12,1
hand-thrown-speckled-mug,,,,,,,2
linen-tote-bag,Linen tote bag,Oat,Small,TOTE-oat-small,35.00,20,1
linen-tote-bag,,Oat,Large,TOTE-oat-large,35.00,20,
linen-tote-bag,,Sage,Small,TOTE-sage-small,35.00,20,
linen-tote-bag,,Sage,Large,TOTE-sage-large,35.00,20,
```

`woocommerce-products.csv`, some of its columns:

```
Type,SKU,Name,Parent,Attribute 1 value(s),Attribute 2 value(s),Regular price,Stock
simple,MUG-01,Hand-thrown speckled mug,,,,28.00,12
variable,TOTE,Linen tote bag,,"Oat, Sage","Small, Large",,
variation,TOTE-oat-small,"Linen tote bag - Oat, Small",TOTE,Oat,Small,35.00,20
variation,TOTE-oat-large,"Linen tote bag - Oat, Large",TOTE,Oat,Large,35.00,20
variation,TOTE-sage-small,"Linen tote bag - Sage, Small",TOTE,Sage,Small,35.00,20
variation,TOTE-sage-large,"Linen tote bag - Sage, Large",TOTE,Sage,Large,35.00,20
```

The report:

```
# Store import report

Products: 2; variants: 4; images: 3
Written: shopify-products.csv, woocommerce-products.csv
Status on import: draft (nothing goes on sale until you publish it)

## Check these variants after import

Etsy's listing download has no price, stock or SKU per variant, so every variant got the listing's price and stock, and a SKU made from the listing's. Fix any that differ:

- Linen tote bag: Colour (Oat, Sage), Size (Small, Large)

## Problems

None found.

## Not in the files

- Weights, shipping profiles, reviews, sales history and personalisation settings aren't in a listings CSV; set them in the new store.
- Images are linked to their current web addresses; the store copies them on import, so import before closing the old shop.
```
