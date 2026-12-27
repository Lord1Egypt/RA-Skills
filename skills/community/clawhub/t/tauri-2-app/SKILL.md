---
name: tauri-2-app
description: >-
    Scaffold a new Tauri 2 desktop app (Rust backend + TypeScript/React frontend) using a
    thin-frontend / rich-Rust-backend architecture with modular commands, trait-based platform
    abstractions, encrypted secrets at rest, single-instance enforcement, a self-hosted updater,
    and a cross-platform CI matrix. Three modes: full project scaffold, add a Tauri command
    slice, add a Rust module slice. Use this skill whenever the user says "create a new Tauri
    app", "scaffold a Tauri 2 project", "new desktop app with Tauri", "Tauri + React project",
    "add a Tauri command end-to-end", "add a Rust module to my Tauri app", "my Tauri
    conventions", or "/tauri-2-app" — even if they don't name the skill. Not for migrating an
    existing app to this layout or from Tauri 1.x.
---

# Tauri 2 App Scaffolder

Generate a Tauri 2 desktop app in the author's house style: a thin TypeScript frontend that invokes commands and renders state, and a Rust backend that owns file I/O, OS integration, secrets and long-running work.

| Mode | For | Output |
|------|-----|--------|
| `scaffold-app` | A new app or an empty directory | The full tree in [`references/folder-layout.md`](references/folder-layout.md), compiled and tested |
| `add-command` | "wire up a command from Rust to React" | The command, its registration, capability entries, a typed hook and a test |
| `add-module` | "add a state/storage slice for X" | `src-tauri/src/<name>/mod.rs` with types, a `thiserror` enum, persistence and tests |

If it is unclear whether the user wants a new app or an addition to an existing one, ask once. If an existing project is on Tauri 1.x, stop and ask whether they want to upgrade.

## References

Read the ones the task touches.

| File | Covers |
|------|--------|
| [`folder-layout.md`](references/folder-layout.md) | The tree, dependency rules, `.gitignore` |
| [`good-patterns.md`](references/good-patterns.md) | Backend conventions, the About page, log file, clipboard, context menus, rename in place, overlay windows, frontend state |
| [`anti-patterns.md`](references/anti-patterns.md) | Pitfalls with their symptom and fix, such as animations that use CPU all day in a hidden window |
| [`theming.md`](references/theming.md) | Tailwind v4 tokens, light and dark, fonts, transparent overlays |
| [`updater-and-e2e.md`](references/updater-and-e2e.md) | Updater, release manifests, a new version on top of real data, driving the app over CDP or macOS accessibility |
| [`user-documents.md`](references/user-documents.md) | The user's own files as documents in a folder they can move |
| [`multi-display.md`](references/multi-display.md) | A window on a chosen monitor, the same content in two windows |
| [`screen-capture.md`](references/screen-capture.md) | Screenshots: frozen-screen overlays, picking an area, permissions, an image editor |
| [`preview-edit.md`](references/preview-edit.md) | An editor that previews when unfocused, selection in a filmstrip |
| [`ai-cli-assistant.md`](references/ai-cli-assistant.md) | A chat panel that runs the user's own AI CLI on their document, or working with another app through its command |
| [`job-progress-and-onboarding.md`](references/job-progress-and-onboarding.md) | Progress for long jobs, first-run flow, global shortcuts |
| [`agent-sessions.md`](references/agent-sessions.md) | Finding, installing, starting and following Claude Code, Codex and T3 Code sessions, one database shared by several programs |
| [`mcp-and-start-screen.md`](references/mcp-and-start-screen.md) | An MCP server inside the app (`<app> --mcp`), agents using the running app, pasting into another app, a start screen without an empty window |
| [`startup-and-closing.md`](references/startup-and-closing.md) | Opening with the computer, closing to the tray or the taskbar, one instance |
| [`reminders.md`](references/reminders.md) | Daily reminders and notifications that react to a click |
| [`large-data.md`](references/large-data.md) | Staying fast with thousands of files |
| [`git-history.md`](references/git-history.md) | Commits of several repos, the branch of each, and what a commit changed |
| [`github-in-the-app.md`](references/github-in-the-app.md) | Sign-in through `gh`, reviewing and merging pull requests safely, pushing branches, a contributor's code in its own folder |
| [`removing-folders.md`](references/removing-folders.md) | Links and folders outside the app's own data: junctions, the Recycle Bin that can delete for good, updating in place, doing only what was shown |
| [`checks-on-three-systems.md`](references/checks-on-three-systems.md) | The same real-app checks on Windows, macOS and Linux |
| [`package-check.md`](references/package-check.md) | Known security holes and unwanted licenses in the packages, checked before a release |
| [`store-release.md`](references/store-release.md) | Publishing, store packages, and linking a C++ library such as ONNX Runtime |
| [`templates/`](references/templates/) | File templates, the source of truth for generated code |

