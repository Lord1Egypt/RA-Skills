# presentation.json fields

```json
{
  "lc": {
    "number": "FLB-LC-26-04417",              // field 20
    "issue_date": "2026-10-02",               // 31C
    "expiry_date": "2026-11-30",              // 31D (date)
    "expiry_place": "Shenzhen, China",        // 31D (place)
    "currency": "USD", "amount": 184500.00,   // 32B
    "tolerance_plus_pct": 5, "tolerance_minus_pct": 5,   // 39A "05/05"
    "about": false,                           // true if amount/quantity says "about"/"approximately" (±10 %)
    "applicant": {"name": "..."},             // 50
    "beneficiary": {"name": "..."},           // 59
    "partial_shipments": "prohibited",        // 43P: "allowed" | "prohibited"
    "transhipment": "allowed",                // 43T
    "port_of_loading": "ANY CHINESE PORT",    // 44E (or 44A place of receipt)
    "port_of_discharge": "LOS ANGELES, USA",  // 44F (or 44B final destination)
    "latest_shipment_date": "2026-10-31",     // 44C
    "presentation_days": 21,                  // 48 (21 if absent)
    "goods_description": "LED PANEL LIGHT 600X600MM 40W 4000K",   // 45A, goods words only
    "quantity": {"value": 4100, "unit": "PCS"},                    // 45A
    "unit_price": 45.00,                      // 45A, if stated
    "incoterm": "CIF LOS ANGELES INCOTERMS 2020",
    "documents_required": [                   // 46A, one entry per document
      {"type": "commercial_invoice", "originals": 3, "signed": true},
      {"type": "bill_of_lading", "originals": 3},
      {"type": "packing_list", "originals": 2},
      {"type": "insurance_certificate", "originals": 1},
      {"type": "certificate_of_origin", "originals": 1},
      {"type": "draft", "originals": 1}
    ],
    "full_set_required": true,                // 46A "full set"
    "bl_consignee": "TO ORDER OF FIRST LAKESHORE BANK",
    "insurance_min_pct": 110,
    "insurance_risks": ["Institute Cargo Clauses (A)", "Institute War Clauses (Cargo)"],
    "country_of_origin": "China",
    "docs_must_show_lc_number": true,         // from 47A
    "additional_conditions": ["...each 47A condition verbatim..."]
  },
  "presentation": {
    "date": "2026-11-06",
    "documents": [
      {"type": "commercial_invoice", "issuer": "...", "buyer": "...", "date": "...", "lc_number": "...",
       "currency": "USD", "amount": 184500.00, "quantity": {"value": 4100, "unit": "PCS"}, "unit_price": 45.00,
       "goods_description": "...", "incoterm": "...", "originals": 3, "signed": true},
      {"type": "bill_of_lading", "date": "...", "shipped_on_board_date": "...", "on_board_notation": true,
       "port_of_loading": "...", "port_of_discharge": "...", "consignee": "...", "vessel": "...",
       "container": "...", "marks": "...", "packages": 410, "gross_weight": 9430.0, "freight": "FREIGHT PREPAID",
       "clauses": ["every remark verbatim"], "originals_issued": 3, "originals_presented": 3, "lc_number": "..."},
      {"type": "packing_list", "quantity": {...}, "packages": 410, "net_weight": 8610.0, "gross_weight": 9430.0, ...},
      {"type": "insurance_certificate", "date": "...", "currency": "USD", "insured_amount": 202950.00,
       "risks_covered": ["..."], "effective_from_shipment": false, ...},
      {"type": "certificate_of_origin", "date": "...", "country_of_origin": "CHINA", ...},
      {"type": "draft", "date": "...", "amount": 184500.00, "drawee": "..."}
    ]
  }
}
```

Document `type` values: `commercial_invoice`, `bill_of_lading`, `air_waybill`, `transport_document`,
`packing_list`, `insurance_certificate`, `insurance_policy`, `certificate_of_origin`, `draft`,
`inspection_certificate`, `beneficiary_certificate`, `weight_list` (any other name is fine for listing).

Fields shared across documents (`vessel`, `container`, `marks`, `packages`, `gross_weight`, `net_weight`,
`port_of_loading`, `port_of_discharge`, `quantity`) are compared for conflicts, so record them on every
document that shows them. Comments (`//`) above are for explanation; the real file must be plain JSON.
