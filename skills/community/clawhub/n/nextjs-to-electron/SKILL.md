---
name: nextjs-to-electron
description: >-
  Convert a static-exportable Next.js App Router app to Windows Electron, including
  offline targets without WebView2. 将 Next.js 静态导出打包为 Windows 桌面应用。

metadata:
  version: "1.1.34"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/nextjs-to-electron
    emoji: "⚛️"
    requires:
      bins: ["node"]
    files:
      - templates/**
      - scripts/**
      - tests/**
      - electron-files.md
---

# Next.js → Windows Electron

Choose this first shell for bundled Chromium or Windows without WebView2. Existing shells use desktop-app-standard. Read-only work stops at blockers. Signing, tagging and publishing need explicit scope.

Confirm static export. Keep build-time Server Components and static GET handlers. Request-time SSR, APIs and Server Actions require a server design. Gate export and image handling to the desktop build if needed.

Choose compatible Windows, architecture, Electron and builder versions. Install both tools as dev dependencies. Adapt [shell and CI](electron-files.md) to the lockfile and exported locales. Keep sandbox and context isolation on, Node integration off. Restrict preload IPC to necessary actions.

Verify the normal web build. Run test:electron and electron:build, then check the unpacked result. Launch the extracted EXE offline, including without WebView2 when required. Test navigation, fonts, relaunch, tray, quit and saved state. Report signing and remaining limits.
