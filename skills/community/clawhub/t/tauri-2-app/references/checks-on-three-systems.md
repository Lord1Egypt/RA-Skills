# The same real-app checks on Windows, macOS and Linux

Write a check once against `connect(port)` with `run`, `click`, `key`, `type`, `shot`, and put what differs in one file per system with the same exports (window state, press the X, quit where it waits, list and click notifications, autostart entry, clean up). "It compiles there" found none of the faults below; running the checks there found all of them.

## Reaching the window

- **Windows**: `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=<port>` and CDP. `taskkill /t` fails when a web view ended by itself a moment before, so ignore its error, and wait until the port is closed before the next start: a copy that starts while an old web view still runs may never open its window. Reject all waiting requests when the socket closes.
- **macOS and Linux** have no remote debugging in the webview. Add a module behind `#[cfg(all(debug_assertions, not(windows)))]` that, only when an environment variable names a port, listens on 127.0.0.1 and takes one line of JSON each way: run this script, or do this. An `initialization_script` reports `console.error`, `error`, `unhandledrejection` and CSP refusals before the page runs. Prove that a release build does not contain it (search the binary for its variable name).

## macOS, over ssh with somebody logged in

- No other program may click or type without a permission given by hand. The app can do it to itself: build `NSEvent`s and hand them to `[window sendEvent:]` (mouse) and `[NSApp sendEvent:]` (keys). Page coordinates need the title-bar height added (`frame` minus `contentLayoutRect`).
- A window that is not key swallows the first click. Wait for `isKeyWindow`, and look again **in the same message that clicks**, or two test windows steal the front from each other now and then.
- One window can be in front, so run the checks one after the other.
- `terminate:` from inside a Tauri event hangs. Use `performSelector:withObject:afterDelay:0`.
- `takeSnapshotWithConfiguration:` gives pictures without the screen-recording permission, of hidden windows too.
- Notifications need the bundle and a signature (`codesign --force --deep -s -` after every build; the one the linker makes does not cover the bundle, and the app then only says that notifications are blocked), and a permission nobody can press. `requestAuthorization` with the *provisional* option needs no answer and delivers quietly, enough to list them and to hand the click to the delegate. The visible banner stays unverified; say so.
- The tray menu: `tray.with_inner_tray_icon(|t| t.ns_status_item())`, send `mouseDown:` to the `TaoTrayTarget` inside its button, and choose with `performActionForItemAtIndex:` and `cancelTracking` from an `NSTimer` in `kCFRunLoopCommonModes`. The click returns only once the menu is closed.
- Give the test build its own identifier, so it never shares permissions or data with the real app.
- Asking for the Dock click (`applicationShouldHandleReopen:hasVisibleWindows:`) from inside a Tauri callback also hangs. Put it on `NSOperationQueue.mainQueue`.
- The snapshot is as high as the window with its title bar, the page is not, so pictures end in an empty strip. Compare `innerHeight` plus the title bar with the window's height before you call it a layout fault.

## Windows

- The tray icon: post message 6002 with `WM_LBUTTONDOWN` and `WM_LBUTTONUP` as `lParam` to the process's window of class `tray_icon_app`; for the menu the right-button ones, then `WM_KEYDOWN` with the first letter of the choice. End a test copy with `WM_CLOSE` to that window first, or dead icons pile up until the mouse passes over them.
- Clicking real notifications fails while a person uses the computer or another system panel is open. Look at who is in front before you blame the app.

## Linux, in a container

