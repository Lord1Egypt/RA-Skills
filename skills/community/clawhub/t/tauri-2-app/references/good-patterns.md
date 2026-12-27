# Conventions and patterns

The code for the standard modules is in [`templates/`](templates/). This file holds the conventions behind it and the patterns that have no template. Pitfalls with a symptom and a fix are in [`anti-patterns.md`](anti-patterns.md).

## Backend conventions

- **Rust does the work.** File I/O, audio, permissions, OS behavior and long computation live in Rust. The frontend doesn't poll with `setInterval` for state that Rust can push with `app.emit`.
- **Commands are thin.** They parse inputs, call a domain module and turn errors into `String` at the boundary with `ResultExt` or `into_string_err!`. Everything below them returns `thiserror` enums; `anyhow` stays inside private helpers.
- **Shared state** is `app.manage(std::sync::Mutex::new(AppState::new()))`. Clone what a command needs, drop the guard, do the work, then lock again to commit. Don't hold the guard across an `.await`; use `tokio::sync::Mutex` for state that must be.
- **Blocking work in an async command** goes through `tokio::task::spawn_blocking`: file dialogs (`blocking_pick_file`), ML inference, encryption, large file reads. Commands share the runtime, so one blocked task stalls the others.
- **Platform differences** go through a trait in `platform/traits.rs`, an implementation per OS and a `Send + Sync` wrapper in `State`. Commands don't branch on the OS. See [`templates/platform-traits.md`](templates/platform-traits.md).
- **Persistence** uses `storage::{load_json, save_json}`, so a missing file is empty, a parse error is logged, and paths stay inside `app_data_dir`.
- **Settings** derive `#[serde(rename_all = "camelCase", default)]`, so the JSON matches the frontend and old files load with defaults for new fields. Shape changes (`"English"` to `"en"`) get a migration in `deserialize_settings(&Value)`.
- **Secrets** are stored as `EncryptedApiKey { ciphertext, nonce, salt }`: AES-256-GCM with an Argon2id key bound to the machine ID. Plaintext found on load is encrypted and saved back. This protects a copied settings file, not a machine where an attacker already runs code; for that, use the OS keychain. See [`templates/encryption-mod.md`](templates/encryption-mod.md).
- **Dates** use a library, never hand-written calendar math. `chrono` when Rust needs local time; `time` when UTC is enough, because Tauri brings it anyway and `time::serde::rfc3339` reads the files `chrono` wrote. Local times for people are made in the page.
- **Few packages.** Before adding one, run `cargo tree -i <crate>`: what Tauri already brings costs nothing. `log` with a logger of 20 lines does what `tracing-subscriber` does in a small app, and the system's name and the autostart entry are a few lines per system ([`startup-and-closing.md`](startup-and-closing.md)). In Shotcraft that took five direct packages and 18 in all out of the lock file. Don't replace the web view, screen capture, image formats, cryptography or the updater: own versions of those are less safe, not more independent. Say so when someone asks to "build it all ourselves". For known holes and licenses, see [`package-check.md`](package-check.md).
- **Errors aren't swallowed.** `let _ =` is for calls whose failure doesn't matter, such as focusing a window. Otherwise propagate, or log with `tracing::warn!`.

## Startup

- `.setup()` returns quickly, because the window draws only after it. Model loading, device enumeration and network calls go on a background thread that emits events (`model-ready`, `model-error`), and the frontend shows a loading state until then. Keep the window hidden until its page has loaded, with a time limit, because an empty window looks broken; see [`mcp-and-start-screen.md`](mcp-and-start-screen.md).
- Clear in-progress state left by the previous run before anything reports ready, and log that you did. A force-quit leaves "running" flags behind.
- If closing the main window hides it to the tray, handle `RunEvent::Reopen` (a macOS-only variant, so in `platform/`) to show it again from the Dock. Hiding has traps on Linux and in full screen on a Mac: see [`startup-and-closing.md`](startup-and-closing.md).

## Global hotkeys and the clipboard

- Pick defaults no OS reserves. `CommandOrControl+Alt+Space` is Finder search on macOS and is often taken on Windows; avoid `Cmd+Space` and `Ctrl+Space` too. A failed registration logs a warning and the app keeps running. Check the launch log for these warnings on each OS.
- Copy from Rust when a hotkey or an overlay triggers it. `navigator.clipboard` needs a focused document, so a hotkey pressed in another app fails silently. Use `tauri-plugin-clipboard-manager` (`ClipboardExt`, `app.clipboard().write_text(..)`) and emit an event so the window can confirm with a toast. A plugin that only Rust calls needs no npm package and no capability entry.

## Overlay windows on macOS

`alwaysOnTop` plus `visibleOnAllWorkspaces` only gives `NSFloatingWindowLevel`. For teleprompters, waveforms and floating toolbars, work in `platform/macos.rs` on the main thread (`window.run_on_main_thread`): cast `window.ns_window()` to `objc2_app_kit::NSWindow`, add `CanJoinAllSpaces | FullScreenAuxiliary | Stationary` to its collection behavior and call `setLevel(NSStatusWindowLevel)`. Re-apply after every `show()`. Pin `objc2-app-kit` to the version already in `Cargo.lock` with `default-features = false, features = ["std", "NSResponder", "NSWindow"]`, because the defaults compile all of AppKit.