## Step 1 — Resolve versions

Look up every version at scaffold time and quote them to the user before writing `Cargo.toml` or `package.json`, so they can object. Versions from memory are stale. Use `npm view <pkg> version`, `cargo search <crate> --limit 1`, or `max_stable_version` from `https://crates.io/api/v1/crates/<crate>`. Check the local `cargo`, `rustc` and `node` versions too, on each machine that builds, against the highest `rust-version` among the plugins, and put that number in `Cargo.toml`. Tauri packages are 2.x, the Rust edition is 2021, and the package manager is npm unless the user prefers another.

| Group | Packages |
|-------|----------|
| Cargo, always | `tauri`, `tauri-build`, `serde`, `serde_json`, `thiserror`, `anyhow`, `tokio` (`sync`, `rt-multi-thread`, `macros`), `tracing`, `tracing-subscriber` (`env-filter`), `chrono`, `dirs`, `embed_plist` (macOS target) |
| Cargo, if used | `tauri-plugin-*` for each wired plugin; `aes-gcm`, `argon2`, `base64`, `rand` (encryption); `reqwest` (`rustls-tls`, `json`); `tokio-tungstenite` (`rustls-tls-native-roots`); `regex` (`default-features = false`, `std`, `perf`) |
| Cargo, per target | macOS: `security-framework`, `objc2-app-kit`, `core-graphics`. Windows: `windows-sys` with only the features the code uses. Linux: `machine-uid` for the encryption module |
| Cargo, dev | `tempfile`, `assert_matches`, `pretty_assertions`, `tokio-test`; `mockall`, `mockito` or `proptest` only where a test needs them |
| npm | `@tauri-apps/api`, `@tauri-apps/cli`, `@tauri-apps/plugin-*` matching the Rust plugins, `vite`, `typescript`, `rimraf`; React: `react`, `react-dom`, their `@types`, `@vitejs/plugin-react`; Tailwind v4: `tailwindcss`, `@tailwindcss/vite` |

Leave out frontend state libraries, ORMs, telemetry and similar unless the user asks for them.

Tauri 1.x patterns look plausible and fail on v2. `invoke` comes from `@tauri-apps/api/core`, not `/tauri`. `tauri.conf.json` has `app`, `bundle` and `plugins` plus `capabilities/*.json`, not a top-level `tauri` key or `allowlist`. Capability entries use the short plugin name (`dialog:allow-open`), never a `tauri-plugin-` prefix. When unsure that a config key or permission exists, check `node_modules/@tauri-apps/cli/config.schema.json`, or `src-tauri/gen/schemas/` after the first build.

## Step 2 — Gather inputs

Ask in one batch, skipping what the user already gave.

For `scaffold-app`:

- **App name**: kebab-case for the directory, Title Case for `productName`, snake_case for the crate. For an app that will be sold, look the name up first: a web search with the kind of app beside it, `<name>.com` and `<name>.app`, GitHub and the app stores. A name in use by the same kind of app goes back to the user with free alternatives, because a later rename touches the identifier, the data folder and the update address. Such a search is no trademark check; say so.
- **License**: an app that will be sold is proprietary from its first commit: `LicenseRef-Proprietary` in `Cargo.toml`, `UNLICENSED` in `package.json`, and a `LICENSE.txt` that forbids reverse engineering, copying and reselling, except for rights the law gives and the open-source parts. The app shows it under About. Use MIT or another free license only when the user says the app is open source. If it isn't clear, ask.
- **Bundle identifier**, reverse-DNS. It comes from the user, because the OS keys permissions, keychain entries, settings and the update channel on it, and it can't change after release. First look for the namespace they already ship under, in their memory or CLAUDE.md and in the `identifier` of sibling apps, and offer `<that prefix>.<app-name>`. Don't build one from the person's name.
- **Frontend**: React + Tailwind, React, vanilla TypeScript, or none.
- **Plugins**: `opener`, `dialog`, `fs` and `single-instance` are on by default; `notification`, `global-shortcut`, `process` and `updater` are off.
- **Updater**: only when the user has, or will set up, a manifest URL and a signing key, because a half-wired updater fails silently in production. They generate the key with `npx tauri signer generate -w ~/.tauri/<app>.key`.
- **Tray icon** (Show, Hide, Quit), **encrypted-secrets module**, **CI matrix** (on by default), and an optional first command or module.