- Xvfb, openbox, `dbus-run-session` and a small stand-in for `org.freedesktop.Notifications` **per check**; then the checks can run at the same time. `xdotool` clicks, `xprop WM_STATE` tells minimized from open, `wmctrl -i -c` is the X, `import` takes pictures.
- For the tray icon the stand-in also owns `org.kde.StatusNotifierWatcher`: it remembers the item, calls `Activate`, and picks from `com.canonical.dbusmenu`. Give it a switch for "no host", to test the other way too.
- GTK makes a window only when it is first shown. After a start without a window there is none to find, and its page has no size to click in.
- Without a graphics card the speed is not the speed of a computer with one. Measure there, but do not set limits by it.
- Start the container with `--cap-add SYS_PTRACE` and `gdb` in it. Without that, a start that hangs leaves no stack trace ("ptrace: Operation not permitted"), and one that comes once in fifty starts may not come again.
- The first start after a debug build can take from 6 to over 30 seconds on a busy disk (the program is over 500 MB). Wait for the port with a generous limit, and tell "the port never opened" (slow) from "the port answers, the page does not" (a real hang).
- From Git Bash, put `MSYS_NO_PATHCONV=1` before `docker exec` with `/tmp/...` arguments, or they arrive as Windows paths.
- Run the checks without `WEBKIT_DISABLE_COMPOSITING_MODE=1`, as most people do, and one of them with it: both ways are out there.
- This does not cover GNOME, KDE or Wayland: next part.

## Linux, real KDE without a Linux computer

Worked in a WSL distro of its own (`wsl --import`, removed with `wsl --unregister`). It found many faults openbox had not shown.

- **WSLg first**: it sets `DISPLAY`, `WAYLAND_DISPLAY` and `PULSE_SERVER` to the person's real desktop and speakers. Unset all three in every script.
- **X11**: `kwin_x11` and `plasmashell` in `Xvnc -geometry 3200x1200 -AcceptSetDesktopSize`, which can have several monitors through `xrandr`. Xvfb has one.
- **Wayland**: `kwin_wayland --virtual --output-count 2` with `KWIN_COMPOSE=O2 LIBGL_ALWAYS_SOFTWARE=1`, its own `XDG_RUNTIME_DIR` and a **new** D-Bus session at each start (an old one makes it hang), then pipewire, wireplumber, plasmashell. Pictures: `spectacle -b -n -f -o`. Mouse and keys: a small client for `org_kde_kwin_fake_input`, with `KWIN_WAYLAND_NO_PERMISSION_CHECKS=1`. Move in steps: Plasma 6 holds the mouse at the border of two screens, so a click after one jump lands nowhere.
- **Take Plasma 6 as well as 5.27.** In virtual mode 5.27 crashes when a whole screen is recorded (with any client), 6.3 does not. `debootstrap` of Debian 13 plus a chroot is enough. If KWin 6 says "Configured compositor not supported", its libdrm does not know the bus of the WSL graphics device: put a newer libdrm in `LD_LIBRARY_PATH` (2.4.134 worked, 2.4.124 did not). If it then says `CREATE_DUMB failed: Permission denied`, preload a shim that opens `/dev/dri/card0` for `renderD128`.
- Before blaming the app for a crash or no picture, run a small independent portal and GStreamer client against the same desktop.
- **Tray**: read and press the menu through `com.canonical.dbusmenu`. The menu changes with the state, so it also tells whether a click arrived.
- **The package**: install the `.deb` in a bare `debootstrap` root of every supported system, start `/usr/bin/<app>`, use it, remove it. Only there missing dependencies show.
- **Sound**: `module-null-sink` with `module-remap-source` on its monitor makes a microphone. WirePlumber does not move a stream back when a device returns.

What it showed, for apps with overlays, capture or a tray:

- KWin and most X11 window managers push a window that is not fullscreen beside the panels, and fullscreen needs a resizable window.
- WebKitGTK enlarges pages by the text size (text DPI / 96). Windows with a fixed size have to grow with it.
- KWin's title bars are not in the pixmap of the window. `xcap` leaves them out, and lists the desktop and the panels as windows.
- Without a compositor a covered window keeps a mark of what lay over it. Redirect it (`composite_redirect_subwindows`) **before** the overlay opens.
- On Wayland the desktop finds a window's icon by its app id, which is `g_get_prgname()` in GTK. It must equal the name of the `.desktop` file.
- KDE's portal dialog for screenshots has no areas. Without the dialog it answers silently with a picture of all screens, needs `~/Pictures` to exist, and leaves a copy there to delete.
- A window that is hidden stays in the shared picture until the desktop sends the next one, and a still screen sends none by itself. Wait for a newer picture, not a fixed time. The fault came only now and then.
- A shadow needs room in a transparent window: offset plus blur. Otherwise it ends in a hard line, seen only on a white background.

