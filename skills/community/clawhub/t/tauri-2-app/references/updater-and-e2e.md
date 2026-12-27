# Updater wiring and end-to-end verification

Read this before wiring the updater or verifying UI in a running app, on Windows or macOS.

## Updater: keep release-only config out of `tauri.conf.json`

- Track `plugins.updater = { pubkey: "<public key>", endpoints: [] }`. The **endpoint and
  `bundle.createUpdaterArtifacts: true` are injected only by the release script**, through
  `tauri build --config <file.json>` (the flag takes a JSON string or a file path; a file
  avoids shell quoting on Windows). With `createUpdaterArtifacts` in the tracked config, every
  dev and CI build fails without `TAURI_SIGNING_PRIVATE_KEY`.
- The release script reads the key from `TAURI_SIGNING_PRIVATE_KEY` or a key file
  (`~/.tauri/<app>-updater.key`), sets `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` (empty string
  when the key has no password), and runs `node node_modules/@tauri-apps/cli/tauri.js build`
  directly. That avoids `npx`/`.cmd` spawning, which Node refuses without a shell on Windows.
- Resolve the endpoint at runtime in this order: saved setting, then an env override
  (`<APP>_UPDATE_ENDPOINT`), then the built-in config value
  (`app.config().plugins.0["updater"]["endpoints"]`). Build the updater with
  `app.updater_builder().endpoints(vec![url])?.build()?`. An env kill switch
  (`<APP>_NO_UPDATE_CHECK`) keeps CI and tests quiet.
- `http://` endpoints only **warn** in debug builds and **fail** in release builds unless
  `dangerousInsecureTransportProtocol` is set. Validate saved endpoints yourself: https, or
  http for localhost only.
- `Update::download` verifies the signature, so a "ready" stage means verified. Keep the bytes
  and call `install(bytes)` only when the user presses Restart. On Windows `install` exits
  the app to run NSIS; then `app.restart()`. No `tauri-plugin-process` is needed for that.
- Map plugin errors to plain sentences (signature, no platform entry, unreachable server) and
  redact URLs from what the UI shows.
- Manifest: one `latest.json` per channel, with platform keys `darwin-aarch64`,
  `darwin-x86_64`, `windows-x86_64`. Artifacts with `createUpdaterArtifacts: true` (v2):
  `bundle/macos/<App>.app.tar.gz` and `bundle/nsis/<App>_<ver>_x64-setup.exe`, each with a
  `.sig`. When two machines build, merge platforms into one manifest only when versions match;
  unit-test that merge with `node --test`.
- Tell the user to **back up the private key**. Losing it strands every installed copy.
- **A website that sells or offers the app** needs its own manifest. `latest.json` lists updater
  artifacts (`.app.tar.gz`), not installers. Have the same release step copy the installers
  (`bundle/dmg/<App>_<ver>_<aarch64|x64>.dmg`, `bundle/nsis/<App>_<ver>_x64-setup.exe`) into
  `release/<version>/` and write `downloads.json`:
  `{ version, pub_date, notes, files: { "<platform>": { url: "<version>/<escaped name>", size } } }`.
  Relative URLs let the site resolve them under one configured base and reject anything outside
  it. Merge across machines with the same same-version rule, skip installers whose name lacks
  `_<version>_` (stale builds sit in the bundle folder), and upload both manifests last.
- Ignore the output folder as `/release/`; unanchored, the pattern also hides `scripts/release/`.

## Proving the updater works, locally, without installing

1. Make a dummy artifact (random bytes) and sign it:
   `node node_modules/@tauri-apps/cli/tauri.js signer sign -f <key> -p "" <file>`.
2. Write `latest.json` with a higher version, pointing at `http://127.0.0.1:<port>/...`, and
   serve the folder with `python -m http.server <port> --bind 127.0.0.1`.
3. Run the dev app with `<APP>_UPDATE_ENDPOINT` pointing there. Check, then download, should
   reach "ready". **Don't press Restart**: it would run the dummy installer.
4. **Negative test:** flip one byte of the artifact, restart, and download again. It must end
   in the signature error and never reach "ready".

Better than a saved endpoint: two env variables that only debug builds read, one for the address
of `latest.json` and one for the public key. A script then uses a throwaway key and never touches the real one.

Also test, because each was a real gap:

