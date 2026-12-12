# 3D printing a logo

From the Proofscene guide https://proofscene.com/guides/how-to-3d-print-a-logo/?ref=skill-3d-logo and the Logo to
STL tool https://proofscene.com/tools/logo-to-stl/?ref=skill-3d-logo.

## Contents

1. The file
2. Width and depth
3. One color or several
4. Check the file
5. Slicer steps
6. Fixes for common problems

## 1. The file

- Start from the cleanest logo there is: an SVG, a PDF or a sharp transparent PNG. The Logo to STL tool takes the
  company's website, an upload (PNG, JPG, WebP or SVG) or a typed name (heavy lettering, for name keychains).
- The STL is one solid with a flat back, in millimeters. The 3MF holds one part per color, in millimeters, with the
  raised colors listed after the color they sit on.
- The logo's longer side is exactly the width picked, so there is nothing to scale in the slicer.

## 2. Width and depth

| Object | Width | Depth |
|---|---|---|
| Keychain or bag tag | 50 mm | Thick (add the ring hole in the slicer) |
| Fridge magnet, badge or pin | 50 mm | Standard (glue the magnet or pin to the flat back) |
| Gift tag, ornament, name badge | 80 mm | Standard |
| Desk sign, coaster, shelf logo | 100 mm | Standard |
| Office sign or plaque | 150 mm | Standard |
| Wall sign, shop counter, booth | 200 mm | Standard or Thick (check the bed holds 200 mm) |

Fine lines and small text print best at 100 mm and up: a detail 1% of the logo's width is 0.5 mm at 50 mm and 1.0 mm
at 100 mm, and a 0.4 mm nozzle lays lines about 0.4 mm wide.

## 3. One color or several

- **One color:** the STL.
- **Several colors on a multi-material printer** (an AMS, an MMU or a toolchanger): the 3MF; each color is its own part.
- **Several colors on one nozzle:** print the STL and change filament at the layer where the raised colors begin.

## 4. Check the file

```bash
python3 scripts/stl_info.py logo.stl --expect-width 100
python3 scripts/stl_info.py logo.3mf --expect-width 80
```

It reports the size in millimeters, the triangle count, the number of parts (3MF), and whether the mesh is closed
(`watertight`, `open_edges`, `non_manifold_edges`). `width_matches: true` confirms the export width. Under 5 mm wide
usually means the file is in meters or inches (a 3MF states its unit, and the sizes are converted to millimeters). Add `--strict` to
fail on open edges, flipped or empty meshes, or any check the script had to skip.

## 5. Slicer steps

| Slicer | One color | Several colors |
|---|---|---|
| Bambu Studio | Open the STL, slice | Open the 3MF; right-click each part and pick its filament, or press 1 to 9; the AMS maps colors to spools |
| OrcaSlicer | Open the STL, slice | Open the 3MF; give each part its filament; without a changer, add a manual filament change (M600 or PAUSE) |
| PrusaSlicer | Open the STL, slice | Open the 3MF; set each part's extruder for an MMU; one nozzle: add a color change on the layer slider |
| UltiMaker Cura | Open the STL, slice | Pause at Height (post-processing script) at the layer where the colors begin, then swap filament |

Typical settings for a logo: 0.2 mm layers, 2 to 3 walls, the flat back on the bed, no supports.

To put the logo on another model: add it as a part (PrusaSlicer: right-click the object, Add part, SVG), or import
the STL or 3MF and place it on the model's face.

## 6. Fixes for common problems

| Problem | Fix |
|---|---|
| The holes in letters fill in | Start from a model built from the logo's shape (the tool's STL or 3MF), not from an SVG the slicer interprets |
| Two colors fight over the same space | Keep every color a separate part (the tool's 3MF does) |
| Imports come out wrong or in pieces | Bring the logo in as one model with one part per color, in millimeters |
| Non-manifold edges reported | Export the model again from the logo rather than patching a broken mesh |
| Engraved text will not fill with a second color | Raise the second color instead of engraving it |
| Thin lines vanish when sliced | Print larger, or choose the Thick depth |
