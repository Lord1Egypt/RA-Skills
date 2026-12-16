<!--
  ⚠️  DO NOT EDIT, auto-generated from skills/shippo/references/label-formats.md by scripts/build-clawhub-bundle.js
  Edits here will be overwritten on the next sync.
  To change this content, edit the canonical source and re-run the sync script.
-->

# Label Formats

Supported label file types, when to use each, and label URL handling.

---

## Supported Formats

| Format | Dimensions | Use Case |
|---|---|---|
| `PDF_4x6` | 4" x 6" | **Default.** Standard thermal label. Supported by most carriers; check carrier capabilities (Mondial Relay, Poste Italiane and Purolator do not list it). |
| `PDF_4x8` | 4" x 8" | 4 x 8 inch label. Listed for DHL Germany, DPD UK, DPD DE, Royal Mail OBA, and Veho; not listed for UPS or FedEx |
| `PDF_A4` | 8.27" x 11.69" | Standard office printer (A4 paper) |
| `PDF_A5` | 5.83" x 8.27" | Half-sheet label on A5 paper |
| `PDF_A6` | 4.13" x 5.83" | Quarter-sheet label on A6 paper |
| `PDF` | 8.5" x 11" | US Letter size PDF for standard office printers |
| `PDF_2.3x7.5` | 2.3" x 7.5" | Narrow format for specific label printers |
| `PNG` | Varies | Image format, good for web display or integration |
| `PNG_2.3x7.5` | 2.3" x 7.5" | Narrow PNG format |
| `ZPLII` | N/A | Zebra Programming Language for thermal Zebra printers |

---

## Choosing a Format

- **Thermal label printer (Zebra, Dymo, etc.):** Use `PDF_4x6` or `ZPLII`. ZPLII prints fastest on Zebra printers but requires ZPL-compatible hardware.
- **Standard office/inkjet/laser printer:** Use `PDF` (US Letter) or `PDF_A4` (A4 paper); the label prints on a full sheet that can be cut or used with adhesive label stock.
- **Integration / programmatic use:** Use `PNG` for embedding in web pages or apps.
- **Batch printing:** Use `PDF_4x6` for consistency. A purchased batch's `label_url` holds merged files of up to 100 labels each, not one URL per shipment (see Label URL Handling).

When in doubt, use `PDF_4x6` -- it is the most universally compatible format.

---

## Setting the Label Format

### Single label (CreateTransaction)
Pass `label_file_type` when purchasing:
```json
{
  "rate": "rate_abc123",
  "label_file_type": "PDF_4x6"
}
```

### Batch labels (CreateBatch)
Pass `label_filetype` at the batch level (note: no underscore between "file" and "type"):
```json
{
  "default_carrier_account": "...",
  "default_servicelevel_token": "...",
  "label_filetype": "PDF_4x6",
  "batch_shipments": [...]
}
```

---

## Label URL Handling

- Label URLs are **S3 signed URLs** with long query strings. Each URL expires at the Unix time in its `Expires` query parameter. If that time has passed and the label is less than a year old, call `GetTransaction` (or `GetBatch` for batch files) to get a fresh `label_url`.
- **Give each label URL exactly as returned.** Its signature covers the whole URL, so a shortened link does not open.
- The URL is returned in the `label_url` field of the transaction response (after status is `SUCCESS`).
- For batches, the batch object's `label_url` is an array of URLs, each pointing to a merged file of up to 100 labels (PDF or ZIP). Each batch shipment carries a `transaction` object_id; call `GetTransaction` to get an individual label's `label_url`.

---

## Notes

- Not all carriers support all formats. If you request an unsupported format, Shippo will fall back to a supported one (usually PDF_4x6).
- ZPLII is only useful for Zebra thermal printers. Do not use it unless the user specifically requests ZPL output.
- Label URLs expire, so download or display them soon after purchase. If a URL has expired, get a new one as described in Label URL Handling.
