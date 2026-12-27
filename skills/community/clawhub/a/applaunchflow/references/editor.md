# Preview drafts and edit saved designs

## Choose the right starting point

- Resolve the project, variant and language from actual tool results. The project ID is called `generationId` on design tools. Keep the explicit variant for saved designs. Omit variant IDs for unsaved drafts. Check the live schemas, especially on older hosts.
- For personalized template browsing, follow the screenshot or graphics picker guide. Open the existing variant when the user asks for changes. A picker selection already creates a variant.
- For a requested [custom screenshot set](custom-screenshots.md), inspect real captures. Use `compose_screenshot_layout` for dashboard templates, gallery drafts and native edits across devices when exposed. Review the unsaved result with `preview_layout`. When the user wants to save a new design, create an empty screenshots variant via `create_variant` if needed. Check capacity first. Pass both phone and tablet layouts to `save_layout` as described in the custom guide. Keep missing device captures explicit. Leave the active variant alone unless switching was requested. The first variant becomes active automatically.
- For an existing design, read the current state before proposing changes. Call `get_editing_reference` with feature `screenshots` or `socialGraphics` and fetch a specific `symbol` from its index when needed. Keep the real UI and its typography readable. Choose a single benefit for each slide and let the capture demonstrate it.

## Compare unsaved screenshot drafts

Inspect revisions with `preview_screenshot_set` and `projectId` plus a saved `variantId`, `draft` or complete `layout`. Resume pending jobs with only `projectId` and `previewId`. Check the JPEG across neighboring screens (up to ten). Use `preview_layout` as fallback.

Keep each candidate in memory. Start with a complete Layout from the editing reference or copy one device layout from `get_layout`. For example, copy `data.layout.mobile_layout` and change the headline on that copy. Do not send the translation wrapper.

1. Pass `projectId` and the full candidate as `layout`. Use project-relative asset paths. Omit `variantId` and `readReceipt`. Choose the matching `device` (phone, tablet or desktop), `platform` and `language` as needed.
2. Request the same zero-based `screens` for each option, up to six for the widget. Keep neighboring screens in the document for panoramas and overlapping artwork. Omit `displaySize` to preserve the draft canvas or set it to inspect a store size.
3. Inspect the rendered image in model context, or use `view_review_snapshot` if a snapshot ID is available. The widget does not send follow-up messages. Compare readability, cropping, spacing and the feature each image demonstrates. Revise the draft and preview the changed screens again. Keep the preferred layout locally because the preview returns no saved design or edit receipt.
4. Stop after showing the options for a comparison request. To apply a selected change to an existing design, read its latest state again and make a scoped edit. Never create a temporary variant just to preview.

## Review the exact selection

- Check the live schema first. On a widget host with app tool calls, add
  `"review":true` to `preview_layout` or a single `get_graphics_format`.
  Immediately call `view_review_snapshot` with exactly the returned `data.review`.
  The widget shares one temporary PNG. Only the uploading user can retrieve
  it once within 15 minutes. Retrieval deletes the PNG immediately.
- With browser access but no widget, use `browserPreview:true` instead of
  `review`. Open the private `data.previewUrl` once within five minutes.
  Inspect every image on the page. The browser renders locally without
  uploading a PNG. Never include a bearer link in the final answer.
- If rendering is still in progress, retry the same reference once. If the
  host only supports direct image context, inspect those pixels. Report
  missing pixels or substituted fonts explicitly. Never replay a save.
- For creative exploration, compare two distinct drafts with the same real
  captures, target, locale and screen indices. Change composition, hierarchy
  or imagery before fine-tuning color. Examine the first three as a strip and
  recheck problem screens individually. Keep the selected editable layout.
- Align headline baselines, device scale and gutters where the design repeats.
  Use intentional crops. Keep frame edges clear of accidental tangents and
  check each UI spotlight for duplicate text underneath it.

## Choose photography and panoramas

Search `search_stock_photos` with a concrete subject and lighting. Compare
Pexels and Unsplash, using `landscape` for a strip or `portrait` for a single
screen. Inspect thumbnails when available. Choose a photo with space for
copy and a focal point away from screen seams. A matching caption alone is
insufficient. Use existing project assets for a read-only exploration.

When project imports are in scope, provide the exact provider and
`importInput` to `import_stock_photo`. Retain the returned path and attribution.
For a draft, use a `panoramaBackground` update operation on
`compose_screenshot_layout`. For saved work use `transform_layout` for
screenshots or `transform_graphics` for social formats after reading the target.
For that update operation set `imageUrl` and `storagePath` to the returned
project path. For a raw screenshot preview layout keep the path in `storagePath`
and set `imageUrl` to an empty string. Choose actual
`screenIds` from this layout, or omit them for all screens. Check the affected
screens for existing background images or gradients that hide the panorama.
Inspect fit, vertical offset, contrast and seams across adjacent screens.

## Inspect options before choosing IDs

