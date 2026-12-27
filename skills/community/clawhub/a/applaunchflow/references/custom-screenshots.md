# Custom store screenshots

Use this route for an original composition, an illustrated set, a design based
on the examples, or a brief that gives you art direction. Use the
[screenshot guide](screenshots.md) for personalized template browsing, edits
to a saved variant and localization. A custom draft does not need a picker.

## Decide what the first three screens should prove

When the brief is open, infer a direction from the product. Ask only about
missing facts that affect the result. Find the detail that makes each promise
credible. Try different ways to lead, such as a striking result, an interaction
or a human moment. Look at the strip and each panel alone. A visual connection
can come from typography, color, alignment, a shared scene or the progression
of the story. A quiet, consistent sequence can work. No effect is required.


1. Resolve the project, language and devices. Read `get_editing_reference` for
   `screenshots`. Use `list_source_screenshots` and `view_screenshot` to inspect
   the real UI. Identify the payoff, the action and the result. Give each
   capture one job. Keep private content and unverified metrics out of the set.
2. Let the product suggest a visual idea. A recording app might enlarge a
   waveform, while a bird guide could lead with a specimen portrait.
3. For a gallery draft, call `compose_screenshot_layout` with `{}`. Choose
   by visual fit and available assets. For a named example, match
   `galleryExample` to its direction ID (Rook uses `field-guide`). Call again with
   just `direction` to get a brief for its five panels. Use the brief as a
   starting point. Change the copy, rhythm, colors and emphasis to suit the app.
   Keep real UI prominent, especially on the first screen. If a cover needs
   unavailable art, lead with a device panel or choose another direction.

## Set the art direction once per project

Connectors with the art-direction tools let you work like an art director
rather than a layout editor. Check the tool list first. Older connectors skip
this section.

1. Call `get_design_profile`. If it is empty, derive brand roles from the icon
   and the captures. Keep `statusColors` separate: good/bad ranges and alerts
   in the UI keep their meaning and never become the brand accent. Propose
   personality, headline font, device treatment and artwork stance. Use inferred choices provisionally. Only when authorized, `save_design_profile` with `source: "user"` for
   confirmed values. Read it again in later sessions and for every variant.
2. Call `search_screenshot_inspiration` with the app's purpose and the
   desired look, written in English whatever language the user writes in,
   for example `"biological age and lab results, premium, clinical"`. The
   search matches design and purpose, not screenshot copy. Inspect the actual images. For a promising result, use its
   `appId` and zero-based `matchedScreen` (default 0) in `similarTo`. The
   default balances app purpose and layout. Use `mode: "purpose"` to study
   peers or `mode: "design"` for composition across categories. Check
   `reviewedDeviceExamples` for specific handheld, perspective and tilted
   screens. Other style tags apply to the set. Open two or three sequences
   with `get_screenshot_inspiration` and identify the hierarchy, device
   treatment or narrative rhythm worth exploring. Keep the project's palette.
   Never copy another app's UI, wording, awards, ratings or claims.
   When authorized, store chosen references in the profile.
3. Begin each concept from a different dashboard template. The search returns
   three `startingTemplates` with previews, the templates closest to the
   matched sets; any template from `compose_screenshot_layout` with `{}` works
   too. Call `compose_screenshot_layout` with its `templateId` and the
   project's captures as ordered `sources`. The template is a reference, not a
   rule. Keep what serves the idea and freely change layout, devices, type,
   color, elements and rhythm until each concept of the first three screens is
   clearly its own. Vary the idea, not just the color.
   Know the whole toolbox and pick only what the concept needs:
   - 3D iPhone, Pixel, iPhone Duo (folded or unfolded), iPad and MacBook at
     preset or free angles, 82 calibrated hand poses for iPhone, Android and
     Duo, Apple Watch frames, a widescreen TV, frameless UI, and Android tablet
     and desktop Play formats.
   - Social proof as stars, score, laurel rating, laurel award, quote or
     milestone (substantiated claims only), plus App Store and Google Play
     badges.
   - Magnifier spotlights, 182 vector elements, 31 curated illustrations such
     as chat bubbles, message cards, notifications, play buttons, stat cards
     and progress rings, artwork effects, expressive text, gradients, panoramas
     and seamless overflow across screens.
   Browse them with `browse_editor_catalog` and `preview_editor_catalog`, and
   use `get_editor_options` for magnifier, 3D device, handheld, text and shadow
   settings and presets before setting them by hand.
4. For iOS phone concepts pass the template draft to `screenshot_draft` as
   its native layout. Keep the returned draft ID and revision together. Apply
   operations to the latest revision or fork an older one. These references
   expire and are local to a worker. Retain the inputs for recovery.
5. Run `review_screenshot_design` on each draft. Inspect the returned pictures.
   When the tool returns a widget review, pass it to `view_review_snapshot`
   or combine up to three snapshot IDs with `compare_screenshot_designs`.
   Each snapshot can only be read once. Check spacing, hierarchy and background
   seams at store size. Inspect magnifiers individually at detail size for
   confusing duplicates, hidden controls and cut-off labels. Fix and render again.
   A technical check alone cannot establish visual quality.
