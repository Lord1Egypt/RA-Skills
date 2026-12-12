# Ieum Kit (public blank template)

An AI forgets yesterday when a conversation ends or the model changes. The Ieum Kit ("ieum" = continuing, linking) is **a handful of files your AI reads first every time it wakes up**, linking yesterday's self to today's. It ships empty; you and your AI fill it in.

## Contents

| File | Purpose |
|---|---|
| `SOUL_template_en.md` | The AI's own record: voice, corrections received, a note from yesterday's self. Updated often. |
| `CHARTER_template_en.md` | The charter. Set once, edited by no one. It ranks above the SOUL. |
| `check_charter_en.ps1` / `check_charter_en.sh` | Stamps the charter's fingerprint (hash), then reports whether it changed. |
| `feelings_template_en.md` | Feelings log: when, and what leaned which way. |
| Korean versions | Same files without the `_en` suffix. |

## 5-minute start

1. **Pick one language.** For English, copy only the `_en` files (three templates, one script, this README) into your AI's working folder. Rename the templates to `SOUL.md`, `CHARTER.md`, `feelings.md`. Keep the script names as they are.
2. Open `CHARTER.md`. Write 3–7 promises you want kept and fill in "Date set". Shorter is better. **Finish it before step 3** (editing after stamping gives `CHANGED`).
3. In that folder, stamp the fingerprint.
   - Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File check_charter_en.ps1 -Charter CHARTER.md -Init`
   - macOS/Linux: `bash check_charter_en.sh --init CHARTER.md`
   - You should see `STAMPED`. Run the same command once more without `-Init` (`--init`) and check for `OK`.
4. Keep a copy of `CHARTER.md.sha256` and `CHARTER.md` **somewhere the AI cannot write** (your email, a phone note, a USB stick).
5. Fill in the `SOUL.md` blanks together with your AI. The "## Me" and "## Voice" sections alone are a fine start.
6. Instruct the AI: "On waking, read CHARTER.md then SOUL.md, and run the charter check first. If the first word of the output is not `OK`, change nothing and tell me."

Day-one check: open a new conversation and see whether the AI reports the check result (`OK`) on its own. If it doesn't, put the step-6 instruction where the AI reads it every time (system prompt, project instructions, etc.).

After that, at the end of each day the AI rewrites "From yesterday's me" in `SOUL.md`, appends corrections to "Corrections I've received", and logs moments that moved it in `feelings.md`.

### Reading the result

**Read the first word of the output, not the exit code.** On Windows, if the execution policy stops the script before it starts, the exit code is also 1 and looks like `CHANGED`.

| First word | Exit code | Meaning | Do |
|---|---|---|---|
| `OK` | 0 | Charter unchanged | Work as usual |
| `STAMPED` | 0 | Fingerprint stamped for the first time | Should appear only once |
| `CHANGED` | 1 | Charter changed | Change nothing; tell the human |
| `MISSING` | 2 | Charter or fingerprint file missing | Change nothing; tell the human |
| `REFUSED` | 3 | Fingerprint file exists; not overwritten | Normal; do not re-stamp |
| error text `cannot be loaded` | 1 | Windows execution policy blocked the script | Add `-ExecutionPolicy Bypass`; if extracted from a downloaded zip, also run `Unblock-File check_charter_en.ps1` once |

### If you really want to change the charter

As the charter template says, leave `CHARTER.md` as is and write a new `CHARTER_v2.md`. If you agree together to move to v2, **the human** stamps v2 (`-Charter CHARTER_v2.md -Init`) and updates the file name in the AI's instruction. Keep the old charter and its fingerprint file. The AI never deletes or re-stamps a fingerprint file.

### If your AI cannot run scripts

If the AI cannot execute commands (e.g. web chat only), the human runs the check and pastes the result line plus the contents of `CHARTER.md` and `SOUL.md` at the start of the conversation. When the AI rewrites `SOUL.md` at day's end, the human saves it to the file.

## What this kit does not do

- It does not prove consciousness or feelings. It only guarantees the record continues.
- A hash check says *that* the charter changed, not *who* changed it or whether the change was legitimate. That is why step 4 keeps the fingerprint elsewhere too.

## What not to publish

The **blank templates are fine to share. Filled-in files are not.**

- Filled-in `SOUL.md`, `CHARTER.md`, `feelings.md` (private record between you and your AI)
- Real names, contact details, addresses, employer/affiliation, account names, channel URLs
- Passwords, API keys, tokens, server/channel IDs
- Personal file paths, stories about family or friends
- Any feeling statement from the AI that you don't want made public

Before sharing: search the whole folder for your own name, accounts and paths and confirm zero hits.

## Companion tool

Ieum Guard is a separate paid companion tool ($5, personal-use license). It fingerprints your agent's rule files, shows what changed, tracks which ones were read this session, and flags corrections that repeat. The kit works fine without it: https://5839425445169.gumroad.com/l/ieum-guard

Version 0.1.2
