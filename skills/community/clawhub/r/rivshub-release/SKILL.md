---
name: rivshub-release
description: Upgrade or downgrade a remote Enrigin (ECU) Debian/Ubuntu machine to a specified RivsHub release version — the rivs-sdk all-in-one container image and/or the rivs-driver ECU driver. Also stages an offline bundle on an internet-connected machine (fetch) and installs it on a machine with no network (import), so customers do not need the website or an account. Use when asked to install, upgrade, downgrade, roll back, verify, download, or offline-install the Enrigin SDK/driver on a machine reachable by IP. The skill discovers the machine environment, installs the rivshub CLI if missing, registers automatically by detecting the accelerator (no customer account needed), resolves the requested release against the published version catalog, applies it (including downgrades), and verifies the result end to end.
license: MIT
---

# RivsHub release upgrade / downgrade

Operate on a **target machine** over SSH. The skill runs on the controller machine and
drives `rivshub` on the target. Nothing is installed on the controller.

## What "release version" means here

| Component | What it actually is | Restart | Needs sudo |
|---|---|---|---|
| `rivs-sdk` (default) | `all_in_one_*` docker image, 23–30 GB | none | no |
| `rivs-driver` | ECU kernel driver + `erml`/`ersmi` debs | catalog-dependent (1.0.6.0 reloads in place) | yes |

`rivs-sdk` versions look like `1.0.6.0-v1`, `1.0.5.2-v1`, `1.0.5.1-v1`. The published
catalog is fetched by `rivshub update check`; registration is automatic when an Enrigin
accelerator (PCI vendor `1fbd`) is present — **no account, no activation code**.

Public entry point: <https://rivshub.enrigin.com.cn/download> (`install.sh`, desktop/cli deb+rpm).

## Prerequisites

- Controller: `python3`, `ssh` and, for password auth, `sshpass` (not needed with
  `--host local`).
- Target: Linux with a Debian-family userland (`dpkg` + `apt-get`; Ubuntu/Debian/UOS/Kylin
  are accepted, others proceed with a warning), x86_64 or aarch64, an Enrigin accelerator,
  `curl`, `sudo` (if not root), `docker` (for `rivs-sdk`; the user must be in the `docker` group).
- Online modes need `https://rivshub.enrigin.com.cn` from the target (or from the
  staging machine for `fetch`). `import` needs no network and no accelerator.

Pass the SSH password through `RIVSHUB_SSH_PASSWORD` (preferred) or `--password-file`.
Use `--identity` when key auth works. For drivers, the install step needs **sudo**
(rivshub itself escalates when it runs the driver package installer). Provide the
sudo password (`--sudo-password`/`RIVSHUB_SUDO_PASSWORD`) unless sudo is passwordless
or the user is root; if none is supplied and the skill is run in a terminal, it
**prompts for the password on the controlling TTY**. In a non-interactive run
(agent/captured output) it stops before applying and asks for the env var rather than
letting sudo hang on its prompt.

## Workflow

Resolve `SKILL_DIR` to this directory (normally `~/.claude/skills/rivshub-release`).

### 1. Discover + plan (read-only)

```bash
python3 "$SKILL_DIR/scripts/rivshub_release.py" \
  --host 192.0.2.10 --user ubuntu \
  --component rivs-sdk --version 1.0.5.2-v1 \
  --mode plan
```

This prints: OS/arch/kernel, accelerator count, rivshub/docker presence, current
versions, whether the target version is installable here (compat/blockers/requires),
the download size, free disk, and the exact action. It installs the CLI only if it is
missing (still read-only w.r.t. the release). Show the plan to the user.

Omit `--version` to install the **newest published version that this machine can
actually install** (no `blockers`). The skill computes this from the live version
list at run time, so a newly published release becomes the default without a code
change. If a newer release is blocked here (for example SDK 1.0.6.0 needs
`rivs-driver >= 1.0.6.0`), the plan warns and uses the newest installable one; pass
`--version` explicitly to see the blocker as an error instead. Do not rely on the
catalog's `recommended` flag: it can lag behind and select an older release.

### 2. Apply

```bash
python3 "$SKILL_DIR/scripts/rivshub_release.py" \
  --host 192.0.2.10 --user ubuntu \
  --component rivs-sdk --version 1.0.5.2-v1 \
  --mode apply --yes
```