Never invent, or copy from another project, an identifier, updater endpoint, public key, Apple Team ID, certificate thumbprint or encryption pepper.

For `add-command`: the snake_case name, its `commands/<domain>.rs`, inputs, return type, whether it blocks, and whether it needs `AppHandle`, `State` or a plugin. For `add-module`: the name, the types it owns, whether it persists, and its error variants.

## Step 3 — Generate

Write files from [`references/templates/`](references/templates/) and replace `{{AppName}}`, `{{app_name}}`, `{{ProductName}}`, `{{bundle.identifier}}` and the other placeholders. Don't bootstrap with `create-tauri-app`, because its layout differs. If a generator does run, Tauri wins on locations it mandates (`src-tauri/`, `capabilities/`, `gen/`, icon paths) and this layout wins on the rest; list each deviation in the report.

Comments in generated code are rare: a `// SAFETY:` note on `unsafe`, an upstream bug with its link, or a platform quirk the names don't show. No doc comments on internal items.

### `scaffold-app`

1. Root files, including `.gitignore`, `.env.example` and `.github/workflows/unit-tests.yml`.
2. Frontend: `src/main.tsx`, `App.tsx`, `tauriReady.ts`, `hooks/useTauriCommand.ts`, `styles.css`.
3. `src-tauri/`: `Cargo.toml`, `build.rs`, `tauri.conf.json`, `Info.plist`, `entitlements.plist`, `capabilities/default.json`, and `icons/`. Generate icons from the user's 1024×1024 PNG with `npx @tauri-apps/cli icon <png>`. A generated placeholder is a TODO in the report, not a finished icon.
4. Rust core: `main.rs`, `lib.rs`, `error/`, `state/`, `storage/`, `settings/`, `platform/`, `commands/mod.rs` and `commands/system.rs`.
5. Checkpoint: `npm install`, then `cd src-tauri && cargo check`. This runs `tauri-build`, which validates `tauri.conf.json` and the capability files and generates `gen/schemas/`. A schema or unknown-permission error is a JSON problem, so fix the JSON and not the Rust. `tauri build` and `tauri dev` reorder the features in `Cargo.toml`, so look at that diff before committing. Get this green before the optional modules, so errors stay in the core tree.
6. Optional modules (`encryption/`, `tray.rs`, extra commands), then `tests/common/mod.rs` and at least one integration test, so CI has something to run.
7. A requested first command or module, using the mode below.

### `add-command`

1. Add the `#[tauri::command]` to `commands/<domain>.rs`, re-export it from `commands/mod.rs` and register it in the single `generate_handler![]` in `lib.rs`. The body parses inputs, calls a domain module and converts errors to `String`.
2. If the frontend calls a plugin, add its specific permission to that window's capability file.
3. Add a typed hook in `src/hooks/use<Domain>.ts` that composes `useTauriCommand`.
4. Test the inner function in `src-tauri/tests/<domain>_test.rs`; the command itself needs a Tauri context.

### `add-module`

1. Create `src/<module>/mod.rs` with types deriving `Debug, Clone, Serialize, Deserialize` and `#[serde(rename_all = "camelCase")]`, and a `<Module>Error` enum with `thiserror`.
2. Persist through `storage::{load_json, save_json}`.
3. Declare it in `lib.rs` and re-export the public types.
4. Add a `#[cfg(test)]` block for pure logic, and `tests/<module>_test.rs` if it crosses modules.

## Step 4 — Verify and report

Run `npm install`, `cd src-tauri && cargo build && cargo test`, and `npm run build`. If a full build is too slow here, `cargo check` is the minimum; say which one ran. A `tauri build -- --debug` bundle is optional.