Use `browse_editor_catalog` with a section. For long lists keep the same filters and send the returned `nextOffset` as `offset` until null. Inspect a relevant visual sheet via `preview_editor_catalog`, for example `{"sheet":"devices-3d-poses"}`. Use exact IDs and compatible finishes from the returned catalog.

| Intent | Approach |
| --- | --- |
| Straight-on device | Select a matching model in `3d_devices`. For example, use `{"model3D":{"modelId":"iphone-18-pro-max","finish":"black","rotationX":0,"rotationY":0,"rotationZ":0}}` on an iPhone screenshot. Use the node's scale and center position. |
| Angled device | Start from a pose recipe. XYZ angles use radians. A small negative X tilts the top back. Positive Y turns right. Keep UI readable and check edge cropping. Node rotation and tilt use degrees. |
| Handheld | Filter `handheld_devices` by family, lighting (`appearance`) and orientation. Preview one exact `handheldVariant`, including its `-mirrored` suffix if needed. Apply the returned `variant3D` and compatible `phoneId`. A transform clears the 3D model and adjusts scale for a calibrated grip. |
| Frameless | Set `variant3D` to `none` and remove an overriding model. Watch and TV use their dedicated frames. Preserve existing Classic 2D frames during unrelated edits. Never introduce Classic 2D by clearing a model or using a bare device ID. |
| Highlight UI | Inspect `spotlights_and_effects` for a magnifier or a flat detached UI detail. Use `cleanStatusBar`, `screenBorder` or blur only when needed. A flat spotlight is independent of the device frame. |
| Artwork and proof | Use `design_elements` for illustration `annotationId` and `curated_elements` for `curatedElementId`. Use `social_proof` on rating nodes only with verified claims, quotes or scores. Never copy example claims. |
| Theme | Check `settings_and_backgrounds`. Use layout `themeColors` for linked roles. Preserve color references and text fit rules. Discover exact families via `list_fonts`. |

## Make the smallest complete edit

1. Call `get_layout` with `generationId`, `variantId` and explicit `language`. Inspect `data.layout`. For screen seven on tablet, add `"previewLayout":"tablet","previewScreens":[6]`. This focuses the widget and leaves the editable document complete. Preview scope never restricts a write.
2. Resolve actual screen IDs and node IDs. Tool indices start at zero. Pass the same target and returned `readReceipt` to `transform_layout`. Set `layouts` explicitly for tablet or desktop. For a single size use `formatId` alone in place of `layouts`. Re-read before each subsequent write.
3. Put screen scope inside the operation's `target`. Without a node ID every matching node in scope can change. This example edits just one text run after confirming its path and IDs in the read.

```json
{
  "type": "update_node",
  "target": {"nodeType":"text","selector":"screenId:cover","nodeId":"headline"},
  "changes": {"richContent.content.0.content.0.text":"Breathe at your pace"}
}
```

- For a local color swap use `replace_color` with `target: {"nodeType":"screen","screens":[6]}` and `changes: {"find":"#171717","replace":"#27214A"}`. For an entire design, explicitly select all screens.
- To reorder slides use `reorder`, `target: {"nodeType":"screen"}` and `changes.order` containing the complete list of screen IDs in reading order. To reorder layers, target their collection within one screen and supply node IDs back to front. Use `bring_to_front` to cross node families.
- Add a screen and its nodes as ordered operations in one batch, targeting the new ID with `screenId:<id>`. Use project-relative asset paths. Replacing a screenshot path clears both platform overrides unless the operation specifies `platform`.
- For a full screenshot save, map `mobile_layout` and `tablet_layout` to required `mobileLayout` and `tabletLayout`. Preserve IDs and untouched properties. Omit `desktopLayout` and `formatLayouts` to retain them. Explicit null clears desktop and an empty format map resets every override. `save_layout` takes no receipt.
- For graphics, read `get_graphics_format` for each relevant format and language. Use `transform_graphics` with explicit formats for scoped edits. A direct `save_graphics_format` needs the matching receipt and one complete screen at that format's canvas dimensions. With `syncFrom`, list unique destination IDs in `formats` and exclude the source. Omit `formats` only when the user intends to replace every other design.

## Inspect the result

For a saved design, call `preview_screenshot_set` with `projectId`, `variantId` and `language`. Add `"platform":"android","displaySize":"play-high","screens":[0,1]` for the first two Google Play screens. Use **Refresh preview** if assets expire. Read `get_layout` with `generationId` before editing to obtain a fresh receipt.

Inspect the actual rendering before claiming a visual check. When the widget supplies a snapshot ID, use `view_review_snapshot`. If neither widget nor browser preview works, link the saved design in the dashboard or explain that the unsaved draft could not be inspected. Never repeat a write or export to get a preview. Check typography in the editor if a fallback font appears. Social graphics can still use `render_graphics` in preview mode.

Check the story at thumbnail size and inspect the result for clipped copy, unintended overlaps, frame choice, image assignments and platform overrides. Correct the saved design and recheck. Return the actual editor link and identify any sizes or locales left unverified. Label any separate local concept clearly.
