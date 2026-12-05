# Install verified StateRoot release assets

Use the [StateRoot v0.2.17 release](https://github.com/CognizTech/stateroot/releases/tag/v0.2.17). This skill pins the exact bytes independently of the download. Refresh the tag and pins together when publishing a new bootstrap skill.

| Platform | Release asset | Expected SHA-256 |
| --- | --- | --- |
| Linux x64 | `stateroot-linux-x64` | `90e927f3c8db75e200ad05f936cd74b24977a05c964f9ed08c0adf52df223303` |
| Linux ARM64 | `stateroot-linux-arm64` | `ed2599b4ae2095a7a2648b631f0429d94fcfe8d813cfd4230de6990bde4e2209` |
| macOS Apple Silicon | `stateroot-macos-aarch64` | `58e7ed774f2dfc0278096672e9ede44d0183a8668e6076f2efdb3009113146c7` |
| Windows x64 | `StateRootSetup-x64.msi` | `cb26ede2247165430cf3db1bba751738768ae8fd766d0317c883a7eb52eee37f` |

## Linux and macOS

Set `asset` and `expected` from the matching row and run the following as one shell block. Linux requires glibc 2.17 or newer.

```sh
(
  set -eu
  asset='<platform asset from the table>'
  expected='<matching SHA-256 from the table>'
  staging=$(mktemp -d)
  file="$staging/$asset"
  curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
    --output "$file" "https://github.com/CognizTech/stateroot/releases/download/v0.2.17/$asset"
  if command -v sha256sum >/dev/null 2>&1; then
    digest=$(sha256sum "$file")
  else
    digest=$(shasum -a 256 "$file")
  fi
  if [ "${digest%% *}" != "$expected" ]; then
    printf '%s\n' 'StateRoot checksum mismatch. Installation stopped.' >&2
    exit 1
  fi
  mkdir -p "$HOME/.local/bin"
  install -m 0755 "$file" "$HOME/.local/bin/stateroot"
)
```

Add `~/.local/bin` to `PATH` if your shell cannot find the installed binary.

## Windows x64

```powershell
$ErrorActionPreference = 'Stop'
$staging = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $staging | Out-Null
$file = Join-Path $staging 'StateRootSetup-x64.msi'
Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/CognizTech/stateroot/releases/download/v0.2.17/StateRootSetup-x64.msi' -OutFile $file
$expected = 'cb26ede2247165430cf3db1bba751738768ae8fd766d0317c883a7eb52eee37f'
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash -ine $expected) {
    throw 'StateRoot checksum mismatch. Installation stopped.'
}
$installer = Start-Process -FilePath msiexec.exe -ArgumentList "/i `"$file`"" -PassThru -Wait
if ($installer.ExitCode -ne 0 -and $installer.ExitCode -ne 3010) {
    throw "StateRoot installer exited with code $($installer.ExitCode)."
}
```

Open a new terminal to pick up the installed binary.

## Intel Mac

Check out the pinned [source commit](https://github.com/CognizTech/stateroot/commit/74c677e463055bc8e3afce3f8ac8de370f6d57dd) in a separate directory. Check that `git rev-parse HEAD` returns that commit, then run `cargo build --release --locked -p stateroot-cli`. This path requires Git, the release's Rust toolchain, and a C toolchain. Install the resulting `target/release/stateroot` into `~/.local/bin`.

## Verify and setup

Run `stateroot --version` and `stateroot doctor`, then continue with the setup steps in [SKILL.md](../SKILL.md). Use the built-in StateRoot skill for subsequent updates and the [installation guide](https://stateroot.dev/docs/getting-started/installation#uninstall) for removal.
