# Alignment, order and pacing

## Estimating the anchor (step 5)

- Look at each image and mark the shape's centre and radius in source pixels. Work from the file you downloaded, not a thumbnail and not the original's listed size (Commons `iiurlwidth=2400` images are smaller than the catalog width). Write down the size you measured against.
- For a near-circle (a plate seen at a slight angle), use the radius of the larger axis so the whole shape fits the target.
- For a triangle, star or arch, use the centre of its bounding box and half of the longer side as r.
- After the manifest is written, run `python scripts/preview_anchor.py manifest.json`. It draws a magenta circle and a green crosshair on a contact sheet (`preview-anchors.png`). Nudge cx, cy, r until each ring hugs the shape, then re-run the preview. A 3% error is visible as drift in the cut.
- Automatic edge-to-background tricks often miss on objects that already fill the frame. Trust the contact sheet, not a first guess.
- If the shape is cut by the image edge or hidden by something, drop the image. A good miss is better than a drifting anchor.

## Target

Default target is the frame centre with radius 0.38 of the shorter side (`"target": {"cx": 0.5, "cy": 0.5, "r": 0.38}`). A smaller radius, including the old 0.28 default, often leaves the source as a sharp rectangle floating on a blurred copy of itself. `check` warns when the placed image does not cover the frame; raise `target.r` or use a tighter crop. Use a smaller r only if the sources are small, because upscaling beyond 4x also gets a warning and looks soft. A circle that already fills a square source needs `r` near 0.5 to cover a square frame.

## Order and pacing

- Alternate dark and bright images, and alternate close-ups with wide scenes, so each cut reads as a change.
- Put the most striking image last; the loop's end is what people remember. An `end_card` (optional, see the manifest at the top of `scripts/build_match_cut.py`) can follow that last shot with a title, on the same ring.
- 10 to 14 shots in 5 seconds (about 0.35 to 0.5 seconds each) reads as a match cut. Fewer than 6 reads as a slideshow.
- Mix at least four libraries.
- Keep the shape word the same across the batch. For a second cut, change it (triangle, star, spiral) and rerun from step 3.
