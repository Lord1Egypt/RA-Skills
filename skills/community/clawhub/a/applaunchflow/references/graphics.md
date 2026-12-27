# Social graphics for apps

Follow the [editor workflow](editor.md) for catalog choices, scoped changes and focused previews.

Use `model3D` for new devices and frame changes. Choose a catalog model and finish, with all three rotations set to zero for a straight-on view. Phones can also use a calibrated `handheld-<id>` pose. Use `variant3D: "none"` for frameless UI. Keep existing Classic 2D frames on unrelated edits. Never add one by clearing `model3D`, using `flat`, or supplying a device ID alone.

## Design for the placement

- Choose what the image should accomplish and where it will appear. A launch
  post can announce availability, an update graphic can show a single new
  feature, and a Story can demonstrate one action and link to the app.
- Start with one message and one legible piece of app UI. For a weekly planner,
  pair “Plan your week at a glance” with the current calendar view. Use other
  art to support the app's identity, while keeping the on-screen evidence
  recognizable.
- Recompose each format. Give a vertical Story room for overlays and keep
  important elements clear of platform controls. A feed image needs a crop
  that works at thumbnail size. A wide banner or link preview can pair a
  concise headline with a single larger UI crop. Check the current
  placement's dimensions and safe areas before export.
- Keep one brand system across placements, while adjusting text size,
  composition, and call to action. Use accurate store badges only for the
  destination and availability the user has confirmed. Keep localized text
  and UI aligned.
- For a Google Play feature graphic, match Play Console's native dimensions
  and use a composition that still works under the optional video play
  button. Verify current placement and file requirements. [Google Play feature graphic guidance](https://support.google.com/googleplay/android-developer/answer/9866151?hl=en).

## Produce in AppLaunchFlow

- **New design.** Resolve the project, source captures, and primary placement.
  In `get_editing_reference` for `socialGraphics`, use the current
  `SOCIAL_FORMATS` definitions for the format IDs, dimensions, and export
  rules. Run `prepare_social_graphics_styles` once with the selected
  screenshot paths. Most styles take 3–7 captures. The App Store header
  supports 1–7. For a graphic with too few sources for the picker, compose it
  in the editor with the assets available. Display the returned picker or call `browse_social_templates`
  with the prepared `generationId`, `catalogKey`, and primary format when the
  host needs that display step. The user chooses a style in the picker, which
  creates the variant. Use `apply_social_graphics_style` for explicit choices
  passed outside the widget.
- **Edit or adapt.** Use `get_graphics_format` and its fresh receipt with
  `save_graphics_format` for a single format in the selected language. Keep the
  complete layout and its native canvas dimensions. Use a scoped
  `transform_graphics` for supported changes across requested placements.
  `syncFrom` replaces target layouts, including custom compositions, so use
  it only when that matches the requested scope.
- **Localize and check.** Inspect existing languages before
  `translate_graphics`. That tool translates layout text. To localize the UI
  inside a graphic, bind the matching screenshot in the target language and
  format. Use targeted edits to preserve a manually composed translation.
  By default in widget hosts, `get_graphics`, `get_graphics_format`,
  `save_graphics`, `save_graphics_format`, and `transform_graphics` render
  client-side in the preview widget and can supply a `snapshotId` for
  `view_review_snapshot`. Without a widget use `get_graphics_format` with
  `browserPreview:true` and inspect the private link locally. Only fall back to server-rendered `render_graphics`
  in preview mode when neither client preview works. For delivery, render in export
  mode and verify the native size and file type for each placement, including
  App Store header and search creatives if requested.
