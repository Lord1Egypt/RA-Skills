# `src-tauri/Cargo.toml`

The version markers are placeholders; resolve them in Step 1 of `SKILL.md`. Include only the plugins and crates the app uses.

```toml
[package]
name = "{{app_name}}"
version = "0.1.0"
description = "{{description}}"
authors = ["{{author}}"]
license = "{{license}}"
edition = "2021"
default-run = "{{app_name}}"

[lib]
# The `_lib` suffix avoids a Windows linker conflict between the bin and lib targets.
# See https://github.com/rust-lang/cargo/issues/8519
name = "{{app_name}}_lib"
crate-type = ["staticlib", "cdylib", "rlib"]

[[bin]]
name = "{{app_name}}"
path = "src/main.rs"

[build-dependencies]
# 2.7.1 or newer with Cargo 1.100+: older ones copy sidecars and resources of dev builds into the wrong folder
tauri-build = { version = "<latest 2.x>", features = [] }

[dependencies]
# Tauri core (2.x). Add features as needed: "tray-icon", "macos-private-api"
tauri = { version = "<latest 2.x>", features = [] }

# Tauri plugins — only those actually wired in lib.rs
tauri-plugin-opener = "<latest 2.x>"
tauri-plugin-dialog = "<latest 2.x>"
tauri-plugin-fs = "<latest 2.x>"
tauri-plugin-notification = "<latest 2.x>"
tauri-plugin-global-shortcut = "<latest 2.x>"
tauri-plugin-single-instance = "<latest 2.x>"
# tauri-plugin-updater = "<latest 2.x>"   # only if updater is wired
# tauri-plugin-process = "<latest 2.x>"

# Serialization
serde = { version = "<latest 1.x>", features = ["derive"] }
serde_json = "<latest 1.x>"

# Errors
thiserror = "<latest>"
anyhow = "<latest>"

# Async runtime
tokio = { version = "<latest 1.x>", features = ["sync", "rt-multi-thread", "macros"] }

# Logging
tracing = "<latest>"
tracing-subscriber = { version = "<latest>", features = ["env-filter"] }

# Date/time — DO NOT hand-roll. `time` is enough when Rust needs no local time, and Tauri brings it anyway
chrono = "<latest>"

# Paths
dirs = "<latest>"

# Optional: encrypted secrets at rest
aes-gcm = "<latest>"
argon2 = "<latest>"
base64 = "<latest>"
rand = "<latest>"

# macOS-specific
[target.'cfg(target_os = "macos")'.dependencies]
embed_plist = "<latest>"
# Add when used:
# security-framework = "<latest>"
# cocoa = "<latest>"
# objc = "<latest>"
# core-graphics = "<latest>"

# Windows-specific
[target.'cfg(target_os = "windows")'.dependencies]
# Add only the windows-sys features actually referenced in code:
# windows-sys = { version = "<latest>", features = [
#     "Win32_Foundation",
#     "Win32_System_ProcessStatus",
# ] }

# Linux-specific
[target.'cfg(target_os = "linux")'.dependencies]
# machine-uid = "<latest>"   # only if encryption module needs a stable machine ID

# Release profile — full LTO + smaller binary
[profile.release]
lto = "fat"
codegen-units = 1
opt-level = 3
strip = true
panic = "abort"

# Dev profile — light optimization keeps debug builds bearable
[profile.dev]
opt-level = 1

[dev-dependencies]
tempfile = "<latest>"          # temporary fixtures
assert_matches = "<latest>"
pretty_assertions = "<latest>" # readable diffs in test failures
tokio-test = "<latest>"        # async test helpers
# mockall = "<latest>"         # only if trait-based mocking is set up
# proptest = "<latest>"        # only if property tests are in scope
```

## Why

- `cdylib` and `staticlib` are for mobile targets, `rlib` is for integration tests.
- `panic = "abort"` means a panic ends the app, so `catch_unwind` doesn't work in release builds.
- Dev `opt-level = 1` keeps crypto, audio and image code usable in debug builds.
