# Store screenshots

Follow the [editor workflow](editor.md) for catalog choices, scoped changes and focused previews. Inspect the stitched JPEG from `preview_screenshot_set` first. Resume pending requests with only `projectId` and `previewId`. Use `preview_layout` with a full unsaved `layout` or a saved `variantId` for client-side previews.

Use `model3D` for new devices and frame changes. Choose a catalog model and finish, with all three rotations set to zero for a straight-on view. Phones can also use a calibrated `handheld-<id>` pose. Use `variant3D: "none"` for frameless UI. Keep existing Classic 2D frames on unrelated edits. Never add one by clearing `model3D`, using `flat`, or supplying a device ID alone.

## Build a story from the actual app

1. Confirm the store, device families, locales, and target audience. Compare how
   the first few images read at the size seen in search and on the product page.
2. Pick one visible benefit per screen. Lead with the clearest payoff, show the
   action that produces it, then use distinct features or results to support the
   story. For a budgeting app, a sequence could show a spending breakdown, a
   budget adjustment, and the resulting progress. Use features that exist.
3. Put short, concrete headlines next to the UI that proves them. Keep treatments
   consistent across the set. Use device frames where they help orientation and
   verify that important UI remains readable at thumbnail size. Use the correct
   device family's captures for each store and placement.
4. Start with the primary locale. Localize captions and capture localized app UI
   where it affects understanding. Inspect text expansion, right-to-left
   direction, line breaks, currency, and the match between translated copy and
   visible controls. Report missing locale captures explicitly.
5. Check the required dimensions, file types, and count per target before final
   export. Apple's screenshots should show the app in use and can include
   explanatory overlays. For Google Play, use Android captures that reflect the
   experience on each target device. [Apple screenshot guidance](https://developer.apple.com/help/app-review/guideline-reference/2-3-3-screenshots/),
   [App Store Connect specs](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/),
   [Google Play preview asset specs](https://support.google.com/googleplay/android-developer/answer/9866151?hl=en).

## Produce in AppLaunchFlow

- **Custom or illustrated set.** Follow [custom screenshots](custom-screenshots.md)
  when the user wants you to design the set, adapt an example or create a
  distinct look. Inspect the actual captures, compose and review an unsaved
  draft, then save only the requested design. Begin each concept from a dashboard template as a loose reference, without the template picker.
- **Personalized template choices.** Resolve the project and use `list_source_screenshots` to pick 3–7
  project-relative source paths in story order for the personalized catalog.
  When only one or two captures are available, make the requested design
  directly in the editor or capture additional distinct screens for a full set.
  Call `prepare_screenshot_styles` once when the catalog inputs are ready. Display the returned picker, or call
  `browse_templates` immediately with the returned `generationId`, `catalogKey`,
  and matching `deviceType` when the host needs a separate display step.
  Reopen that catalog for more review. The user's choice in the picker creates
  the variant. Use `apply_screenshot_style` when the user supplies an explicit
  template choice outside the picker. Verify the generated screen order and
  source assignments against the planned story. The catalog can sort source
  files for caching. After a fresh read, use `transform_layout` with a screen
  `reorder` operation and the ordered screen IDs if needed.
- **Edit.** Read `get_editing_reference` for `screenshots` and `get_layout` for the
  exact variant and language. Use `browse_editor_catalog` and `preview_editor_catalog`
  to browse and visually inspect available 3D device angles/finishes, 82 calibrated
  handheld poses (164 with `-mirrored`), Widescreen TV, 182 vector design elements
  (`annotationId`), 31 curated illustration elements (`curatedElementId`), 6 social
  proof presentations, standalone flat UI spotlights, and artwork effects before
  choosing IDs. Use `transform_layout` with its fresh read receipt for scoped changes.
  Use `save_layout` when the edit requires full layouts and preserve the other device
  families and per-size overrides. Resolve the actual screen and node IDs before
  editing. User screen numbers usually start at 1.
- **Localize.** Check `list_translations` and pass the chosen `variantId` to
  `translate_layouts` for new locales. Use a scoped edit for a correction to
  existing translated copy. Retranslation can replace format-specific edits.
  For localized app UI, use `apply_locale_screenshots` on the intended
  variant, languages, device, and platform. Match each translated frame to
  the corresponding app screen, then preview using those per-language paths
  or the matching locale folders. If the live schema exposes
  `frameAssignments`, pass its previewed variant, language, layout hash, and
  exact frame map for each locale. Use `null` for a frame that should keep its image. Preview again if the
  layout changes. Use a scoped frame edit or the dashboard when the guarded
  apply flow is unavailable.
- **Review and deliver.** By default in widget hosts, `get_layout`,
  `transform_layout`, and `save_layout` render client-side in the preview widget
  and can supply a `snapshotId`. Inspect it with `view_review_snapshot`. Without
  widget support use `preview_layout` with `browserPreview:true` and open
  the private link once in a browser. If both paths fail, share the editor link and disclose the missing visual check. For final files, check `get_plan_usage`.
  If API access or allowance is insufficient, link the requested variant and
  direct the user to **Export** in the dashboard. Otherwise check
  `list_export_formats`, request `render_screenshots` with explicit
  formats and languages, and poll `get_release_render` to completion. Deliver
  the completed artifact and check its format, dimensions, and screen order.