## Linux, on someone's own computer without touching their desktop

Worked over SSH on a Linux Mint 27 laptop in use, without `sudo`. It found a fault that openbox and KDE had not shown.

- **Nothing is installed**: `apt-get install -s ./app.deb` says what would come in, `apt-get download` plus `dpkg -x` puts it, Xvfb and `xdotool` into one scratch folder. Point `LD_LIBRARY_PATH`, `PATH`, `GST_PLUGIN_PATH` and `GST_REGISTRY` there **before** the first `gst-inspect-1.0`, or it leaves a cache in the person's home.
- **A second desktop beside the real one**: `cinnamon` runs on Xvfb inside `env -i` with its own `HOME`, `XDG_RUNTIME_DIR` and `dbus-run-session`, and with `LIBGL_ALWAYS_SOFTWARE=1`. It stops without a system bus, but must not get the real one (it signs in there for passwords and networks). Start an empty `dbus-daemon` of your own and set `DBUS_SYSTEM_BUS_ADDRESS`.
- Its own programs need `LD_LIBRARY_PATH=` empty.
- The real screen, mouse and microphone need the person's yes. Ask for all of it once, with everything ready, restore the mouse, and judge the video by numbers (`ffprobe`, `volumedetect`) where it is.
- A sound that seems far too loud: measure the bare microphone with `ffmpeg -f pulse` before blaming the app. Here the gain of the laptop was at its maximum.
- `tailscale ssh` in check mode needs a sign-in while the connection waits, and it holds for a limited time.

What it showed:

- **Cinnamon's frames are 10 pixels wider than what is seen**, to be easy to grab, and that edge is black in the window's pixmap. Draw only the client plus `_NET_FRAME_EXTENTS`, unless `_GTK_FRAME_EXTENTS` says that the app draws its own shadow.
- GStreamer leaves out Intel's older VAAPI driver (i965, up to about 2014), so such a computer encodes with the processor. Test that it keeps up: 1080p at 30 took one and a half cores of a Haswell laptop.

## Code of the checks that breaks on the other systems

- CDP takes several statements, a socket that wraps the code in `(async () => (code))()` takes one expression. A syntax error there is never answered and looks like a hung app. Parse it first with `new Function`, and give every request a time limit: a page that died does not answer either.
- An app that asks the login shell for `PATH` finds the real programs before a stand-in put first on `PATH`. Set `SHELL` to a small script that runs `sh -c "$2"`.
- Node 23 on a Mac refuses `rmSync` on a link to a folder. Use `unlinkSync`.
- `*.sh text eol=lf` in `.gitattributes`, or a script checked out on Windows fails in the container.

## What only running it there showed