- **Replay.** Serve the old, correctly signed file under a higher version number. Only
  `requireSignedVersion: true` refuses it; the version then sits inside the signature.
- **A version that is out for one system only.** `TargetNotFound` and `TargetsNotFound` mean "no news", not an error.
- A connection that breaks off, and no internet at all.

## Proving an update really installs

The checks above stop before Restart. Do this once per system before the first release:

1. Build 1.0.0 and 1.0.1 with `tauri build --debug --bundles nsis|app|deb --config <file>`, where the file sets another
   `productName`, `identifier`, **`mainBinaryName`**, a throwaway `pubkey` and an `http://127.0.0.1` endpoint. The user's
   own copy is never touched. Build the page of each version into its own `frontendDist`. A `--debug` build opens a console
   window beside the app unless `windows_subsystem = "windows"` is set for it too. With another `mainBinaryName` and a shared
   `target`, `target/debug/<app>.exe` is gone afterwards, so build it again before a check that starts it.
2. Install 1.0.0, write something, update, and check: the old process ended, one new process, the version of the
   file on disk, the words, the "updated" message, the window in front.
3. On macOS and Linux nothing can press the page's buttons easily. Put a small script into the 1.0.0 page of the test
   build that presses Update and Restart. Start the Mac app with `open`: started directly over ssh, its timers may not run.
4. On Linux, answer the password question with a polkit rule that says yes, then once with one that says no.
   The tray menu can be read without a desktop: a small D-Bus service named `org.kde.StatusNotifierWatcher` gets the icon's address,
   and `com.canonical.dbusmenu` there answers `GetLayout` and takes a click with `Event`.
5. Uninstall with PowerShell (`Start-Process -Wait uninstall.exe -ArgumentList /S`). Git Bash turns `/S` into a path.
   Wait until the app's process is gone first (`Wait-Process` after `Stop-Process`). A silent uninstaller that meets an app
   that is still closing exits without removing anything and without an error, so check that the program file is gone.
   Two things stay behind: the downloaded installer in `%TEMP%\<Name>-<version>-updater-*`, and `HKCU\Software\<publisher>`.
   Remove only those of the test name.

Once this works by hand, make it a script that runs the **release** script itself, so signing and notarizing are tested too:

- Copy the repo to a temp folder, patch name, identifier, `mainBinaryName`, key and address there, and link `node_modules`
  and `target` back to the original. That saves the install and most of the compiling.
- Set `beforeBuildCommand` in the copy to call the bundler with `node` directly. A package manager may start an install and
  change the linked `node_modules`.
- The script in the page reports with `fetch(..., { mode: 'no-cors' })` to the local server. Add that address to the
  `connect-src` of the CSP, and on a Mac `NSAllowsLocalNetworking` to `Info.plist`.
- Building the second version empties `bundle/dmg`, so copy the first version's packages aside before it.
- A Linux user who refuses the password: start the app with a folder at the front of `PATH` that holds a `sudo` and a `pkexec` which only
  `exit 1`. The app has to stay on the old version, keep running and say why.
- To prove that the update replaced the program, compare it with the one from a fresh install of the new version, not with the
  file in `target`: the bundler writes the package type into the packed copy (`__TAURI_BUNDLE_TYPE_VAR_UNK` becomes `NSS`).
- An app installed for all users (`installMode: "perMachine"`): repeat the rounds as `currentUser`, then do one as `perMachine`.
  `tauri bundle --config` packs both from one build. Windows asks for administrator rights three times (install, update,
  uninstall), so agree on a moment with the user first. The new app must not run with those rights. The uninstaller leaves
  `HKLM\Software\<publisher>\<Name>`, which takes administrator rights to remove, so remove it together with the uninstall.
  After No at the update's prompt the plugin (2.9) quits the app anyway, as it ignores the answer (read in its code, not tried).
- Remove the links one by one (`unlinkSync`) before the temp folder is deleted recursively.

**Windows: helper processes make the update hang.** Tauri's NSIS installer asks the Restart Manager to close every
process that has the program open and waits 30 s for ones without a window, such as `<app> --mcp` started by an AI app.
The update took 50 s instead of 6. End the app's other copies (same full path, other process id) right before `install`.

