# Building the store apps

Do the work on a branch, open a pull request, and do not merge without the student's yes.

## The wrapper: always made by the script

`node "${CLAUDE_PLUGIN_ROOT}/scripts/add-shell.mjs" <appDir> mobile` writes the whole `mobile/` folder (Capacitor, the offline page, icons, permissions, sign-in return, `STORE.md`). Never write a wrapper by hand or run `cap init`: that makes a second one. Then follow `mobile/README.md`: `npm install`, `npm run icons`, `npm run add:android` and `npm run add:ios` (a Mac), `npm run apply-native`. After every change in `mobile/`: `npm run sync`.

- Needs Node 24 or newer. If the computer has an older one: `npx -y node@24 node_modules/.bin/cap ...` in the `mobile` folder.
- `mobile/android` and `mobile/ios` are made on the computer and stay out of the web build.
- The phone app adds `ShipyardPhoneApp` to the browser line. With the payments add-on the website then shows no prices and starts no payment, because the stores want digital plans sold through them.

## Android on Linux

- Needs the JDK that the made project asks for and the Android command-line tools. Read `compileSdkVersion` in `mobile/android/variables.gradle` (37 with Capacitor 9) and install that platform: `sdkmanager "platforms;android-37" "build-tools;37.0.0"` (run `sdkmanager --list` if a name is not found).
- Google Play requires a recent target SDK. The Capacitor project already sets it; raise it only through a newer Capacitor.
- Upload key: create it once with `keytool -genkeypair -v -keystore <app>-upload.jks -alias upload -keyalg RSA -keysize 2048 -validity 10000`. Keep the `.jks` and a `keystore.properties` (store file, alias, passwords) outside the repo, `chmod 600`, and backed up somewhere safe. Never print or commit the passwords; read them from the properties file in `android/app/build.gradle` `signingConfigs`. Use Play App Signing so a lost upload key can be reset.
- Build: `cd mobile/android && ./gradlew bundleRelease`, which writes `app/build/outputs/bundle/release/app-release.aab`. Check the signature with `jarsigner -verify`.
- Bump `versionCode` for every upload.
- An Android emulator often does not start on a headless server; test on a real phone or say plainly it was not run.

## iOS on a Mac

- Needs Xcode 27 or newer and the paid Apple account. `npm run open:ios` in `mobile`, set the team, bundle id and version, then Product > Archive and upload to App Store Connect (or `xcodebuild archive` and `xcrun altool`/Transporter).
- Screenshots: Apple requires the 6.9 inch size, 1320x2868. Boot an iPhone Pro Max simulator, clean the status bar first with `xcrun simctl status_bar booted override --time 9:41 --batteryLevel 100 --batteryState charged --cellularBars 4 --wifiBars 3`, sign in with the demo account, then `xcrun simctl io booted screenshot shot1.png`.
- Test on TestFlight before submitting.