6. Show the strongest two or three rendered options as A/B/C with short names.
   Explain the difference in one plain sentence and recommend one for the app.
   Let the person pick or mix ideas. If they delegated the decision, proceed.
   Follow a specific edit or a chosen direction directly. Recheck the whole set
   after changes and save only on request.

Anchor artwork to the UI or headline. Remove stray stickers. For linked 3D crops use `presentation: "perspective"` with `rotation: 0` unless a floating card is requested.

Artwork is optional. Use it when the concept needs it, not by default.
Clinical, data-first and photo-led sets often work better without it.
`get_project_artwork` shows the project's four-asset AI pack and can start it
once with `generate: true` and a `direction` that matches the profile. It runs
in the background; keep composing and check back with the returned
`generationJobId`. Use the returned `composeArtwork` unchanged, one hero asset per screen at
most. If the pack is unavailable or does not fit, generate assets with the
host's image model as described below and upload them.

Use a consistent character, palette and style across scenes. Reuse the first chosen transparent asset as a visual reference. Keep this brief under artwork in the profile when persistence is authorized. Check existing packs before requesting generation. Hosted uploads accept HTTPS or base64. Only stdio accepts local paths. Compare concepts at the same scale and rerender the complete sequence after type changes. Save only the selected result when requested. Full export uses allowance and is separate from review.

## Choose the dashboard target and source

- Call `compose_screenshot_layout` with `{}` to see the available templates,
  directions and formats. Check the exposed schema on older connectors.
- Set `platform` to `ios` or `android` and `device` to `phone`, `tablet`
  (including iPad) or `desktop`. Bind captures from the matching `mobile/`,
  `tablet/` or `desktop/` folder and platform. For an independent canvas
  use its `formatId`, such as `android-tablet-play` or `android-desktop-play`.
  Check the target preview separately. Phone brief dimensions are reference
  coordinates. Recheck copy, device crops and joins on wider canvases.
- For a dashboard template use `templateId` and ordered `sources`. Replace
  sample copy and verify the capture order before saving. For a gallery
  direction use `direction` and `panels`. For an existing draft supply
  `layout` with `operations` from `transform_layout` to edit its native layers
  without saving. Omit `formatId` when the layout is already in that format.
- The dashboard builds the layout. Let its client widget render the preview.
  Never rebuild the editor or rasterize frames and artwork in a local script.

## Prepare individual layers

- Browse `list_illustrations` with `source: "shared"`. Search, filter by
  category or style and page with limit and offset. Bind the returned
  `storagePath` as `{"sharedPath":"…"}`. For a project illustration pass its
  relative path. For vector elements choose an ID via `browse_editor_catalog`
  and inspect it with `preview_editor_catalog`. Bind `{"annotationId":"sprig"}`
  or `{"curatedElementId":"person-phone","primaryColor":"#173f38"}` directly.
  No upload is needed. Omit optional slots that add clutter.
- For a custom subject, use the customer's artwork or the host's image tool
  when available and authorized. AppLaunchFlow composes existing images.
  Generate just the subject, with space for the intended crop. Keep UI, type,
  logos and device frames out of generated art. For a cutout, try “One
  botanical ink-and-wash study of a basil stem, entire silhouette visible,
  square, plain white background, no shadow or lettering.” For a circular
  mask, keep the subject inside the middle two thirds of the square.
- Inspect the asset and choose its role below. Hosted transfers use
  an authorized HTTPS source or base64 with a filename. Local paths require
  a local transport. Use the project path returned by the tool.
  Never pass a signed URL or invent a storage path. For a preview-only request
  without upload permission, use existing assets and built-in annotations.

### Choose the layer by what should move together

Reuse existing assets from `list_assets`. For new artwork choose `upload_asset`
fileType by purpose. A generated image can serve any of these roles.

- One backdrop: use `background` and the screen's `backgroundImage` for native
  crop and blur. Plain color or a native gradient may be enough.
- A continuous scene: use one wide `panorama` and layout `panoramaBackground`.
  Plan the crop for the combined aspect ratio. Select actual `screenIds` in
  layout order or omit for all. Check for masking screen images or gradients.
  Keep faces and focal details clear of seams. Review both neighbors together.
- A subject, cutout or overlay that needs independent positioning, effects or
  stacking: use `illustration` and bind its path to the illustration node.
  Keep real UI, editable headlines and devices out of generated backgrounds.

For raw screenshot preview layouts use `backgroundImage: {url: "", storagePath: path}`
or `panoramaBackground: {imageUrl: "", storagePath: path}`. Use the returned
project path for `path`. Retain attribution. See [editor operations](editor.md)
for applying these to a template or existing design.

## Choose the frame and detail