**Windows: about one update in ten stops, unless the installer waits for the app.** The installer starts while the old app is
still quitting, and Tauri's script (CLI 2.x, NSIS) trips over that in two ways: the app ends just as the Restart Manager tells
it to close, which counts as a failure, or Windows still holds the program file and a box says "Error opening file for writing:
Abort, Retry, Ignore". The user sees an app that doesn't come back. Measured: 8 of 70 failed without this hook, 0 of 60 with it,
and the file was locked at first in half of the rounds. Opening the file for writing is no proof that it is free, removing it is.
Save this as `src-tauri/windows/hooks.nsh` and set `bundle.windows.nsis.installerHooks` to `"./windows/hooks.nsh"`:

```nsis
; Tries to remove the program, ten times a second.
!macro RemoveProgram tries
  ${For} $R0 1 ${tries}
    Delete "$INSTDIR\${MAINBINARYNAME}.exe"
    ${IfNot} ${FileExists} "$INSTDIR\${MAINBINARYNAME}.exe"
      ${ExitFor}
    ${EndIf}
    Sleep 100
  ${Next}
  ClearErrors
!macroend

!macro FreeProgram
  ; An app that updates itself is given time to quit. Otherwise somebody runs the
  ; installer by hand, and is asked soon whether the app may be closed.
  ${If} $UpdateMode = 1
    !insertmacro RemoveProgram 100
  ${Else}
    !insertmacro RemoveProgram 5
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\${MAINBINARYNAME}.exe"
    !insertmacro CheckIfAppIsRunning "$INSTDIR\${MAINBINARYNAME}.exe" "${PRODUCTNAME}"
    !insertmacro RemoveProgram 100
  ${EndIf}
!macroend

!macro NSIS_HOOK_PREINSTALL
  !insertmacro FreeProgram
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  !insertmacro FreeProgram
!macroend
```

To try a change of it in seconds, compile the script that the last build left in `target/release/nsis/x64/installer.nsi` with
`%LOCALAPPDATA%\tauri\NSIS\makensis.exe`. Then start the app, start the installer with `/S /UPDATE`, and stop the app 0 to 0.5 s later,
some 60 times. Keep no handle on the app in the test (`$app.Dispose()`), it holds the file as well. One good update proves nothing here.
**With `/S` a locked file is skipped and the exit code is still 0**, so add a byte to the installed program before each round and
look afterwards whether it is gone. The quick proof: hold the file open from another process for 3 s and install with `/P /UPDATE`.
Without the hook a box stays open, with it the update finishes. That also catches what the race rarely shows.
An app with an older CLI or its own template calls `CheckIfAppIsRunning` differently: 2.10 takes `"${MAINBINARYNAME}.exe"` without the
path. Copy the call from the script that the build made. 2.10 also ends the app itself and waits half a second, so there only a held
file stops it (0 of 80 in the race, stuck in the 3 s test).

## What is new

- Keep `releases/<version>.md` in the repo: title, one sentence, `##` sections with points. The release tool refuses to
  build without it, puts it in `latest.json`, and Vite's `define` builds it into the app, so notes also show offline.
- Save the last version that ran. A first start of a new version says "updated to X" with a link to the notes, once.
- The installer passes on the arguments of the old process. After `--minimized` the updated app would come back
  minimized, so bring the window up on that first start.
- Before `install`, save everything and finish a running sync. If saving fails, the update waits.
- A native `<dialog>` needs `margin: auto` again after a CSS reset, and it covers toasts: put the state inside the dialog,
  and dismiss the toast that led to it.
- Build the list statelessly from the files and `.sig`s present, so three computers can add their part in any order.

Windows gotcha: `WinError 10013` on bind means the port is in a Hyper-V reserved range. Check
with `netsh int ipv4 show excludedportrange protocol=tcp` (8765 and 50000-50059 are common),
or let the OS pick one with `bind(('127.0.0.1', 0))`.

## Driving and screenshotting the webview (Windows)

- Launch with `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9333`. WebView2
  then serves the Chrome DevTools Protocol on `[::1]` or on `127.0.0.1` (both have been seen;
  try both): `http://[::1]:9333/json`. If `netstat` shows the port LISTENING under a PID that
  no longer exists (a ghost socket from a killed run), use another port rather than fighting it.
- **Take a free port, never just a fixed one.** With the port taken, the app starts without debugging and the script connects to whatever
  listens there, such as the browser of another tool, and clicks in its page. Try to listen on the port on `127.0.0.1` and `::1` first,
  and go one up while it is taken.
