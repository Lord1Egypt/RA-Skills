# Auto-repair watchdog (GitHub package only)

> **This directory is not part of the ClawHub artifact.** The ClawHub package ships the
> portable core (`SKILL.md`, docs, `scripts/`, `sponsors/`). The watchdog below is a
> Windows-only convenience that lives in the GitHub repository.

## The problem it solves

`npm i -g openclaw@<version>` replaces the whole `dist/control-ui/` directory. That deletes
both the injected `<script>` tag in `index.html` and the enhancement asset in `assets/`, so
the two-column model picker silently disappears after every OpenClaw upgrade. The core
installer is idempotent, but somebody has to run it again.

`pcl-watchdog.ps1` closes that gap: it checks whether the injection still matches the
packaged script (filename **and** content fingerprint) and re-runs the installer only when
something is missing or stale. Registered as a scheduled task it repairs an upgrade within
minutes, and the browser side (the enhancement's own self-update watchdog) then reloads the
open tab automatically — no manual step at all.

## Usage

```powershell
# report only; exit 0 = healthy, 10 = needs repair, 1 = error
powershell -ExecutionPolicy Bypass -File platform\pcl-watchdog.ps1 -Check

# check and repair if needed
powershell -ExecutionPolicy Bypass -File platform\pcl-watchdog.ps1 -Repair

# register the scheduled task (default: every 15 minutes)
powershell -ExecutionPolicy Bypass -File platform\pcl-watchdog.ps1 -Install
powershell -ExecutionPolicy Bypass -File platform\pcl-watchdog.ps1 -Install -IntervalMinutes 30

# inspect / remove
powershell -ExecutionPolicy Bypass -File platform\pcl-watchdog.ps1 -Status
powershell -ExecutionPolicy Bypass -File platform\pcl-watchdog.ps1 -Uninstall
```

| Item | Value |
|------|-------|
| Scheduled task name | `BigLobster-PclModelPickerRepair` |
| Launcher | `conhost.exe --headless` wrapping `powershell.exe` (Windows 11+) — no console window, no VBScript dependency |
| Default cadence | every 15 minutes (first run ~2 minutes after registration) |
| Log | `%USERPROFILE%\.openclaw\logs\pcl-model-picker-watchdog.log` (last 200 lines kept) |
| Exit codes | `0` healthy · `10` repaired / needs repair · `1` error |

### Why `conhost.exe --headless` instead of `powershell.exe` directly

A scheduled task that runs `powershell.exe` directly makes Task Scheduler allocate a
console window in the interactive session, which can flash on screen every cycle —
even with `-WindowStyle Hidden`, because the console exists before PowerShell can hide
it. `conhost.exe --headless` (Windows 11+) creates a headless console host instead, so no
window ever appears and there is **no VBScript dependency** (v1.5.1 and older registered a
`pcl-run-hidden.vbs` + `wscript.exe` wrapper; that file is **no longer shipped** since v1.5.2).
`-Install` registers that launcher automatically, passing an **8.3 short script path** so a
repo path with non-ASCII characters survives the `schtasks` encoding conversions (the bug
fixed in v1.6.0).

> If the task was first registered from an **elevated** shell, its ACL only grants write
> access to Administrators. Re-register it from an elevated PowerShell (one time):
>
> ```powershell
> powershell -ExecutionPolicy Bypass -File platform\pcl-watchdog.ps1 -Install
> ```

## What it touches

Only the same two paths as the core installer — it never edits OpenClaw's packaged code:

1. `<control-ui>\index.html` (one `<script>` line, via `scripts\pcl-patch.ps1`)
2. `<control-ui>\assets\pcl-model-picker.v*.js`

When everything already matches, it writes nothing (read-only check, no installer run).

## Security notes

**Risk you accept with `-Install`**: the task is unattended and
re-runs `scripts\pcl-patch.ps1` every 15 minutes with `-ExecutionPolicy Bypass`, injecting
JavaScript into the local Control UI. That is a supply-chain surface: a **tampered local
repository copy** could inject arbitrary JS into your Control UI automatically.

- **Fail-closed integrity check**: before every repair the watchdog verifies the SHA-256 of
  `scripts/pcl-patch.ps1` and the injected JS asset against pinned values inside
  `pcl-watchdog.ps1`, cross-checked with the repository `checksums.txt`. Any mismatch or
  unknown build aborts the repair **without touching the Control UI** and writes an alert to
  `%USERPROFILE%\.openclaw\logs\pcl-model-picker-watchdog.alert.log` (`-Status` shows it).
- **What the check cannot do**: it cannot prove `pcl-watchdog.ps1` itself is untampered —
  whoever can rewrite the script can rewrite the pins. The root of trust is this repository
  (the published `checksums.txt` / git history). If you suspect tampering, remove the task
  first, then re-clone and compare checksums.
- **Release checklist**: a new `scripts/` build must update the `$pinnedSha256` table in
  `pcl-watchdog.ps1` **and** recompute `checksums.txt`; otherwise the watchdog (by design)
  refuses to inject the new build.

**Uninstall**:

```powershell
powershell -ExecutionPolicy Bypass -File platform\pcl-watchdog.ps1 -Uninstall   # remove the scheduled task
schtasks /query /tn BigLobster-PclModelPickerRepair                             # confirm it is gone
powershell -ExecutionPolicy Bypass -File scripts\pcl-patch.ps1 -Remove          # remove the injected tag + assets
```

## Summary

**Problem**: `npm i -g openclaw@<new version>` replaces the whole `dist/control-ui/`; the injected tag and the enhancement script are deleted together,
so the model picker silently reverts to stock.

**Approach**: this watchdog compares the injected tag in `index.html` with the packaged script (filename + content fingerprint) and only re-runs the
installer when something is missing or stale. Once registered as a scheduled task, upgrades are repaired within minutes and the browser side
auto-reloads the page — no manual steps.

**Common commands**: `-Check` report only (0=healthy / 10=needs repair), `-Repair` check and fix, `-Install` register the scheduled task
(default every 15 minutes), `-Uninstall` remove the task, `-Status` inspect the task and recent logs.

**No console flash**: `-Install` registers a `conhost.exe --headless` wrapper around `powershell.exe`
(Windows 11+, no console window, no VBScript dependency; the old `pcl-run-hidden.vbs` has not shipped since v1.5.2),
avoiding a black console flash every 15 minutes when Task Scheduler starts `powershell.exe` directly. The script path is
resolved to an 8.3 short path (pure ASCII) first, so repo paths with non-ASCII characters are no longer broken by `schtasks` encoding.
If an old task was registered differently, re-run `-Install` once from an elevated PowerShell to overwrite it.

**Touches only two files**: one injected tag line in `index.html` + the enhancement script under `assets/`; zero writes when everything is healthy.
