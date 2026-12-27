# `src-tauri/src/main.rs`

A shim; all logic lives in `lib.rs`. The attribute stops a console window opening behind the app in Windows release builds, and `embed_plist` lets a macOS binary run outside its `.app` bundle still carry the plist.

```rust
// Prevents additional console window on Windows in release. DO NOT REMOVE.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

#[cfg(target_os = "macos")]
embed_plist::embed_info_plist!("../Info.plist");

fn main() {
    {{app_name}}_lib::run()
}
```
