# macOS `Info.plist` and `entitlements.plist`

Both files live at `src-tauri/Info.plist` and `src-tauri/entitlements.plist` and are referenced from `tauri.conf.json` `bundle.macOS`.

## `Info.plist`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <!-- Usage descriptions: REQUIRED for every OS permission the app requests. -->
    <!-- Without these, the permission prompt never shows and the call returns "denied". -->

    <!-- Microphone — required if the app uses cpal / AVFoundation audio input. -->
    <!-- <key>NSMicrophoneUsageDescription</key>
    <string>{{ProductName}} needs the microphone to record voice input.</string> -->

    <!-- Accessibility — required if the app sends synthetic keystrokes / reads UI. -->
    <!-- <key>NSAccessibilityUsageDescription</key>
    <string>{{ProductName}} needs Accessibility access to insert text into other apps.</string> -->

    <!-- AppleEvents — required if the app sends AppleScript to other apps. -->
    <!-- <key>NSAppleEventsUsageDescription</key>
    <string>{{ProductName}} needs AppleEvents to control other applications.</string> -->

    <!-- Camera, Location, Contacts, Calendar, Photos, etc. — add as needed. -->
</dict>
</plist>
```

Leave out the bundle's id, name and version. Tauri writes them from `tauri.conf.json`, and a copy here wins over that: the app then reports
its first version to macOS for ever.

Uncomment only the permissions the app uses, and write a string that says why ("X needs the microphone to transcribe voice notes"), because it is shown in System Settings.

## `entitlements.plist`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <!-- Start with an EMPTY dict and add entitlements only when needed. -->
    <!-- Each entitlement weakens the hardened runtime; the goal is minimum. -->

    <!-- Audio input — required for microphone capture under sandbox/hardened runtime. -->
    <!-- <key>com.apple.security.device.audio-input</key>
    <true/> -->

    <!-- AppleEvents — only if Info.plist also has NSAppleEventsUsageDescription. -->
    <!-- <key>com.apple.security.automation.apple-events</key>
    <true/> -->

    <!-- JIT — only if the app embeds a JIT VM (rare; e.g. some ML runtimes). -->
    <!-- <key>com.apple.security.cs.allow-jit</key>
    <true/> -->

    <!-- Unsigned executable memory — needed by some unsigned native libraries. -->
    <!-- AVOID if possible; it weakens code-signing protections. -->
    <!-- <key>com.apple.security.cs.allow-unsigned-executable-memory</key>
    <true/> -->
</dict>
</plist>
```

## Finding a missing entitlement

Run the built app and watch Console.app. A line like this names the missing one, here `com.apple.security.device.audio-input`:

```
{{ProductName}} (12345) deny(1) device-microphone
```

The network entitlements (`com.apple.security.network.client`, `com.apple.security.network.server`) matter only in the App Store sandbox; the hardened runtime doesn't block network access.
