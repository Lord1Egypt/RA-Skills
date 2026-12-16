# What a Windows installer must show to be GO

For projects that ship a Windows installer (MSI). Run each row on the exact installer, identified by its hash. How to
run installers and GUI checks on a remote Windows machine, if the project has one:
[testing-on-remote-windows.md](testing-on-remote-windows.md).

## Install

- One entry in Installed Apps, with the right name, version and icon.
- The Start menu finds it; no console window appears.
- User data lives in the per-user folders, not in the install folder.
- Read the feature state after every step and expect **Local**, for every feature, including optional ones. A launch from
  the Start menu alone does not prove the install: old files left behind can answer the launch.

## Files

- A document double-clicked before any default is chosen opens in the app.
- "Open with" lists the app. An explicit choice survives repair and upgrade.
- Paths with spaces and non-ASCII characters work.

## Upgrade and uninstall

- Upgrade from the previous release and from any older packaging, on a profile that has that history.
- Uninstall leaves nothing on disk or in the registry, and keeps no component "because another client exists", while
  the person's own files stay.
- New contents need new component codes. Microsoft's rule: adding or removing a file, registry key or shortcut, or
  changing a resource's name or location, effectively makes a new component, which needs a new component code.
  Reusing the old code is how an uninstall leaves a broken shortcut behind.

## Rollback

- A forced install failure restores the old app with its feature state still **Local**, and the old app then
  uninstalls cleanly.
- On some Windows editions a failed per-user install leaves the product published as **Advertised**; read the state
  and check for it.

## The app's own checks on the installed build

The app's main workflows, for example open, edit, save, reopen, export and recover after a kill, plus native dialogs,
screen-reader names and display scaling.

## Before it goes to a person's own machine

Only the installer that passed all of the above goes to a real person's machine, and installing it in their own account
waits for their go. Publishing it: [ship-release](../../ship-release/SKILL.md).
