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
Dataset search, version listing, and deletion require CLI >=v0.117.0; record reads
and CSV creation require >=v0.117.7, and JSON creation >=v0.117.8. See the
[dataset reference](../aimonitoring/references/datasets.md).

## Supported installation routes

Snap is no longer published: upstream's last Snap release was 0.68.7 (May 2023) and existing Snap installations receive no updates. Linux Snap users must uninstall the Snap package themselves, following upstream [installation guidance](https://github.com/newrelic/newrelic-cli/blob/607819c84ccc0d75f2a28680811a3aed778d126f/README.md#installation--upgrades), then install from a checksum-verified official Linux release archive as described at the top of this reference. Uninstalling and installing software are operator actions; this skill does not run them. After migration, check `command -v newrelic` and `newrelic --version`; stop if the shell still selects `/snap/bin/newrelic` or reports the old version. This is upstream-attributed migration guidance, not a local test of Snap or any installer.

This skill documents Homebrew on macOS, verification-gated Scoop on Windows
x86_64, and explicit official release archives. Upstream also lists automated
installers, Chocolatey, and an MSI; listing them does not validate their safety or
authorize their execution.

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
   The URL must be on `github.com`, in the official `newrelic/newrelic-cli`
   repository's release assets for the tag `v<VERSION>`, and name that exact
   version's Windows x86_64 ZIP.
   Require root `bin: ["newrelic.exe"]` and verify the selected URL and SHA-256
   using step 3 for every installation selection. Every selection requires this
   full check; no earlier result carries over.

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

## Verification limits

The checksum comparison detects corruption and manifest drift. It does not authenticate the release: someone able to replace both the archive and its checksum manifest can make them agree. This procedure does not verify a signing key, a detached signature, or a Windows Authenticode signature. Where authenticated origin is required, stop until a trusted signing identity and verification procedure have been established. No Scoop installation has been run end to end; the Scoop steps are operator instructions.
