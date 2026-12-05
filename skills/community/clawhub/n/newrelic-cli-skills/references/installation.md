# CLI installation and checksum verification

Use an explicit release from the [official release list](https://github.com/newrelic/newrelic-cli/releases).
Download its archive for your OS/architecture and its official checksum manifest.
Compute SHA-256 locally (PowerShell: `Get-FileHash -Algorithm SHA256 <archive>`;
macOS: `shasum -a 256 <archive>`; Linux: `sha256sum <archive>`). Compare against the
entry for that exact filename in the same release's manifest. Compare hexadecimal
hashes case-insensitively: PowerShell prints uppercase, while these manifests use
lowercase. If absent or different, stop. Never skip or disable checksum checks.
Only after a match, extract the archive, place `newrelic` (`newrelic.exe` on Windows)
on `PATH`, and run `newrelic --version`.
Confirm the selected release before configuring credentials or using commands.
Dataset and dataset-version commands require CLI >=v0.117.0. The v0.117.4
packaging correction does not raise command minima or replace earlier workflow minima.

## Current Scoop check: v0.117.4

Scoop uses the bucket's default branch. On 2026-12-02, `main` resolved to
[`f87a3db6d28071261fb539c7dc037a757585e585`](https://github.com/newrelic/newrelic-cli/blob/f87a3db6d28071261fb539c7dc037a757585e585/newrelic-cli.json)
and a second read returned the same revision. That manifest selects **0.117.4** and
[`newrelic-cli_0.117.4_Windows_x86_64.zip`](https://github.com/newrelic/newrelic-cli/releases/download/v0.117.4/newrelic-cli_0.117.4_Windows_x86_64.zip).
The downloaded 8,692,931-byte archive has SHA-256:

`dc7a7ae53b295d7672148ca8ed2ce8bef1993c38cf380598df14a8b8de9eff35`

This matches the pinned Scoop hash, the exact filename entry in both official
[`newrelic-cli_0.117.4_checksums.txt`](https://github.com/newrelic/newrelic-cli/releases/download/v0.117.4/newrelic-cli_0.117.4_checksums.txt)
and [`checksums_sha256.txt`](https://github.com/newrelic/newrelic-cli/releases/download/v0.117.4/checksums_sha256.txt),
and the [GitHub release asset metadata](https://api.github.com/repos/newrelic/newrelic-cli/releases/tags/v0.117.4)
(asset ID `821840281`). Release assets can be replaced; the recorded digest identifies
the checked bytes, while the manifest link pins an immutable source revision.

The complete ZIP member list is `CHANGELOG.md`, `LICENSE`, `README.md`, and
`newrelic.exe`, all at the root, with no extra members; all member CRC checks passed.
This satisfies the manifest's `bin: ["newrelic.exe"]` path. The earlier checksum
block is cleared, and layout checked, for this manifest/archive pair only. Before using the Scoop route,
check the current manifest's exact URL, hash, and executable path against the
selected release; stop if any URL, hash, or executable path is missing or mismatched.
Never bypass checks.
No Scoop install or Windows execution was performed, so this is not an end-to-end
installation validation. The same v0.117.4 ZIP is the current manual Windows
x86_64 alternative; follow the checksum and version checks above.

## Scoop verification procedure (Windows x86_64)

Scoop is permitted only after these checks, using an already installed Scoop client.
These are operator instructions, not a claim that a Scoop installation was tested.

1. Add the official bucket if it is absent, then inspect the configured sources:

   ```powershell
   scoop bucket add newrelic-cli https://github.com/newrelic/newrelic-cli.git
   scoop bucket list
   ```

   If the bucket already exists, do not assume the add command replaced its source.
   Require the `newrelic-cli` bucket's source to be the official repository above;
   stop if it differs. Complete any intended Scoop/bucket updates before reviewing
   the manifest, and do not update or edit the bucket between verification and install.

2. Read the actual local bucket manifest, rather than a release tag's older copy:

   ```powershell
   scoop cat newrelic-cli/newrelic-cli
   ```

   This displays that bucket's `newrelic-cli.json` (normally under
   `$HOME\scoop\buckets\newrelic-cli\`; a custom Scoop root changes the prefix).
   Record `version`, `architecture.64bit.url`, `architecture.64bit.hash`, and
   `architecture.64bit.bin`.
   The URL must name that exact version's Windows x86_64 ZIP under the official
   `https://github.com/newrelic/newrelic-cli/releases/download/v<VERSION>/` path.
   For the recorded pair above, require its exact URL, SHA-256, and root
   `bin: ["newrelic.exe"]`. A different selection requires a fresh full check;
   the recorded success is not transferable.

3. Download the exact selected ZIP and the same release's official checksum manifest.
   Compute SHA-256 as described above and require a three-way match with the
   selected manifest hash and the checksum entry for the exact filename. List the
   ZIP members and verify its executable path matches `bin`; do not execute it to
   discover its layout. Stop if the URL, checksum entry, hash, or executable path is
   absent or mismatched. Never pass `--skip-hash-check` or its short form `-s`.

4. Only after verification, install from that explicit bucket, using the reviewed
   64-bit selection and suppressing Scoop's automatic pre-install update:

   ```powershell
   scoop install newrelic-cli/newrelic-cli --arch 64bit --no-update-scoop
   newrelic --version
   ```

   Confirm the reported version before configuring credentials. If Scoop reports
   the app is already installed, stop and inspect its source/version rather than
   treating the no-op as installation of the reviewed bytes. Updating an existing
   installation requires its own fresh selection/verification step.

The bucket-add command follows the [pinned upstream instructions](https://github.com/newrelic/newrelic-cli/blob/b7366e95e11e33b3f7b861346a194134abd245e6/README.md#windows).
The qualified app name avoids another bucket's same-named app. Scoop's
[manifest lookup](https://github.com/ScoopInstaller/Scoop/blob/e6aa3b366bdee8ed138c1e0f7b85192ebdd35d0f/lib/manifest.ps1)
and [install options](https://github.com/ScoopInstaller/Scoop/blob/e6aa3b366bdee8ed138c1e0f7b85192ebdd35d0f/libexec/scoop-install.ps1)
establish those selection and no-update flags. Do not confuse `--no-update-scoop`
with disabling hash checks: hash validation remains required.

## Historical Scoop failures (retained evidence)

Scoop uses the bucket's default branch, not a release tag. The official bucket's
[default-branch manifest reviewed on 2026-11-24](https://github.com/newrelic/newrelic-cli/blob/1e741dd170d59df6b356a68cc7f56a0a72c98194/newrelic-cli.json)
identifies **0.117.1**, but its SHA-256 still does not match the published Windows
archive. The tag commits below carry older manifests; that release-version lag is
not itself the checksum defect. That historical manifest bump did not fix the mismatch.

Each row names an immutable manifest revision and its selected Windows x86_64 ZIP.
The downloaded ZIP SHA-256 was independently recomputed and matches both that
release's official checksum manifest and GitHub asset digest, but not the Scoop hash.
The three ZIPs were also inspected on 2026-12-02: each contains only
`dist/newrelic_windows_amd64_v1/newrelic.exe`, with no root `newrelic.exe`.
All member CRC checks passed. Each manifest expects `bin: ["newrelic.exe"]`, so
these pairs fail Scoop's executable layout as well as its hash check:

| Manifest revision | Manifest version | Manifest SHA-256 | Published ZIP SHA-256 |
|---|---|---|---|
| [`05ba094109ac9db08c72c6e13f213ee8c58f0959`](https://github.com/newrelic/newrelic-cli/blob/05ba094109ac9db08c72c6e13f213ee8c58f0959/newrelic-cli.json) (v0.117.0 tag) | 0.116.4 | `3af5fd7185959f85b2780476429ab261c8df6d9b80e333087c28034a01fd4a7e` | `227993a3332e458e92f1f5eb569d051b0473a26b4b57e6f0c08b71d247e446e7` |
| [`68884ea61cd53b328e3bf391dc61995173ed8dd6`](https://github.com/newrelic/newrelic-cli/blob/68884ea61cd53b328e3bf391dc61995173ed8dd6/newrelic-cli.json) (v0.117.1 tag) | 0.117.0 | `dbe3ae9b440e15ae0f46715bf96828c520c4423307c133724f091162abf2d3c0` | `bebf021ebfa17a2119d510981c560abce7671bb96deb98ff85c6b7ceb316908d` |
| [`1e741dd170d59df6b356a68cc7f56a0a72c98194`](https://github.com/newrelic/newrelic-cli/blob/1e741dd170d59df6b356a68cc7f56a0a72c98194/newrelic-cli.json) (default branch at review) | 0.117.1 | `d91e109082cf7c1840a3b7839bbb0664ec75efc4fc66c033d4bf60ebb940b91c` | `65fed60b603b360a8b1ea547bd03e4c9a254a3b6d5016d7488eecdaef801e88d` |

These historical manifest/archive pairs remain unsuitable for Scoop; do not bypass
checksum verification. The current v0.117.4 check above supersedes the blanket
block, without changing these historical observations. A version bump alone is not proof.
These observations cover the three rows, not every historical or future manifest;
the cause was not established by this repository's original byte checks. Upstream
[commit 87db69d70f90d62596e25e5ad38cb4b295af65b6](https://github.com/newrelic/newrelic-cli/commit/87db69d70f90d62596e25e5ad38cb4b295af65b6)
identifies post-goreleaser Windows signing/repacking as the cause and moves signing
before archive/hash/signature/Scoop generation. That is upstream's stated cause,
not an independent reproduction of each historical publishing run.

The historical manual Windows x86_64 alternative recorded by the earlier review was:

https://github.com/newrelic/newrelic-cli/releases/download/v0.117.1/newrelic-cli_0.117.1_Windows_x86_64.zip

Its SHA-256 is the last row above. Its only executable is nested at
`dist/newrelic_windows_amd64_v1/newrelic.exe`; after checksum verification, locate
that file inside the extracted tree before placing it on `PATH`, rather than
expecting a root executable. Still apply the checksum and version checks at
the top of this reference. The previously verified
[v0.117.0 archive](https://github.com/newrelic/newrelic-cli/releases/download/v0.117.0/newrelic-cli_0.117.0_Windows_x86_64.zip)
is the middle row, not a v0.117.1 binary.

The v0.117.4 tag's own
[`b7366e95e11e33b3f7b861346a194134abd245e6` manifest](https://github.com/newrelic/newrelic-cli/blob/b7366e95e11e33b3f7b861346a194134abd245e6/newrelic-cli.json)
still selects **0.117.3**, with Scoop hash
`62be2f97ae156b93743d856e6ce2924c25dd6758bec1df59cd49e27e97b63bb1`.
The exact [v0.117.3 ZIP](https://github.com/newrelic/newrelic-cli/releases/download/v0.117.3/newrelic-cli_0.117.3_Windows_x86_64.zip)
downloaded on 2026-12-02 instead hashes to
`bb99dcf6607e01f4f593de26668e9adbbcfe06e16b91aca4a618e66f37f17cb3`,
matching both official release checksum files and GitHub asset digest (asset ID
`816661773`). Its sole member is `dist/newrelic_windows_amd64_v1/newrelic.exe`;
there is no root `newrelic.exe`. Both the checksum and executable path disagree
with that older manifest. This is distinct from the verified current default branch.

## Scope of evidence

The checksum check detects corruption and manifest drift; it does **not authenticate
the release**. An attacker able to replace both the archive and its adjacent checksum
manifest can make them agree. These releases also publish detached signatures, but
this procedure has not verified a signing key, detached signature, or Windows
Authenticode certificate/signature; it makes no signature-verification claim.
Where authenticated origin is required, stop until a trusted signing identity and
verification procedure have been independently established.

The earlier [immutable source comparison](https://github.com/newrelic/newrelic-cli/compare/05ba094109ac9db08c72c6e13f213ee8c58f0959...68884ea61cd53b328e3bf391dc61995173ed8dd6)
and full-source verification of 574 Git blobs show changes only to CHANGELOG.md
and newrelic-cli.json. Runtime, commands, help, and dependencies are unchanged.
This refresh did not execute any release binary or installer. The Windows archive
checksum observations do not validate every OS artifact or establish installer
safety. Existing activation, diagnostic, security, and publication blockers remain
separate and unresolved. Raw verification evidence is retained outside this repository.

This refresh evaluates the complete [v0.117.1 to v0.117.4 range](https://github.com/newrelic/newrelic-cli/compare/68884ea61cd53b328e3bf391dc61995173ed8dd6...b7366e95e11e33b3f7b861346a194134abd245e6),
covering 10 commits and 18 changed paths since the previously reviewed release:

- [v0.117.2](https://github.com/newrelic/newrelic-cli/compare/68884ea61cd53b328e3bf391dc61995173ed8dd6...9af3c862da34eeef7287d1761ed0dad9326b97b5)
  changes E2E/cleanup CI to the maintained deployer image, plus changelog/Scoop maintenance.
- [v0.117.3](https://github.com/newrelic/newrelic-cli/compare/9af3c862da34eeef7287d1761ed0dad9326b97b5...c8e84b586a4bd01d89a3cd0276d57a5a7f8315c0)
  updates Go 1.26.9 to 1.26.11, runtime gojq 0.12.16 to 0.12.20, x/exp and indirect
  dependencies, build-tool dependencies, and CI scan/checkout actions. The
  [runtime module](https://github.com/newrelic/newrelic-cli/blob/c8e84b586a4bd01d89a3cd0276d57a5a7f8315c0/go.mod)
  and [build-tool module](https://github.com/newrelic/newrelic-cli/blob/c8e84b586a4bd01d89a3cd0276d57a5a7f8315c0/tools/go.mod)
  distinguish these: OpenTelemetry's updates to 1.47.0 are in the latter, not the
  CLI runtime module.

The separately scoped [v0.117.3 to v0.117.4 source comparison](https://github.com/newrelic/newrelic-cli/compare/c8e84b586a4bd01d89a3cd0276d57a5a7f8315c0...b7366e95e11e33b3f7b861346a194134abd245e6)
and supplied verification of all 575 Git blobs identify seven changed leaves:
publishing documentation, two release workflows, `.goreleaser.yml`, `CHANGELOG.md`,
`newrelic-cli.json`, and `scripts/sign-windows.sh`. The
[post-build hook](https://github.com/newrelic/newrelic-cli/blob/b7366e95e11e33b3f7b861346a194134abd245e6/.goreleaser.yml)
moves Windows signing before archive/checksum/signature/Scoop generation and the
release workflow removes later repackaging. This explains the intended correction;
the downloaded-byte checks above establish only the observed integrity and layout.
Dependencies are unchanged only in this last hop. Across the cumulative range,
`cmd/`, `internal/`, and `docs/cli/` sources are unchanged; no new command minima
were identified. No new help was captured, and existing captures retain their
original provenance. Source review does not prove byte-identical current help or
unchanged dependency-driven runtime behavior. No all-OS, S3, installer, or
signature-verification claim follows. Existing activation, diagnostic, security,
and publication blockers remain separate and unresolved. These documentation
corrections are not security, publication, or installation clearance.
