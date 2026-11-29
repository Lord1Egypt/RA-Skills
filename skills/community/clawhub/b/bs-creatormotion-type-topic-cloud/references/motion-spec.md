# Topic Cloud Behind Presenter motion specification

Headline is placed behind a separately masked subject; smaller free-position terms grow into a typographic cloud at staggered times, preserving the headline and subject throughout.

## Inputs and geometry

The same-frame alpha matte is required. Use a short topic and up to eight short terms. All typography remains behind the real foreground; the subject and headline persist throughout.

Supply a continuous local presenter/background take at least 6.8 seconds long with `--media`. Never loop a shorter take. Keep videos muted; narration is a separate asset. Image-map keys used by this effect: `presenter-matte`. Replacement image-map values are local file paths; relative paths resolve beside the supplied image JSON. Unspecified raster slots retain their bundled defaults. The generator copies them into the editable project.

## Authored direction and timing

The camera crop and oversized white anchor make the presenter part of the lettering. Related terms now form uneven upper/side/lower clusters with stronger size contrast, instead of uniformly sized labels in a loose frame. Every entered word stays fixed.

Anchor 0.25–0.58 s; cloud terms 0.95–3.74 s; whole arrangement holds with foreground subject consistently above type.

Use HyperFrames only. Keep the Google font assets local and preserve the static light-grey grid on every canvas. A quiet final reading hold is intentional; do not add arbitrary ambient movement. Review real rendered frames around the principal change, not only the poster.

## Composition constraints

Only typography behind the matched alpha subject permits foreground occlusion. Smaller terms stay outside the main headline field and away from other terms. Visible text collisions or a mismatched matte are failures, not permissible layering.

## Verification

Use the deterministic HyperFrames at 30 fps in each of the four aspect ratios. Keep identical content and movement across all three palettes. Verify full-frame entry, every edit or relationship change, and the final reading hold in rendered frames. Check actual text bounds, readable contrast, connector endpoints and media alignment. Intentional camera clipping or foreground occlusion is limited to the named layers; it does not excuse unreadable labels. Use bundled generated imagery or the user's supplied replacements for image content, and editable geometry for diagrams; do not fabricate metrics or source evidence.

## Image material contract

Use the raster defaults in `default-image-slots.md` when no image reference is supplied. User replacements through `--images` override only their named slots. Preserve the reference's image-rich material: photos, avatars, covers, document imagery and content thumbnails must not become HTML drawings or placeholder text lines. Text labels, real charts, controls and motion remain editable. Generated default imagery is illustrative, not factual evidence. See `image-policy.md` for generation, provenance and replacement details.
