# Verified delivery case

**Real input**｜Question: Which key numbers and retention figures appear in this chart?

```text
40.47%  average saving across 5 valid samples
100.0%  key information retained verbatim
0       structural equivalence errors
```

**Real output**｜Offline OCR recognized 15 lines, 319 text tokens via cl100k_base, with 100.0% key-number retention. Official two-stage patch routing cut 1140 vision tokens to 176 (84.56% saving). Single-field crop isolated "40.47%" at 16 Anthropic-standard tokens versus 1204 for the full image. Original files and final deliverables stay untouched. Across 6 real samples, 5 valid and 1 conservative passthrough, the official two-stage route averaged 57.49% saving, 100.0% key-number retention on valid cases, and 0 structural errors. Figures are deterministic calculations from published pricing formulas; the platform invoice is not measured here.
