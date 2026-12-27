# Opening with the computer, closing to the tray or the taskbar, one instance

Settle the wording first: "minimize to the taskbar" is a minimized window with its button still there; the tray is an icon next to the clock. GNOME shows no tray without an extension. People say "taskbar" for both, so ask which app they know it from: one asked for "minimize in the taskbar", got exactly that, and had meant the icon next to the clock.

In both, `closing()` below decides. With a tray it hides the window instead of minimizing it.

## The X hides behind the tray icon

- Features `tray-icon` and `linux-ksni`. The second speaks StatusNotifierItem over D-Bus, needs no system package, and hears a left click, which the AppIndicator way does not.
- Left click opens the window on Windows and Linux (`show_menu_on_left_click(false)`); on a Mac it shows the menu, with a black-and-transparent picture through `icon_templated`. The menu needs "Open" and "Quit", and "Quit" goes through the same `quit()` as everywhere else.
- **On Linux ask before hiding.** Without a host the window would be gone for good. Read `IsStatusNotifierHostRegistered` of `org.kde.StatusNotifierWatcher` (with `zbus`, off the main thread, 1 s at most) at every close, and minimize when it is false. After an automatic start the host may come later than the app, so ask again after about 3 s before giving up.
- **On a Mac a full-screen window must leave full screen before it hides**, or a black screen stays. `is_fullscreen()` turns false when the animation *starts*; a window hidden then comes back by itself, and the next Quit only closes that ghost. Call `set_fullscreen(false)` and hide at `NSWindowDidExitFullScreenNotification`, unless the person opened the app again meanwhile.
- Failing to make the icon is logged, never fatal: closing then minimizes.
- Windows 11 puts every new icon behind the ^ arrow, and no app can change it. Tell the person, or they think it is missing. `HKCU\Control Panel\NotifyIconSettings` shows whether Windows knows the icon.
- Name the place in the texts for each system: "next to the clock", "in the menu bar".

## The X minimizes or hides, quitting is separate

- Let the page decide in `onCloseRequested`: ask a Rust command `closing()`. It minimizes the window and returns `false` (the page saves and calls `preventDefault`), or returns `true` when the app is really quitting. A page that failed to load has no listener, so its X still closes the app.
- A close request while the window is already minimized means quit. It can only come from the taskbar's or the dock's own menu, and without it people cannot get rid of the app there.
- Wayland never reports a minimized window. Remember "put aside" in a flag, clear it on `WindowEvent::Focused(true)`, and use it next to `is_minimized()`.
- `quit()` sets a `leaving` flag and calls `window.close()`, so the last save and sync run in the same place as before. Give people Ctrl/Cmd+Q and a visible "Quit".
- **macOS: the default menu's Quit ends the process without a close request**, so unsaved work is lost. Take the last item out of `Menu::default(app)`'s first submenu and add a `MenuItem` with `CmdOrCtrl+Q` that calls `quit()`. Handle `RunEvent::Reopen` for clicks on the Dock icon.
- `isVisible` is false for a minimized window on macOS. Do not use it to tell whether the app was opened again; use the flag.
- An app that stays open for days needs a look at everything it computes at start, like "today". Refresh it on `visibilitychange`.

## Opening with the computer

