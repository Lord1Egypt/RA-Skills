# Question Bubble Pause motion specification

## Shot intent

Turn a spoken question into a short reading pause. The solid balloon and dimensional thinking mark are the two focal points; the blank canvas and fine dark grid support them. This is a graphic shot, not an interface card.

## Timing, 5.2 seconds

- 0.00–0.16: Clear canvas, suitable for cutting from a presenter.
- 0.16–0.44: Balloon settles quickly from a small scale/angle offset.
- 0.25–0.43: The complete question reveals as a phrase. Do not type individual characters.
- 0.33–0.69: Thinking mark enters beside the balloon tail.
- 1.05–1.55: One small change of the mark's angle suggests consideration.
- 1.55–5.20: Still reading hold. The last frame remains usable for an editorial cut.

## Geometry and type

The body and tail are a single filled SVG path. No separate bordered square or overlapping triangle. The tip points down-right toward the thinking mark with visible clearance. The word block stays within the body, never over the tail. Use a deliberately heavy 850-weight Google font, slight forward slant and balanced natural wrapping. The display role is an intentional exception to the general lighter headline weights.

The fixed body permits a short question of 1–110 characters. Font size steps down for longer copy. Validate the actual wrapped output after content changes; split a longer passage into another shot rather than shrinking indefinitely.

## Assets and controls

- `question`: concise original question.
- Image key `thinker`: the bundled generated thinking-face raster, or the user's replacement local image.
- Black & White desaturates the face inside the composition. No source creator image or identity is included.

The generated thinking-face raster and its provider provenance are included in `default-images/manifest.json`. All media stay local and deterministic.

## Acceptance

Inspect the entrance, both tail roots, the tail tip, full question and final hold. The complete phrase must be comfortably readable at thumbnail scale. A quiet hold is intentional. Do not add breathing backgrounds, looping bounces, glows or an empty end fade. Preserve this shot design across palette changes; validate each rendered palette.

## Image material contract

`thinker` supplies the generated raster thinking face. The continuous balloon body and tail remain one editable SVG path, while the character is an actual image. Do not substitute a text glyph or embedded SVG for the character image.

Use the raster defaults in `default-image-slots.md` when no image reference is supplied. User replacements through `--images` override only their named slots. Preserve the reference's image-rich material: photos, avatars, covers, document imagery and content thumbnails must not become HTML drawings or placeholder text lines. Text labels, real charts, controls and motion remain editable. Generated default imagery is illustrative, not factual evidence. See `image-policy.md` for generation, provenance and replacement details.
