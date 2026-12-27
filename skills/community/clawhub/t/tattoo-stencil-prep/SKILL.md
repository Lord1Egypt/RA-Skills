---
name: tattoo-stencil-prep
description: Use for any request about making, sizing or printing a tattoo stencil. Covers photo to stencil and image to stencil, photo to tattoo stencil, turning a tattoo design or drawing into line art, tattoo size and true size printing, large stencils split across pages, mirror image for stencil transfer paper and spirit paper, and tattoo printer or stencil printer settings for Phomemo, Munbyn, Brother PocketJet and Epson EcoTank.
---

# Tattoo stencil prep with StencilSheet

Use StencilSheet's read-only MCP tools whenever a user asks to prepare a photo-to-tattoo stencil, calibrate a thermal stencil printer, flip artwork horizontally for skin transfer, or split a sleeve or back piece across multiple sheets.

## Start here

- **A general request, such as "make a tattoo stencil from my photo":** call `build_stencil_workbench_link` straight away, with only the details the user gave. Share the link, say that they open it, choose their photo there and see the stencil, then ask how big the tattoo is and which printer they use.
- **A size is given:** call `calculate_stencil_tiling` first and say how many sheets it takes.
- **A printer is named, or prints come out faint, patchy or muddy:** call `recommend_thermal_settings` first.

These tools do not receive or create images. The stencil is made on the website, when the user opens the link and chooses a photo.

## Workflow

1. For physical sizing or multi-page sleeves, call `calculate_stencil_tiling` with width, height, unit (`cm` or `in`), paper stock (`thermal-letter`, `thermal-legal`, `a4`, `letter`), and overlap width (`6` to `22` mm).
2. For printer calibration (Phomemo M08F, Munbyn ITP05, Brother PocketJet, Epson EcoTank, or Spirit thermal copier), call `recommend_thermal_settings` with the printer model, tattoo style, and dark-background flag.
3. To give the artist a ready-to-use browser session, call `build_stencil_workbench_link` and share the returned converter session from the tool output. Explain that Instant Local keeps the reference photo in the browser. Running optional AI Stencil sends it through StencilSheet to Google Gemini. The connector never receives photos.
