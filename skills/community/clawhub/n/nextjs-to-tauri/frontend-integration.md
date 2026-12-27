# Frontend integration

Mount [one client child](templates/desktop/TauriIntegration.tsx) inside the router and dialog providers. Keep server layouts. Place desktop files outside shared paths that sync jobs overwrite. Guard runtime calls so ordinary web routes remain unaffected.

- Use [opener](templates/desktop/externalLink.ts) with the matching JS and Rust plugin and URL scopes. Keep a single link handler to prevent duplicate launches.
- The [update hook](templates/desktop/useAutoUpdate.ts) [downloads](templates/desktop/updater.ts) before asking to install. Confirm that fits the product's network policy. Include updater and process plugins only when used.
- Use soft navigation. If remembering languages, save only [explicit choices](templates/language-switcher.fragment.ts). [Restore](templates/desktop/useLanguagePreference.ts) a supported saved choice once across locale remounts, otherwise preserve deep links, query and hash. Replace sample storage keys.
