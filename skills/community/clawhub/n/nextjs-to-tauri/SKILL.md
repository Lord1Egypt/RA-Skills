---
name: nextjs-to-tauri
description: >-
  Convert a static-exportable Next.js 16 App Router app to a Tauri 2 desktop shell
  with native packaging and optional updates. 将 Next.js 静态导出迁移到 Tauri 2。

metadata:
  version: "1.1.40"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/nextjs-to-tauri
    emoji: "🦀"
    requires:
      bins: ["node"]
    files:
      - templates/**
      - scripts/**
      - tests/**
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

For the first App Router shell. Existing apps use desktop-app-standard. Read-only work stops at blockers. Signing, secrets and public release require explicit scope.

Keep build-time Server Components and static GET routes. Request-time SSR, Server Actions and APIs need a separate server design. Merge [desktop export](templates/next.config.ts) with existing wrappers and image settings. Use the project's package manager and a square 1024px master.

```bash
yarn add -D @tauri-apps/cli@^2
yarn tauri init --ci --app-name "<app>" --window-title "<Title>" --frontend-dist "../out" --dev-url "http://localhost:3000" --before-dev-command "yarn dev" --before-build-command "yarn build:tauri"
yarn tauri icon public/logo.png
```

Adapt [native files](tauri-files.md), [client hooks](frontend-integration.md) and optionally [signed releases](release-workflow.md). Verify ordinary web and desktop exports. In a native build test startup, tray, second launch, locale deep links and external links. For updates test a signed upgrade from an installed old version. Report platform gaps.
