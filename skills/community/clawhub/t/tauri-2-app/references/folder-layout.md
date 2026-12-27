# Folder layout

The source of truth for `scaffold-app`.

```
{{app-name}}/
├── package.json                  # frontend deps + scripts (dev, build, tauri:dev, tauri:build)
├── package-lock.json             # commit it (or pnpm-lock.yaml / bun.lockb — whichever PM)
├── tsconfig.json                 # strict TS config
├── tsconfig.node.json            # for vite.config.ts itself
├── vite.config.ts                # base: './', port 5173, ignores src-tauri
├── index.html                    # single entry; anti-flash theme script if dark/light is in scope
├── .gitignore                    # see the list below
├── .env.example                  # only the keys, never the values
├── README.md
├── .github/
│   └── workflows/
│       ├── unit-tests.yml        # cross-platform cargo test on PRs + pushes
│       └── publish.yml           # (optional) tag-triggered release pipeline
├── src/                          # FRONTEND (TS / React)
│   ├── main.tsx                  # createRoot(...).render(<App />)
│   ├── App.tsx
│   ├── tauriReady.ts             # isTauriReady() guard
│   ├── types.ts                  # cross-cutting frontend types
│   ├── styles/                   # or styles.css if simple
│   ├── hooks/
│   │   ├── useTauriCommand.ts    # generic invoke() wrapper with loading/error/data
│   │   └── use<Domain>.ts        # per-domain hooks composing useTauriCommand
│   ├── components/               # PascalCase .tsx files
│   └── utils/
└── src-tauri/                    # RUST BACKEND
    ├── Cargo.toml                # [lib] name = "{{app_name}}_lib", target-cfg deps, release profile
    ├── Cargo.lock                # commit (binary crate)
    ├── build.rs                  # tauri_build + the platform libraries the code uses
    ├── tauri.conf.json           # productName, identifier, bundle, plugins, windows
    ├── tauri.local-no-updater.conf.json  # (optional) local-only overlay disabling updater
    ├── Info.plist                # macOS permission usage descriptions (no id or version)
    ├── entitlements.plist        # macOS hardened-runtime entitlements
    ├── icons/
    │   ├── icon.png              # 1024x1024 source
    │   ├── icon.ico              # Windows
    │   ├── icon.icns             # macOS
    │   ├── 32x32.png
    │   ├── 128x128.png
    │   └── 128x128@2x.png
    ├── capabilities/
    │   └── default.json          # permissions for the "main" window
    ├── binaries/                 # (optional) externalBin entries — ffmpeg, sidecar, etc.
    ├── src/
    │   ├── main.rs               # #![cfg_attr(not(debug_assertions), windows_subsystem = "windows")] + macOS embed_plist + fn main()
    │   ├── lib.rs                # pub mod ...; pub use ...; pub fn run() { tauri::Builder... }
    │   ├── commands/
    │   │   ├── mod.rs            # pub mod ...; pub use *;
    │   │   ├── system.rs         # generic: dialogs, notifications, saving to a path the user picked
    │   │   └── <domain>.rs       # one file per cohesive command set
    │   ├── state/
    │   │   └── mod.rs            # pub struct AppState { app_handle, settings, ... }
    │   ├── storage/
    │   │   └── mod.rs            # get_app_data_dir, get_storage_path, load_json, save_json, ids, timestamps
    │   ├── settings/
    │   │   ├── mod.rs            # Settings struct + AppHandleSettings extension trait
    │   │   ├── defaults.rs       # impl Default for Settings + sub-settings
    │   │   ├── storage.rs        # load_settings, save_settings, deserialize_settings (with migrations)
    │   │   └── commands.rs       # get_settings, save_settings_command, reset_settings_command
    │   ├── platform/
    │   │   ├── mod.rs            # re-exports + #[cfg(target_os)] gated module decls
    │   │   ├── traits.rs         # e.g. PermissionChecker, FileOpener, AutostartManager — one trait per OS-specific behavior
    │   │   ├── macos.rs          # #[cfg(target_os = "macos")] impls
    │   │   ├── windows.rs        # #[cfg(target_os = "windows")] impls
    │   │   ├── linux.rs          # #[cfg(target_os = "linux")] impls
    │   │   └── wrappers.rs       # Send + Sync wrappers managed in Tauri State
    │   ├── error/
    │   │   └── mod.rs            # into_string_err! macro, ResultExt trait
    │   ├── encryption/           # (optional)
    │   │   └── mod.rs            # AES-256-GCM + Argon2id + machine-bound salt
    │   ├── tray.rs               # (optional) tray icon menu, click events
    │   └── <domain>/             # one folder per major feature area
    │       ├── mod.rs
    │       └── ...
    └── tests/                    # cargo integration tests (one binary per file)
        ├── common/
        │   └── mod.rs            # shared test helpers (tempfile fixtures, mock builders)
        ├── system_test.rs
        ├── storage_test.rs
        ├── settings_test.rs
        └── <domain>_test.rs
```

## Why it is split this way

- **`commands/` holds every command**, not the feature folders, so "what can the frontend call?" has one answer and capability entries line up with it. Bodies hold no business logic.
- **`state/`, `storage/` and `settings/` are separate**: memory that lives while the app runs, shared disk primitives, and the shape of `settings.json` built on those primitives. Merged, settings end up holding the app handle and can't be tested.
- **One capability file per window.** A transparent overlay doesn't need `fs:allow-write-file`.
- **`tests/common/mod.rs`** exists because Cargo compiles each file in `tests/` as its own binary; each one starts with `mod common;`.
- **Icons sit in `src-tauri/icons/`**, where Tauri's bundler reads them, not in the frontend.

## Dependency rules

- `commands/**` calls into `state/`, `settings/`, `storage/`, `platform/` and domain modules. Nothing calls back into `commands/`.
- `<domain>/**` may use `storage/` and `platform::traits`. It doesn't store an `AppHandle`; take `&AppHandle` as an argument where persistence needs it.
- Only `platform/{macos,windows,linux}.rs` and the `#[cfg]` wiring in `platform/` contain OS checks. Everything else goes through a trait and its wrapper in `State`.
- Components use hooks from `src/hooks/` and don't call `invoke()`. Hooks don't import components.

## `.gitignore`

- `src-tauri/target/`, `dist/`, `node_modules/`
- `.env` (commit `.env.example` with keys and no values)
- `*.backup`, `*.orig`, `*.temp`, `*.rej`
- `/release/`, if a release script writes there, anchored so it doesn't match `scripts/release/`
- `src-tauri/binaries/*` when CI downloads them (keep a `.gitkeep`)

Commit `package-lock.json` and `Cargo.lock`. Committing the generated `icon.icns` and `icon.ico` is the project's choice.
