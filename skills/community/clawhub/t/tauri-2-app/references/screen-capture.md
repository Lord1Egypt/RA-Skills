# Screenshots: capturing the screen and picking an area

For an app that takes screenshots with `xcap` (Windows, macOS, X11) and the desktop portal (`ashpd`, Wayland). Seen working on Windows with mixed scales and on X11. The macOS and Wayland parts come from documentation and a build that compiles, so check them in the real app.

## Picking an area on a frozen picture

- Capture every monitor first, then show each picture in its own borderless, always-on-top window. Nothing moves while the user picks, menus and tooltips stay in the picture, and the overlay is never in it.
- Build the overlay windows a moment after the start and only hide them later. Building them at the hotkey costs a few hundred milliseconds each. Create them on demand for a monitor plugged in since. Guard "find it or build it" with a mutex (never on the main thread): a hotkey pressed while the windows are still being prepared otherwise builds the same label twice, and the second page stays forever. That happens most when the app opens with the computer.
- Show an overlay only when its page reports that the picture is drawn, or an empty window flashes. Keep a time limit (1.5 s) after which it is shown anyway: macOS suspends the page of a window hidden for about five minutes, and such a page never reports. Also set `background_throttling(BackgroundThrottlingPolicy::Disabled)` on the overlays and `"backgroundThrottling": "disabled"` on a main window that works while hidden; both need macOS 14.
- Send selections as fractions of the monitor (0 to 1) and crop the captured picture in Rust. Then no display scale enters the calculation. `xcap` reports pixels on Windows and points on macOS, so match its monitors to Tauri's by comparing both ways.
- With mixed display scales, moving a window to another monitor resizes it. Set position and size, show it, then set both again.
- Send the frozen picture as eight PNG strips (RGB, `CompressionType::Fast`, `FilterType::Up`), encoded on scoped threads and returned as raw `tauri::ipc::Response` bytes. The page turns them into `ImageBitmap`s and draws them on one canvas. WebView2 takes in only about 130 MB per second, so a 32 MB BMP of a 4K screen needed 250 ms to arrive; the strips are 2.6 MB and take 6 ms to encode. With three screens, the last overlay came up after 200 to 320 ms instead of 560 to 820 ms.
- Pass the session id with every request, so an old picture is never shown.
- Capture each monitor on its own thread and list the windows at the same time. `xcap::Monitor` isn't `Sync` on Windows, so each thread looks its monitor up again by index.
- Only one overlay has the keyboard. Register Escape as a global shortcut while the overlays are open and unregister it when they close.
- A second hotkey while the overlays are open must do nothing (one `AtomicBool`), and every way out has to clear it.
- Hide your own window about 200 ms before a capture started from it; the system fades windows out.

## Per system

- **macOS**: without Screen Recording permission the capture succeeds and shows only the wallpaper. Ask `CGPreflightScreenCaptureAccess` first, and tell the user that the app has to be opened again after they allow it. A button that opens the system settings must call `CGRequestScreenCaptureAccess` once before: until then the app isn't in the list there, and the user has nothing to switch on.
- **Wayland**: the app can't grab the screen or receive global hotkeys. Use the portal's screenshot dialog, accept `<app> --capture region` through the single-instance plugin, and show that command in Settings for a shortcut in the desktop's own settings.
- **Linux**: clipboard contents belong to the process that set them. Keep one `arboard::Clipboard` alive in the app state.

## Showing that a screenshot was taken

Sound, a flash, the picture flying to the corner of its screen, and a small card there that opens it. Seen working on Windows and X11.

- Let the flight run in the overlay window that is already on that screen (`transparent(true)`, and `macOSPrivateApi` on macOS, which rules out the Mac App Store). After an area was picked it starts on the next frame. After a hotkey, show the same window empty, without focus and with `set_ignore_cursor_events(true)`.
- Give the card a small window of its own, `focusable(false)`, placed with the monitor's `work_area()`. Then nothing covers the screen once the picture has landed. Show it when both the flight has landed and its page has drawn, with a time limit of about 2 s for a page that is asleep, and hide the overlay about 70 ms later so there is no gap.
- On Windows show such a window with `ShowWindow(SW_SHOWNOACTIVATE)`, remember `GetForegroundWindow` before the overlay opens, and give the keyboard back after an area was picked.
- Windows fades a window out when it is hidden, so the last card can be in the next picture. Set `DWMWA_TRANSITIONS_FORCEDISABLED` on the overlays and the card, and hide them before the capture.
- `emit_to(label, …)` isn't enough: `listen(name, handler)` in the page without a target also hears events meant for other windows, so every screen plays the animation. Pass `{ target: getCurrentWebviewWindow().label }`.
- Play the sound when the picture is on the clipboard, not at the hotkey. `PlaySoundW` with `SND_MEMORY | SND_ASYNC` on Windows, `NSSound` on macOS, `pw-play`, `paplay` or `aplay` on Linux. No audio crate is needed.
- X11 without a compositor shows see-through windows black (`gdk::Screen::is_composited`). Skip the flight there and give the card a plain background.
- A message to a page that is still loading is lost, for example at a hotkey right after signing in, and the card then stays as an unseen window that catches clicks. Let the card page ask at its start what it missed, and skip the flight when the overlay doesn't exist yet.
- A change to the card ("Copied", a styled picture) can arrive milliseconds after the card itself. Store it on the Rust side too, or a page that is still loading asks and gets the old state. In React, set the ref that handlers read inside the event handler, not only while drawing: otherwise the change is merged into the card before and brings that one back. Both found by reading the code.
- On Linux `set_focusable(false)` for the flight stays on the window. Set it back to true before the next area capture, or Enter does nothing there.
- WebKit gives a hidden window no animation frames. Wait for `img.decode()`, not for `requestAnimationFrame`, before telling Rust that the card has drawn.
- WebKitGTK without graphics acceleration needs 1 to 2 s for its very first drawing, once per window. Showing the window earlier, empty, doesn't help. Measure from the second capture on, and say so.

