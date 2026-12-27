# Pitfalls

Each entry is a failure that looks fine in development or in review. Section names are linked from other files.

## Security and configuration

- **Paths from the frontend.** A command that runs `std::fs::write(&path, ..)` on a string the page sent bypasses the capability system, so a compromised page can overwrite `~/.ssh/authorized_keys`. Use `tauri-plugin-fs` with its scopes, derive the path from `app_data_dir()`, or write only to a path the user just picked in a dialog. A file name joined to `app_data_dir()` needs its `..` parts and separators rejected too.
- **Tokens in web storage.** Keep them in Rust-side encrypted storage. Best is for the backend to make the authenticated request and return the result.
- **`"devtools": true` in `tauri.conf.json`** ships the inspector to every user. Omit it, since Tauri defaults to off in release, and open DevTools from `.setup()` under `#[cfg(debug_assertions)]`.
- **Plugin `default` permission sets** can widen when the plugin updates. List the actions the window uses (`fs:allow-read-file`, `dialog:allow-open`).
- **`"csp": null`** turns off every Content Security Policy protection. Set one that allows `tauri://localhost` and the origins the app needs, or record in the README why the app can't have one.
- **Missing usage descriptions.** Without `NSMicrophoneUsageDescription` and its siblings in `Info.plist`, macOS denies the request without asking the user.
- **Copied entitlements.** Start from an empty `entitlements.plist` and add one when a build or runtime error shows it is needed: usually `com.apple.security.device.audio-input` for the microphone and `com.apple.security.automation.apple-events` for sending Apple events. `cs.allow-jit` and `cs.allow-unsigned-executable-memory` weaken the hardened runtime.
- **Unlisted external binaries.** `Command::new("ffmpeg")` works in development from the PATH and is missing from the installer. List it in `bundle.externalBin` as `binaries/ffmpeg` and place `binaries/ffmpeg-<target-triple>` for each target. Models go in `bundle.resources`.
- **A second `[[bin]]` for a sidecar** pulls in the full Tauri dependency tree. Make `src-tauri` a Cargo workspace and give the sidecar its own crate.
- **`release/` in `.gitignore`** also matches `scripts/release/` and silently keeps the release scripts out of git. Anchor it as `/release/`. `git check-ignore -v scripts/release/<file>` should print nothing.
- **Files that differ only in case**, such as `markdown.ts` beside `Markdown.tsx`. Windows and macOS file systems ignore case, so TypeScript reports TS1261 and imports resolve to the wrong file.

## State requested before `setup` has managed it

**Symptom:** after a fast reload the app dies with `0xc0000409` ("state() called before manage()"), or it opens empty, with no documents and default settings.

**Why:** windows declared in `tauri.conf.json` load before `.setup()` reaches `app.manage(..)`, so the page can call a command first. A sync command runs on the main thread, where `app.state::<T>()` on unmanaged state panics inside a WebView2 callback that can't unwind.

**Fix:** sync commands take managed state as an argument (`engine: State<'_, Arc<Engine>>`), so Tauri rejects the early call with an error instead. When the body reaches the state through `AppHandle` helpers, add an unused `_ready: State<..>` argument. In the frontend, the single `invoke` wrapper retries that one "state not managed" error for the first few seconds after page load.

## HTML5 drag and drop does nothing on Windows

With the default `"dragDropEnabled": true`, WebView2 hands drags to Tauri's native file drop and the page never gets `dragover` or `drop`. Set it to `false` on that window, and stop files dropped elsewhere from opening in it. See "Folders inside the folder" in [`user-documents.md`](user-documents.md#folders-inside-the-folder).

## `explorer /select` opens the wrong folder

