# Polygon Scene Wipe motion specification

Full-frame black and light polygon masks expand from edges across the old scene, expose a centered interstitial title, then reverse their cover-and-reveal sequence over the next scene.

## Inputs and geometry

Two large complementary corner polygons cover each edit. The middle title and next scene become visible only while the masks cover their switch. Keep all three supplied text stages.

This is a graphic-only composition; a presenter file is not required.

## Authored direction and timing

Both diagonal passes are shortened to decisive cover/open edits. The interstitial is condensed uppercase with an angular stamp and separate ordinal; before and after remain broad calm statements without a slow generic entrance.

First cover 0.94–1.22 s/open 1.24–1.54 s; stamp 1.31–1.65 s; next cover 3.94–4.22 s/open 4.24–4.56 s; final reading hold.

Use HyperFrames only. Keep the Google font assets local and preserve the static light-grey grid on every canvas. A quiet final reading hold is intentional; do not add arbitrary ambient movement. Review real rendered frames around the principal change, not only the poster.

## Composition constraints

Both future scenes begin at CSS opacity zero. Switch the outgoing scene at the fully covered points, 1.22 s and 4.22 s; opening the masks must never reveal the previous text underneath the destination. The middle ordinal is unboxed type.

## Verification

Use the deterministic HyperFrames at 30 fps in each of the four aspect ratios. Keep identical content and movement across all three palettes. Verify full-frame entry, every edit or relationship change, and the final reading hold in rendered frames. Check actual text bounds, readable contrast, connector endpoints and media alignment. Intentional camera clipping or foreground occlusion is limited to the named layers; it does not excuse unreadable labels. Use bundled generated imagery or the user's supplied replacements for image content, and editable geometry for diagrams; do not fabricate metrics or source evidence.

## Image material contract

Use the raster defaults in `default-image-slots.md` when no image reference is supplied. User replacements through `--images` override only their named slots. Preserve the reference's image-rich material: photos, avatars, covers, document imagery and content thumbnails must not become HTML drawings or placeholder text lines. Text labels, real charts, controls and motion remain editable. Generated default imagery is illustrative, not factual evidence. See `image-policy.md` for generation, provenance and replacement details.
