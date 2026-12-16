# `src-tauri/` templates

Merge the linked files into the generated project and replace `<placeholders>`. Cargo.toml is a fragment. Preserve the generated package, library and build-dependency sections. The `2` / `^2` ranges below keep this playbook on Tauri 2; the lockfiles pin resolved versions. Follow SKILL.md to select compatible stable 2.x releases, rather than copying a higher upstream major into these templates.

---

## `tauri.conf.json`

`mainBinaryName` (no spaces) gives a clean portable-exe filename while `productName` stays the display name. `webviewInstallMode: downloadBootstrapper/silent` auto-installs WebView2. For a build without auto-update, apply the cross-file checklist below rather than removing only the config block.

Choose the WebView2 deployment mode for the target environment. `downloadBootstrapper` requires network access during installation; `offlineInstaller` bundles the runtime installer; `skip` makes an existing runtime a prerequisite. Silent modes may install the runtime without an interactive prompt. Bundling avoids the download, not the runtime installation.

[templates/src-tauri/tauri.conf.json](templates/src-tauri/tauri.conf.json)

The production CSP starts with bundled resources and Tauri IPC; Tauri adds hashes/nonces for bundled scripts at compile time. Inline styles support the sample UI library. Add only the application's actual remote origins, workers or WebAssembly requirements and verify the packaged app; do not replace the policy with `null` to hide a blocked resource. See [Tauri CSP](https://v2.tauri.app/security/csp/).

- `url` — the app's **default locale directory**, e.g. `"/en/"` when the default locale is `en` (single-locale apps: `"/"`). It is a configurable value, not a fixed locale: point it at whichever locale the app should start in and keep it in sync with the app's `DEFAULT_LOCALE` (frontend-integration.md) — the app opens there until the user picks another language. Why a trailing slash: SKILL.md gotcha #1.
- `dragDropEnabled: false` enables the frontend HTML5 drop zone on Windows. With the default value, the webview handles file drops before frontend handlers receive them. Applications without a frontend drop zone can retain the Tauri default.

---

## `Cargo.toml` (`[dependencies]` + profile)

Single-instance is desktop-only, so target-gate it. `tray-icon` feature is required for the system tray. The release profile shrinks the binary.

[templates/src-tauri/Cargo.toml](templates/src-tauri/Cargo.toml)

Also fill in the `[package]` `description` / `authors` / `license` / `repository` (the scaffold leaves placeholders).

---

## Linux EGL 与 AppImage 兼容性

`EGL_BAD_ALLOC` 不一定是前端路由故障。先在目标机器区分两类原因：

- **WebKit DMABUF**：确认 `WEBKIT_DISABLE_DMABUF_RENDERER=1` 在 Builder 初始化前生效后是否恢复；只在受影响环境采用，并尊重已有环境设置。
- **AppImage 库冲突**：若错误仍在，对隔离的解包副本测试去掉 bundled `libwayland-*` 后能否恢复。确认原因后再选择构建时排除冲突库，或采用下方示例的一次性宿主库 preload；架构、库路径和重启 sentinel 都需验证。

不要把禁用全部 compositing 当作通用修复，它会改变渲染路径，也不能解决动态库冲突。默认模板不设置 `WEBKIT_*`。确认 DMABUF 故障后可在启动环境设置 `WEBKIT_DISABLE_DMABUF_RENDERER=1`；确认 AppImage 库冲突后，用 `APP_USE_SYSTEM_WAYLAND=1` 显式启用下方 helper。helper 只选择当前 CPU 架构的宿主库，并用 sentinel 避免重启循环。

来源：[Tauri EGL issue](https://github.com/tauri-apps/tauri/issues/9394)、[AppImage 兼容案例](https://github.com/espressif/idf-im-ui/issues/755)、[宿主库 preload 实现](https://github.com/refactoringhq/tolaria/commit/8c286a4856637d662f05428f679faa4aee607c66)。

## `src/lib.rs`

Single-instance registered **first** (gotcha #5). Tray + single-instance gated to `#[cfg(desktop)]`. Drop any plugin/block you don't need.

[templates/src-tauri/src/lib.rs](templates/src-tauri/src/lib.rs)

---

## `capabilities/default.json`

Only frontend→Rust IPC needs permissions. Rust-only plugins (window-state, single-instance, tray) need none here.

[templates/src-tauri/capabilities/default.json](templates/src-tauri/capabilities/default.json)

---

## `update-version.cjs`

Run `yarn update-version` before building to copy the root package version into `tauri.conf.json`. Review the diff for unrelated changes. For ESM compatibility, rename an older `src-tauri/update-version.js` to `.cjs` and adjust the npm script. The workflow command stays unchanged.

[templates/src-tauri/update-version.cjs](templates/src-tauri/update-version.cjs)

`package.json` scripts to add: `"tauri": "tauri"`, `"update-version": "node src-tauri/update-version.cjs"`, and `"build:tauri": "cross-env TAURI_BUILD=1 next build"` (the flag that turns on `trailingSlash` — gotcha #1; `yarn add -D cross-env`).

## Updater signing keys

Read only when shipping updates. Reuse the existing key and client trust chain; generate a new key only for an unconfigured application:
```bash
yarn tauri signer generate --ci -p "" -w src-tauri/app.key   # private key — gitignore it, NEVER commit (gotcha #7)
cat src-tauri/app.key.pub   # paste this base64 into tauri.conf.json plugins.updater.pubkey
```
> **Signing secrets the release workflow needs:** the private key has to be stored as a
> repository secret named `TAURI_SIGNING_PRIVATE_KEY` (plus
> `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` when the key has a password). Without them the CI
> signing step fails and **no updater artifacts are produced**. The private key file
> itself must never be committed.
>
> Do **not** add `-f` to `signer generate`: it force-overwrites an existing key file,
> which would invalidate the key already published in `plugins.updater.pubkey`.
>
> Set the secrets when credentials and authorization are available; otherwise hand off the exact missing setup:
```bash
gh secret set TAURI_SIGNING_PRIVATE_KEY < src-tauri/app.key   # bash / Git Bash
# only if you generated the key WITH a password (not `-p ""`):
gh secret set TAURI_SIGNING_PRIVATE_KEY_PASSWORD
```
**PowerShell** has no `<` redirection — pipe instead:
```powershell
Get-Content src-tauri/app.key -Raw | gh secret set TAURI_SIGNING_PRIVATE_KEY
```
Manual path: repo → Settings → Secrets and variables → Actions → New repository secret.

## Optional updater: keep the layers consistent

If updates are not part of the product, remove the updater/process JS dependencies, hooks and mount calls; matching Cargo dependencies and Rust plugin registrations; `updater:default` / `process:allow-restart` permissions; and `plugins.updater` / `bundle.createUpdaterArtifacts`. Keep any process API still used by other features.

The supplied tag workflow expects signed updater artifacts and verifies `latest.json`. A no-updater build must also drop those signing inputs and feed-specific verification, while retaining tests, package/version checks and checksums for its actual assets. Manual build-only runs do not create a release. Do not remove a published updater endpoint from an existing application without considering installed clients.

## `.gitignore` (gotcha #3)

```
src-tauri/target
src-tauri/gen/schemas
# the private signing key only; its .pub half is public and meant to be committed (gotcha #7)
src-tauri/*.key
```