A scaffold that hasn't compiled is not delivered. Paste the lines that prove it: cargo's `Finished`, `test result: ok`, Vite's `✓ built in`. If something is red, say exactly what.

When a command fails, fix the first cargo error (later ones usually cascade), change one thing and retry. If the same step fails twice, stop and show the user the error verbatim, because more files on a broken base make it harder to diagnose.

If a second OS is reachable, for example a Mac over ssh, prove the build there from a copy in a scratch directory, not the user's clone. See "Driving the bundled app on macOS" in [`updater-and-e2e.md`](references/updater-and-e2e.md).

Then grep the generated tree. Every command must return nothing; fix a hit and re-run it.

```bash
grep -rn "cfg!(target_os" src-tauri/src --include='*.rs' | grep -v "src/platform/"   # platform checks outside platform/
grep -rn "@tauri-apps/api/tauri" src/                          # v1 import path (v2 is /core)
grep -n "allowlist\|systemTray" src-tauri/tauri.conf.json      # v1 config schema leaking in (v2: capabilities/, app.trayIcon)
grep -rn "tauri::api::" src-tauri/src --include='*.rs'         # v1 Rust API paths (v2 moved these to plugins)
grep -rnE "pub (api_key|token|secret)\w*: String" src-tauri/src/   # plaintext secret fields (must be EncryptedApiKey)
grep -rn "localStorage.setItem\|sessionStorage.setItem" src/   # tokens/secrets in web storage
grep -n "\"devtools\": true" src-tauri/tauri.conf.json         # devtools enabled in release config
grep -rn "std::fs::" src-tauri/src/commands/                   # raw fs in command bodies
find src-tauri/src -name "*.backup" -o -name "*.orig" -o -name "*.temp"   # WIP artefacts
awk '{ if (d==0 && $0 ~ /^(button|input|select|textarea|a)[ ,{:]/) print FILENAME":"NR": "$0; d+=gsub(/\{/,"{")-gsub(/\}/,"}") }' src/*.css 2>/dev/null   # unlayered element resets override Tailwind v4 utilities
```

And check what a grep can't. An item that needs the running app is `not run` when the app wasn't run.

- [ ] `main.rs` starts with the `windows_subsystem` attribute, and `embed_plist` is gated to macOS.
- [ ] `lib.rs` registers `tauri_plugin_single_instance` first.
- [ ] No free license in `Cargo.toml`, `package.json`, the README or a `LICENSE` file, unless the user chose one.
- [ ] `identifier` is the user's, not a `com.example.*` placeholder.
- [ ] No updater `pubkey` unless the user supplied it.
- [ ] If the updater is wired, the tracked config has `endpoints: []` and no `createUpdaterArtifacts`, `tauri build --debug` works without `TAURI_SIGNING_PRIVATE_KEY`, and the local signed-artifact check ran, including the tampered byte.
- [ ] Before the first release, a real update was installed on each system ("Proving an update really installs" in `updater-and-e2e.md`).
- [ ] A `csp` of `null` is a decision recorded in the README.
- [ ] Capabilities are per window, with no blanket `default` sets beyond those in the capability template.
- [ ] `Info.plist` has a usage description for every permission the code requests, and `entitlements.plist` has only entitlements in use.
- [ ] Blocking work in async commands runs in `spawn_blocking`, and sync commands take managed state as an argument.
- [ ] `.gitignore` covers the list in `folder-layout.md`; a release output folder is anchored as `/release/`.
- [ ] `[profile.release]` sets `lto`, `codegen-units`, `opt-level`, `strip` and `panic`.
- [ ] `rerun-if-changed` lines for git paths in `build.rs` are guarded with `exists()`.
- [ ] CI covers macOS, Windows and Ubuntu, with the Ubuntu system packages from the template.
- [ ] Bundled binaries and models are listed in `bundle.externalBin` or `bundle.resources`.
- [ ] Right-click in every window shows no browser menu.
- [ ] Holding an arrow key through a long list leaves `document.scrollingElement.scrollTop` at 0.
- [ ] If the crate path-depends on a parent crate, saving a frontend file in `tauri dev` hot-reloads the page without restarting the app.

Report the project path, versions, wired plugins, bundle identifier, proof lines, deviations and what the user still has to do (icon, usage descriptions, updater keys, `npm run tauri dev`).
