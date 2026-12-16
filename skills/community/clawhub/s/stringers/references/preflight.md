# App Store Preflight Track (`stringer-preflight`)

Use this track when the user asks to check an iOS / Expo / React Native / Flutter app before submitting it, wants to know why a build might be rejected, or pastes an App Review rejection. **100% free, zero login, no network calls.**

Three steps, in order. The scanner decides what is wrong; you do not guess, and you do not "fix everything while you are in there".

## Step 1 — Deterministic scan first (read-only)

`stringer-preflight` is a single-file Python 3 stdlib scanner. It never edits files and never touches the network. It ships **inside this skill** at `scripts/stringer-preflight`, so there is nothing to download or install. Find it in this order:

1. The bundled copy: `<skill-dir>/scripts/stringer-preflight`, where `<skill-dir>` is the directory that holds this skill's `SKILL.md` (this file is `<skill-dir>/references/preflight.md`). In a Claude Code plugin install that is `${CLAUDE_PLUGIN_ROOT}/skills/stringers/scripts/stringer-preflight`.
2. `stringer-preflight` already on `PATH` (the user installed it themselves).

**Do not download the scanner.** Never `curl` / `wget` it from a branch URL, never pipe a download into a shell, and never install it into `~/.local/bin` or change file permissions on the user's behalf. If neither copy exists (you are running outside an installed skill), stop and ask the user to install the skill (`npx skills add komako-workshop/stringers`) or `git clone https://github.com/komako-workshop/stringers` and review the checkout — ideally a tagged release or a pinned commit — then run `python3 <clone>/cli/stringer-preflight`.

Run it from the app's root with `python3` (no execute bit or install needed):

```bash
python3 <skill-dir>/scripts/stringer-preflight .                       # human-readable report
python3 <skill-dir>/scripts/stringer-preflight . --json                # same findings, machine-readable
python3 <skill-dir>/scripts/stringer-preflight . --metadata fastlane/metadata   # also audit name / subtitle / keywords / description / URLs
python3 <skill-dir>/scripts/stringer-preflight . --strict              # exit 2 on HIGH as well as CRITICAL
```

(If it is already on `PATH`, plain `stringer-preflight . …` is equivalent.)

Exit code `0` = `CLEAR` (or only `HIGH` / `WARN`), `2` = `BLOCKED` (at least one `CRITICAL`), `1` = usage or scanner error.

Then report to the user, without editing anything:

- The verdict line and the scan line exactly as printed (`Verdict: BLOCKED - 2 critical, 1 high, 1 warn`, `Scanned 142 files in 85ms`).
- Every finding grouped `CRITICAL` → `HIGH` → `WARN`: rule id, Apple guideline, `file:line`, and the fix the scanner suggests. Do not drop, merge, or re-rank findings, and do not add findings of your own to the list.
- If a finding looks wrong for this app (for example Stripe used for physical goods under `IOS-IAP-003`), say so and why. The user decides; a confirmed false positive is silenced with a comment on that line (`// preflight-ignore: IOS-IAP-003`) or in `.stringers-preflight.json` (`{"ignore_rules": [...], "ignore_paths": [...]}`), never by deleting code.
- The **5 manual checks no static scanner can prove** — always list them, even on `CLEAR`:
  1. A sandbox purchase **and** a restore complete on a real device with a fresh sandbox Apple ID.
  2. The demo account in App Store Connect still signs in and reaches every gated screen.
  3. The app offers enough original, lasting value (4.2) and is not a re-skin of another app (4.3).
  4. Screenshots and previews show this exact build, with no mockup-only features.
  5. The privacy policy and support URLs load in a private browser window without a login.

Stop here and ask which findings to fix.

## Step 2 — Minimal targeted fixes (only after the user approves)

Fix **only** the findings the user approved, with the smallest diff that satisfies the rule:

- Config findings (`IOS-PLIST-*`, `IOS-PRIV-*`): add or correct the key in `Info.plist`, `PrivacyInfo.xcprivacy`, `app.json`, or the build settings. Write usage descriptions that say what the data is used for in this app; ask the user if you do not know.
- Missing-capability findings (`IOS-IAP-001` Restore Purchases, `IOS-IAP-002` Terms / Privacy links, `IOS-AUTH-002` account deletion, `IOS-AUTH-001` Sign in with Apple, `IOS-AI-001` AI data disclosure): add the one control or call that is missing, in the existing screen, in the existing style.
- Leak findings (`IOS-BUILD-*`): move the dev host or bypass behind `#if DEBUG` / `__DEV__` / `kDebugMode`, or remove it. A hardcoded live secret (`IOS-BUILD-002`) must be **revoked by the user** first; removing it from the source does not un-leak it.

