---
name: nextjs-to-electron
description: >-
  Convert a static-exportable Next.js App Router app to Windows Electron, including
  offline targets without WebView2. 将 Next.js 静态导出打包为 Windows 桌面应用。

metadata:
  version: "1.1.25"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/nextjs-to-electron
    emoji: "⚛️"
    requires:
      bins: ["node"]
    files:
      - templates/**
      - electron-files.md
---

# Next.js → Windows Electron

For a first shell with bundled Chromium, including machines without WebView2. Existing apps use desktop-app-standard. Read-only assessments list blockers without installing or building. Remote tags, publication and signing setup require explicit scope.

## Migration

1. Confirm [static export](https://nextjs.org/docs/app/guides/static-exports#supported-features). Keep build-time Server Components and static GET handlers. Request-time SSR, server APIs and Server Actions need a server design. Gate `output: "export"` and unoptimized images or an export-compatible loader to desktop. Verify the normal web build too.
2. Check target Windows and architecture against supported Electron and builder versions. Add both as dev dependencies. Merge [package scripts and CommonJS scope](electron-files.md#packagejson-additions), including binary installation when needed. Start the Next dev server separately.
3. Install the complete skill, then copy the [shell, tests and builder](electron-files.md#layout). Adapt placeholders. Register scheme privileges before ready, protocol.handle after ready. Keep contextIsolation and sandbox enabled, nodeIntegration disabled.
4. Check out/ for _next/ and the actual start page. For locale-only exports pass the shipped default to `startUrl(store, defaultLocale)` and populate LOCALES from routes. Preserve [existing state](electron-files.md#existing-installations).
5. Adapt [CI](electron-files.md#ci) to the same export command, frozen lockfile and cache. Examples assume Yarn Classic. Pin Active LTS Node in CI, derive engines from actual tool support. Manual runs produce artifacts. Tag runs publish after draft verification. Use the coordinator for multiple apps.

## Gotchas

1. White screen: serve root assets via app:// rather than file URLs.
2. Flat routes: fall back through .html, /index.html and 404.html. Match full locales.
3. Persist navigation in the main store. Static export has no locale middleware.
4. Prefer main-process events. Limit any preload IPC to required operations.
5. Keep tests Electron-free and verify nonzero discovery.
6. Match extraResources to process.resourcesPath for out/ and icon.png. Track build/icon.png.
7. Bundle runtime fonts. Google fonts may require network during build.
8. Retain Tray, app.isQuitting and a failed-tray exit path.
9. Lock single instance and restore/show/focus on relaunch.
10. Keep workflow on default branch for dispatch and in the tagged commit.
11. Ship the full unpacked dir as ZIP. Portable extracts each launch.
12. Pin source SHA, derive version from tag and verify ZIP and SHA256 before publication.

## Verification & Delivery

Run `yarn test:electron` and `yarn electron:build` or equivalents. Launch the unpacked EXE offline, without WebView2 when required. Test assets, locale, bounds, second launch, tray reopen and actual quit. Report measured package sizes, signing status, tested paths and remaining limits.
