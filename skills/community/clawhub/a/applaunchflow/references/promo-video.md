# App promo videos

## Choose the format before storyboarding

- **App Store App Preview.** Build a 15–30 second cut from actual screen
  recordings of the app on the target device. Keep important actions visible
  with sound off and use explanatory overlays where they help. Select a poster
  frame that makes sense on its own. Check the target display, orientation, and
  codec against Apple's current specs. Reserve 3D device animation, lifestyle
  imagery, and cinematic shots for separate marketing edits. [App Review Guidelines §2.3.4](https://developer.apple.com/app-store/review/guidelines/#accurate-metadata),
  [App Preview specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications/).
- **Google Play preview video.** Show the Android app in use and make the
  opening understandable muted. The store listing takes a single embeddable
  YouTube video URL. Verify visibility, ads, and availability against the
  current requirements when publishing is in scope. [Google Play preview video guidance](https://support.google.com/googleplay/android-developer/answer/9866151?hl=en#promo_video_requirements).
- **Social, web, or a device demo.** Choose the placement and crop first. Use
  motion to direct attention to a specific interaction or reveal the product.
  An animated device with real captures or recordings works well for a short
  walkthrough. Reserve stylized scenes for places that allow them.

## Plan, cut, and review

- Start with the benefit and a recognizable app moment. Show an action, then
  its result. A habit app, for example, could show choosing a reminder, marking
  a habit complete, and seeing the streak update. Use short overlays sized for
  mobile and let the viewer read important text before cutting away.
- Write a shot list with source clip or screenshot, action, overlay, intended
  duration, and aspect ratio. For social, adapt the ending to the requested
  call to action. Use a close-up where it helps explain the UI.
- Design for muted playback. Use captions when speech carries information and
  use music, recordings, and logos the user can publish. For each locale,
  match the footage to the localized copy. Reuse a recording across languages
  when its visible UI and audio work for those languages. Check crops and text
  clearance at the actual placement. Play the result through to inspect
  timing, transitions, and audio before approving it.

## Produce and verify the actual video

- **Footage-only App Preview.** Edit the source screen recording in a timeline
  that can keep the app footage full frame. Use AppLaunchFlow when the
  available editor can preserve that composition. Otherwise prepare the cut in
  a video editor with the local recording. An `appStore` export preset sets
  technical output dimensions. Verify the content and file against Apple's
  requirements independently of the preset.
- **AI promo concepts in AppLaunchFlow.** Use `generate_promo_video` with the project's
  ordered source captures and the creative direction. Show the returned
  candidate picker or browser link and let the user choose. Picker confirmation
  saves the chosen variant. Use `apply_promo_video_candidate` only for an
  explicit choice supplied outside the picker. Reuse the current candidates
  when revisiting them. Resume an existing preparation with
  `get_promo_video_generation` using the project and generation job IDs.
- **Device demo in AppLaunchFlow.** Find matching captures with `list_source_screenshots` or
  clips with `list_video_recordings`. Use recording metadata to confirm the
  clip length and rendering support. Create a device-only video with
  `create_device_video`. Use a preset motion or, when needed,
  `generate_promo_video_motion` for custom keyframes. Work on the returned video
  variant with the same editor tools as other videos.
- **Edit and localize.** Read `get_editing_reference` for `promoVideo` and
  `get_promo_video` for the selected variant and language. `update_promo_video`
  writes the whole configuration. Preserve untouched scenes, media, audio,
  settings, and IDs, and pass the fresh receipt. Use `translate_promo_video`
  for new languages and the normal edit flow for corrections to an existing
  locale.
- **Explore motion.** Use `plan_promo_motion` on a saved variant to inspect
  an unsaved proposal. Compare with a fresh read before applying an authorized
  change. Preserve intervening edits.
- **Review and export.** Use `review_promo_video` for the saved video. For a
  review or proposal, pass its returned `review` to `view_review_snapshot`.
  Inspect the actual frames. If the host cannot run the widget, share the
  editor link. Reserve `preview_promo_video` for an explicitly requested
  server still. Verify continuous motion and sound in playback. Check plan
  access and the live export limits before using `export_promo_video`. The
  hosted video export currently requires a visible duration under 30 seconds.
  Poll `get_promo_video_export` for the final file. Choose the export category
  and dimensions for the requested destination and check the actual file
  against its specifications.