- **macOS changes what people type.** WKWebView text fields turn `"` into curly quotes and `--` into a long dash, which breaks commands and flags. Before the first window, `registerDefaults:` on `NSUserDefaults` with `WebAutomaticQuoteSubstitutionEnabled` and `WebAutomaticDashSubstitutionEnabled` set to false. Keep a text with both in the checks.
- **Linux tells a file watcher about reading too.** With `notify`, an app that reads a repo after each change then hears itself and never stops (a rescan every two seconds, unseen, only the processor use showed it). Drop events where `kind.is_access()`, and test that reading a watched file tells nothing.
- **`document.startViewTransition` ends the page on Linux** when WebKitGTK runs with `WEBKIT_DISABLE_COMPOSITING_MODE=1` or `WEBKIT_DISABLE_DMABUF_RENDERER=1`, the usual workarounds for NVIDIA. The window stays and is frozen. Change without the transition there.
- A `<select>` with the app's own border still gets the system's height and color: too low on a Mac, too high and grey on Linux. Use `appearance: none` and draw the arrow.
- Quit in the Dock and logging out skip your closing code on macOS (see startup-and-closing.md).
- After the last window closes, WebKit may still draw a frame and crash the app on quitting. On macOS, once the window is gone and all is saved, clean up and end the process in `RunEvent::ExitRequested { code: None, .. }`.
- A Linux desktop does not take a notification away when the app ends. Keep the handle and close it, with a time limit.
- GTK shows a `title` tooltip on top of a popover opened from the same button. Drop the `title` while it is open.
- Reopening within a moment after quitting, WebView2 sometimes waits 10 to 20 seconds for the browser process before it. After two seconds it never did (measured on a very busy PC). Give a check that restarts the app that much patience.
- After a forced quit it can also fail at once with `0x800700AA` ("The requested resource is in use"), and an app whose window comes from `tauri.conf.json` then ends at the start. Set `"create": false` on that window, build it in `setup` with `WebviewWindowBuilder::from_config`, and try again every 300 ms for up to 15 seconds.
- `cargo test` after `tauri build --debug` replaces the program with one that asks for the development server ("Could not connect to localhost"). Run the tests first, or build again before starting the app.
- Run at most two or three real-app checks at once, never next to a Rust build. With four or five, a different item failed every time, and each check passed alone. Give every check its own debug port, and run the speed check by itself.
- `xdotool type` comes back before the last letters have reached the page (up to 0.1 s, in one of ten tries with three checks running), so a check that then presses a button saves half a title. Wait until `document.activeElement.value` ends with the text.
- Before calling Linux done, run the command the README gives, in a new container and with its own defaults. Two checks shared a port, which only showed there: by hand they had always run two at a time.
- A wrapper that runs the checks must end with their exit code. After `check | tee log` or a last `echo` it is 0, and failed checks look passed. Keep it in a variable, print it, and read the failures of every check.
- A stand-in for a program on Windows has to be an `.exe` if the app starts it directly: copy `node.exe` under that name and load the script with `NODE_OPTIONS=--require …`. The first start of a new `.exe` takes about 10 seconds while the virus scanner reads it, so start it once before the check.
- If the app asks something every 30 seconds, a check of it needs room for two rounds. One slow answer makes it miss the first.
- A check ended by a time limit leaves its app open, and with a single instance the next check then talks to that one. Close it by its path first, never by its name: the person's own copy may be open.
- On a first run or with no data the app shows other screens. Wait for something that is there in every state, or fill the data first.
- When only deleting the temporary folder fails, look whether a process of the app was left behind before you raise the limit.
- Timeouts on a busy computer are not findings. Look at what uses the processor before you believe a failure, and at the failure before you blame the load.
- To see a fault that only comes on a busy computer, keep one container up with the built app (`docker run -d --entrypoint sleep …`, then `docker exec`) and give it one processor with `docker update --cpus 1`. That starves the app without loading the computer, and a rerun takes seconds instead of a new build.
- Putting a new version on the person's own data is not only a file copy. If the app does work by itself (a queue, a schedule, a sync), opening it starts that work with the new rules. Read the saved settings first, read only, and say what will start before you open it.
- Never test "these changes are told once" of a file watcher by writing files: on a busy disk two writes can land further apart than the quiet time, and the test fails now and then. Test the merging by sending the events straight to the code, and with a real file only that a change is noticed at all.
- Windows may tell a watcher once more, and late, that the *parent folder* changed, on the first read after a new file landed in it. A test that wants silence after reading should read twice and expect silence only from the second read. In the app it is one extra refresh, not a loop.
