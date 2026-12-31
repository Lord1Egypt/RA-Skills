# The catalog document

`create_catalog` and `validate_catalog` take a JSON document. The full and current format is the resource `foldsquare://schemas/catalog-dsl.json`. Read that first. This page is a short orientation.

## Example: a line sheet

```json
{
  "dsl": "foldsquare.catalog/v1",
  "title": "Spring line sheet",
  "usage": "wholesale",
  "wholesaleDiscountPercent": 40,
  "template": "<id the user chose from list_templates>",
  "pages": [
    { "kind": "front_cover" },
    {
      "kind": "products",
      "grid": { "columns": 2, "rows": 3 },
      "productCell": {
        "fields": [
          { "id": "title" },
          { "id": "sku" },
          { "id": "price" },
          { "id": "suggested_retail_price" }
        ]
      },
      "products": { "from": "collection", "ids": ["<collection id>"] }
    },
    { "kind": "back_cover" }
  ]
}
```

The 40 stands for the number the user gave. Always ask.

## Page kinds

`front_cover`, `back_cover`, `table_of_contents`, `about_us`, `full_text`, `products`, `empty`. Wholesale catalogs can also use `wholesale_contract` and `wholesale_order_form`.

## Rules that are easy to miss

- `products`, `productCell`, `grid` and `productsPerPage` belong on `products` pages only.
- Use `grid` or `productsPerPage`, not both.
- Pages have no `title`. The heading on a products page is `category`. With a single collection it is filled in for you.
- `suggested_retail_price` needs `usage: "wholesale"`.
- Leave out `productCell` to keep the template's own product design.
- `theme.brandColors` takes up to 6 hex colors.

## Product fields people ask for

| Asked for | Field id |
|---|---|
| Name | `title` |
| Price | `price` |
| Sale price with the old price crossed out | `price_with_compare` |
| SKU | `sku` |
| Brand | `vendor` |
| Stock | `stock` |
| Sizes and colors | `variants_table` or `variants_list` |
| Barcode | `barcode_ean13`, `barcode_upca`, `barcode_code128` and others |
| QR code | `qrcode` |

The complete list is the resource `foldsquare://schemas/product-fields.json`.
