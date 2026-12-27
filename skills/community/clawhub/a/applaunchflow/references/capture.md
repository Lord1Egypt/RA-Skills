# Capture screenshots from an iOS codebase

Use existing assets or a working capture harness when they meet the brief.
Use these templates when a new SwiftUI or Flutter simulator capture workflow is
needed. For a different framework or Android, start with the app's existing
test, emulator, or device capture flow.

## Prepare the app and inputs

1. Identify the runnable scheme or entry point, real screens to capture,
   supported locales, and a simulator that matches the destination. SwiftUI
   projects typically declare languages in string catalogs or `.lproj` folders.
   Flutter projects commonly use ARB files or a `supportedLocales` declaration.
2. Use existing demo fixtures or seed believable synthetic data with stable
   state. Scope seeding and offline behavior to the capture run. Use a local or
   isolated store and keep normal builds and user data outside the harness.
3. Derive the route for each target screen from the actual navigation code.
   Prioritize relevant workflows and their results. Capture the requested
   languages and device families, and check the status bar, safe area, and
   appearance before starting a batch.

## SwiftUI

Use the [SwiftUI template](../templates/MarketingCapture.swift.template) with the
[build and capture script](../templates/capture-marketing.sh.template). Both
are starting points that need the app's actual model and navigation.

- Keep launch argument `-MarketingCapture 1`, demo seeding, and navigation
  hooks behind `#if DEBUG`. If the project uses synchronized Xcode groups,
  verify target membership before editing the project file.
- Seed before view models read persistent state. Disable cloud sync for the
  capture store where needed and seed once per prepared state. Refresh any
  cached model snapshots that were created before seeding.
- Use the coordinator's `CaptureStep` to navigate, prime any state such as a
  running timer, wait for the UI to settle, capture the foreground window,
  and clean up. Dismiss presented sheets through their actual dismissal
  mechanism. Inspect the navigation binding when a screen persists into the
  next capture. End any demo Live Activities that would appear in subsequent
  screenshots.
- The runner builds Debug once, installs on the matching simulator, and
  relaunches with `-AppleLanguages` and `-AppleLocale` for each locale. Match
  the runner's expected output folder to the exact name emitted by the app.
  The template normalizes to the base language, so give region variants
  distinct names in both places when the brief needs them. Pull the PNGs
  after the completion marker. Configure a dedicated output folder because
  a rerun replaces that locale's capture output.
- For isolated images, use `ImageRenderer` for the real card, chart, or widget
  views that are visible to the app target. Supply dependencies, size and
  internal background explicitly. Check transparent corners and render
  animated states at a stable point. Widget-only types may need a shared
  view target or a capture wrapper.

## Flutter

Adapt the [Flutter capture entry point](../templates/main_screenshots.dart.template)
and [simulator capture script](../templates/capture-screenshots-flutter.sh.template).

- Launch the app's real widgets from a separate screenshot entry point. Seed
  its state and disable live listeners and writes through capture-only
  overrides. Confirm state providers expose the exact types expected by the
  screens. Initialize SDKs only as needed by the real widgets and keep backend
  reads and writes isolated from the capture data.
- Walk tabs, routes, and overlays in a stable order. Wait for fonts,
  animations, and loaded values before emitting a screen-ready marker.
  Configure the shell runner and coordinator with the same dedicated marker
  directory and screen names. The runner clears that directory before capture. Capture with the matching simulator's `simctl io` using
  an absolute output path. If markers get ahead of the capture, have the
  coordinator wait for a capture acknowledgment before navigating.
- For a short locale list, pass the locale with `--dart-define` and wire it to
  `MaterialApp.locale`. For a larger batch, reuse the existing entry point and
  change locale in process when the widgets reliably rebuild. Adapt the runner
  to name markers and outputs per locale if capturing several in one run.
- If screenshots show sparse data, check for backend listeners replacing demo
  state or stats cached before seeding. A wrong view usually means a route
  transition, an overlay that stayed open, or a runner marker mismatch.

## Verify and shortlist

Run the adapted harness for at least one representative locale, then run the
requested batch once the screenshots are correct. Inspect the PNGs to confirm
the correct UI, language, crop, display size, and demo data. File counts help
detect missing screenshots. Compare visible translated UI to confirm locale
changes. Only claim simulator verification for runs you performed.

Keep raw captures under `marketing/<locale>/` and isolated renders under
`marketing/<locale>/elements/`. If the user wants a store set, copy the
strongest full-screen images in story order to
`marketing/<locale>/app-store-shortlist/`. Use stable ordered filenames and
matching filenames in counterpart locales when those captures exist. Keep
the broader capture set intact. For AppLaunchFlow's personalized screenshots
and most social catalogs, select 3–7 source images from the shortlist.