`Command::new("explorer").arg(format!("/select,{path}"))` quotes the whole argument, and Explorer then opens the default folder. Use `CommandExt::raw_arg`, as in the `reveal` function in [`good-patterns.md`](good-patterns.md#replace-the-webviews-right-click-menu).

## Finding user CLIs with the inherited PATH on macOS

**Symptom:** The app looks up `claude`, `codex`, `git` or similar with `which::which` (or spawns them by name) and
works from `npm run tauri dev`, but the bundled app opened from the Finder, the Dock or `open` finds none of them.

**Why:** launchd starts GUI apps with `PATH=/usr/bin:/bin:/usr/sbin:/sbin`. `~/.local/bin`, Homebrew and
nvm are missing, and an npm-installed CLI that is found by absolute path still fails because it can't find `node`.
Dev runs inherit the terminal's PATH, so nothing in development shows it.

**Fix:** Resolve the login shell's PATH once per process and use it for the lookup and for every child:

- Run `$SHELL -ilc "printf '%s%s' __MARKER__ \"$PATH\""` with stdin closed and a 5 s timeout. `-i` matters:
  nvm and most PATH edits live in `.zshrc`/`.bashrc`, which a login-only shell skips.
- Take what follows the **last** marker: start-up files can print banners and terminal escapes first.
- Merge it in front of the current PATH without duplicates. Cache it in a `OnceLock<OsString>`.
- Use `which::which_in(name, Some(path), cwd)` and `Command::env("PATH", path)` on every spawn. Don't call
  `std::env::set_var`: it's `unsafe` in edition 2024 once threads (or a tokio runtime) exist.
- Windows GUI apps get the user's PATH, so do this on Unix only (`#[cfg(unix)]`).
- Tests that simulate "no CLIs installed" with `PATH=""` stop being hermetic on a dev Mac, because the login shell
  restores the real PATH. Set `SHELL=/usr/bin/false` in those tests too.

Put it in the shared crate when a CLI or MCP server spawns the same tools: MCP clients launch servers with their
own, often minimal, PATH as well.

## Renaming the app without moving its data

**Symptom:** the product is renamed and `identifier` changes with it (`com.acme.oldname` to `com.acme.newname`). On the next launch, every existing user looks like a new install: onboarding again, no settings, new MCP or API tokens (so connected agents stop working), and voice models or other downloads fetched again.

**Why:** Tauri keys `app_data_dir`, `app_log_dir` and the WebView2 data folder on the identifier. The old folder is still on disk, but nothing reads it.

**Fix:** keep the identifier if the app has shipped. If it hasn't, or the rename is worth it:

- Add a `migrate` module: on start-up, if `<parent of app_data_dir>/<old identifier>` exists and the new folder has no `settings.json`, **move** each entry across (`fs::rename`, with copy-then-delete when it crosses drives). Don't copy, because downloaded models can be hundreds of MB. Skip entries already in the new folder, the old `logs` and the webview cache (`EBWebView`), which can be locked by an old copy still running.
- Run it in `setup` **before** the log subscriber starts: on Linux the log folder is inside the data folder, so logging would create the new folder first. Log the result once logging is up ("Moved N items from the old data folder").
- If documents default to `Documents/<Product Name>`, keep `Documents/<Old Name>` as the default while it exists and the new one doesn't. Never move the user's own files without asking.
- Leave keys that the user can't see alone: crate names, `localStorage` keys, drag MIME types, the updater key file name. Rename what users see and what integrations match on: window titles, tray, `Info.plist` strings, the MCP `serverInfo.name` and the `claude mcp add <name>` line, log file prefix, release folder.
- The old version can still be open, because single-instance goes by the identifier. With one database file, rename the whole folder. If that fails (Windows moves no folder with an open file in it), use the old folder for this run and try again at the next start. Copying a database that is open can lose what is still in its `-wal` file.
- Every way into the program needs the same function for the data folder, `--mcp` and other helper modes included. Otherwise an agent that starts first makes an empty new folder.
- The entry that opens the app with the computer goes by the old name too: remove it, and carry over what the person switched off in Task Manager (`StartupApproved\Run`) or with `Hidden=true` on Linux.
- macOS resets privacy grants (microphone, accessibility) under a new bundle id. Say so in the release notes.
- Unit-test the migration with `tempfile`: data moved and not copied, existing new data never replaced, nothing happens without an old folder. Then check it once in the real app with a marker file in the old folder.

## `window.confirm` / `alert` / `prompt` for destructive actions

**Symptom:** delete does nothing on macOS. WKWebView returns `false` from `confirm()` without showing anything. On Windows the native dialog appears but ignores the app theme.

**Fix:** Use an in-app confirmation modal behind a promise hook (`const ok = await confirm({ title, message, confirmLabel: "Delete", destructive: true })`), provided once at the root of the window:

- The confirm button names the action ("Delete", "Rotate tokens", "Move scripts"), never "OK".
- Destructive actions get a solid red button.
- Cancel has initial focus, so a stray Enter never confirms. Esc and a backdrop click cancel.
- Say what happens and how to undo it ("Its file moves to the Recycle Bin", using "Trash" on macOS and Linux).
- Ask before anything that deletes, invalidates credentials, or moves the user's files. Don't ask before actions the user can undo with one click.

If the app also exposes MCP tools, agents don't get this dialog, because the confirmation belongs to the UI and not the engine. Give the MCP tools that remove something `annotations.destructiveHint: true` (and every other tool `false`), so MCP clients that ask before destructive tools will ask. Have them send to the Trash like the UI does, and say so in the tool description. Keep MCP at parity with the editor's own actions: if a user can create, rename, move, reorder or delete something with the UI, an agent should have a tool for it, sharing the engine method the command uses. Test the whole flow through `tools/call`, plus a test that only the removing tools carry `destructiveHint`.

## `tauri dev` restarts the app on every frontend edit

**Symptom:** the Tauri crate depends on a crate higher up the tree (`my-core = { path = "../.." }`), and every save of a `.tsx` file restarts the Rust app instead of hot-reloading the page. App state such as the open folder or a running job is lost on each edit.

**Why:** the dev watcher watches each path dependency's whole folder. With `path = "../.."` that's the repo root, so it also sees `app/src/**`, `dist/**` and `node_modules/**`.

**Fix:** add `.taurignore` in the frontend folder (`app/.taurignore`):

```
src/**
dist/**
node_modules/**
```

- Patterns are matched per file. `src/` alone matches nothing, so use `src/**`.
- It's read only when `tauri dev` starts. Restart dev after adding or changing it.
- To check: touch a `.tsx` file and count `Running` lines in the dev log. It should stay at one, while Vite still hot-reloads the page.

## `scrollIntoView` in an app shell

**Symptom:** moving the selection with the arrow keys scrolls the whole window. The toolbar slides off the top, and there's no scrollbar to bring it back. Separately, a horizontal row of cards grows to thousands of pixels wide instead of scrolling.

**Why:**
- `scrollIntoView` scrolls every scrollable ancestor, including the document. If the root can scroll at all, it will.
- A flex child's minimum width defaults to its content width (`min-width: auto`), so an `overflow-x-auto` row inside a flex column never gets narrower than its content.

**Fix:**
- Give the root and `main` `overflow-hidden`. Only the view's own container scrolls.
- Put `min-h-0 min-w-0 flex-1` on every view root that sits in a flex parent.
- Replace `scrollIntoView` with a helper that scrolls only the container:

```ts
export function reveal(box: HTMLElement, el: HTMLElement): void {
  const b = box.getBoundingClientRect();
  const r = el.getBoundingClientRect();
  if (r.top < b.top) box.scrollTop -= b.top - r.top;
  else if (r.bottom > b.bottom) box.scrollTop += r.bottom - b.bottom;
  if (r.left < b.left) box.scrollLeft -= b.left - r.left;
  else if (r.right > b.right) box.scrollLeft += r.right - b.right;
}
```

- To check over CDP: after the key presses, `document.scrollingElement.scrollTop` is still 0, and the row's `getBoundingClientRect().width` is no wider than the window.

## Animation in a hidden window

WebView2 keeps running `requestAnimationFrame` and CSS animations in a window hidden with `window.hide()`, and in a minimized one. One overlay window that was created hidden at startup, with an idle animation, used half a CPU core all day. This is Windows only: with the same page in the same app, WKWebView (macOS 27) suspended the hidden page and WebKitGTK (Ubuntu 24.04, X11) gave it no frames, both under 0.01 cores. So measure on Windows; a clean result on a Mac proves nothing.

- Start the frame loop when the content starts (recording, playing) and cancel it when it ends. Draw the resting state once.
- Don't leave an `infinite` CSS animation on anything that stays on the page while the app is idle.
- Unit test: after load, and after the stop event, no frame is pending. Browser test: open every screen and expect no `document.getAnimations()` entry whose `effect.getTiming().iterations` is `Infinity`.
- Check the real app: sum the CPU time of its whole process tree (app, browser, GPU, renderers) over about 8 seconds with every window hidden or minimized. It should be close to 0. The app process alone always looks idle, because the work happens in the `msedgewebview2.exe` children.

## A test copy that takes over the app's links

`app.deep_link().register_all()` in debug builds writes `HKCU\Software\Classes\<scheme>` on Windows. That entry beats the installed app's own (in HKLM for a per-machine install), also when the test copy has another identifier. Once the test build is deleted, `<scheme>://` links and everything that uses them open nothing.

- After running a debug copy, check `reg query HKCR\<scheme>\shell\open\command`. If it names the test build, delete the HKCU key and check again.
- In a new app, call `register_all()` only when the build has the app's real identifier.

## Judging an interactive Rust path from a dev build

`tauri dev` can be several times slower than release for image and pixel work: about 700 ms per slider render against 100–120 ms in one photo editor. Measure latency in a release build (`npm run tauri build -- --no-bundle`, launched with the CDP port) before redesigning a feature for speed.

Time each stage, not only the total. Analysis that depends only on the image, such as face detection or histograms, often dominates and doesn't change while a slider moves. Cache it per image under a cheap fingerprint (size plus a grid of sampled pixels), and time repeat renders in one process, since a fresh process never hits the cache.

## Link errors after editing Rust while `tauri dev` runs

The watcher rebuilds between edits, so a two-step change (use a helper, then add it) gives a spurious compile error, and interrupting that build can leave `LNK2019 unresolved external symbol anon.*.llvm.*` in the incremental cache. Apply a multi-part Rust change in one write. If the link error appears, stop `tauri dev` and remove `src-tauri/target/debug/incremental/<crate>-*`. `cargo clean -p <crate>` also works but may clear far more of the cache.