- Downgrade (`target < current`) is refused unless `--allow-downgrade` is given.
  Only pass it when the user explicitly asked to downgrade.
- The apply runs detached on the target (downloads survive SSH drops) and is polled.
  A 30 GB image can take tens of minutes.
- Driver apply additionally needs `--allow-reboot` (the skill never reboots by itself
  unless `--reboot` is passed) and, for running ModelHub instances, `--stop-workloads`.

### 3. Verify

```bash
python3 "$SKILL_DIR/scripts/rivshub_release.py" \
  --host 192.0.2.10 --user ubuntu \
  --component rivs-sdk --version 1.0.5.2-v1 \
  --mode verify
```

SDK verification checks the local docker image ID against the published `imageId`, then
runs a smoke container (`/opt/rivs/bin/rivsexec` present and responding). **The docker
image is the source of truth**: `rivshub update status` reports `current` as the newest
image present locally, so after a downgrade it still shows the newer version until that
image is removed. The applied version is confirmed from the job/history record plus the
image ID, not from `status.current`. Driver verification checks `rivshub update status`,
`ersmi -q -d DRIVER`, `modinfo enrigin`, and reports `awaiting-restart` until the
machine reboots.

`--mode all` chains discover → install CLI → check → plan → apply → verify.
Use `--json-out report.json` for a machine-readable report.

## Offline staging (target has no internet)

The build server needs network + an Enrigin card + docker. The target needs neither
network nor a card for import; it only needs docker and (for the CLI) root/sudo.

### Build the bundle (on a networked machine)

```bash
python3 "$SKILL_DIR/scripts/rivshub_release.py" \
  --host 192.0.2.10 --user ubuntu \
  --component rivs-sdk --version 1.0.5.2-v1 \
  --mode fetch --output ./offline
```

Or, when the skill runs on the same machine, `--host local` (no SSH at all).

The output directory ends up with:

| File | Purpose |
|---|---|
| `rivshub-update-<comp>-<version>-<arch>.tar` | the bundle: signed catalog + extracted `docker save` tree (+ CLI deb in `installer/`) |
| `...tar.sha256` | integrity check for the copy |
| `README.txt` | manual commands, in case the skill is not used on the target |
| `RivsHub-CLI_<ver>_<arch>.deb` | CLI installer for a machine that does not have rivshub |

Image bundles are stored as a plain `.tar` on purpose: docker layers are already
compressed, so gzip would only burn ~25 minutes for well under 1%. `--compress`
forces gzip if a customer insists.

If the image is already present locally it is reused; otherwise `rivshub update
download` pulls it (still needs the card for registry auth).

Copy the `.tar` (and `.deb`) to the target — USB, scp, whatever the site allows.
Verify with `sha256sum -c <bundle>.tar.sha256` after the copy.

### Install (on the offline target)

```bash
# bundle already copied to the target:
python3 "$SKILL_DIR/scripts/rivshub_release.py" \
  --host 192.0.2.20 --user ubuntu \
  --mode import --bundle-on-target /data/rivshub-update-rivs-sdk-1.0.5.2-v1-x86_64.tar \
  --yes --allow-downgrade

# or upload from this machine (progress is shown):
python3 "$SKILL_DIR/scripts/rivshub_release.py" \
  --host 192.0.2.20 --user ubuntu \
  --mode import --bundle ./offline/rivshub-update-rivs-sdk-1.0.5.2-v1-x86_64.tar \
  --yes --allow-downgrade
```

Import first installs `rivshub` from the bundle's CLI deb when it is missing (root or
sudo), runs `rivshub update import` (verifies the signed catalog, image ID, tags and
layers), then applies and verifies exactly like the online flow. Nothing contacts the
network. The bundle uploaded by `--bundle` is removed from `/tmp` afterwards unless
`--keep-bundle` is given. `--target-dir` changes the upload location.

`--mode import` without `--yes` stops after import and prints the apply command.

### Cardless staging

A machine with internet but no Enrigin card cannot pull the SDK image. It can still
download the public CLI (and optional desktop package):

```bash
python3 "$SKILL_DIR/scripts/rivshub_release.py" --host local \
  --mode installer --output ./offline [--with-desktop]
```

