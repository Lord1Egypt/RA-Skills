# Electron shell

Copy the entire templates/electron/ directory including [main.js](templates/electron/main.js), CommonJS scope and tests. Copy [scripts/electron-dev.cjs](templates/scripts/electron-dev.cjs), [scripts/check-export.cjs](templates/scripts/check-export.cjs) and [electron-builder.yml](templates/electron-builder.yml) to matching project paths. Supply a square build/icon.png (≥256 px). Install [electron.yml](templates/electron.yml) under .github/workflows/ after adapting the build. Keep pure modules independent of Electron.

## package.json additions

```jsonc
{
  "main": "electron/main.js",
  "scripts": {
    "electron": "electron .",
    "electron:dev": "node scripts/electron-dev.cjs",
    "electron:build": "next build && node scripts/check-export.cjs && electron-builder --win dir",
    "test:electron": "node --test --test-reporter=tap electron/resolvePath.test.js electron/store.test.js electron/locale.test.js electron/window-state.test.js"
  }
  // devDependencies: electron, electron-builder  (yarn add -D electron electron-builder)
}
```

Adapt TextDiff, appId, scheme and locales. For a locale-only export set DEFAULT_LOCALE to an exported LOCALES entry. Preserve userData, app identity and saved keys. Compare isolated clean and prior profiles after changing language and window position.

Build from a clean out/ directory. If desktop export is conditional, replace next build with the matching script in local and CI builds. Preinstall the Electron runtime using the installed package's installer if required. Start the Next dev server separately.

## Check a target project

With Node 22+ run `node "{SKILL_DIR}/scripts/check-project.mjs" --unpacked dist-electron/win-unpacked` from the app. Use --source-only alone before build. Review custom wrappers and generated config separately. Distribute the complete unpacked folder.

## CI

Adapt frozen installs and cache to the lockfile. Manual dispatch builds artifacts only, even on a tag. A v* tag push publishes automatically after draft verification. Confirm publication scope and source SHA first. Retry only a draft. For multiple desktop branches pin full source SHAs at the release commit, verify each artifact against its SHA and use a single publishing job.
