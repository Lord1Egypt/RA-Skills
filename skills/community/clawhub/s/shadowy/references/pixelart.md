# Shadows token icon language

The target is a crafted, readable miniature with personality. A correct concept still fails if the pixels read poorly. This reference guides generation; it does not claim the model has been fine-tuned or mastered the craft.

## Construction contract

- Logical canvas 18×18. All ink fits inside the centered 10×10 box: x=4..13, y=4..13 (zero-based). Smaller ink is allowed with optical balance. No accidental ink in margins.
- Binary white pixels on black. Hard integer edges; no gray, gradients, antialiasing, glow, texture or subpixel scaling. Preview with nearest-neighbor integer scaling and at 1×.
- Prefer one clear silhouette with deliberate black cutouts. Solid, outline and mixed treatments are all valid. One-pixel details must carry meaning; avoid noise, accidental tangencies and checkerboard texture.
- Use disciplined staircase rhythms for diagonals/curves. Keep holes open and limb/features distinct. Preserve consistent visual weight, but choose structure per concept rather than forcing every icon into a ring.
- A token can be a character or a simple object. Preserve the established characterful direction where requested. NULL's CRT personality should not drift into a speaker or generic sound icon. BYTE's chip silhouette needs clear core and teeth. A 3×3 GRID must read as a grid; a skull's eyes/jaw should remain legible (no nose when specified).
- Letters can be integrated with a meaningful object, never substitute arbitrary glyphs for a weak concept. A sound-wave icon can work graphically even if its megaphone concept needs review. A wave, atom or zipper can each have an intentional miniature silhouette. These are design examples, not a fixed catalog for every future token.

## Generation and validation loop

1. Supply the model a small, relevant set of approved **binary matrices** and paired bad/good corrections, plus token intent. Distinguish exact approved assets (preserve) from fresh concepts. Images alone do not define pixel coordinates.
2. Request a 10-row × 10-column binary matrix (0/1) plus a short concept explanation. Render it deterministically into the centered canvas. Validate row/column lengths, binary values, nonempty ink, bounding box and margins in code. Text from the model cannot waive these rules.
3. Review 1×, enlarged integer scale, positive/negative space and consistency next to approved references. A valid matrix is not proof of quality: test recognizable silhouette, intentional detail and concept fit. Keep rejected work as labeled feedback, never as a positive example.
4. Allow a bounded number of revisions (for example 2), passing precise coordinate-level corrections. If acceptance fails, hold the launch/ask for curation under the configured policy. Never silently relax the grid or replace approved assets.
5. Persist accepted matrix, render hash, model/prompt version, supplied example IDs, validator output and feedback. Use a held-out set of fresh briefs to measure acceptance/revision rates before widening autonomous use. Prompt teaching and shared history are not weight training or guaranteed mastery.

Study references for silhouette, cadence and negative space; create original shapes. External icon catalogs may use larger grids and their own licenses. Do not claim full Figma layer inspection when only previews were accessible. Do not redistribute third-party packs or scraped icons as approved training assets without applicable rights. This skill does not bundle the private curated matrix history: a new operator must supply their own reviewed examples before trusting autonomous generation.

Use the bundled validator with caller-authorized streams:

```sh
python3 scripts/pixelart/validate-icon.py < matrix.json
python3 scripts/pixelart/validate-icon.py --format svg < matrix.json > preview.svg
```

Input is a JSON array of ten binary strings, bounded to 4096 characters. Default output is a JSON validation summary; SVG mode emits the image to stdout and the summary to stderr. `qualityApproved:false` deliberately requires a separate craft review. The helper opens no files and accepts no filesystem paths. The host authorizes the selected input and output paths; shell redirection can overwrite an existing output, so choose an intended task artifact. This replaces the 1.9.0 positional-path/`--svg path` interface without changing pixel validation or rendering.
