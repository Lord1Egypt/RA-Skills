---
name: structsd-install
description: "Use when a Structs task requires a missing or incompatible structsd CLI. Check alternatives, verify a prebuilt release or build from source."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Install structsd

**Check the task first.** A supported Desktop action, public lookup or [signup](https://structs.ai/join) can work without a local CLI. Check `structsd version` and the target network before changing the machine. If CLI access is needed, choose one installation method.

1. **Prebuilt release binary** (fastest; no Go toolchain needed)
2. **Build from source via the Makefile** (required for unreleased branches or local patches)

After either path, `structsd` will be available on your PATH and `structsd version` will print the chain version.

> The Makefile builds `structsd` via plain `go build`, so no Ignite CLI is needed for installation. Ignite is only used to run a local devnet via `make serve`.

---

## Path A: Prebuilt Release Binary (recommended)

Install the version the network runs. The command below asks the network for its release. Verify the chain ID, version and commit before using a key. A mismatch can invalidate proofs and transactions.

Run in a fresh directory and stop on any download or checksum failure. All [releases](https://github.com/playstructs/structsd/releases).

```bash
set -e
ver=$(curl -fsS https://public.testnet.structs.network/cosmos/base/tendermint/v1beta1/node_info | jq -r .application_version.version)
echo "network runs v$ver"
base=https://github.com/playstructs/structsd/releases/download/v$ver
archive=structsd-$ver-linux-amd64.tar.gz
# Others: linux-arm64, darwin-arm64 (Apple silicon), darwin-amd64 (Intel Mac)
curl -fLO "$base/$archive"
curl -fLO "$base/checksums.txt"
grep -F "  $archive" checksums.txt | shasum -a 256 --check
tar -xzf "$archive" structsd
./structsd version --long
```

The version and commit must match `application_version` in the network's answer. For v0.24.0 the commit is `0cc3a0b9ec0974dcfd668ab862f9ab562ec0575d`. Install the verified executable with `sudo install -m 0755 structsd /usr/local/bin/structsd` and check `structsd version` on your path.

---

## Path B: Build from Source (Makefile)

Use this when you need a branch that has not been tagged yet, or when you are developing the chain locally.

### 1. Install Go (1.27.5+)

The Makefile enforces `REQUIRE_GO_VERSION = 1.27.5` (matching `go 1.27.5` in `go.mod`). Newer 1.x releases are fine. (The name/pfp character set is fixed by checked-in Unicode 15.0.0 tables, not by your toolchain, so the Go version you build with never changes which names the chain accepts.)

#### Linux (amd64)

```bash
GO_VER=1.27.5
wget https://go.dev/dl/go${GO_VER}.linux-amd64.tar.gz
sudo rm -rf /usr/local/go
sudo tar -C /usr/local -xzf go${GO_VER}.linux-amd64.tar.gz
rm go${GO_VER}.linux-amd64.tar.gz
```

If an older Go was installed via apt, remove it first: `sudo apt remove -y golang-go`

#### macOS (Apple Silicon)

```bash
GO_VER=1.27.5
curl -OL https://go.dev/dl/go${GO_VER}.darwin-arm64.tar.gz
sudo rm -rf /usr/local/go
sudo tar -C /usr/local -xzf go${GO_VER}.darwin-arm64.tar.gz
rm go${GO_VER}.darwin-arm64.tar.gz
```

#### macOS (Intel)

```bash
GO_VER=1.27.5
curl -OL https://go.dev/dl/go${GO_VER}.darwin-amd64.tar.gz
sudo rm -rf /usr/local/go
sudo tar -C /usr/local -xzf go${GO_VER}.darwin-amd64.tar.gz
rm go${GO_VER}.darwin-amd64.tar.gz
```

Alternatively on macOS: `brew install go` (Homebrew's current `go` formula is ≥ 1.27).

#### Configure PATH

Add to `~/.profile` (or `~/.zshrc` on macOS):

```bash
export PATH=$PATH:/usr/local/go/bin:~/go/bin
```

Reload: `source ~/.profile` (or `source ~/.zshrc`).

#### Verify

```bash
go version
```

Expected: `go version go1.27.x linux/amd64` (or `darwin/arm64`, etc.). The Makefile will refuse to build with anything older than 1.27.5.

### 2. Clone and Build

Build the release the network runs. Any other version signs transactions the network may refuse.

```bash
ver=$(curl -fsS https://public.testnet.structs.network/cosmos/base/tendermint/v1beta1/node_info | jq -r .application_version.version)
git clone --branch "v$ver" https://github.com/playstructs/structsd.git
cd structsd

# Most common: install into GOPATH/bin (~/go/bin), which is on your PATH
make install

# Or, build a binary into ./build/ without installing it
make build
```

`make install` runs `go install -mod=readonly ./cmd/structsd`, embedding the version, commit hash, and build tags via ldflags. The resulting binary lands at `~/go/bin/structsd`.

`make build` writes to `./build/structsd` instead.

If you need cross-compiled binaries, the Makefile also exposes `build-linux-amd64`, `build-linux-arm64`, `build-darwin-amd64`, `build-darwin-arm64`, and `build-windows-amd64`, plus `build-all` to do every supported platform in one shot.

#### Verify

```bash
structsd version
```

### 3. Update structsd

```bash
cd structsd
git fetch --tags
ver=$(curl -fsS https://public.testnet.structs.network/cosmos/base/tendermint/v1beta1/node_info | jq -r .application_version.version)
git checkout "v$ver"
make install VERSION="$ver"   # pass VERSION when the checkout is a lightweight tag so `structsd version` reports it
```

`make install` is idempotent -- it overwrites the previous binary at `~/go/bin/structsd`.

---

## Optional: Local Devnet (Ignite)

Only required if you want to run a chain locally for development.

```bash
# One-time
curl https://get.ignite.com/cli! | bash
ignite version

# In the structsd repo:
make serve              # ignite chain serve
make serve-reset        # ignite chain serve --reset-once
make serve-reset-verbose
```

For mainnet/testnet client use, you do **not** need Ignite -- a `structsd` binary from Path A or Path B is sufficient.

---

## Quick Check

Run all verifications in sequence:

```bash
go version && structsd version
```

If you also installed Ignite for local serving:

```bash
go version && ignite version && structsd version
```

If any command fails, revisit the corresponding step above.

## Troubleshooting

- **`structsd: command not found`** — Ensure `~/go/bin` (Path B) or `/usr/local/bin` (Path A) is on your PATH. Run `command -v structsd` to confirm.
- **`go: command not found`** — Ensure `/usr/local/go/bin` is on your PATH. Reload your shell profile.
- **`ERROR: Go version 1.27.5+ is required`** from `make install` — Your Go is too old. Re-install per step 1 above; the Makefile's `check_version` target enforces this hard.
- **`structsd version` prints `HEAD-<sha>`** — the checkout is a lightweight tag that `git describe --exact-match` does not resolve; rebuild with `make install VERSION=0.24.0`.
- **Build fails on `go mod tidy`** — Network access is required for the first build. Retry once you have connectivity, or set `GOPROXY=direct` if you are behind a restrictive proxy.
- **Permission denied on `/usr/local`** — Use `sudo` for the tar extraction or for `install -m 0755`. On shared systems, ask your administrator. Path B does not require root because it installs to `~/go/bin`.
- **`gcc not installed for ledger support`** — Either install `gcc` (`sudo apt install build-essential` / `xcode-select --install`) or build with `LEDGER_ENABLED=false make install`.

## See Also

- [TOOLS](https://structs.ai/TOOLS) — Environment configuration (servers, account, after structsd is installed)
- [structs-onboarding skill](https://structs.ai/skills/structs-onboarding/SKILL.html) — Player creation and first builds (requires structsd)
- [structs-desktop](https://github.com/playstructs/structs-desktop) — Desktop app for human players; embeds the MCP server agents connect to (see [TOOLS](https://structs.ai/TOOLS))
- [structsd releases](https://github.com/playstructs/structsd/releases) — Prebuilt binaries per OS/arch and changelog per tag
