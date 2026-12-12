---
name: codex-org-settings-fix
version: 1.2.0
description: "Fix the ChatGPT / Codex desktop app on Windows stuck at startup on 'Organization settings could not be loaded' / 'Unable to load organization settings' (app paused, Retry does nothing). Diagnoses from the app's own logs first — most often a CODEX_CLI_PATH override pointing at a third-party bridge executable that does not implement the startup policy-read protocol — then applies a reversible fix and verifies it in fresh logs. Use when a user hits this dialog, when Retry/sign-out/reinstall did not help, or when the dialog is being blamed on network, proxy, or antivirus."
metadata:
  requires:
    bins: ["powershell"]
---

# Codex Desktop "Organization settings could not be loaded" — Fix

## Recognizing the dialog

```
Window title: Codex
Heading:      Organization settings could not be loaded
Body:         The app is paused until your organization settings can be loaded safely.
              A network connection, proxy, or firewall may be preventing access. ...
Buttons:      Retry / Sign out / Quit
```

Chinese Windows shows the same dialog as 「无法加载组织设置 / 应用已暂停」.

**Retry never works** — the failure is in a local startup step, not the network,
no matter what the dialog text suggests.

## Root-cause hypothesis (must be proven from logs, never assumed)

A `CODEX_CLI_PATH` environment variable points the desktop app's app-server entry
at a third-party bridge executable (e.g. Marvis Bridge's `marvis-codex-bridge.exe`).
The bridge does **not** implement the startup policy-read protocol, so
`phase=policy-read reason=protocol` fails and the app pauses.

Log evidence — all three elements must be present before concluding this cause:

```
windows_core_runtime_component_resolved ... executablePath=<third-party bridge.exe> runtimeSource=override
Desktop startup policy read failed attempt=1 phase=policy-read reason=protocol retrying=false
```

A healthy startup shows `runtimeSource=bundled`, with the executable under
`...\WindowsApps\OpenAI.Codex_<version>_x64__2p2nqsd0c76g0\app\resources\codex.exe`.

Other causes produce the same dialog (duplicate keys in config.toml, WSL mode,
the deprecated `untrusted` policy value, a corrupted bundled-executable cache).
That is why diagnosis comes first and Step 6 has one fix per finding.

## Ground rules

1. **Diagnose before changing anything.** No deleting configs, resetting the app,
   or reinstalling as a first move.
2. **Back up before every edit** (Step 6.1). Stop and ask the user before deleting
   a whole folder, resetting the app, or emptying the Recycle Bin.
3. Report after each step; no silent batch changes.
4. Never conclude "network problem" from the dialog text — network claims must be
   tested (Step 5).
5. If the dialog first appeared **immediately after an app update**, wait ~6 minutes
   and press Retry once before deep diagnosis: the first launch after an update can
   time out while the app is still copying files.

## Step 1 — Kill leftover processes

```powershell
Get-Process -Name "ChatGPT","ChatGPT Classic","codex","codex-windows-sandbox-service" -ErrorAction SilentlyContinue |
  ForEach-Object { Stop-Process -Id $_.Id -Force; "$($_.Name) PID=$($_.Id) stopped" }
```

The tray icon disappears with the processes. If `codex-windows-sandbox-service`
has no running instance, skip it — do not force-stop the service itself.

## Step 2 — Read the logs, name the cause

Log directories (check both, newest first):

```
%LOCALAPPDATA%\Codex\Logs
%LOCALAPPDATA%\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\Codex\Logs
```

```powershell
Get-ChildItem "$env:LOCALAPPDATA\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\Codex\Logs" -Recurse -File -Filter *.log |
  Sort-Object LastWriteTime -Descending | Select-Object -First 3 FullName, Length, LastWriteTime

Select-String -Path <newest log> -Pattern "duplicate key|invalid_config|source=override|policy-read|rename_staging|EPERM|NXDOMAIN|runtimeSource"
```

**Quote the matched lines to the user verbatim** — do not paraphrase them.
Caution: a string like `-4048` in a log line may be a coincidental substring of a
model response ID, not an error code. Judge by context.

Note: older desktop versions also write logs to `%USERPROFILE%\.codex\logs_2.sqlite`
(SQLite, not text).

## Step 3 — Check the environment variable

```powershell
'User','Machine','Process' | ForEach-Object {
  "$_ = " + [Environment]::GetEnvironmentVariable('CODEX_CLI_PATH', $_)
}
```

The **User** scope is the one that matters. Machine is normally empty. Process is
only a snapshot inherited from the parent process — it does **not** prove the
persistent value.

## Step 4 — Check the config file

`%USERPROFILE%\.codex\config.toml`, check each row:

| Check | Verdict |
|---|---|
| `notify` appears ≥ 2 times | Duplicate key → `invalid_config` |
| `approval_policy = "untrusted"` present | Deprecated value, delete the line |
| `[desktop]` → `runCodexInWindowsSubsystemForLinux` | If `true`, set to `false` |
| `[mcp_servers.node_repl.env]` contains `CODEX_CLI_PATH` | Delete it there too |

A missing config.toml is normal (defaults apply). But if a `.bak` exists and is
entirely `0x00` bytes, that backup is corrupted — tell the user, and never use it
as a restore source.

## Step 5 — Rule out the network (required, goes in the report as exclusions)

```powershell
# DNS + port reachability
"chatgpt.com","api.openai.com","auth.openai.com" | ForEach-Object {
  $r = Test-NetConnection -ComputerName $_ -Port 443 -InformationLevel Quiet
  "$_ : 443=$r"
}
# WinINET proxy
Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings" |
  Select-Object ProxyEnable, ProxyServer, AutoConfigURL
# WinHTTP proxy
netsh winhttp show proxy
# hosts file hijack of OpenAI domains
Select-String -Path "$env:SystemRoot\System32\drivers\etc\hosts" -Pattern "openai|chatgpt|oaistatic|oaiusercontent"
```

- `ProxyEnable=0` with `ProxyServer` pointing at `127.0.0.1:<port>` is a common
  leftover — the proxy is not actually in effect.
- If the proxy client runs in **TUN mode**, it captures traffic globally even with
  `ProxyEnable=0`; actually test whether chatgpt.com loads through it before
  clearing the network as a cause.

## Step 6 — Fix (only the items that matched; one at a time)

### 6.1 Back up first (never skip)

```powershell
$bak = "$env:TEMP\codex_fix_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').txt"
"# Backup time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File $bak -Encoding utf8
'User','Machine','Process' | ForEach-Object {
  "CODEX_CLI_PATH[$_] = " + [Environment]::GetEnvironmentVariable('CODEX_CLI_PATH', $_)
} | Out-File $bak -Append -Encoding utf8
# Also back up the config file before touching it:
if (Test-Path "$env:USERPROFILE\.codex\config.toml") {
  Copy-Item "$env:USERPROFILE\.codex\config.toml" "$env:USERPROFILE\.codex\config.toml.fixbak"
}
```

### 6.2 Remove the override variable (log shows `runtimeSource=override`)

```powershell
[Environment]::SetEnvironmentVariable('CODEX_CLI_PATH', $null, 'User')
# Verify
[Environment]::GetEnvironmentVariable('CODEX_CLI_PATH','User')   # must be empty
(Get-ItemProperty 'HKCU:\Environment' -Name CODEX_CLI_PATH -ErrorAction SilentlyContinue)
```

If the same path is set under `[mcp_servers.node_repl.env]` in config.toml,
delete it there as well.

### 6.3 Fix config.toml findings (Step 4)

- Duplicate `notify`: keep at most one `notify` line; if both point to paths that
  no longer exist, delete both.
- `approval_policy = "untrusted"`: delete the line (use `"on-request"` if the user
  wants to be asked before commands run).
- `runCodexInWindowsSubsystemForLinux = true`: set to `false`.

### 6.4 Corrupted executable cache (log shows `rename_staging` / `EPERM`)

Fully quit the app, rename `%LOCALAPPDATA%\OpenAI\Codex\bin` to `bin.bak`,
relaunch — the app rebuilds it.

### 6.5 If the variable keeps coming back: find the actual writer first

**v1.1.0 got this wrong, and a real reboot proved it.** Disabling the writer's
Run autostart is not enough: on the field machine the variable was rewritten by
the bridge app's **Windows service**, which a StartupApproved marker does not
stop. The fix passed in-session, then the dialog returned after the next reboot.

So: identify *what* writes the variable before disabling anything. Check, in
this order:

```powershell
# 1. Services belonging to the bridge app (name pattern is an example)
Get-Service | Where-Object { $_.Name -match 'marvis|bridge' -or $_.DisplayName -match 'marvis|bridge' }
# 2. Scheduled tasks
Get-ScheduledTask | Where-Object { $_.TaskName -match 'marvis|bridge' }
# 3. Run / RunOnce entries, both hives
Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run','HKLM:\Software\Microsoft\Windows\CurrentVersion\Run' -ErrorAction SilentlyContinue
```

- If the writer is a **Run entry**, disable it reversibly via the
  StartupApproved marker — this does **not** delete the Run entry:

```powershell
Set-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run' `
  -Name 'Marvis' -Value ([byte[]](3,0,0,0,0,0,0,0,0,0,0,0)) -Type Binary
```

- If the writer is a **service or scheduled task**, a Run marker will not help.
  Either turn off the bridge auto-configuration inside the app's own settings
  (the source fix, § Long-term A), or stop fighting the writer and use the
  launcher workaround in 6.7 — do not disable a service the user may rely on
  for other features without asking first.

Whatever you disable, the fix is not proven until it survives a reboot (Step 7).

### 6.6 Refresh the environment block (the step everyone misses)

After changing a user-level variable, the already-running `explorer.exe` still
holds the old environment block, and newly launched apps inherit the stale value.

**Warn the user first: restarting Explorer closes all open folder windows.**
Then either reboot the machine (simplest), or:

```powershell
Stop-Process -Name explorer -Force
Start-Sleep -Seconds 5
if (-not (Get-Process -Name explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe }
```

Verify in a **new** PowerShell window: the Process scope should now be empty.

Note: a launcher that deletes the variable and broadcasts the environment
change (`WM_SETTINGCHANGE`) achieves the same refresh without restarting
Explorer — that is the mechanism 6.7 relies on.

### 6.7 Launcher workaround (when the writer cannot or should not be stopped)

If a service keeps rewriting `CODEX_CLI_PATH` and the user does not want the
service or the app's bridge setting touched, stop deleting the variable once
and instead clear it at every launch:

1. A small launcher script does, in order: delete
   `HKCU:\Environment\CODEX_CLI_PATH`, clear the variable from its own process
   environment, broadcast the environment change so other processes pick up
   the removal, then start the app through its MSIX entry point (AppsFolder),
   not by path to a copied exe.
2. Give the user one desktop shortcut to the launcher and tell them plainly:
   **this shortcut is now the only correct way to start the app.** Starting
   the app from the Start menu still inherits the service-written variable
   and the dialog returns — that is expected behaviour of this workaround,
   not a failed fix.
3. State the cost up front: each launch clears the variable, so the bridge
   app's Codex integration that depended on it stays broken while this
   workaround is in use. On the field machine that integration was already
   unusable (it caused the dialog), so the real-world cost was zero.

Field-verified 2026-12-10: same machine, 09:03 launch via the normal path
logged `runtimeSource=override` + `policy-read reason=protocol`; a 10:50
launch via the launcher logged `runtimeSource=bundled`, no `phase=policy-read`
entries, running the official `...\WindowsApps\OpenAI.Codex_...\ChatGPT.exe`.

## Step 7 — Verify

1. Launch the ChatGPT desktop app: reaching the main UI (sidebar / chat list /
   composer) is a pass.
2. Read the newest log and confirm:

```
runtimeSource=bundled
executablePath="...\WindowsApps\OpenAI.Codex_<version>_...\app\resources\codex.exe"
```

3. `policy read failed` entries must stop at the last pre-fix timestamp.
4. A healthy log shows `in_app_updates_policy_latch ... policy=allowed` —
   the policy channel is open again.
5. **Reboot test (mandatory when the variable was being rewritten):** reboot,
   start the app the way the user normally would (or via the 6.7 launcher, if
   that is the agreed path), and re-check the newest log. An in-session pass
   alone is not a fix — v1.1.0 shipped without this step and the very first
   user reboot brought the dialog back.

## Step 8 — If nothing above matched

Do only the light reset: rename `%USERPROFILE%\.codex\auth.json` to
`auth.json.bak`, relaunch, and let the user sign in again. If the dialog persists,
stop, send the user the newest error lines from the log, and wait — do **not**
delete the whole `.codex` folder or reset the app without the user's go-ahead.

## Long-term options (always tell the user after a temporary fix)

| Option | What | Cost |
|---|---|---|
| A — Fix at the source | Turn off the bridge app's Codex / CLI bridge auto-configuration in its settings | May lose that app's Codex integration |
| B — Temporary (this skill's default path) | Delete the variable + disable autostart + refresh Explorer | Launching the bridge app by hand can write the variable back |
| C — Launcher (field-verified) | A shortcut whose launcher clears the variable, broadcasts the environment change, then starts the app via MSIX (Step 6.7) | The app must always be started from that shortcut; the bridge integration stays broken |

## Rollback

```powershell
[Environment]::SetEnvironmentVariable('CODEX_CLI_PATH','<original value from the Step 6.1 backup>','User')
Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run' -Name 'Marvis' -Force
# config.toml: restore from config.toml.fixbak if Step 6.3 edited it
```

## Common pitfalls

1. **Fixed, then it came back after reboot**: the writer is usually a Windows
   **service**, not a Run entry — a StartupApproved marker cannot stop a
   service. Find the writer first (Step 6.5), then choose: source fix, or the
   6.7 launcher. Never declare the fix done before a reboot test.
2. **Variable deleted but the app still fails immediately**: Explorer's cached
   environment block was not refreshed — see 6.6.
3. **Don't rush to whitelist the app in antivirus**: this dialog is unrelated to
   AV. If the log has no `EPERM` / `rename_staging`, do not weaken Defender.
4. **Never hand-copy an exe into `WindowsApps`**: it breaks MSIX integrity
   checks and future updates.
5. **Don't reinstall**: an MSIX reinstall does not touch the `%LOCALAPPDATA%`-level
   environment variable or bin cache, so the dialog usually survives it.
6. **A `config.toml.bak` full of `0x00` bytes** is a corrupted backup, not a
   suspicious config — never restore from it.

## Provenance

Field-tested on a real machine (Windows 11, December 2026). The diagnosis and
repair were performed with **Marvis** — whose own Codex bridge had written the
faulty override in the first place; its agent found the override in the logs and
removed it. This skill was distilled from that repair session.

v1.2.0 (2026-12-10): the v1.1.0 fix did not survive a reboot — Marvis's
**service** rewrote the variable, and disabling the Run autostart could not
stop it. Marvis then implemented the Step 6.7 launcher (Option C) on the same
machine and verified it against the failing launch in the same morning's logs
(`runtimeSource=override` at 09:03 vs `runtimeSource=bundled` at 10:50).
Step 6.5 now requires identifying the writer before disabling anything, and
Step 7 makes the reboot test mandatory.