## The editor

- Draw the preview and the export with the same canvas code, at different scales. WebKit has no `ctx.filter`, so blur the pixels yourself (three box blurs are close to a Gaussian).
- Read the picture's pixels once, not during a drag. `getImageData` on a canvas that lives on the graphics card made frames of 40 to 75 ms, and now and then froze the page for seconds. Draw the picture several times smaller into a canvas with `willReadFrequently: true` and derive everything from that: one blurred or pixelated copy of the whole picture per strength, with each cover cut out of it. Moving a cover is then only a `drawImage`.
- Reading the full 4K picture for that copy, and averaging it in JavaScript, took about 90 ms on every open; drawing it reduced takes 17 ms and no pixel differs by more than 2 levels of 255. If the size doesn't divide evenly, fill the last row and column completely, or the original shows through a cover there.
- Keep the original file and save the edit as data beside it, so covers can be moved later.
- Colors picked from the picture are computed after the covers are applied, or a hidden part shows up in the background. Limit the second hue of a gradient to about 70° from the first; opposite hues mix to grey in the middle.
- Keep arrows, text and shapes as data in pixels of the original, and let their sizes grow with `sqrt(width * height)`, so they look the same on a small area and on 4K. Pick them by geometry in one place, not with a DOM element per mark. With a tool in hand only the selected item can be moved, or nothing can be drawn on top of something else.
- A light or dark halo around each mark keeps it readable on a background of its own colour. A highlighter is two layers: multiply for light backgrounds, a faint normal one for dark ones.
- Type in a `textarea` styled like the finished text, and leave that text out of the canvas meanwhile. Wait for `document.fonts.load(font, text)` before drawing text anywhere, or the export uses a stand-in font.
- Send the edit in the body of the save, with its length in front. One long pen stroke is about 14 KB, and headers have a limit.
- Edits saved after a short pause are lost when the app ends at once. Let Quit ask the page to finish typing and save, end from there, and end after 5 s without an answer. Run saves one after another, and let "nothing to save" return the save that is still running. The Mac's own Quit entry skips all of this; replace it in the app menu.
- After a click, focus stays on the toolbar button, so Enter presses it again instead of applying the crop. Move focus off it when the user starts on the canvas, and let Enter apply unless focus is inside the floating controls.
- Say in the interface or README that blur and pixelation can sometimes be reversed, and offer a solid cover.

## Checking it

- Never look at the user's own screen for this. Open a borderless window with a pattern whose pixels encode their position, one per monitor, drag over it with real input, and compare the saved file pixel by pixel. That proves the scale and the offset at once.
- Open overlays only after the computer has had no input for 20 s (`GetLastInputInfo`), and close them at once. One that stayed up for a second while its user was working took their click as a selection and replaced what was on their clipboard.
- Compare speed with the previous build by running old and new in turns: `msiexec /a <old.msi> /qn TARGETDIR=<scratch>` unpacks it without installing. Another build running on the computer doubles every number, so figures from different moments prove nothing. Reset the test picture before each round; covers saved by the last round make the next open slower.
- Open the test picture by its id, never as the first in the list. A new capture by the user moves it, and the check then edits theirs.
- Check the first seconds too: press the hotkey when the first overlay page exists, and count the pages afterwards. There must be one per monitor.
- Close every overlay at the end of a check, also after a failure. One left open looks like a frozen computer, and what the user then picks lands in the history and on the clipboard.
- `document.visibilityState` stays `"visible"` in a hidden WebView2 window. `document.hasFocus()` can be true there as well. Ask `getCurrentWindow().isVisible()`.
- Look at the processor load before believing a time. Another program's build made a start look like a 6 s bug in the app.
- Don't tap Alt to be allowed to bring a test window to the front: with a title bar it opens the system menu and the script hangs. `0xE8` does the same without that.
- With picom, a test background has to be set with `hsetroot`, or the film shows black.
- Filming the screen: `PIL.ImageGrab.grab(include_layered_windows=True)`, or see-through windows are missing from the frames.
- Look at which window is in front before sending keys, and stop if it isn't yours. A firewall or sign-in question can open at any moment, and answering it is the user's decision.
- `CreateForWindow` of Windows.Graphics.Capture answers `0x80070057` on Windows Server 2022 and 2025, also GitHub's, for a window without a taskbar button (`WS_EX_TOOLWINDOW`, or `WS_EX_NOACTIVATE` without `WS_EX_APPWINDOW`), at once and later. Windows 11 build 26300 takes them all. So a test that records its own window gives it `WS_EX_APPWINDOW`, or it passes at home and fails on GitHub.
- A debug-only environment variable for the data folder keeps checks out of the user's library.
- `cargo test` and `cargo clippy` replace `target/debug/<app>.exe` with a build that expects the dev server. Check with a copy of what `tauri build --debug --no-bundle` made.
- Drive the editor with `Input.dispatchMouseEvent`, `dispatchKeyEvent` and `insertText` over CDP: real events in the page, while the user's mouse and keyboard stay untouched, also with the window hidden. To see what a copy button would send, replace `window.fetch` for that command; `__TAURI_INTERNALS__.invoke` can't be replaced.
- To press a tray menu entry without the mouse on Windows, post `WM_COMMAND` with the entry's number to the app's window of class `tray_icon_app`. Numbers start at 1000, separators count.
- The web view's storage (`localStorage`) is shared with the installed app even when the data folder is not. Remove what a check left there, and wait some seconds before ending the app, or the removal isn't written.
- Checks overwrite the clipboard. Save what was on it, and put it back only if it still holds your test picture.

