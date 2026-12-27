# Native integration

Merge [Cargo dependencies](templates/src-tauri/Cargo.toml) into the generated package. Preserve its library and build sections. Match stable Tauri 2 JS and Rust versions. Adapt [Rust startup](templates/src-tauri/src/lib.rs), [window permissions](templates/src-tauri/capabilities/default.json) and [app config](templates/src-tauri/tauri.conf.json) together.

Replace placeholders. Point the window at the exported locale directory. Limit CSP and opener scopes to required origins. For offline Windows installs bundle WebView2 or document it as a prerequisite. Portable builds still need the runtime.

Copy [update-version.cjs](templates/src-tauri/update-version.cjs) and [check-export.cjs](templates/src-tauri/check-export.cjs) into src-tauri/. Install cross-env and merge these scripts.

```json
{
  "tauri": "tauri",
  "update-version": "node src-tauri/update-version.cjs",
  "build:tauri": "cross-env TAURI_BUILD=1 next build && node src-tauri/check-export.cjs"
}
```

Run update-version after setting the root version. From the app with Node 22+ run `node "{SKILL_DIR}/scripts/check-project.mjs"` after export or add --source-only before building. Inspect platform overrides and dynamic configuration separately.

## Updates

Preserve existing keys and feed. Generate a signing key only for an unconfigured app. Ignore private files before creation. Commit the public key and tracked configuration. Store private material only in protected secrets TAURI_SIGNING_PRIVATE_KEY and TAURI_SIGNING_PRIVATE_KEY_PASSWORD. A leak needs a trust migration.

For manual-only updates remove JS hooks and plugins, Rust registration and dependencies, capabilities, updater config and artifacts together. Remove only the corresponding signing and feed checks from the [workflow](release-workflow.md). Keep package and digest checks.

## Linux EGL

On EGL_BAD_ALLOC test DMABUF separately from AppImage Wayland library conflicts. Try WEBKIT_DISABLE_DMABUF_RENDERER=1 before initialization on the affected host. If needed test a disposable unpacked copy without bundled libwayland libraries. Limit any workaround to confirmed architectures and environments.