- The page can be reached a moment before Tauri has put its bridge into it. A first call then fails now and then with
  "Cannot read properties of undefined (reading 'invoke')". After connecting, wait until `window.__TAURI_INTERNALS__?.invoke`
  exists, once, in the shared helper.
- **Dates in tests use the local day**, like the app. `new Date().toISOString().slice(0, 10)` is the UTC day, so west of Greenwich the
  test fails every evening and passes again in the morning.
- **Wait for the window, not for the data, before the next click.** A check that asks the backend passes before the list is drawn
  again, so `querySelector('.row button').click()` hits the row that was just removed. Click by a label that names the item
  (`Mark as done: <text>`), or wait until its text is on the page.
- Two copies of the app with different debugging ports can't be open together: they share one web view folder, and
  the second window never appears. Run such scripts one after the other. A copy without a port (the installed app) is no problem.
- Every window shows up as a `page` with the same title. Pick the window by evaluating
  `window.__TAURI_INTERNALS__.metadata.currentWindow.label`.
- `Runtime.evaluate` drives the UI: click buttons by their text, read `innerText`. Call
  commands with `__TAURI_INTERNALS__.invoke(...)`, or emit events through
  `plugin:event|emit` to simulate the tray.
- With a modal open, search for controls inside the modal's root, not `document`. A dialog's "Picks 2" chip and
  the toolbar's "Picks 2" filter chip behind it have the same text. `find` returns the first in DOM order, so the
  click changed the grid's filter instead of the dialog. Give dialog regions a `data-testid` and query under them.
- Read the result in a separate `evaluate` after the click, not in the same one. React re-renders after the
  click handler returns, so reading in the same call returns the state from before the click.
- `Page.captureScreenshot` (with `Emulation.setDeviceMetricsOverride` for a fixed size)
  captures **only the webview**. That avoids full-desktop captures and other windows leaking
  into the shot. Don't keep or share shots that show tokens: MCP or remote URLs with a bearer.
- **Marketing screenshots** (for a landing page) come from the same CDP session:
  - `Emulation.setDeviceMetricsOverride` with `deviceScaleFactor: 2` at 1280×800 gives crisp
    2560×1600 shots. **Overrides last only for one CDP connection**, so set the metrics and
    capture in the same script run.
  - Changing the metrics resizes the page, which closes open menus. Open a context menu with a
    trusted right-click (`Input.dispatchMouseEvent` pressed and released with `button: "right"`)
    **after** the override, in the same session, then capture.
  - For a transparent overlay window, `Emulation.setDefaultBackgroundColorOverride` with alpha 0
    captures it with real transparency. Composite it onto a wallpaper (PIL) to show "it floats
    over your screen" without capturing the real desktop.
  - Seed demo content through `__TAURI_INTERNALS__.invoke` (create folders and documents) after
    moving the user's real data file aside, and restore it afterwards (`cmp` against the backup).
    Avoid screens that show tokens or paths with the user's name, and don't let the hero and a
    gallery image show the same view; crop a panel instead.
- **Global hotkeys and the clipboard** can be checked without touching the real keyboard:
  `powershell -Command "Set-Clipboard 'before'; Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.SendKeys]::SendWait('^%c'); Start-Sleep -m 500; Get-Clipboard"`
  sends Ctrl+Alt+C to whatever window is in front (not the app), so it proves the hotkey works
  from another app. Seed the clipboard first so a stale value can't pass the check.
- **Driving an MCP or HTTP API with a bearer token**: put the request in a small script that
  reads the token from the app-data file itself, so the token never appears in a command line
  or in output.
- **Native dialogs** (folder and file pickers) are Win32 windows CDP can't reach. Start the command from CDP without awaiting it, then fill and click the dialog with user32 calls from PowerShell. See [`user-documents.md`](user-documents.md#driving-the-native-folder-dialog-in-an-e2e-run-windows).
- Back up the app-data settings first and restore them afterwards. First-run flags set while
  testing would otherwise hide onboarding from the user.
- **A speed check on a busy computer proves nothing by itself.** When other programs use most of the processor, run the old and the new build in turns, three times each, and compare the two. Give each build the data-folder variable that it knows: after a rename the old build ignores the new variable and opens the real data.

## Driving the bundled app on macOS (over ssh)

