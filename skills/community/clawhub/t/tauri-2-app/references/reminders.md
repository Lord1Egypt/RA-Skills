# Daily reminders and system notifications

For "remind me every day at a time I choose". Tested on Windows 11 (popup and notification centre clicked by a script), macOS (delivered quietly, click handed to the app) and Linux (stand-in desktop).

## Where the clock lives

- In a Rust thread, not in the page: a minimized webview throttles its timers. Keep the plan in a `Mutex`, wait on a `Condvar` until the next full minute or the next change, and compare the wall clock each time. That survives sleep, a changed clock and daylight saving; one long timer does not.
- The app must be running. Say so next to the setting, and pair it with opening with the computer and closing to the taskbar.
- Keep the rules in a plain struct that is handed `now`, and unit test them: at most once a day (store the last day in a file, or a restart repeats it), late on the same day is fine, never the next morning, a time chosen after it has passed is for tomorrow, the current minute still counts, skip the day when the thing is already done.
- Put the notification away once it is answered by other means, the next day, and on `RunEvent::Exit`.
- Never put the user's content in it. Others can see the screen.

## Per system

`tauri-plugin-notification` does not report clicks on desktop, so use the system libraries.

- **Windows** (`windows`, features `Data_Xml_Dom`, `Foundation`, `UI_Notifications`): `CreateToastNotifierWithId(<bundle id>)`. The NSIS and MSI shortcuts carry that id. For debug and test copies register `HKCU\Software\Classes\AppUserModelId\<id>` with a `DisplayName`, and remove it afterwards. Keep the `ToastNotification` in a static: its `Activated` handler then also fires for a click in the notification centre later.
- **`ToastNotifier::Setting()` returns an error until the app has shown its first notification.** Treat only a real `Disabled...` answer as blocked, or every new user is told that Windows blocks the app.
- **macOS** (`mac-usernotifications`): needs a bundled app and asks for permission the first time. Give the notification a long timeout; without one the crate polls twice a second. Taking it away on exit has to be waited for (up to a second), or the app is gone first. Over ssh nobody can press "Allow"; [checks-on-three-systems.md](checks-on-three-systems.md) has the way around it for tests.
- **Linux** (`notify-rust`): add an action called `default`, that is what a click sends. Wait for it in its own thread. Keep the handle and close the notification yourself, also on exit, with a time limit: the desktop does not do it. In a container a 20-line `python3-dbus` stand-in for `org.freedesktop.Notifications` can press it.
- Two versions of `windows-result` can be in the tree (`windows` and `windows-registry`), and `?` does not convert between them.

## Testing on Windows

- `ToastNotificationManager.History.GetHistory(<id>)` from PowerShell lists what was shown, with its text.
- To click: `FindWindowEx` for class `Windows.UI.Core.CoreWindow` titled `New notification`, then the UI Automation element of class `FlexibleToastView`, `InvokePattern`. UI Automation's root does not list that window. In the notification centre (`start ms-actioncenter:`, window `Notification Center`) the entry is a `ListViewItem`.
- Clear the history of the test id before removing its registry key. A killed test copy leaves its notifications in the person's notification centre.

## Phones (Expo)

- `expo-notifications` with `enableRemoteNotifications: false`; schedule seven weekly triggers (weekday 1 is Sunday) with fixed identifiers, so planning again replaces them. A repeating trigger cannot skip one day: when today is done, replace today's weekday with a one-time date next week. Plan again whenever the app becomes active.
- Without the exact-alarm permission Android may be some minutes late. Say so.
- Create the channel before asking for permission.
