# Build and release templates

The table is the complete bundle for the signed-updater tag workflow. Install these files together in the application repository when adopting that workflow. For an application without updates, adapt the jobs and asset checks using the [no-updater checklist](tauri-files.md#optional-updater-keep-the-layers-consistent). A local shell build only needs the application configuration and its build command.

| Bundled source | Application destination |
| --- | --- |
| [desktop-build.yml](desktop-build.yml) | `.github/workflows/desktop-build.yml` |
| [tauri-build.yml](tauri-build.yml) | `.github/workflows/tauri-build.yml` |
| [release-assets.js](release-assets.js) | `.github/scripts/release-assets.mjs` |
| `release-assets/` (all files, including package.json) | `.github/scripts/release-assets/` |
| `ci/` (all shell scripts) | `.github/scripts/ci/` |

Copy the `.mjs` entry and its entire `release-assets/` directory, including the module declaration. The helpers work without npm dependencies in CommonJS and ESM projects.

Replace `<App Title>` and `<AppName>` in `tauri-build.yml` and `ci/prepare-portable.sh`. Match the application's product title and `mainBinaryName`. Follow the [migration guide](SKILL.md) for the package manager, cache settings and toolchain versions.

## Workflow responsibilities

Keep the local reusable workflow at the same commit. Manual builds produce artifacts only. A tag prepares an unpublished draft and passes its ID, source SHA and version to each target. Serialize targets because latest.json is shared. Verify the full asset set, checksums and attestation before **manual publication**. Drafts cannot serve releases/latest. Never replace a public release.

## Operations and safety checks

Only the ephemeral Linux runner needs sudo for system packages. Pass TAURI_SIGNING_PRIVATE_KEY and, if needed, TAURI_SIGNING_PRIVATE_KEY_PASSWORD as secrets. Keep OS signing separate. Portable Windows builds require WebView2 and may need manual upgrades.

Keep asset patterns, platform targets, verifier expectations and feed URLs aligned when changing distribution. Review writes to draft assets, including checksum replacement, before reruns. See [verification](release-assets/verify.js) and [feed validation](release-assets/feed.js).

## Before publishing a draft

A tag run sets the package version before propagating it to tauri.conf.json. Manual builds retain the committed version. Keep `releaseAssetNamePattern` aligned with each platform and use the built appVersion for the portable EXE.

Recheck the tag SHA and each target’s evidence against the same run. A retry regenerates SHA256SUMS after checking the exact asset list, digests and merged latest.json. Investigate stale assets before retrying. Feed consistency alone cannot establish signature trust. Test the signed upgrade from an installed previous release and check its actual download channel after publication.