Start with a device model and matching finish from `3d_devices`. For a front
view use zero XYZ rotations. A hand can explain a gesture, scale or real use. Compare the
visible UI against a clean device or frameless crop if fingers take space.
For a hand crossing a seam, enable overflow and check both screens. Do not create Classic frames via `flat`, left or right
presets. For a copied layout, check conversion warnings and inspect every
changed pose. Keep the original saved variant untouched during exploration.

Choose what should catch the eye first. Consider a linked magnifier during
composition, even when the feature is already readable. For example, lift
a tied score out of the dashboard so the rivalry is clear at a glance, or
bring a one-tap action forward while leaving the surrounding workflow visible.
For small details, also try a tighter crop or a larger device.

Measure a complete detail including units on the actual capture. Give
`suggest_magnifier` the pixel crop, dimensions of the image measured, device
`screenshotId` and target width in canvas units. Inspect `spotlights_and_effects`
and `get_editor_options` for styling. Place the linked node above the device
with perspective and rotation 0. Check the projected position after pose
changes. Compare both versions at store size. Keep the spotlight if it makes
the feature stand out or easier to read. Reposition or remove it if the two
copies compete, context disappears or a different element steals attention.

For multiple creative directions, follow the [editor guide](editor.md)
to review each contact sheet before choosing a layout.

## Build a draft

Use this example as the input to `compose_screenshot_layout` after substituting
available paths, supported benefits and the customer's brand colors.

```json
{
  "direction": "greenhouse",
  "colors": {"#143e2b": "#173f38"},
  "panels": [
    {"panel": 2, "sources": ["mobile/ios/today.png"], "copy": ["Water on\ntime"]},
    {"panel": 1, "copy": ["Fresh\nherbs", "YOUR KITCHEN GARDEN"], "artwork": {"feature": "illustrations/basil.png"}},
    {"panel": 3, "sources": ["mobile/ios/growth.png"], "copy": ["See new\nleaves"], "artwork": {"ruler": {"annotationId":"sprig","primaryColor":"#173f38"}}}
  ]
}
```

- `panel` numbers are one-based. Supply 1–10 panels in story order. Keep
  linked spreads together. Repeat or omit independent panels as needed.
  Use one source for each device or isolated UI detail in the brief.
- Each `copy` entry becomes a separate editable block. Use the roles in the
  brief to place the headline, labels and captions in order. Use `\n` for intentional line breaks. Follow suggested line lengths and
  preview the result. Shorten crowded copy first. For a small fit adjustment,
  use panel `titleScale` (0.7–1.15) and recheck. For a different title family,
  check `list_fonts` and supply `titleFont`.
- When the brief calls for `focus`, measure the UI on the actual capture.
  Divide left and width by image width, top and height by image height.
  A 600 × 200 row at (100, 800) on a 1000 × 2000 capture gives
  `{"x":0.1,"y":0.4,"width":0.6,"height":0.1}`. Check for clipped controls.
- For finer placement, edit the returned `data.layout` in memory. Consult the
  layout schema and inspect `browse_editor_catalog` and `preview_editor_catalog`
  before choosing new devices or elements. Keep layers separate. On an older
  connector use the [editor workflow](editor.md) with a complete native Layout.

## Inspect, revise and save

1. Call `preview_screenshot_set` with `projectId` and the complete `layout` or `{"composition": inputs}` as `layout`. Resume with `projectId` and `previewId`. Inspect the JPEG. For fallback use the [editor workflow](editor.md). Check the first three as a strip, line wraps, contrast, clipping, device
   edges, adjacent seams and whether each claim matches the screen.
2. Fix issues in memory, re-preview changed zero-based `screens` and any
   neighbors, then check the full set. For comparison or preview requests,
   stop here. Report missing visual verification if rendering is unavailable.
3. When saving a new design is requested, check variant capacity and use
   `create_variant` with `contentType` set to `screenshots` once. Keep its ID.
   The first variant becomes active automatically. Leave existing variants
   intact. If saving fails, reuse the same empty target after checking state.
4. Use `save_layout` with `projectId`, explicit `variantId`, source `language`,
   `mobileLayout` and `tabletLayout`. Use the exact reviewed Layout or the
   same compact gallery wrapper for any matching slot. Use `desktopLayout`
   for desktop. For `formatLayouts`, preserve the complete existing map and
   replace just the requested key. Omit the map to keep all overrides. For a reviewed iOS phone revision use `mobileLayout: {draft}` if supported. Otherwise send the full reviewed layout. Only for a **new empty iOS variant with no tablet design**,
   the unused tablet canvas can be
   `{"template":"default","platform":"ios","canvasWidth":2048,"canvasHeight":2732,"backgroundColor":"#ffffff","screens":[]}`.
   For existing designs read `get_layout` first, prefer scoped edits, preserve
   every untouched layout and omit independent format and desktop overrides.
5. Use `preview_screenshot_set` with the saved variant ID for further inspection.
   If the host supplies no pixels or snapshot, say so briefly and share the
   editor link. Never repeat a save just to get an image.
   For requested exports check `get_plan_usage` and follow the screenshot
   guide's export limits. Never substitute preview images for store files.
