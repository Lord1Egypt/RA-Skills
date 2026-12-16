---
name: clearsheet-mcp
description: Verify Excel formulas and reconciliation assertions, compile .xlsx workbooks with cached results, and produce SVG charts and printable executive reports through ClearSheet MCP.
version: 1.0.0
homepage: https://clearsheet.pistacks.com
---

# ClearSheet

Connect over Streamable HTTP to `https://clearsheet.pistacks.com/mcp`. Use the workspace bearer token from the client's secure configuration when available. Keep keys out of tool arguments, logs, chat and generated files. Send only data the user is authorized to share with ClearSheet.

1. Call `check_credit_balance` with an empty object to inspect available credits.
2. Build a workbook spec. Use rows starting at A1 or a cells object keyed by address. Supply untrusted strings as explicit value objects. Include useful assertions and set asOf for reproducible TODAY caches.
3. Call `verify_spreadsheet_formulas` for free. Parse the JSON text result. Check verification.zeroErrorProof, errors, assertions and values. Report the exact failing cell or cycle path. Keep reconciliation checks intact when correcting formulas.
4. For a chart alone, call `render_verified_svg_chart` with a chart object and the sheets it references. Save the returned svg as UTF-8.
5. When a workbook is requested and spending a credit is authorized, call `compile_verified_xlsx` once with the verified spec. A successful compile costs one credit. Verification failures cost zero. Avoid retrying an uncertain charge automatically.
6. Confirm ok and zeroErrorProof. Decode xlsxBase64 to bytes and compare SHA-256 with verification.checksumSha256. Save the .xlsx, each chartsSvg item and any requested htmlReport. Tell the user the verification result and credits charged.

## Example tool input

```json
{
  "sheets": [{
    "name": "Revenue",
    "header": true,
    "rows": [["Quarter", "Sales"], ["Q1", 120], ["Q2", 130], ["Total", "=SUM(B2:B3)"]]
  }],
  "assertions": [{"label": "Reconcile sales", "cell": "Revenue!B4", "equals": 250, "tolerance": 0.01}],
  "charts": [{"type": "bar", "title": "Sales by quarter", "range": "Revenue!A1:B3"}],
  "report": true
}
```

Discovery is available at `https://clearsheet.pistacks.com/.well-known/mcp.json`. Direct users to the workbench for license redemption.
