# Rules the checker enforces (2-layer, 1 oz, JLCPCB/PCBWay standard process)

| rule | limit | where it is checked |
|---|---|---|
| copper trace width | >= 0.15 mm | top and bottom copper, from the Gerber files |
| copper space | >= 0.15 mm | same |
| silkscreen stroke | >= 0.15 mm (text >= 1.0 mm tall, auto-thickened below 1.6 mm) | top and bottom silk |
| drill diameter | >= 0.30 mm | Excellon |
| annular ring | >= 0.10 mm | around every drill, both layers |
| copper to board edge | >= 0.30 mm (the generator keeps 0.5 mm) | outline vs copper |
| hole to board edge | >= 0.30 mm | outline vs drills |
| hole to hole | >= 0.25 mm edge to edge | Excellon |
| silk over a drill hole | none | silk vs drills |
| mask bridge | >= 0.10 mm (advisory only, does not fail the check) | mask openings |

Raster tolerance: layers are checked at 25 px/mm (0.04 mm per pixel) with a half-pixel (0.02 mm) tolerance,
so a 0.15 mm rule flags anything below about 0.13 mm. JLCPCB's own capability is 0.127 mm trace/space.

Also checked before "fab-ready" is printed: the Gerber outline is exactly `--width-mm` wide, every file has
balanced regions and an end-of-file, the Excellon has a header, and the Gerber files read back to the same
bitmaps the design used (no gross mismatch).

# Files in the zip

| file | content |
|---|---|
| name.GTL / name.GBL | top / bottom copper |
| name.GTS / name.GBS | top / bottom solder mask (dark = opening) |
| name.GTO / name.GBO | top / bottom silkscreen (GBO only if the back has silk) |
| name.GKO | board outline (rounded rectangle, 0.1 mm line) |
| name.DRL | Excellon drill, metric, plated holes |

# JLCPCB order options that matter for this art

- Surface finish ENIG for the gold look (HASL gives silver tin). ENIG costs extra.
- Via covering **Untented**: the little decorative vias stay as gold dots, as in the preview. "Tented" hides them.
- PCB color: white mask comes with black silkscreen automatically.
- Remove Mark: otherwise the fab prints an order number somewhere on the board.
