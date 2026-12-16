# Frontend integration templates

The examples use `src/app/desktop/` to keep desktop code together. Use the project's existing boundary when it serves the same purpose. If repository-sync tools overwrite shared folders, exclude desktop-specific files or place them outside the overwritten paths.

Install the JS plugins for the selected features. External links use the opener:

```bash
yarn add @tauri-apps/plugin-opener@^2
```

The update example also uses `yarn add @tauri-apps/plugin-updater@^2 @tauri-apps/plugin-process@^2`. Match the selected JS plugins to their [Rust registrations, capabilities and release settings](tauri-files.md#optional-updater-keep-the-layers-consistent). If your own code imports `invoke`, declare `@tauri-apps/api` directly and dynamically import `@tauri-apps/api/core` at the desktop call site.

All of this **no-ops outside a Tauri webview**, so it's safe to ship in the same bundle to the web. Rename the storage keys (`<app>_*`) per project.

---

## `desktop/externalLink.ts` — Tauri detection + system-browser links

A plain `.ts` (no JSX). `isTauriRuntime` is **synchronous** so click handlers can branch without awaiting (gotcha #4). Opening uses `@tauri-apps/plugin-opener` — the dedicated Tauri 2 plugin for opening URLs (the shell plugin is for spawning processes).

[templates/desktop/externalLink.ts](templates/desktop/externalLink.ts)

The example uses a global link delegate. Retain an existing link component when it already routes external URLs correctly; avoid installing both and opening links twice.

---

## `desktop/updater.ts` — check + download (defer install)

By default the hook checks `plugins.updater.endpoints` after 3 seconds and every 24 hours. **It downloads before asking to install**, except for a skipped version. To disable requests, remove the hook and updater configuration.

[templates/desktop/updater.ts](templates/desktop/updater.ts)

---

## `desktop/useAutoUpdate.ts` — startup + interval check, confirm-to-install, skip-version

[templates/desktop/useAutoUpdate.ts](templates/desktop/useAutoUpdate.ts)

---

## next-intl i18n — switching, and (optionally) remembering the language

**Switch locales with plain soft navigation (`router.push`).** It's client-side RSC
routing that never touches the webview's asset protocol, so it just works in Tauri —
exactly as on the web. **Do NOT hard-navigate** (`window.location`) for a switch: a hard
reload remounts the `[locale]` layout subtree, which resets `useRef` guards and re-fires
any startup redirect — the bounce that makes switching look broken (gotcha #11).

Preserve the application’s language policy. Set the default in the window entry URL and keep `DEFAULT_LOCALE` aligned. Without a saved choice, preserve the current route, including localized deep links. Wait for a pathname before switching. Test query strings, hashes, removed locales and layout remounts. If the product uses system-language detection, validate the result against supported locales and fall back safely; keep an existing saved choice ahead of detection.

Remembering the language across launches is **optional**. If you add it, two rules keep
the launch-time redirect from fighting the switcher:

1. The "redirect once per session" guard must be a **MODULE-LEVEL variable, not a
   `useRef`** — a locale switch remounts the hook's host, resetting a ref and re-running
   the redirect every switch.
2. Persist the preference in the **switcher** (explicit user action), NOT in a navigation
   effect — an effect races the startup redirect and can save the entry locale over the
   saved one.

`desktop/useLanguagePreference.ts` (self-contained; Tauri-only so the web build is untouched):

[templates/desktop/useLanguagePreference.ts](templates/desktop/useLanguagePreference.ts)

**Language switcher** — plain soft nav, and save the choice here (not in an effect):

[templates/language-switcher.fragment.ts](templates/language-switcher.fragment.ts)

> Cross-launch language memory is optional. Applications without it can use
> the router directly for locale switching.

---

## Mount point — one client component inside your providers

A server-component layout can render this client child directly. The example installs the external-link handler (gotcha #10). If an existing link component already handles these links, keep a single handler.

[templates/desktop/TauriIntegration.tsx](templates/desktop/TauriIntegration.tsx)

For automatic updates, import `useAutoUpdate` from `./useAutoUpdate` and call it at the top of the component under your dialog provider (antd `<App>` in the example). For remembered locale routes, import `useLanguagePreference` and the project's routing config and call `useLanguagePreference([...routing.locales])` under its router. Include each selected hook unconditionally in that component.
