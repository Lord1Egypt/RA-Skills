---
name: pdf-proof-diff
description: Compare PDF proofs locally after an edit. Find unexpected PDF changes, locate visible differences and flag pages where a requested edit appears to be missing. Returns JSON for editors and agents.
---

# Compare PDF proofs

A catalog editor requested a spelling fix on PDF page 3. Which other pages changed?

The six-page demo produces this result. See the [full sample report](https://github.com/epistemedeus/pdf-proof-diff/releases/download/v0.1.0/report.json).

```json
{"decision":"review_outside","changed":[3,5],"outside":[5],"missing":[]}
```

Open page 5. A red square appeared near the lower right even though the words stayed the same. Review all of page 3 too. The spelling fix could share the page with another change.

## Your own proof

Confirm the baseline, completed export and expected **one-based PDF positions** including covers and blanks. Resolve any printed folio to its PDF position first. Ask if the mapping is unclear. Keep the original scope for each run. Never expand it to fit the result.

## First use

Use trusted, readable, static local PDFs with matching pagination and normal 1/72-inch units. Keep documents and results private. Use Python 3.11+ and a compatible, verified pypdfium2 5.15.2 wheel. Stage the wheel from PyPI separately, checking its SHA256 against the release for your platform. Stop if unavailable. No network is needed here.

From the skill directory, choose fresh private paths for the environment and sample. Replace the wheel path with its actual filename. These shell examples use pip with `--python` support. On Windows use the environment's `Scripts/python.exe`.

```sh
python3 -I -m venv --without-pip local
python3 -I -m pip --isolated --disable-pip-version-check --python local install --no-index --no-deps --only-binary=:all: /path/to/verified.whl
python3 -I scripts/sample.py demo
local/bin/python -I scripts/proof.py demo/before.pdf demo/after.pdf --allow 3
```

The generator alone needs only Python. Expect exit 1 with changes on 3 and 5. Inspect the extra square on 5. For a different pair try `scripts/sample.py second --pages 12 --fix 8 --mark 0` with Python and compare allowing 8.

## Each export

```sh
local/bin/python -I scripts/proof.py "baseline.pdf" "revision.pdf" --allow 8,12
```

Capture fresh stdout and exit status together. Never redirect to an input. The helper reads both files and writes one JSON object to stdout. It saves no report, text or page images. Discard prior results before retrying.

| Decision | Exit | Action |
|---|---|---|
| `review_outside` | 1 | Hold and inspect every `outside` page. Also check `missing`. |
| `check_missing` | 1 | No visible change on one or more expected pages. Verify the files, positions and edit. |
| `review_allowed` | 0 | Visible changes match the expected page list. Inspect every allowed page in full for the requested correction and collateral edits. |
| `incomplete` | 2 | Stop. Check `reason`, correct the inputs or renderer and rerun both files. |

Treat absent or malformed JSON, crashes and inconsistent status as incomplete. Count changes and geometry differences stop comparison. Geometry errors identify the first affected position with before and after values. For reflow or reordered pages, establish alignment manually.

Report `changed`, `outside` and `missing` as PDF positions. Give folios separately only when verified. In `locations`, each `box_px` encloses all changed pixels on that page, measured from the displayed top left as [left, top, right, bottom], excluding right and bottom. Use `canvas_px` to scale to a local preview. Multiple edits may share one box. **Always review all allowed pages**, even when outside changes take priority. Never infer content correctness, approval or retailer acceptance.

## Coverage

Both files use the same PDFium view, white background, annotations enabled and two pixels per canvas unit (normally 144 dpi). Any color byte difference counts. Rotation, size, visible bounds and reported media, crop, trim, bleed and art boxes must match exactly. Inherited boxes, custom UserUnit, rounding, missing fonts, layers and renderer repair can hide or introduce differences. Metadata, invisible text, off-crop marks, fine detail, separations and press output require separate checks.

Use flattened forms. Skip encrypted, damaged, untrusted or dynamic documents. Limits per file are 64 MiB and 1 to 1000 pages. Each page allows up to 3600 units per side and 12 million rendered pixels. Complex PDFs can still exhaust resources. Use stable local files during comparison.

Original skill files licensed under MIT-0. The separately installed renderer has its own terms.