**Never** rewrite UI, navigation, or paywall architecture during a preflight pass, never refactor unrelated code, and never "improve" copy or layout on the way. If a correct fix needs a product decision (what the deletion flow does to user data, which login to offer), ask instead of inventing one.

Re-run the scanner after the fixes and show the new verdict next to the old one.

## Step 3 — Submission pack or rejection appeal

**Preparing to submit** — write `REVIEW_NOTES.md` at the project root for the user to paste into App Store Connect → App Review Information. Keep it short and factual:

```markdown
# Review Notes — <App name> <version> (<build>)
## What the app does            (2–3 sentences, no marketing)
## Test account                 (exactly "Username: <DEMO_ACCOUNT_EMAIL>" / "Password: <DEMO_ACCOUNT_PASSWORD>", or "no login required")
## How to reach each feature    (numbered taps from launch to every gated or paid screen)
## Permissions                  (each permission requested, where it is asked, why)
## Purchases & subscriptions    (product ids, prices, trial terms, where Restore Purchases is)
## AI & third-party data        (which provider receives what, where the user consents; or "none")
## Anything unusual             (hardware needed, region limits, content behind a server flag)
```

Fill in only what the code and the user confirm; leave a visible `TODO` where a fact is missing rather than guessing.

**Demo credentials never pass through you.** In the Test account section, always write the literal placeholders `<DEMO_ACCOUNT_EMAIL>` and `<DEMO_ACCOUNT_PASSWORD>` — every time, even if a real demo login is visible in the code, an `.env` file, or earlier in the chat:

- Do not ask the user for the demo email or password, and do not read them out of the project to fill them in.
- If the user offers or pastes real credentials, do not copy them into `REVIEW_NOTES.md` or any other file, and do not repeat them back; keep the placeholders and tell the user they did not need to share them.
- Tell the user to type the real demo username and password **directly into App Store Connect → App Review Information → Sign-in required**, and never to paste them into an AI chat or commit them to git.
- The same goes for API keys and tokens: none in this file.

With placeholders only, `REVIEW_NOTES.md` is safe to commit.

**Already rejected** — ask for the full Resolution Center message, then:

1. Map each guideline number Apple cites (for example `5.1.1(v)`, `3.1.1`, `2.1`) to the scanner rule and the exact file or setting behind it. Run Step 1 if it has not been run on this build.
2. Fix it through Step 2, or, if the reviewer misread the app, collect the facts that show it (screen path, build number, where the control is).
3. Draft the Resolution Center reply: calm, factual, specific. One short paragraph per cited guideline saying what changed and in which build, or where the existing feature is and how to reach it. No arguing, no blame, no promises about future versions, no claims the code does not back.

The user sends the reply and submits the build; you do not.

## Optional: block submission while CRITICAL findings remain

A `PreToolUse` hook runs the scan only when the agent is about to run a submission or archive command (`eas submit`, `fastlane deliver` / `pilot` / `release`, `xcrun altool --upload-app`, `xcodebuild archive` / `-exportArchive`, `flutter build ipa`). Every other command passes through in milliseconds. Install it only if the user asks.

**Claude Code** — `.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          { "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/skills/stringers/scripts/stringer-preflight\" --hook" }
        ]
      }
    ]
  }
}
```

**Cursor** — `.cursor/hooks.json`:

```json
{
  "version": 1,
  "hooks": {
    "beforeShellExecution": [
      { "command": "stringer-preflight --hook" }
    ]
  }
}
```

The Claude Code example assumes the skill is installed in the project (`.claude/skills/stringers`); if it lives elsewhere, or for Cursor when `stringer-preflight` is not on the hook's `PATH`, point the hook at the bundled copy by absolute path: `python3 /absolute/path/to/skills/stringers/scripts/stringer-preflight --hook`. Add `--strict` to block on `HIGH` findings too. To submit anyway once, prefix the command: `STRINGER_PREFLIGHT_OK=1 eas submit ...`.

---

*Optional: preflight only makes a paywall compliant. If the user separately wants to redesign the paywall or onboarding for conversion, open a new pass with [flows.md](flows.md).*
