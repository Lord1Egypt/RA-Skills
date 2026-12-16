---
name: nextjs-to-tauri
description: >-
  Convert a static-exportable Next.js 16 App Router app to a Tauri 2 desktop shell
  with native packaging and optional updates. 将 Next.js 静态导出迁移到 Tauri 2。

metadata:
  version: "1.1.30"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/nextjs-to-tauri
    emoji: "🦀"
    requires:
      bins: ["node"]
    files:
      - templates/**
      - tauri-files.md
      - frontend-integration.md
      - desktop-build.yml
      - tauri-build.yml
      - release-workflow.md
      - release-assets.js
      - release-assets/**
      - ci/**
---

# Next.js 16 → Tauri 2

Use for the first App Router shell. For existing shells see desktop-app-standard. Read-only assessments stop at blockers and proposed checks. Secrets, platform signing and public release require explicit scope.

**Existing updater users trust the installed public key.** Reuse that key pair and feed. Never overwrite keys with `-f`. Generate keys only for an unconfigured app. Follow [signing setup](tauri-files.md#updater-signing-keys) for the public config and private CI secrets.

## Migration

1. Check [static export](https://nextjs.org/docs/app/guides/static-exports#supported-features). Keep build-time Server Components and static GET handlers. Request-time SSR, server APIs and Server Actions require a separate server design.
2. Merge [next.config.ts](templates/next.config.ts) preserving image settings and wrappers. Add cross-env and `"build:tauri": "cross-env TAURI_BUILD=1 next build"`. Check stable Tauri 2 JS/Rust plugin pairs. Adapt Yarn Classic commands, frozen installs and caches to the actual lockfile. Pin Active LTS Node in CI and check Action versions.
3. Install the complete skill. Scaffold with the JS CLI and a square 1024px master:

```bash
yarn add -D @tauri-apps/cli@^2
yarn tauri init --ci --app-name "<app>" --window-title "<Title>" --frontend-dist "../out" --dev-url "http://localhost:3000" --before-dev-command "yarn dev" --before-build-command "yarn build:tauri"
yarn tauri icon public/logo.png
```

4. Adapt [native files](tauri-files.md), CSP, WebView2 mode, binary name and permissions. Mount [client hooks](frontend-integration.md) under their providers. The updater downloads before asking to install. For apps without updates follow the [full checklist](tauri-files.md#optional-updater-keep-the-layers-consistent), including verifier changes.
5. Wire the [version script](tauri-files.md#update-versioncjs). Preserve project release policy. The bundled [workflows and helpers](release-workflow.md) prepare a verified draft for manual publication.

## Gotchas

1. Set trailingSlash for export. Match window URL to the shipped directory, e.g. /en/.
2. Locale middleware is unavailable offline. Gate export with TAURI_BUILD=1.
3. Track src-tauri config. Ignore target, generated schemas and private keys only as applicable. Check with `git check-ignore src-tauri/tauri.conf.json`.
4. Detect the runtime synchronously, independent of API imports.
5. Register desktop single-instance first and verify refocus.
6. Latest excludes drafts and prereleases. Fix published builds with a new version.
7. Commit only the public key. Keep TAURI_SIGNING_PRIVATE_KEY and optional password in secrets. Treat leaks as a trust migration.
8. Portable EXEs still need WebView2 and may require manual upgrades.
9. Respect saved language, supported system locale and app fallback in policy order.
10. Match external links to opener permission scopes.
11. Use soft navigation, module-level redirect guard and switcher-only preference writes.
12. Diagnose [Linux blank windows](tauri-files.md#linux-egl-与-appimage-兼容性) before changing libraries.
13. Tag a commit containing CI. Inject tag version before update-version, keep v__VERSION__ and preserve full source SHAs on retries.

## Verification & Delivery

Run regular web and desktop exports. Check the actual out/ launch page. Use Rust and platform libraries or a CI artifact to test startup, tray, locale and a signed upgrade from an installed release. Report sizes, offline limits, platform signing separately from updater signing, pending publication and untested devices.
