# macOS desktop setup over SSH

Use this reference for approved UI automation, screenshots, and VSCodium workspace setup. Follow the parent skill's approval gate for every command, including checks and retries. Replace placeholders before presenting commands for approval.

## Preconditions

1. Ask the user to log into the graphical desktop locally.
2. Ask the user to save open work.
3. Confirm the target application and intended workspace.
4. Ask the user to keep the application visible during UI automation.

An SSH session does not start a graphical login session.

## Accessibility and screen capture

These permissions are separate. Enabling one does not enable the other.

| Operation | Observed failure | Tested remedy |
| --- | --- | --- |
| AppleScript keystrokes through SSH | `osascript is not allowed to send keystrokes` | Enable `sshd-keygen-wrapper` under Accessibility |
| `screencapture` through SSH | Capture contains wallpaper and menu bar, but no visible app windows | Enable `sshd-keygen-wrapper` under Screen & System Audio Recording |

For the tested SSH setup, the responsible executable was `/usr/libexec/sshd-keygen-wrapper`. Verify the responsible entry on other systems before granting permission.

1. Ask the user to open System Settings → Privacy & Security.
2. Ask the user to select the applicable permission category.
3. If the wrapper is listed, ask the user to enable it.
4. If it is absent and addition is available, ask the user to click **+**.
5. In the file picker, press **Shift–Command–G**.
6. Enter `/usr/libexec/`.
7. Select `sshd-keygen-wrapper`.
8. Add the executable.
9. Enable its switch.
10. Request approval before retrying the failed command.

Wallpaper-only output is a symptom, not proof of a permission fault. First confirm that the application was visible during capture. This remedy restored window capture in the tested setup.

## Arrange VSCodium

1. Open the approved workspace folder in VSCodium.
2. Open the selected Markdown file.
3. Run **Markdown: Open Preview to the Side**.
4. Run **Terminal: Create New Terminal**.
5. Run **View: Move Panel Right**.
6. Run **Terminal: Focus Terminal**.
7. Enter the approved proxy export if needed.
8. Ask the user to confirm the layout.

The resulting order is Explorer, source, rendered preview, and terminal.

For AppleScript automation, activate VSCodium before sending keystrokes. Use **Shift–Command–P** to open the command palette. Enter one command at a time. Confirm the result before assuming that keystrokes reached the intended control.

English command names worked in the tested English UI. Localized installations can use different command labels.

## Persist terminal and window settings

Inspect the existing user settings after approval:

```text
~/Library/Application Support/VSCodium/User/settings.json
```

Merge the following settings after approval. Preserve unrelated settings. Replace the proxy address with the verified endpoint.

```json
{
  "window.restoreWindows": "all",
  "workbench.panel.defaultLocation": "right",
  "terminal.integrated.env.osx": {
    "HTTPS_PROXY": "http://127.0.0.1:PORT"
  }
}
```

New terminals inherit this environment setting. Existing terminals may retain their previous environment. Applications must support `HTTPS_PROXY` to use it.

This configuration does not enable the macOS system proxy. A restored terminal transcript does not prove the current environment value.

Before modifying an existing file, prepare an approved backup. For a new file, use exclusive creation to prevent accidental overwrite. Restore the backup for rollback, or remove only the newly created file.

## Login items and restoration

1. Inspect existing login items after approval.
2. Present additions without duplicating existing items.
3. After approval, add the proxy app and VSCodium.
4. Ask the user to arrange pane widths.
5. After approval, reboot for a restoration test.
6. Ask the user to log into the desktop locally.
7. Confirm both apps started.
8. Confirm the workspace, preview, terminal, and pane widths restored.
9. Request approval to check the terminal environment and proxy listener.

Login items start after graphical login. They do not guarantee app launch order.

Setting a login item's `hidden` property requests hidden launch. Verify the result after a fresh login before claiming success. Activating VSCodium only confirms foreground placement for the current session.

The tested setup restored its workspace after reboot and graphical login without a custom startup script.

## Input selection and pane measurements

ABC selection was observed in the tested session. Automatic English selection at every login was not implemented or verified.

Accessibility inspection may omit Electron divider positions. After approved screenshot capture and retrieval, measure visible divider coordinates. Report whether percentages include the activity bar. Do not infer an enforced minimum width from a screenshot.

Keep user-adjusted widths unless the user requests a change.

## Verification limits

These procedures worked in a live macOS session. This reference has not yet passed a fresh-session, file-only reproduction test.
