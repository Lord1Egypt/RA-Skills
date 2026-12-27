---
name: convert-bead-pattern
description: Convert a PNG or JPEG into a Perler, Hama, Artkal, or MARD bead pattern with an exact bead count list and a coordinate grid.
---

# Convert a bead pattern

Use `convert_image_to_bead_pattern` for photo-to-pattern requests.

## Arguments

- `image`: host file object when the user attaches a PNG or JPEG. This is preferred over pasting a private file URL into the reply.
- `image_url`: public HTTPS PNG or JPEG link, such as an example image on beadpattern.net. Use this only when the user shared a link.
- `brand_palette`: `Perler` (default), `Hama`, `Artkal`, or `MARD`.
- `grid_width`: integer 16 through 96. Default 40.
- `pixelation_mode`: `dominant` (default, most common opaque color in each cell) or `average` (mean opaque color). Pixels with alpha below 128 are empty and are not counted.

The image must be a PNG or JPEG at or below 8 MB and within 4096 by 4096 pixels.

## How to present the result

- Lead with the brand, grid size, and total bead count.
- Include the code, color name, hex, count, and percentage for the colors that are actually used.
- Mention the three cross-brand equivalents returned for each used code when the user is substituting beads.
- The preview card draws the grid. Hover text uses 1-based `(Row, Col)`, the catalog code, the color name, and the hex value.
- `Download Pattern PNG` on the card saves a coordinate sheet with a beadpattern.net watermark.
- `Refine in BeadPattern Studio` opens `workbench_url`. A public `image_url` is passed through as `sourceImage`. A private attachment opens the studio without that private URL.

## Color lookup

Use `lookup_bead_palette_colors` instead of converting an image when the user only wants a match:

- `hex_color`, for example `#FF6B6B`
- `source_brand` plus `bead_code`, using catalog codes such as Perler `80-15206`, Hama `H01`, Artkal `S01`, or MARD `A01`
- `keyword`, an English color name such as `pewter` or `white`

Report the code, name, hex, match type, and delta for Perler, Hama, Artkal, and MARD. If a code is not in the catalog, say so and ask for one of those real codes. Do not guess a short code that the tool did not return.