- Start with `--minimized`. Build the window with `.visible(false).focused(false)`, call `minimize()` before `show()`. The single-instance callback must ignore a second start that has this argument.
- `tauri-plugin-autostart` and `auto-launch` turn the entry on again even when the person switched it off in Task Manager. With "on by default" that means at every start. Write the entry yourself (about 100 lines): Windows `HKCU\...\CurrentVersion\Run`, value named after `productName` so the NSIS uninstaller removes it; macOS a plist in `~/Library/LaunchAgents` with `AssociatedBundleIdentifiers`; Linux `~/.config/autostart/<app>.desktop` with `TryExec`. Shotcraft's `src-tauri/src/platform/` has all three with tests.
- The program is `tauri::process::current_binary(&app.env())` on macOS and Linux, which knows an AppImage. On Windows its path starts with `\\?\`, so take `std::env::current_exe()` there. It goes in quotes, on a Mac it needs `&`, `<` and `>` escaped, and in `Exec=` on Linux a backslash becomes four, `"`, `` ` `` and `$` get two in front, and `%` is doubled.
- Linux desktops switch an entry off inside the file, with `Hidden=true` or `X-GNOME-Autostart-enabled=false`. That counts as off too.
- Windows: an odd first byte in `Explorer\StartupApproved\Run` means the person turned it off there. Respect it, show the switch as off, and clear it only when they turn it on in the app.
- Name the switch after what people look for, "Start when the computer starts", and say below it that the app opens minimized after signing in. "Open with the computer" was in Settings and a user still asked for the feature. In another app it had the right name, as a small checkbox at the bottom of the page, and was asked for again. Make it the first group in Settings, with a real switch.
- After a click, ask the system for its answer only once the entry is written. Asked at the first change of the settings, it still sees the old state and the switch says "your system turned this off".
- Check it with the release build, because development builds have no entry: turn it on, start the exact command from the registry, look for a minimized window, set the odd byte, turn it off and on, and remove both values at the end.
- Rewrite the entry at start when the app's path changed (moved, AppImage). On macOS skip `/Volumes/` and `/AppTranslocation/` paths.
- Development builds must not touch the real entry. Tests use their own registry key or folder, removed afterwards.
- Mac App Store: opening at login needs the person's consent (2.4.5) and the sandbox blocks LaunchAgents. Hide the setting when `APP_SANDBOX_CONTAINER_ID` is set.

## One instance, also in tests

`tauri-plugin-single-instance` goes by the config's `identifier`. For a test copy change it before `build()`: `context.config_mut().identifier = ...`. Then a test never meets the real app, and a second start can be tested too.

Testing on Windows: `(Get-Process -Id <pid>).CloseMainWindow()` is the X. `taskkill` without `/f` also closes the plugin's hidden window.

Lessons from checking it:

- WebView2 does not report a minimized page as hidden. Use the window's blur and focus events.
- .NET's `MainWindowHandle` returns the single-instance plugin's hidden window once the real one is minimized. Find the window by title and process id with `EnumWindows`.
- macOS cannot minimize a window that was never shown. An app opened by the computer there has no window at all, only its Dock icon.
- Checks that run at the same time each need their own debugging port. A run that was cut off leaves `msedgewebview2.exe` processes that keep the port; the next start then looks 30 s slow. End them by the test folder in their command line.
- `quit` sent before the page is listening is lost. Wait for a real button, not for the root element.

## Linux in a container

Docker is enough to check the real app: an image with `libwebkit2gtk-4.1-dev`, `libasound2-dev` (microphone), `xvfb`, `openbox`, `dbus-x11`, `xdotool`, `wmctrl` and `x11-utils`. `wmctrl -i -c <window>` is the X, `xprop -id <window> WM_STATE` says Normal or Iconic, and `import -window root` takes the picture. Set `WEBKIT_DISABLE_COMPOSITING_MODE=1` and `LIBGL_ALWAYS_SOFTWARE=1`.

A `.deb` lists only WebKit and GTK by itself. Check `ldd` and add the rest to `bundle.linux.deb.depends` (`libasound2t64` for `cpal`). Never write plain `libasound2`: on Ubuntu 24.04 it is only a virtual name, a clean system may get `liboss4-salsa-asound2` for it, and the app dies at the start with `undefined symbol: snd_pcm_...`. Add the lowest `libc6 (>= ...)` and `libstdc++6 (>= ...)` the build needs too, so an older system refuses the package with a reason. A `.deb` that was installed is not yet tested: open it on a clean container of every system you name (for example Ubuntu 24.04 and Debian 13).

## macOS: Quit in the Dock, logging out, shutting down

These call `terminate:`, which ends a Tauri app without `CloseRequested`, so words that are not saved yet are lost. Tauri's delegate does not answer `applicationShouldTerminate:`; add it at `RunEvent::Ready` with `class_addMethod`, set the delegate again (AppKit looks at its methods only then), return `NSTerminateLater` (2) and quit your own way. If the person brings the app back meanwhile, answer `replyToApplicationShouldTerminate: NO`, or logging out stays stuck. Return `NSTerminateNow` once the window is gone. Test it by typing and quitting at once, with the fix and without.
