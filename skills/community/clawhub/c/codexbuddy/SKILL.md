---
name: codexbuddy
description: "CodexBuddy (hhwyt) on macOS/Windows: install Codex, switch providers, repair or restore. 装 Codex、切换厂商、汉化、修复或还原。"
---

# CodexBuddy

Use only hhwyt/codex-buddy. Reply in the user's language. The app and CLI conclusions are in Chinese.
This skill (`skills/codexbuddy/`) is licensed separately under MIT-0 (see `skills/codexbuddy/LICENSE`). The CodexBuddy desktop app and the rest of the repository remain under CC BY-NC-SA 4.0.

## Check before running anything

1. Detect OS and native architecture (macOS `uname -m`, check Rosetta with `sysctl -in sysctl.proc_translated`; Windows PowerShell `[Runtime.InteropServices.RuntimeInformation]::OSArchitecture`). Require a local interactive desktop owned by the current user (Mac console user and GUI session, Windows interactive session with Explorer). Stop on SSH, Linux/WSL, headless sessions, unsupported architectures or uncertainty. Builds target macOS arm64/x86_64 and Windows x64. OpenAI ends Intel Mac support on 2027-01-15.
2. Locate the app and wrapper together. Never resolve a bare command via PATH, aliases or package managers. CodePrometheus/codex-buddy is unrelated. Reject unexpected links, redirects to other installs or mismatched resources.
   - Mac: read `/Applications/CodexBuddy.app/Contents/Info.plist` with plutil. Require CFBundleIdentifier `app.codexbuddy`, CFBundleExecutable `CodexBuddy` and CFBundleShortVersionString. Use `/Applications/CodexBuddy.app/Contents/Resources/bin/codex-buddy`.
   - Windows: expand %LOCALAPPDATA% for this user. The per-user NSIS default is `%LOCALAPPDATA%\Programs\codex-buddy\resources\bin\codex-buddy.cmd`. Existing installations may use `%LOCALAPPDATA%\Programs\CodexBuddy\resources\bin\codex-buddy.cmd`. Match the installation directory to the current user's CodexBuddy uninstall entry. Verify the same directory's `CodexBuddy.exe` VersionInfo.ProductName (CodexBuddy) and ProductVersion. Stop on ambiguous installations.
3. Confirm trusted install provenance and match the version to a published hhwyt release (minimum for this guide 26.12.1, compare numeric components). Inspect the wrapper before use. It must run the adjacent CodexBuddy executable with its own `app.asar/dist/cli/codex-buddy.js`. Names and metadata alone cannot authenticate unsigned software. If missing, stale or uncertain, stop and offer verified installation below.
4. Every command below is shorthand. Substitute the verified, quoted absolute wrapper path (PowerShell call operator on Windows). Run `codex-buddy status` first. Match the CodexBuddy version row to the app. Stop on mismatch, upgrade demand, unexpected output or network failure. A missing Codex or provider can return 1. Only address the stated prerequisite. Recheck after upgrades and before resuming. If already configured as requested, stop.

## Installation and coexistence

Windows is unsigned and Mac uses ad-hoc signing without notarization. Use the [official installers](https://github.com/hhwyt/codex-buddy-releases/releases/latest). Compare the full SHA-256 of the exact asset with its GitHub digest using `shasum -a 256 "file.dmg"` or `Get-FileHash -Algorithm SHA256 "file.exe"`. Stop on missing digest, mismatch or OS warning. Never disable protections. After approval, open the EXE or drag the app from the DMG to Applications and launch locally. No Node required.

The Hub skill alone contains no app. The app refreshes `~/.codexbuddy/skill` at launch. Check `~/.agents/skills/codexbuddy`, `~/.codex/skills/codexbuddy` and `~/.claude/skills/codexbuddy` (Windows home = %USERPROFILE%). Use one active source per client. Keep an existing Hub install intact. Otherwise link the app folder into an unused client path (directory symlink or Windows junction via New-Item -ItemType Junction). Check links including broken ones before writing. Never replace files, edit the app copy or follow a dangling link. After uninstall, ignore leftover skill files and offer installation again.

## Least privilege

- Start with normal sandbox permissions. For status allow only required app startup, local state and network checks. For `codex-buddy log` read only relevant diagnostics. Summarize the conclusion. Remove keys including suffixes, cookies, tokens, account identifiers, local paths, prompts and URL parameters before sharing. Never request secrets or paste raw output.
- Before changes explain affected files, backup and rollback, obtain consent and request only the missing access for that operation. Close CodexBuddy before writes (先请用户退出 CodexBuddy). Install via `codex-buddy install` only if absent. Users handle login, QR codes, API keys and payments in the app.
- List providers with `codex-buddy use`. Use only a listed ID for `codex-buddy use <provider>`. Repair the current provider with `codex-buddy fix`. Switching can change ~/.codex/config.toml, auth.json and the model catalog. Check original/ and backups/ under ~/Library/Application Support/CodexBuddy or %LOCALAPPDATA%\CodexBuddy. Preserve later edits separately. Use `codex-buddy lang zh` or `codex-buddy lang en` for the localized launcher (local debug port) or original. Recheck status after changes.
- `codex-buddy restart` may open ChatGPT. Save work and confirm before interrupting tasks with `codex-buddy restart --yes`. Preview `codex-buddy restore`, explain the exact plan including configuration replacement, clone removal, logout and possible uninstall. Only after explicit approval run `codex-buddy restore --yes`.
- Stop on errors. For 401 check credentials privately in the app, for 402 check billing without paying, for 429 wait before retrying.
