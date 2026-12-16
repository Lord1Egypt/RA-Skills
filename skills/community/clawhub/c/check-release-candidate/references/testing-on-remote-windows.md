# Testing on a remote Windows machine

A remote shell on Windows is not a person at the desktop. Installers and windows need the interactive session, and a
few small traps make a check fail for reasons that have nothing to do with the app. What the installer must show to
pass: [windows-installers.md](windows-installers.md). Everything here is
Windows-only: skip it for other platforms.

Status of each claim below: **documented** means Microsoft's documentation says it; **observed** means it was seen to
work or fail on a real machine and has not been confirmed in public documentation. Re-check observed items on your
setup.

## Access first

Find which machine and account the project gave you for this (its instructions, Project facts if it has them). If none
is named, ask once and write the answer down there. Use only that test account, keep the machine's other accounts off
limits, and do not change another machine because an example here does. Install per-user, within the disk allowance,
and leave the account as you found it, saying what you left behind.

## What an SSH session cannot do (observed)

An SSH logon runs without the interactive desktop. Windows Installer can fail with an access-denied error (such as
`0x80070005`), service queries can be denied, and programs that need a window station may not run. Read state with
PowerShell cmdlets instead, and run installers and GUI apps inside the desktop session:

1. Create a one-shot interactive task that runs your script: `schtasks /create /tn Name /tr "<command>" /sc once
   /st 23:59 /it /f`.
2. Start it with `schtasks /run /tn Name`, read the script's log file, then delete it with `schtasks /delete /tn Name /f`.
3. An interactive task (`/it`) runs only while that account is signed in at the desktop.

## Script traps

- **Encoding (documented).** Windows PowerShell 5.1 reads a script without a byte-order mark as the legacy ANSI code
  page, so a non-ASCII character silently breaks it. Save scripts as UTF-8 with BOM.
- **A task that reports success but wrote nothing** usually did not parse. Parse first, over SSH:
  `[System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$null, [ref]$errors)`. A common cause:
  `"$name:"` is read as a drive-qualified variable; write `"${name}:"`.

## Installing an MSI

- Run `msiexec /i <msi> /L*V <log>` from the desktop-session task, and keep the verbose log with the evidence.
- After every step (install, repair, upgrade, uninstall, forced failure), read each feature's state with
  `MsiQueryFeatureState` (documented). It returns values such as local, advertised, absent or unknown. It does not
  check that the feature is reachable, so pair it with a launch check.
- Give each build revision its own build output folder. A shared one can rebuild only part of a multi-package project
  against an older part and fail with errors that are not in the source. Before testing, confirm the log compiled every
  part, and record the executable's hash and `--version`.

## A locked screen (observed)

Remote sessions are often locked. Screenshots then fail ("the handle is invalid"), but UI Automation could still read
each control's name, type and state (toggle, selection, value), press buttons (Invoke, Toggle) and close windows. That
covers screen-reader names, opening by file association, edit/save/reopen, export and the save-before-close question.
Open a file as the shell would with `Start-Process` on the file, and edit a copy so the original's hash stays.

## What needs a person (observed)

Real keyboard input, how it looks, a real double-click in the file manager, and choosing "Open with, Always": Windows
accepts that default only from a person. Ask them to sign in and leave the session unlocked, and say exactly what to
click.

## Evidence and cleanup

Keep probe scripts in a dated scratch folder, write a dated report with logs, delete your scheduled tasks, and hand the
account back stating what remains.
