# Apple app release playbook

Read this when building a Mac utility, choosing an iPhone companion, or preparing any Apple release. Pick the distribution path first (section 1), then follow only the sections that path names. Every path also includes section 10 (what the student does themselves, including pressing Submit). Web apps wrapped in a shell (Capacitor phone app, Electron desktop app) start in `stores.md` and come back here for signing, notarization and review.

Prices, limits and Apple's rules change. Say "at the time of writing" and have the student check Apple's pages before paying or submitting.

## 1. Pick the path

Ask what they want people to do: find it in a store, download it from the app's own site, or both. Then pick one row. Name the path in chat before any work.

| Path | Use when | Read |
|---|---|---|
| **A. Mac App Store** | Discovery and one-click install matter, the app works inside the App Sandbox | 2, 3, 4, 5, 6, 10 |
| **B. Direct download (Developer ID, notarized)** | The app needs what the sandbox blocks (Accessibility, other apps' windows, global input, helper tools), or they want their own payments and pricing | 2, 3, 4, 5, 7, 10 |
| **C. Both A and B** | Store for reach, direct build for power users. Two builds, one code base, different entitlements | 2 to 7, 10 |
| **D. iPhone companion** | A phone app next to a Mac or web app | 3, 4, 5, 8, 10 |
| **E. Shell around the web app** | It is a Shipyard web app and the phone or desktop app only shows the site | `stores.md` first, then 3, 4, 5, 9, 10 |

Every path except an unsigned test build needs the paid Apple Developer Program account ($99 a year at the time of writing) and a Mac with the current Xcode. The student signs up and pays; never do that for them.

## 2. Building a Mac utility

- Default to a native SwiftUI app. A menu bar utility uses `MenuBarExtra`; set `LSUIElement` to `YES` in Info.plist when it should have no Dock icon. Launch at login uses `SMAppService.mainApp.register()`, not an old login item helper.
- Choose Electron only when the utility is the existing web app in a window (path E). A small utility in Electron ships a 100+ MB download for a few buttons.
- Decide sandbox or not before writing features, because it decides the path:
  - Works in the sandbox (path A possible): files the person picks (`com.apple.security.files.user-selected.read-write`), network (`com.apple.security.network.client`), camera, microphone, contacts and calendars with their entitlements and usage strings, iCloud and CloudKit, keychain.
  - Blocked or near impossible in the sandbox (path B): the Accessibility API (moving or reading other apps' windows, global keyboard and mouse events), screen-wide automation, sending Apple Events to any app without a fixed list, privileged helpers, installing command-line tools into `/usr/local/bin`, reading arbitrary files.
- Ask for permissions at the moment they are needed, with a sentence saying why, and handle "denied" with a screen that links to the right pane in System Settings.
- Minimum macOS: support the current release and the one before it unless the student asks for more.
- Store settings in `UserDefaults` or files in the app's Application Support folder; secrets (API keys the person typed, tokens) go in the Keychain, never in a plist or `UserDefaults`.

## 3. Identity, accounts and signing assets

- **Bundle id**: reverse domain (`com.example.appname`), chosen once. It cannot change after the first upload. A Mac and iPhone app sold as one purchase ("universal purchase") share one bundle id and one App Store Connect record.
- **Team id**: from the developer account; set it in Xcode's Signing and Capabilities. Prefer "Automatically manage signing" for paths A and D.
- **Certificates** (each made once per team, in Xcode > Settings > Accounts or the developer site):
  - Apple Development: running on own devices.
  - Apple Distribution: App Store and TestFlight uploads (A, D).
  - Developer ID Application: signing the app for direct download (B). Developer ID Installer: only if shipping a `.pkg`.
- **App Store Connect API key** (`.p8`, key id, issuer id) for uploads and notarization from scripts or CI. Store the `.p8` outside the repo with `chmod 600`, or in the CI secret store. Never commit a `.p12`, `.p8`, provisioning profile with secrets, or a password. Never print them.
- For notarization on the Mac, save the credentials once in the keychain: `xcrun notarytool store-credentials "<profile>" --key <path.p8> --key-id <id> --issuer <issuer>`. Scripts then pass `--keychain-profile "<profile>"` and never see the key.

## 4. Entitlements, Info.plist and privacy files

- Keep entitlements to what the app uses. Each extra one is a review question and an attack surface.
- **App Sandbox** (`com.apple.security.app-sandbox`): required for the Mac App Store. For path C make two entitlement files (`App-Store.entitlements` with the sandbox, `Direct.entitlements` with the hardened runtime exceptions it needs) and two build configurations or schemes.
- **Hardened Runtime**: required for notarization (path B and any direct download). Turn it on in Signing and Capabilities. Add exceptions only when needed: `com.apple.security.cs.allow-jit` (Electron and some JS engines), `com.apple.security.cs.allow-unsigned-executable-memory` (older Electron), `com.apple.security.automation.apple-events` (when it scripts other apps, with `NSAppleEventsUsageDescription`).
- **Usage strings** in Info.plist for every protected resource the app touches (`NSCameraUsageDescription`, `NSMicrophoneUsageDescription`, `NSContactsUsageDescription`, `NSCalendarsFullAccessUsageDescription`, `NSLocationWhenInUseUsageDescription`, `NSPhotoLibraryUsageDescription`, `NSAppleEventsUsageDescription`). Plain sentences saying what it is for. A missing one crashes the app the first time it asks.
- **Privacy manifest** (`PrivacyInfo.xcprivacy`): required for App Store uploads (A, D). List the data collected, tracking (normally none) and a reason code for each "required reason" API the app or its packages use (for example `UserDefaults`, file timestamps, system boot time, disk space). Third-party packages must ship their own.
- **Export compliance**: set `ITSAppUsesNonExemptEncryption` to `NO` when the app only uses HTTPS and Apple's own encryption, so each build does not stop at the encryption question.
- Version (`CFBundleShortVersionString`, like `1.2.0`) is what people see; build number (`CFBundleVersion`) goes up on every upload.

## 5. Before any release

- The app's public privacy page and terms (Shipyard's `legal.md`) are live, and the support address is one the owner reads.
- Account rules: if the app has accounts, people can delete their account inside the app (the Shipyard template's `/settings` does it for wrapped apps). A native app must not call `POST /api/account/delete` from its own code: that route only accepts the web login cookie and a same-site request, so it answers 401 or 403. Instead open the web app's `/settings` deletion step inside the app (`ASWebAuthenticationSession` or `SFSafariViewController`), which Apple accepts when it leads straight to deletion. Letting the route accept a native session is a separate security change: propose it, do not add it as part of a release. If the app offers Google or another third-party sign-in on iPhone or in the Mac App Store, it must also offer an equal privacy-focused option; Sign in with Apple is the usual answer.
- A demo account for reviewers with real sample data, set in the review notes. Test that its password works right before submitting.
- Run on a clean user account or a fresh Mac, not only the build machine: first launch, every permission prompt, denied permissions, offline, quit and relaunch, update from the previous version.
- Check the signature locally: `codesign --verify --deep --strict --verbose=2 <App>.app` and `codesign -d --entitlements - <App>.app` to see the real entitlements.

## 6. Path A: Mac App Store

1. Create the app record in App Store Connect (bundle id, name, primary language, SKU).
2. In Xcode choose the "Any Mac" destination, Product > Archive, then in the Organizer: Validate App, then Distribute App > App Store Connect. From scripts: `xcodebuild archive` then `xcodebuild -exportArchive` with an `ExportOptions.plist` whose `method` is `app-store-connect`, and upload with the API key.
3. TestFlight for Mac: install the build through the TestFlight app on a Mac before submitting.
4. Listing: screenshots at one of Apple's Mac sizes (2880x1800 covers most), description, keywords, support and privacy addresses, App Privacy answers that match the privacy manifest and the privacy page, age rating.
5. Payments for digital features inside the app go through Apple's in-app purchase. Do not add a Stripe button for digital goods in the store build without checking the current rules for the student's region.
6. The student submits for review (section 10). Reply to rejections in Resolution Center with what changed, then resubmit. Say the review can still reject it; it is not a promise.

## 7. Path B: direct download, signed and notarized

1. Archive in Xcode, then Distribute App > Direct Distribution (or Developer ID > Export). Xcode can notarize in the same step. From scripts: `xcodebuild -exportArchive` with `method` `developer-id` and `signingStyle` `manual` with the Developer ID Application certificate.
2. Notarize: zip the app (`ditto -c -k --keepParent <App>.app <App>.zip`), then `xcrun notarytool submit <App>.zip --keychain-profile "<profile>" --wait`. On "Invalid", read the log: `xcrun notarytool log <submission-id> --keychain-profile "<profile>"`. Common causes: hardened runtime off, an unsigned nested binary or framework, a debug entitlement (`get-task-allow`).
3. Staple: `xcrun stapler staple <App>.app`, so it opens offline on first launch.
4. Package as a DMG (drag to Applications), sign the DMG with the Developer ID Application certificate, notarize the DMG, and staple the DMG too.
5. Check as a stranger would: `spctl --assess --type execute -vvv <App>.app` must say "accepted, source=Notarized Developer ID". Download the DMG from the real address on another Mac and open it. Since macOS 15, an un-notarized app can only be opened through System Settings > Privacy and Security, so an unsigned download is not a real release.
6. Updates: use Sparkle 2. Add the Sparkle package, start the updater when the app launches (`SPUStandardUpdaterController` in SwiftUI or AppKit, with a "Check for Updates" menu item), and set the feed address in Info.plist (`SUFeedURL`, an HTTPS appcast URL). Without these the first release can never find an update. Generate its EdDSA key once (`generate_keys`), keep the private key out of the repo and backed up, put the public key in Info.plist (`SUPublicEDKey`), serve the appcast and DMGs over HTTPS (the app's own domain or GitHub Releases), and sign each update with `sign_update`. Test updating from the previous version before announcing.
7. Payments: the app may use Stripe, Paddle or Lemon Squeezy (Shipyard's `payments.md` for Stripe). License checks talk to the app's own server; never put a server key in the app.
8. Publish: a download page on the app's site with the version, the minimum macOS, the file size and a checksum, and release notes.

## 8. Path D: iPhone companion

- First ask whether it needs to be native. A Shipyard web app installed to the home screen (PWA) costs nothing and has push notifications on iOS 16.4 and later. Go native when the companion needs widgets, Live Activities, Shortcuts, background work, the share sheet, HealthKit, or a feel the web cannot give. If it only shows the site, it is path E (Capacitor) and Apple's "4.2" rule in `stores.md` applies.
- Keep it a companion: the few things people do on the phone (glance, capture, approve), not a copy of the Mac app.
- Data between Mac and iPhone: for a Shipyard app, both talk to the same Supabase project with the person's own session (row level security still protects each row; never ship the server key in an app). For an app without a server, CloudKit with the person's iCloud account. App Groups only share data between apps and extensions on the same device.
- Links: universal links (`apple-app-site-association` on the app's domain, Associated Domains entitlement) so links and sign-in returns open the app.
- Build: one Xcode project with a Mac target and an iOS target, or a multiplatform SwiftUI target, shared code in a Swift package. Same bundle id for universal purchase.
- Release: archive, upload to App Store Connect, then TestFlight. Internal testers (people on the team, up to 100) need no review; external testers (up to 10,000, by email or a public link) need a short beta review on the first build. Test on a real iPhone before submitting.
- Listing: screenshots in one of the iPhone sizes Apple accepts; 6.9 inch (1320x2868) is the usual choice and how to take them cleanly is in `stores-build.md`. Check Apple's current screenshot specifications for the other accepted sizes. App Privacy answers, age rating, review notes with the demo login, and the privacy and support addresses.

## 9. Path E: shells around the web app

- Phone (Capacitor): follow `stores.md`, `stores-audit.md`, `stores-build.md`, `stores-listing.md` and `stores-gotchas.md`. Sections 3 to 5 here add the signing, privacy manifest and export compliance details.
- Desktop (Electron from `add-shell.mjs desktop`): for a Mac release set the hardened runtime, the `allow-jit` entitlement, the Developer ID Application identity and notarization with the App Store Connect API key in the build config (electron-builder's `mac.notarize` with `APPLE_API_KEY`, `APPLE_API_KEY_ID`, `APPLE_API_ISSUER` from CI secrets). Then check it as in section 7 step 5. The Mac App Store build of an Electron app needs the sandbox and the `mas` target; prefer path B for Electron.

## 10. What the student must do themselves

Join the Apple Developer Program and pay, accept agreements in App Store Connect (including the Paid Apps agreement and tax and bank forms before selling), create the API key, and press Submit. Everything else (project setup, entitlements, builds, notarization, listing drafts, checks) is yours. Say plainly what was not run, for example "not tested on a real iPhone" or "notarization not run, no Mac in this session".

## 11. Gotchas

- Notarization uses `notarytool`. The old `altool` notarization no longer works; guides that use it are out of date.
- A nested helper, framework or command-line tool signed without the hardened runtime fails notarization even when the main app is fine. Sign inside out, and let Xcode embed and sign frameworks.
- Changing the bundle id after upload makes a new app; reviews, purchases and TestFlight testers do not carry over.
- Sandbox apps keep data in `~/Library/Containers/<bundle id>/`, not in `~/Library/Application Support/`. Moving an existing direct-download app into the store needs a data migration.
- Apple raises the minimum Xcode and SDK for uploads each spring. Check Apple's "Upcoming requirements" page before a release and build with the current Xcode.
- App Privacy answers, the privacy manifest and the public privacy page must say the same thing. Re-read the code before each submission; new features are often missing from all three.
