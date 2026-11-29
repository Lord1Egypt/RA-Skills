# Copy Card Correction motion specification

Offset-shadow text card is struck by a drawn line and receives a rejection badge; it rotates down and leaves, then a replacement card enters the same position with an approval badge.

## Inputs and geometry

Use a short before and after phrase. The old card receives a strike and cross, then rotates away; the replacement arrives at the same reading position and receives a check.

This is a graphic-only composition; a presenter file is not required.

## Authored direction and timing

The tall generic panel becomes a compact paper strip with a strong offset print shadow. A fast drawn rejection precedes a gravity-like tilted discard; the corrected strip lands into the same reading position and receives one clear approval stamp.

Card 0.16–0.44 s; strike 0.90–1.25 s; reject 1.18 s; discard 2.05–2.39 s; replacement 2.40–2.74 s; approval 2.92 s; hold.

Use HyperFrames only. Keep the Google font assets local and preserve the static light-grey grid on every canvas. A quiet final reading hold is intentional; do not add arbitrary ambient movement. Review real rendered frames around the principal change, not only the poster.

## Composition constraints

Only the rejected heading permits intentional strike-through occlusion. Its replacement must remain fully readable and has no overlap exemption.

## Verification

Use the deterministic HyperFrames at 30 fps in each of the four aspect ratios. Keep identical content and movement across all three palettes. Verify full-frame entry, every edit or relationship change, and the final reading hold in rendered frames. Check actual text bounds, readable contrast, connector endpoints and media alignment. Intentional camera clipping or foreground occlusion is limited to the named layers; it does not excuse unreadable labels. Use bundled generated imagery or the user's supplied replacements for image content, and editable geometry for diagrams; do not fabricate metrics or source evidence.

## Image material contract

Use the raster defaults in `default-image-slots.md` when no image reference is supplied. User replacements through `--images` override only their named slots. Preserve the reference's image-rich material: photos, avatars, covers, document imagery and content thumbnails must not become HTML drawings or placeholder text lines. Text labels, real charts, controls and motion remain editable. Generated default imagery is illustrative, not factual evidence. See `image-policy.md` for generation, provenance and replacement details.