- Copy the tree without `node_modules`, `target` and `dist` (`tar -cz … | ssh host 'tar -xz'`) into a scratch
  directory, never the user's clone. Run `npm ci && npm run build && cargo test`, then
  `npm run tauri build -- --debug --bundles app`.
- To capture tracing output such as hotkey warnings, start `<App>.app/Contents/MacOS/<bin> > log 2>&1 &`.
- Inspect window layer, bounds and on-screen state with a `swift` script over `CGWindowListCopyWindowInfo`.
  Without Screen Recording permission `kCGWindowSharingState` reads 0 for every window, so report capture
  protection as not visually verified rather than opening Terminal on the user's screen to get around it.
- `open path/to/App.app` from ssh starts the app in the logged-in GUI session. `screencapture` fails over ssh,
  so read and drive the UI through accessibility instead (the ssh client, e.g. Terminal or sshd-keygen-wrapper, needs
  the Accessibility permission once).
- `entire contents of window 1` returns **0 elements** for a Tauri window: it doesn't descend into the WKWebView, and
  setting `AXManualAccessibility` is refused (-10006). Walk `uiElements()` recursively from JXA instead
  (`osascript -l JavaScript walker.js`). The web area sits at window → group → group → scroll area → `AXWebArea`.
  Print role plus name, description, value and title for each element; press with
  `element.actions.byName("AXPress").perform()`.
- A `<select>` reads as `AXPopUpButton` whose value is the **displayed** option. If React's `value` isn't among
  the options, WebKit shows the first one, so a value that disagrees with the app's saved setting exposes a
  filtered-out option.
- Seed state through the app-data folder (`~/Library/Application Support/<identifier>/settings.json`) before
  launching, back up what was there, and remove it afterwards. Read the app's log from `~/Library/Logs/<identifier>/`.
- Poll for completion by re-walking the tree (for example until a Stop button disappears) rather than sleeping a
  fixed time. The walk takes about a second.

## Microphone checks

- A level meter alone can't tell a muted microphone from a quiet room. Muted or blocked
  inputs on Windows deliver exact zeros (about -160 dBFS), while a real mic in a silent room
  stays above -100 dBFS. Flag `rms < 1e-5` as "silent" and warn after about 2 s.
- Reading macOS `AVCaptureDevice::authorizationStatusForMediaType` (and the Windows
  `ConsentStore\microphone` registry values, including `NonPackaged`) never prompts, so a unit
  test can call it. Opening the stream is what triggers the macOS prompt, so start the meter
  from a user click. Needs `NSMicrophoneUsageDescription` and the `audio-input` entitlement.

## A new version on top of data that people already have

A release build uses the real data folder, so it can't be tried out next to an app that is in use.
Rehearse a change of the database with a development build and a copy:

- Copy an open SQLite file with `VACUUM INTO '<scratch>/app.db'` on a read-only connection. Copying the
  file alone misses everything that is still in the `-wal` file, which can be nearly all of it.
- Point the development build at the copy, and check that it can't touch the computer: no startup entry,
  no registration in other apps. Then look at the window with that data, not only at made-up data.
- Read values that a scan stores again after such an upgrade (`read_at = NULL`), and let the page cope
  with stored values from before that lack the new fields.
- Do not upgrade the file while the old version is open. It keeps writing in the old shape.
- A program that runs can't be overwritten on Windows. Give the new one the old path only after the person
  quits, because startup entries and MCP registrations point to that path.

`tauri build` can rewrite `Cargo.toml` while it runs. With a build in the background, commit named files
instead of `git add -A`, and restore that file afterwards.

## Build stamps

`build.rs` that emits `cargo:rerun-if-changed=../.git/HEAD` (and friends) must check that
each path **exists** first. A missing path makes Cargo rerun the build script, and relink the
crate, on every build. Projects without git yet are the common case.

## Node test runner

`node --test <dir>/` fails on Node 22 ("Cannot find module"). List the test files explicitly
in the npm script.

Pure frontend helpers (formatters, parsers) can be tested without adding Vitest: Node 22.18+
strips TypeScript types, so a `*.test.mjs` next to the helper can
`import { fn } from "./helper.ts"` and run under `node --test`. Use `.mjs`, not `.test.ts`, so
`tsc` (whose `types` usually lack `node`) never type-checks it; this needs
`allowImportingTsExtensions` only if a `.ts` file imports another with the extension.