## The About page

- Reach it from the header and the tray menu.
- Show the icon, name, one line on what the app does and the copyright; version, build, system and webview version, each with a copy button, plus one button that copies them all for a bug report. Leave the data folder out of that text, because its path holds the user's name.
- `build.rs` passes the commit (with `+changes` when the tree is dirty) and the date through `cargo:rustc-env`. Build from a clean commit before a release, or users see `+changes`.
- Say plainly where the data is and whether anything is sent, with a button that opens the folder.
- Generate the license list from `cargo metadata` and `package-lock.json` with a script, check the JSON in, and load the dialog with `lazy()`. The page may only open addresses that are in that list; Rust checks it.
- Copy text through Rust. `navigator.clipboard` is missing where the webview doesn't count the app's pages as secure.

## A log file users can send

A release build on Windows has no stdout, so without a file there is nothing for a user to send. The terminal layer keeps `EnvFilter::from_default_env()`, so `RUST_LOG=debug` works; a second `fmt` layer writes to a file:

- **Where:** `app.path().app_log_dir()`. That's `%LOCALAPPDATA%\<id>\logs` on Windows, `~/Library/Logs/<id>` on macOS (Console.app shows it) and `~/.local/share/<id>/logs` on Linux. It needs the `AppHandle`, so set up the subscriber first thing in `.setup()`. Anything logged before that goes only to the terminal.
- **Rolling by age, not count:** one file a day, `<app>-YYYY-MM-DD.log` in local time. At startup and at each new day, delete the app's files whose date is 7 or more days old. `tracing-appender`'s `max_log_files(7)` keeps 7 *files*, which can stretch to months if the app is used once a week, and it has no size cap. A small `MakeWriter` of your own does both: a `Mutex` holding the day's `File` opened for append, the bytes written so far (seeded from the file's length, so restarts count), and a 5 MB daily cap that writes one "log full" note and then drops lines. `fmt` writes each event with one `write_all`, so you can count per event. Never return an error from the writer.
- **Local timestamps:** a `FormatTime` with `chrono::Local::now().format("%Y-%m-%d %H:%M:%S%.3f %:z")`, so the times match the file's local date. The default is UTC.
- **Fixed filter for the file** (`"warn,<crate>=info"`), separate from `RUST_LOG`. A user's `RUST_LOG=debug` shouldn't put debug-level private data (dictation, document text) into a file they then send.
- **Startup line:** version, build sha, OS and arch, so every report names its build.
- **Panics:** `std::panic::set_hook` that logs `{panic}` plus `Backtrace::force_capture()` at error level, then calls the previous hook.
- **Frontend errors:** a command (no `State`, so it works before setup) that takes a message, truncates it to a few KB and logs it with the window label. In the frontend, forward `error`, `unhandledrejection`, `console.error` (wrap it, and never call `console.error` from the forwarder) and failed user actions. Rate-limit it (about 30 a minute) so a render loop can't flood the log.
- **UI:** a Logs row on the About page with the path and a "Show log file" button that reveals the newest file (`explorer /select,` via `raw_arg`, `open -R`). Add one line telling users to attach it to a report.
- **Test** the writer with an injectable clock (`fn() -> NaiveDate`): old files deleted and unrelated files kept, a new file at midnight, the cap with its note, and a restart on a capped day staying under the cap.

## Rename in place with a double click

- When one click already opens the item, the first click can replace the page under the pointer, so `onDoubleClick` on the name never fires. Catch it above the page: a capturing click handler on the container remembers the last click on a `[data-name]` element (id, time, position) and treats a second click within 500 ms and 5 px as the double click. Skip clicks with `detail === 0`, which come from the keyboard.
- Draw the field over the text with the same font and negative margins equal to its padding and border, so nothing moves. Check the height of the row before and after, and look at a picture: the field must not cover the next line.
- Select the text on open, save on Enter and on blur, keep the old name on Escape and when it is empty, and ignore Enter while `isComposing`. Offer Rename in the right-click menu too, since a double click can't be discovered.
- When a narrow layout hides the name, rename where the name is shown.
- In a test, use real mouse events over CDP and wait until a moving row has settled.

## Replace the webview's right-click menu

WebView2 and WKWebView show their browser menu in release builds too, and its Back and Refresh reload the app and drop unsaved state. Turn it off in every window and offer the app's own menus (rename, move, delete, show in Explorer or Finder).

