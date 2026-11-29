# Keyword Caption Build motion specification

Words reveal consecutively in a pre-laid two-line caption; selected tokens retain a different color while previous words stay in place.

## Inputs and geometry

Use one or two short lines and exact accentWords tokens. Selected words use heavier pale accent text and a fine underline over the lower-third footage shade; there are no word tiles. Words reveal in place without changing line geometry.

Supply a continuous local presenter/background take at least 6.8 seconds long with `--media`. Never loop a shorter take. Keep videos muted; narration is a separate asset.

## Authored direction and timing

Removed every word tile. Plain 58 px broadcast-style captions sit together on a quiet lower-third shade, while selected words gain weight and a fine underline so monochrome remains meaningful. Words appear in place without bouncing.

Caption begins 0.7 s; words accumulate over 3.25 s; no word moves after entering and the complete sentence holds through 6.8 s.

Use HyperFrames only. Keep the Google font assets local and preserve the static light-grey grid on every canvas. A quiet final reading hold is intentional; do not add arbitrary ambient movement. Review real rendered frames around the principal change, not only the poster.

## Verification

Use the deterministic HyperFrames at 30 fps in each of the four aspect ratios. Keep identical content and movement across all three palettes. Verify full-frame entry, every edit or relationship change, and the final reading hold in rendered frames. Check actual text bounds, readable contrast, connector endpoints and media alignment. Intentional camera clipping or foreground occlusion is limited to the named layers; it does not excuse unreadable labels. Use bundled generated imagery or the user's supplied replacements for image content, and editable geometry for diagrams; do not fabricate metrics or source evidence.

## Image material contract

Use the raster defaults in `default-image-slots.md` when no image reference is supplied. User replacements through `--images` override only their named slots. Preserve the reference's image-rich material: photos, avatars, covers, document imagery and content thumbnails must not become HTML drawings or placeholder text lines. Text labels, real charts, controls and motion remain editable. Generated default imagery is illustrative, not factual evidence. See `image-policy.md` for generation, provenance and replacement details.