Copy the `.deb` files, install them with `dpkg -i`, and use a bundle built elsewhere
for the image.

## Progress output

Every mode prints numbered phases such as `[3/6] Downloading release` and a moving
detail line: pull size (`pulling ... 8.75 GiB`), layer counts, percent, `saving image`,
`packing the bundle`, `uploading ...`, `verifying and loading the bundle`,
`installing image into docker`, `apply running`, with elapsed time. In a TTY the line
is rewritten in place; when output is captured it is emitted as throttled plain lines.

## Safety rules

- **Never** run the whole `rivshub` command with `sudo`; it uses the user's
  `~/.config/RivsHub` state and only escalates for the package-install step.
  A driver apply therefore still needs a sudo password: supply it via
  `--sudo-password`/`RIVSHUB_SUDO_PASSWORD`, or let the skill prompt for it on
  the terminal. The password is only typed into sudo's TTY prompt — it is not put
  on a command line, written to disk, or included in the report.
- Show the plan before applying. Ask the user explicitly before a **downgrade**, a
  **driver update**, or anything that needs a **reboot**. Upgrades of `rivs-sdk` are
  non-disruptive to running containers and may proceed after the plan is shown.
- Do not stop customer containers/processes. For driver updates, only `--stop-workloads`
  (ModelHub instances) when the user agrees, and warn that other workloads holding
  `/dev/ecu*` will also need to be stopped.
- The skill refuses when: no accelerator, device revoked, no eligible version,
  blockers present, arch/OS unsupported, `requires` unsatisfied, or insufficient disk.

## Known quirks

- **Driver catalog now parses (server fix, 2026-12-10).** Until then the server sent a
  `downloads` array (`format: "run"`) at the version level, which CLI 1.0.2 rejects with
  `invalid version list: rivs-driver: bad downloads`, dropping the whole list (so
  `versions/download/apply` for the driver exited rc=2). The server now nests
  `install`/`artifacts`/`compat` under `component`, and the same CLI 1.0.2 lists and
  updates the driver normally. If `bad downloads` reappears it is a server schema
  regression: do not retry; install the driver from its `RivsDriver_<version>_deb_amd64.run`
  manually (see references) and report it.
- Driver version numbering differs from the catalog: catalog `1.0.6.0` installs driver
  `1.1.0.7` (an installed 1.1.0.7 is **not** ahead of 1.0.6.0), and catalog `1.0.5.2`
  ships `1.0.5.1`. Never compare `/sys/module/enrigin/version` with a catalog version.
- `rivs-sdk` current version is detected from the docker image, so a pre-existing
  image (e.g. copied from another machine) is recognized without download.
- **Downgrade installs the older image alongside the newest one.** The newer image is
  not removed (it may be in use by running containers), so `status.current` keeps
  reporting the newest local image. The applied version is in
  `status.components[].job` and `update history`. To make the older version the only
  one, remove the newer image explicitly after confirming nothing uses it.
- `apply` on an already-current version prints `[]` and exits 0 (idempotent).
- Keep at least ~1.1× the image size free on the **docker root** (`docker info`
  → `Docker Root Dir`), not necessarily `/`.
- After a driver update, behavior follows the catalog's `install.restart`. The 1.0.6.0
  catalog says `none`; the run installer unloads/reloads the module in place and
  replaces `erml`/`ersmi` (verified 1.1.0.7 ↔ 1.0.5.1, no reboot). If a catalog says
  `system`, the component stays `awaiting-restart`; run
  `rivshub update apply --component rivs-driver` once after rebooting.

## Troubleshooting

| Symptom | Action |
|---|---|
| `onlineAccess.eligible=false` | No Enrigin accelerator detected; online updates need a card. Offline: `rivshub update import <bundle.tar>` then apply. |
| `permission denied ... docker.sock` | Add the user to the `docker` group and re-login. |
| `rivs-driver has no version list` / `bad downloads` | Was a server schema bug, fixed 2026-12-10 (CLI 1.0.2 parses the driver list now). If it reappears, install the `.run` package manually (see references) and report the regression instead of retrying. |
| Download stalls | The detached job keeps running: check `/tmp/rivshub-apply.{log,err,rc}` on the target. |
| Port 22 refused after reboot | Wait for the host; do not retry in a tight loop. |