- One provider at the root of every window adds a `document` `contextmenu` listener. React's handlers run first (they're on the root element), so the listener checks `e.defaultPrevented`: if a component already opened its own menu, do nothing; otherwise `preventDefault()` and show a fallback.
- Fallback: in a text `input` or `textarea`, Cut, Copy, Paste and Select all. Where text is selected, Copy. Anywhere else, nothing.
- Cut and Copy: `document.execCommand("cut" | "copy")` on the focused field. Paste: `document.execCommand("insertText", false, text)`, which keeps the field's undo history and fires React's `onChange`. Get the text from a Rust command (`tauri-plugin-clipboard-manager`, `app.clipboard().read_text()`). The page can't read the clipboard without a permission prompt, and a command needs no JS capability.
- Work out whether Cut and Copy are enabled when the menu opens, from `selectionStart`/`selectionEnd`. In Chromium, a right-click outside the selection moves the caret first, so they're correctly off then. When testing, right-click on the selected text.
- App menus: a component's `onContextMenu` calls a shared `open(e, label, items)`. Draw one popup in a portal with `position: fixed`, clamp it to the window, and let it flip up near the bottom. Focus the first item and handle arrows, Home/End, Esc and Tab, then give focus back. Close it on outside `mousedown` (bubble phase on `document`, so a "…" toggle button can stop it), on resize, on window blur, and on scroll only when the scrolled element contains the menu's anchor. Reacting to every scroll outside the menu also hears a dialog that is still fading out, and the menu closes right after it opens, now and then. Highlight the row while its menu is open.
- A submenu (Move to › folders) works better in a narrow sidebar as a page that replaces the items, with a Back row (Esc and ← go back), than as a flyout. Focus the current choice when it opens, and the item that opened it on Back.
- The Menu key and Shift+F10 also fire `contextmenu`, sometimes at 0,0. Anchor the menu to the element's rect then.
- Run side effects (focus, callbacks) in the close handler, never inside a `setState` updater: StrictMode runs updaters twice.
- Prompter-style windows with nothing to offer just get the suppression.

"Show in Explorer / Finder" for a file the app manages:

```rust
// platform/mod.rs
#[cfg(windows)]
pub fn reveal(path: &Path) -> Result<(), String> {
    use std::os::windows::process::CommandExt;
    // `.arg()` quotes the whole `/select,<path>` argument, and explorer then ignores it.
    Command::new("explorer").raw_arg(format!("/select,\"{}\"", path.display())).spawn().map(|_| ()).map_err(|e| e.to_string())
}
#[cfg(target_os = "macos")]
pub fn reveal(path: &Path) -> Result<(), String> {
    Command::new("open").arg("-R").arg(path).spawn().map(|_| ()).map_err(|e| e.to_string())
}
// Linux file managers have no common "select this file": open the parent folder.
```

Test over CDP with real input, not synthetic events: `Input.dispatchMouseEvent` with `button: "right"` (pressed and released) fires a trusted `contextmenu`. Check `defaultPrevented` in a `document` listener, and click menu items with real mouse events too, since `execCommand("copy")` needs user activation. Save the clipboard through the Rust command before testing Copy or Cut, and put it back afterwards.

## Frontend state

- **`isTauriReady()`** in `src/tauriReady.ts` returns `typeof window !== "undefined" && "__TAURI_INTERNALS__" in window`. Auto-loading hooks call it, so the UI can be previewed under plain `vite dev`, where there is no backend.
- **A new item opens even before the list refreshes.** When "the selected id isn't in the list" resets the selection, a just-created item is reset before the list event arrives. Treat an id as gone only if the list has shown it before (keep a `seen` set), and let the create handler select the new id directly.
- **The window that draws the content owns its visual state.** When "which block is at the reading line" depends on layout, the visible window measures it and reports changes over IPC, once per change and not per frame. The backend estimates from the data only while that window is hidden. Side effects of reaching a block, such as auto-pause, fire only on forward moves, so scrolling back doesn't trigger them again.
- **Status words match the real state.** A badge that says "Live" whenever an item is loaded is wrong once its window is hidden. Derive it from the visibility and playback the backend publishes, with a word for each state: grey Loaded (ready, hidden), accent Showing (visible, paused), accent with a pulsing dot Live. Every way of hiding (Esc, hotkey, tray, an agent) goes through the one command that publishes it.

## Toolbar buttons that insert markup into a `<textarea>`

- Keep the transform a pure function, `(text, selStart, selEnd, kind) -> { from, to, insert, selStart, selEnd }`, with node unit tests.
- Apply it with `el.setSelectionRange(from, to)` and `document.execCommand("insertText", false, insert)`. That keeps native undo and fires React's `onChange`, while setting `value` through state wipes the undo history. Fall back to state only if `execCommand` returns false.
- Give the buttons `onMouseDown={e => e.preventDefault()}` so the selection survives the click.
- Wrap a selection without its edge spaces, unwrap it if it is already wrapped, and with no selection insert a selected placeholder. Follow the parser's rules, such as no inline markup in headings or code blocks.

## Short messages (toasts)

- Bottom centre of the window, not over the top (Dennis, 2026-12-24). On a page with a bar at the bottom they stand 12 px above it and centred over the content, so they never cover its buttons or straddle a side panel. Shotcraft marks such bars with `data-bottom` and measures them (`Notes` in `src/App.tsx`).
