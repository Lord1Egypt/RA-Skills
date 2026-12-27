---
name: maestro-mobile-test
description: >-
  Write and run E2E tests for React Native / Expo apps with the Maestro CLI, which drives the real native app on an
  Android emulator or iOS simulator, not a web build. Covers what browser-based e2e cannot reach: native components,
  biometrics, secure storage, push notifications, platform-specific modules. The bundled scripts automate the Android
  path; iOS setup is documented, not scripted. Use this skill whenever the user says "test my react native app", "e2e
  test the mobile app", "write maestro tests", "test the expo app", "automate emulator testing", or
  "/maestro-mobile-test" — even if they don't name the skill. Not for web apps (e2e-verify), unit/component tests
  (write-tests with RNTL + Jest), or API contract tests.
---

# Maestro Mobile Test

A React Native app renders native views, not a DOM, so browser tools can't test it. Maestro drives the real binary on an emulator or simulator from YAML flows, with nothing added to the app beyond accessibility labels.

## Setup

`<skill-dir>` is the folder holding this file.

```bash
bash <skill-dir>/scripts/setup.sh
source ~/.maestro/activate.sh      # in every new shell
```

`setup.sh` runs on macOS, Linux and Windows (git-bash). It installs JDK 17 when Java 17+ is missing (Homebrew, apt/dnf or winget) and the Maestro CLI, and writes `activate.sh`. It needs the Android SDK and at least one AVD, both created in Android Studio, and exits 1 without them.

iOS needs a Mac with Xcode: boot a simulator with `xcrun simctl boot <udid>`, install the app on it, and run the same `maestro test` commands. The scripts don't cover it.

## Run

```bash
bash <skill-dir>/scripts/run_flow.sh <avd-name> .maestro/navigation/tab-nav.yaml [backend_port]
```

It uses whatever emulator is already running, or boots `<avd-name>` in a visible window, runs `adb reverse` for the backend port, runs the flow or suite, and passes Maestro's exit code through. Debug artifacts are in `~/.maestro/tests/`.

For a headless run, boot the emulator first and then use the same command (`emulator.exe` on Windows):

```bash
$ANDROID_HOME/emulator/emulator -avd <avd-name> -no-window -no-audio -no-snapshot-load &
```

In GitHub Actions, `reactivecircus/android-emulator-runner` boots the emulator; its `script` installs Maestro and the APK and runs the smoke suite. iOS in CI needs a macOS runner.

## Pitfalls

**Test an APK that contains the JS bundle, not a dev build.** An Expo dev build needs a live Metro connection, and `launchApp` cold-starts the app and drops it, so the flow sees the Expo Dev Launcher. A plain `assembleDebug` APK has the same dependency, because the React Native Gradle plugin skips bundling for debuggable variants. Set `debuggableVariants = []` in the `react { }` block of `android/app/build.gradle` so the debug APK embeds the bundle, then:

```bash
cd android && ./gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

`assembleRelease` embeds it without that edit, but Android blocks plain HTTP in a release build by default, which cuts off an `http://localhost` backend.

A dev build is acceptable for local authoring only. Connect it to Metro before running, don't use `clearState: true`, and give it time to reconnect with `extendedWaitUntil`. On a dev build `back` exits to the launcher and `hideKeyboard` can background the app, so blur an input by tapping a non-interactive element, such as the screen title, followed by `waitForAnimationToEnd`.

**The emulator can't reach your `localhost`.** Inside it, `localhost` is the emulator, so the app shows a connection error while the backend runs fine. Map each port before launching, and again after every emulator reboot. `run_flow.sh` does it for the one port you pass:

```bash
adb reverse tcp:8888 tcp:8888
adb reverse tcp:8081 tcp:8081   # Metro, if using a dev build
```

**`assertVisible` has no `timeout`** (`Unknown Property: timeout`). Use a timed wait:

```yaml
- extendedWaitUntil:
    visible: "Welcome"
    timeout: 10000
```

**Icon-only buttons have no text to match.** Add `accessible={true}`, `accessibilityLabel="Add Item"` and a `testID` to the touchable in the app source, then `- tapOn: "Add Item"`.

**Screenshots are `takeScreenshot: "name"`.** Maestro has no `captureScreenshot` command.

## Writing flows

Start from `scripts/flow_template.yaml`. The app ID is `package` in `android/app/build.gradle` or `app.json` (`bundleIdentifier` on iOS). The full command list is at https://docs.maestro.dev.

```
.maestro/
├── navigation/    # tab-nav.yaml, dashboard-elements.yaml
├── features/      # create-item.yaml, view-list.yaml
└── suites/
    ├── smoke.yaml        # ~30 s: tabs work, screens load, elements visible. Every PR
    └── regression.yaml   # ~3–5 min: create / edit / delete lifecycles. Before release
```

A suite is a flow made of `- runFlow: ../navigation/tab-nav.yaml` lines. In a project with no `.maestro/`, write the navigation smoke flow first, then the core journeys.

1. **One flow per user journey.** Flows are slow and can flake, so business-logic variations belong in unit tests.
2. **Selectors a user would recognize:** `accessibilityLabel`, then `testID`, then text. Don't use coordinates (`point: 93%,9%`), which break on any layout change.
3. **No blind sleeps.** Use `waitForAnimationToEnd` and `extendedWaitUntil`; they are also the fix for a tap that flakes because its element wasn't loaded.
4. **Prove each flow can fail.** Break the behavior or the assertion target, run, quote the red; revert, run, quote the green.
5. **Quote the run summary.** A result you didn't observe is `not run`, never "passed".
