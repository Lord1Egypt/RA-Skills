# Signed updater release

Copy these together for the tag workflow. Local builds do not need a publishing workflow.

| Bundled source | Application destination |
| --- | --- |
| [desktop-build.yml](desktop-build.yml) | `.github/workflows/desktop-build.yml` |
| [tauri-build.yml](tauri-build.yml) | `.github/workflows/tauri-build.yml` |
| [release-assets.js](release-assets.js) | `.github/scripts/release-assets.mjs` |
| `release-assets/` (all files, including package.json) | `.github/scripts/release-assets/` |
| `ci/` (all shell scripts) | `.github/scripts/ci/` |

Replace app title and binary placeholders in the reusable build and portable script. Adapt toolchain, cache and frozen install to the lockfile. Keep updater secrets separate from OS signing. Reserve sudo for system packages on the ephemeral Linux runner.

Manual dispatch builds artifacts only, even on a tag. A v* tag push stages a draft for manual publication. Before retrying verify the pinned source SHA, draft ID and stale assets. Match the target matrix, naming, merged feed, digests and attestations to this run. Never overwrite a public release. Verify live downloads and upgrade with the old key after publication.