## An image editor that stays fast, and gives memory back (Shotcraft, 2026-12)

- On a large, dense window the graphics card, not JavaScript, limits a canvas editor: 2 ms of page work per step, yet 8 frames a second, because every step drew background, shadow and 4K picture again. Keep **one** layer with all that lies below the moving part. That gave 30 frames on the same busy card. A layer per part was not better, and clipping twice changed the corners.
- Build that layer only when its inputs were the same twice in a row. A style slider changes them at every step, and then the layer costs more than it saves. In the preview, on the graphics card, a smaller shadow gained nothing; in the export it gained most (below).
- Draw what gets exported on a canvas with `willReadFrequently: true`. Packing a 4K PNG needs its pixels, and off the card it took 340 ms instead of 650. The preview stays on the card.
- Set `width = height = 0` on every canvas that is done, `close()` bitmaps, and take `src` off a video and call `load()`. Otherwise the memory of the GPU process grows by hundreds of MB while the JS heap looks perfect. Measure the private memory of all processes of the app, after a fixed number of rounds through it.
- Hiding the app before a capture: on Windows set `DWMWA_TRANSITIONS_FORCEDISABLED`, hide, ask `is_visible()` (its answer comes after the hide), then `DwmFlush()` twice, and switch the fade on again. 43 ms instead of a fixed 220. To prove it, paint the page magenta and count magenta in the captured pixels in memory, with "no wait" as the case that must fail, so no picture of the real screen is kept.
- A check of the editor must not press the real Copy: `__TAURI_INTERNALS__.invoke` can't be replaced. Replace `window.fetch`, answer requests whose address has the command in it with `new Response("null", { headers: { "Content-Type": "application/json", "Tauri-Response": "ok" } })`, and prove that it catches a made-up command before pressing Copy. Then nothing reaches the clipboard of the person at the computer.

### Making Copy twice as fast

4K, the page and Rust measured apart: together about 400 ms before, 200 after, without the sending between them. Measure the stages first. Packing looked guilty, but two thirds of the time in the page was drawing.

- Canvas work waits until pixels are read, so the time of drawing shows up in the first `getImageData`. Compare variants (no shadow, plain background) to find what costs.
- On an unaccelerated canvas a soft shadow over 4K takes about 190 ms and three radial gradients 70. Draw both up to 8 times smaller, then enlarge, and clip away what the opaque card covers. 311 ms became 89, with no pixel more than 6 of 255 off. Compare old and new drawing pixel by pixel, also with weak shadows, clear backgrounds and round corners.
- `canvas.toBlob` in Chromium waits until the page is idle. On a busy computer that took 7 s. `OffscreenCanvas.convertToBlob` in a worker starts at once; WKWebView on macOS 27.2.1 has it too. Pack strips in several workers and let Rust join them. Keep `toBlob` as the fallback.
- `arboard` on Windows packs every picture as PNG again. With your own PNG at hand, set the format `PNG` and a bottom-up `CF_DIBV5` yourself.
- Pack a PNG in parallel: deflate parts of the rows on their own (raw, `Sync` flush, the last with `Finish`), one `IDAT` each, join the Adler-32 sums. 4K in 15 to 20 ms instead of 36 to 78.
- Test clipboard code without touching the user's: in a child process `CreateWindowStationW(NULL)` and `SetProcessWindowStation`. That station has its own clipboard. It is shared by the whole sign-in session and outlives the test, so check that its name starts with `Service-`, not that it is empty.
