# Getting a Tauri app ready for the stores

Checked on Windows and Mac builds with a bundled C++/ONNX speech runtime.

## Windows: ship the C++ runtime when any native library is linked

A Rust-only exe runs on a fresh Windows. An exe that links a C++ library (`ort`/ONNX Runtime, whisper.cpp, OpenCV)
imports `MSVCP140.dll` and friends, which a fresh Windows does **not** have. It works on every developer machine and
fails at launch on a customer's.

1. Look at the imports of the release exe: `dumpbin /dependents app.exe`, or REA's `inspect_pe_imports`. Anything
   named `MSVCP140*` or `VCRUNTIME140*` must be shipped. `DirectML.dll` with `DMLCreateDevice1` means Windows 10
   version 2004 or later; write that in the store requirements.
2. In `build.rs` (`#[cfg(windows)]`, build-dependency `cc` for Windows only) find the compiler with
   `cc::windows_registry::find_tool(&target, "cl.exe")`, go up to its `VC` folder and copy the DLLs from
   `Redist/MSVC/<newest>/<arch>/*.CRT/` to a git-ignored `runtime/`, only when they differ, before `tauri_build::build()`.
3. `tauri.windows.conf.json`: `{ "bundle": { "resources": { "runtime/*.dll": "./" } } }` puts them beside the exe.
4. Prove it: install silently into a scratch folder, `setup.exe /S /D=<folder>` (from Git Bash with
   `MSYS_NO_PATHCONV=1`), start the installed exe with `PATH` cut down to `C:\Windows\system32;C:\Windows`, look at it
   over CDP, then `uninstall.exe /S`. A developer's `system32` usually has these DLLs too, so listing them in the
   install folder is part of the proof.
5. The NSIS uninstaller leaves `HKCU\Software\<publisher>\<app>` holding the install folder, and the next install
   reuses it. After a test in a scratch folder, delete that key.
6. A release build ignores a debug-only data-folder variable, so that proof run also creates `%APPDATA%\<identifier>` and
   `%LOCALAPPDATA%\<identifier>`. Note whether they existed before, and remove them after only if the test made them.
   Do this before an app ID change too: a real data folder under the old ID has to be moved, not left behind.

Microsoft Store (EXE/MSI listing): the installer must work offline and silently, be signed, and stay at a fixed
versioned URL. Keep a `tauri.microsoftstore.conf.json` with `webviewInstallMode: offlineInstaller` (about 300 MB) for
`--config`, and leave the normal build small. Publisher and product name must differ. `tauri bundle --config ...`
packs again without recompiling, but writes to the same file name.

## Mac App Store: try the sandbox before you have certificates

Sign the built `.app` ad hoc with the store entitlements (minus the team-specific ones) and hardened runtime:
`codesign --force --deep --options runtime --entitlements <file> -s - App.app`. It then really runs in the App Sandbox
and writes to `~/Library/Containers/<id>`, which shows path and permission problems early. Remove that container
afterwards. `security-scoped` access, microphone and file dialogs still need a run with the real signature.

## Test instances beside the user's own copy

- Read a data-folder override from an environment variable, and give each such instance its own WebView2
  `data_directory`. Two instances sharing one with different browser arguments fail to open.
- Declare the window with `"create": false` and build it as the last step of `.setup()`, after `app.manage(..)`. The
  page then cannot call a command before its state exists.
- A CDP connection made while the window opens can stay attached to `about:blank`. Check `location.href` after
  connecting and reconnect.
- To end a test instance, kill its process tree by the PID you started (`taskkill /pid <pid> /t /f`), wait for the exit,
  then remove the folder with retries at a fixed pause (every 0.5 s for up to 20 s):
  WebView2 lets go of its files a moment later, on a busy machine several seconds later.
- Run window checks on a quiet machine. A bundler or Gradle build next to them makes timeouts look like bugs.

## Downloaded models and other large files

Pin the exact revision and the SHA-256 of each file, not `main`. Do one real download through the finished app from an
empty folder. Tests that copy the files into place never touch that path.

## Store pictures

Take the screens with a script from a made-up diary or project, and keep captions and sizes in code, so a changed
screen costs one command. Look at every caption beside its picture: a caption written for the desktop screen can be
untrue on the phone. Look at tablet width too. Seven cells of `100 / 7 %` in a wrapping row broke after six there,
putting every date under the wrong weekday; use one row per week with `flex: 1` cells.
