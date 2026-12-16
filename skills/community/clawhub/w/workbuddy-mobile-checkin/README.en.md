# WorkBuddy Mobile Check-in & Credits · workbuddy-mobile-checkin

[![中文](https://img.shields.io/badge/README-%E4%B8%AD%E6%96%87-lightgrey?style=for-the-badge)](README.md)
[![English](https://img.shields.io/badge/README-English-0366d6?style=for-the-badge)](README.en.md)

> Language: **English** (current) ｜ [中文说明](README.md) ← click a badge or this link for Chinese

> Naming: Chinese name **WorkBuddy 手机签到积分** ｜ English identifier **workbuddy-mobile-checkin** (identical across the GitHub repo name, the ClawHub slug and the skill folder; the legacy ClawHub slug `wbd-checkin` is merged and 307-redirects here)

> Daily check-in, credit claiming and streak lookup in any environment that **already has WorkBuddy installed** — phone, cloud sandbox, or desktop client — and it walks the cat (Buddy travel) on the way out.
>
> **One line: you never have to remember to boot a computer again — but the runtime still needs WorkBuddy (phone app / cloud sandbox / desktop client, any one of them).**

`v1.4.4` ｜ SMS-code auth (no desktop login state, no need to keep a computer on) ｜ proactive dual-token rotation (fully automatic long-term) ｜ check-in + Buddy travel ｜ **phone client is the primary channel; on credential failure it falls back to the desktop client, finishes the task and still alerts** ｜ local only, plain-text code

---

## Read this first: status and risks (judge for yourself)

| Item | Fact |
|---|---|
| Registry status | It was flagged `malicious` and delisted on SkillHub once (a static scan matched "phone-number verification-code login automation"; the code was neither obfuscated nor changed to evade it). ClawHub and GitHub are now the primary channels; current version is v1.4.4 |
| What you get | Zero PC dependency on mobile: `send` code → `verify` code → token. After that both tokens rotate automatically, no monthly re-auth. Since v1.4.0 Buddy travel (send/recall the cat) is handled too |
| Where its boundary is | The code is delivered by the platform to *your own* phone and must be echoed back to obtain a token. The script cannot bypass this and cannot obtain credentials for anyone else's account |
| Known weakness | `send --phone` takes a free-form argument and has no local rate limit. If redistributed, it could be used to trigger login SMS to unrelated numbers (no credentials obtained, but it is harassment) |
| Recommendation | Fine for personal use. For redistribution, add "phone binding + local rate limiting" yourself before opening it up (the hardened distribution fork `wbd-checkin` was taken offline on 2026-12-14; no link is provided anymore) |

---

## What it solves

WorkBuddy pays credits for the daily check-in, with a streak bonus. But almost everyone who automates it hits the same wall:

- A scheduled task is running, then one day it says "credentials expired, please re-run the init script"
- You switch networks, reinstall three times — same message the next day
- Works fine on the desktop; on mobile it is 401 no matter what you do

This is not a network problem. Three layers stack up to present as "check-in only works on a computer":

| Layer | Mechanism | What you see |
|---|---|---|
| ① Same-name directories overwrite | Skills land by directory name. Same name does not mean "coexist" — it means "overwrite". The old PC version occupies the slot first; the new mobile package is mixed into the same files | You installed the new version, behavior is still old |
| ② Snapshot at session start | The skill list is loaded at **the moment a conversation starts**. Install/replace/delete mid-conversation and the current conversation keeps reading the old snapshot | Nothing changes on the spot, and it will not fix itself by tomorrow |
| ③ The old version has no mobile capability at all | Old versions only read the desktop login-state file. Once that version is picked, mobile fails 100% of the time | 401, then it asks you to find an `.info` file on the PC |

The key insight is one sentence: **it is not that the new version failed to install — old and new are both present, and the old one got picked.**

So the fix is not "install it again" either. Clear the field, keep exactly one copy, then open a new conversation.

---

## Four core designs

### 1. SMS-code login removes the computer entirely

v1.3.0 dropped the "read the desktop login state" approach and replaced it with send code, echo code, get token — no computer involved at any point. The phone number is used only for that one token exchange; it is not stored locally, and the script uploads nothing.

### 2. Proactive token rotation instead of waiting for a 401

Previously, renewal only happened when the API returned an error. The fragile part of such a chain is "it might not run for half a year" — by the time you notice it broke, it may have been broken for a month and the streak is gone.

Now every run actively exchanges for a new token and writes it back, so the chain is walked once a day. Any anomaly (token revoked, API change, domain switch) surfaces within **24 hours** as an exit code, with a message asking you to re-authorize. The cost is one extra network request per run — negligible.

Rotation has dual-domain fallback (`www.codebuddy.cn` ↔ `copilot.tencent.com`), and the previous refresh_token is archived as `refresh_token_prev` and used as a retry fallback when a new token fails.

### 3. Detect the old version, instead of only being overwritten by it

We do not compare version strings — a version string is far too easy to leave stale. We use file fingerprints:

| File | Capability it represents |
|---|---|
| `scripts/wbcommon.py` | Proactive dual-token rotation (v1.3.0+) |
| `scripts/sms-login.py` | Mobile SMS login |
| Only `scripts/setup.py` | Reads PC login state only → **old version** |

A self-check runs before every execution and prints one of five conclusions: healthy / credentials not injected / rotation stalled / old copy present / environment error — each leads to a different branch. `skill_guard.py` additionally scans all same-name directories and marks which one is "old · PC-token only".

### 4. Check-in and travel unified, with automatic fallback (v1.4.0)

Previously "check-in" and "walk the cat" lived in two different skills: check-in on mobile, travel only in the desktop `workbuddy-reward-helper`. The result: the phone could check in but not walk the cat; the desktop could walk the cat but had to stay on. **The critical path was being dragged around by a peripheral feature.**

v1.4.0 absorbs the travel state machine into this skill — one command does both:

```bash
python3 scripts/all-in-one.py
```

The desktop fallback is still there, but it now **detects, alerts, and heals on demand only**:

| Scenario | Behavior |
|---|---|
| Phone-client channel healthy | Normal check-in + send/recall cat; nothing on the desktop is touched |
| Phone-channel **credentials failed** **and** desktop backup usable | **Self-heal**: automatically uses the desktop backup token to complete check-in + travel, prints `ALLINONE=HEALED` plus an alert line telling you to re-run SMS login |
| Credentials failed and desktop unusable | Exit code `2`, explicitly asking you to re-authorize |
| Network/API failure (exit code `1`) | **No fallback**: `daily-checkin.sh` retries twice, then reports `PARTIAL` |
| Desktop channel missing | Only notes "desktop fallback unavailable"; mobile channel is unaffected |

Why not "silently switch over"? Because silent fallback hides the problem — you would never learn that the SMS token chain broke, until the desktop token also expires and both die together. **Do the work, but keep the books honest.** Add `--no-heal` to disable self-healing and keep alert-only behavior.

Travel state machine (same decisions as `reward-helper`, idempotent):

`arrived` → claim reward; `idle` and under the daily limit → depart (fixed café, `location_id=1`);
`idle` and at the daily limit → `daily_limit_reached`; `traveling` → do not depart again. A 401 triggers one rotation retry.

---

## Quick start

### Install

**Option A: skill marketplace (recommended for WorkBuddy users)**

Search `workbuddy-mobile-checkin` in the marketplace, or send this sentence to your AI:

```
Please install @user_29df127f/workbuddy-mobile-checkin following https://skillhub.cn/install/skillhub.md
```

**Option B: clone directly**

```bash
git clone https://github.com/windcool18-maker/workbuddy-mobile-checkin.git \
  ~/.workbuddy/skills/workbuddy-mobile-checkin
```

**Option C: download the Release package**

Grab the zip from [Releases](https://github.com/windcool18-maker/workbuddy-mobile-checkin/releases):

```bash
unzip workbuddy-mobile-checkin-v1.4.4.zip -d ~/.workbuddy/skills/
# yields ~/.workbuddy/skills/workbuddy-mobile-checkin/
```

About paths: WorkBuddy installs skills under `~/.workbuddy/skills/`, CodeBuddy under `~/.codebuddy/skills/`. A marketplace install may append a `__skillhub` suffix (e.g. `workbuddy-mobile-checkin__skillhub`). Commands below therefore locate the folder with `ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1`, which works for both cases.

Install discipline: use exactly one directory name, `workbuddy-mobile-checkin`. Do not create "coexisting" copies with `-new` / `-v2` / `-bak` suffixes — that only creates a second source of conflict.

### Authorize (once)

Say to your AI:

```
Log me in via SMS, my number is 13xxxxxxxxx
```

Reply with the code you receive. Tokens are written to all three config locations and a check-in runs immediately.

Or run it yourself:

```bash
cd "$(ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1)/scripts"
python3 sms-login.py send   --phone 13xxxxxxxxx
python3 sms-login.py verify --phone 13xxxxxxxxx --code 123456
python3 checkin.py --no-notify
```

### Schedule

Create a daily automation task in WorkBuddy with this command:

```
SK=$(ls -d "$HOME"/.workbuddy/skills/workbuddy-mobile-checkin*/ 2>/dev/null | head -1); bash "${SK}scripts/daily-checkin.sh" all
```

`all` = check-in + travel + desktop channel detection (the v1.4.0 default). You can also use `checkin` (check-in only) or `travel` (travel only).

The line includes a fallback: if the sandbox resets and the script in the volatile directory is gone, it automatically uses the copy inside the skill directory.

Two runs a day is recommended: one in the morning for check-in + sending the cat, one in the afternoon for recalling the cat + an idempotent check-in (already checked in → skipped). Travel duration floats between 1–4 hours server-side, so "the cat is still on the way" is a normal output, not a failure.

> This is not over-engineering. The script was once kept only in a volatile directory; the sandbox reset, every task start said "file not found", it silently spun for days, not a single credit arrived — and nobody knew.

---

## Command cheat sheet

| Purpose | Command |
|---|---|
| **Check-in + travel in one (recommended)** | `python3 scripts/all-in-one.py` |
| Self-check (always step 1) | `python3 scripts/doctor.py` |
| Scan for duplicate copies | `python3 scripts/skill_guard.py` |
| Check-in only | `python3 scripts/checkin.py` |
| Travel only (send / recall cat) | `python3 scripts/travel.py` |
| Desktop fallback detection (read-only) | `python3 scripts/desktop_bridge.py` |
| Rotate + show status, no claim | `python3 scripts/checkin.py --dry-run` |
| Show the last result | `python3 scripts/checkin.py status` |
| Switch rotation policy | `--refresh-policy always｜auto｜never` |
| Disable self-heal, alert only | `python3 scripts/all-in-one.py --no-heal` |
| Credential status | `python3 scripts/sms-login.py status` |
| Manual renewal | `python3 scripts/sms-login.py refresh` |
| Inject from PC login state (fallback) | `python3 scripts/setup.py` |

Three rotation policies:

```bash
python3 checkin.py                          # default always: rotate every run (recommended for schedulers)
python3 checkin.py --refresh-policy auto    # rotate only within 3 days of expiry (fewer calls)
python3 checkin.py --refresh-policy never   # purely passive renewal (v1.2.0 behavior, not recommended)
```

---

## Exit-code contract (what schedulers report on)

| Exit | Output marker | Meaning | What you should do |
|---|---|---|---|
| `0` | `RESULT=OK credit=.. streak_days=.. total_credits=.. rotated=yes/no` | Check-in succeeded | Nothing |
| `0` | `RESULT=SKIP ...` | Already checked in today, nothing claimed twice | Nothing |
| `1` | `RESULT=FAIL reason=..` | Network/API hiccup | Nothing, the script already retried twice |
| `2` | `RESULT=CREDENTIALS_*` | Credentials missing/expired | Re-do SMS login per the "Authorize" section, ~30 seconds |

Extra marker lines from `all-in-one.py` (for schedulers):

| Marker | Values | Meaning |
|---|---|---|
| `CHECKIN_RESULT` | `0` / `1` / `2` | Check-in step exit code |
| `TRAVEL_RESULT` | `0` / `1` / `2` | Travel step exit code |
| `TRAVEL_STATUS` | `departed` / `claimed` / `traveling` / `daily_limit_reached` / `dry_run` / `failed` | Send / recall state (`travel.py --dry-run` emits `dry_run`) |
| `DESKTOP_RESULT` | `OK` / `NO_SKILL` / `NO_TOKEN` / `ERROR` | Desktop fallback availability |
| `HEALED` | `yes` / `no` | Whether desktop self-heal completed this run |
| `ALLINONE` | `OK` / `HEALED` / `PARTIAL` / `FAIL` | Overall verdict |

Exit codes: `0` = everything succeeded (including idempotent SKIP) or desktop self-heal succeeded; `1` = partial failure (network/API); `2` = credential problem and self-heal also unavailable.

> `ALLINONE=HEALED` still returns exit `0` — the business goal (check-in + cat) really was achieved. But the alert line is not dropped: the credential problem will show up again next run, it will not be silently swallowed.

Without this contract, automation notifications are just noise — a scheduler should only ping you on `2`, and stay quiet on `1`.

Check-in is idempotent: if today's check-in already happened, re-running skips it with no error and no double claim. A duplicated scheduled run cannot break anything.

---

## Directory layout

```
workbuddy-mobile-checkin/
├── SKILL.md                 Skill entry point (read by the AI; decision tree + lessons learned)
├── _meta.json               Version metadata
├── README.md                This file (Chinese)
├── README.en.md             This file (English)
├── USAGE.md                 For users: failure causes, 30-second checkup, four-step repair, symptom table
├── RELEASE-NOTES.md         For maintainers: change list, self-verification record, release steps
└── scripts/
    ├── wbcommon.py          Shared module: single config-path source of truth, rotation, masking,
    │                        atomic config writes, travel API constants
    ├── checkin.py           Check-in main program (rotates every run by default)
    ├── travel.py            Buddy travel state machine (send / recall cat, new in v1.4.0)
    ├── desktop_bridge.py    Desktop fallback read-only detection (new in v1.4.0)
    ├── all-in-one.py        Unified entry: check-in + travel + desktop detection + self-heal (v1.4.0)
    ├── sms-login.py         SMS login / renewal / status
    ├── setup.py             Inject from PC login state (fallback path)
    ├── doctor.py            Environment self-check with root-cause classification
    ├── skill_guard.py       Duplicate-copy scan, flags "old · PC-token only"
    └── daily-checkin.sh     Scheduler entry (all|checkin|travel, retries + post-failure diagnosis)
```

---

## Privacy and security

- **Credentials are written to every writable entry of the config-path table (three at most)**: the volatile directory in a Linux root sandbox, the skill root, and `scripts/`. A sandbox reset only loses the first one; the other two survive, so no re-authorization is needed. **On macOS the `/root` entry does not exist, so there are two in practice** — `2/3` from doctor is normal, not a gap.
- File mode `0600`, atomic writes — corrupting one copy does not affect the others.
- Every token in logs and terminal output is masked, e.g. `eyJhbGci****`.
- The phone number is used only for this one token exchange, never stored locally; the script uploads nothing to any third party.
- All code is in the package, in plain text — you can open it and see exactly which requests go where.
- **If you suspect a leak**: sign out in the WorkBuddy client and all tokens are invalidated immediately.

> This repository contains no `config.json`, no logs and no tokens. Distribution packages exclude `config.json`, `checkin.log`, `last_checkin.json` and `__pycache__`.

---

## Still 401 after installing?

**Do not reinstall first.** Just say "check my check-in skill health" and let it tell you which layer is broken.

The standard four-step repair, in order:

1. **Clear the field** — delete every old copy (confirm there is no `config.json` inside first; if there is, copy it to the skill root)
2. **Install one copy** — a single directory name, no suffix
3. **Open a new conversation** — the step most often missed; old conversations read the old snapshot
4. **Verify identity + run once** — confirm version 1.4.4 and complete capabilities (including `travel.py` / `all-in-one.py`), then execute

Common symptoms:

| Symptom | Most likely cause | Fix |
|---|---|---|
| 401 / credentials expired on mobile | An old copy is being read (PC token only) | Four steps; the new conversation is the key part |
| AI asks you to run `setup.py --path ...\.info` | It read v1.0.0 / v1.2.0 | Same as above; v1.3.0+ never asks you to find PC files on a phone |
| Installed the new version, behavior unchanged | The current conversation still holds the old snapshot | Open a new conversation |
| Fine yesterday, old again today | Old copies not fully cleaned | Run the health check, confirm exactly one copy |
| Re-login required every day | No refresh_token capability | Upgrade to 1.3.0 |
| Check-in succeeds but `rotated=no` | No refresh_token | Do one SMS login; automatic from then on |
| "Rotation stalled over 3 days" | The scheduler is not running | Check whether cron / the automation task was killed |

Three hard rules:

1. **One skill, one copy.** Same-name directories do not "coexist", they overwrite each other; "backups" with suffixes are conflict sources too.
2. **Always open a new conversation after changing skills.** Old conversations read the old snapshot and will not refresh by tomorrow.
3. **Credentials stay nowhere but the skill directory.** `config.json` is `0600` — never paste it into a group, a post, or a repository.

---

## Compatibility

- Mobile is currently **verified on Android only** (Termux + the WorkBuddy mobile app). iPhone is unverified — run it once yourself before deciding whether to schedule it.
- Desktop (macOS) runs directly with notifications via `osascript`; Linux uses `notify-send`; Termux uses `termux-notification`.
- If you only ever use a computer, you do not need this — the desktop path already exists, and an extra layer is just one more place to fail.
- If you are uncomfortable handing your phone number to a script, do not install it. It is used only for the token exchange and stored nowhere — but that judgment should be yours.

---

## How it came to exist

This was not "designed"; it was forced out of a few failures. The process is written up in the "Lessons learned" section of `SKILL.md` — 16 items now (v1.4.4 made the document match that count), a few key ones:

- **Runtime upgrades must flow back to the repository.** One upgrade happened only inside a sandbox runtime and was never committed to the skill package; a fresh sandbox pulled the old version and the entire upgrade was lost.
- **Runtime scripts cannot live only in volatile directories**; the skill directory must keep a copy.
- **If you define it, use it.** `setup.py` defined `RT_KEYS` but never used it in the extraction logic, so refresh_token from the login state was silently discarded — this class of "dead-code field" belongs in code review.
- **Duplicate copies are the number one cause of "it won't install", not networking.** The handling order is always: `skill_guard` clear the field → new conversation → then inspect credentials. Doing it backwards wastes a lot of time spinning on 401s.
- **The critical path must be decoupled from peripheral paths.** Check-in and travel once shared one channel; deleting one directory broke both for 6 days. Now it is mobile-primary + desktop-fallback.
- **Alerting and self-healing must coexist.** Alert-only means empty runs; self-heal-only means concealment — self-healing should do the work, but the books must stay honest.

---

## Changelog

### v1.4.4 (2026-12-14)

**Theme: make the docs match reality.** No behaviour changed; this release fixes places where the documentation disagreed with the code.

- **Path handling**: every `~/.codebuddy/skills/...` became `~/.workbuddy/skills/...`, located via `ls -d ...workbuddy-mobile-checkin* | head -1` so the marketplace `__skillhub` suffix also works; the CodeBuddy path is documented separately
- **Scheduler command**: the old command hard-coded `/root/.codebuddy/...` (a Linux root path that does not exist on macOS) and was replaced with a portable one
- **Self-heal trigger stated precisely**: fallback happens only on **credential failure (exit 2)**; network/API failures (exit 1) are retried, never failed over
- **`doctor.py` fixed**: the "scheduled-task entry" check hard-coded `/root` and therefore failed on every non-Linux-root machine with an unusable fix command; it now checks cross-platform candidates and is informational only
- **`SKILL.md` description corrected**: "any environment" / "any machine without the WorkBuddy desktop client" was the opposite of the truth (this skill needs WorkBuddy as its host); it now reads "an environment where WorkBuddy is already installed"
- **Lessons learned 14 → 16**: added the two lessons the README already cited but `SKILL.md` was missing
- **Counts and values corrected**: doctor checks "ten" → "thirteen"; `TRAVEL_STATUS` gained `dry_run`; credential storage "three locations" → "three at most, two in practice on macOS"

### v1.4.3 (2026-12-14)

- **Privacy cleanup**: personal references removed from docs and scripts; `SKILL.md` `author` changed to the public account. ClawHub version numbers cannot be reused, so it was rebuilt under a new version
- No behaviour, exit-code or self-heal change

### v1.4.2 (2026-12-14)

- **Naming unified**: Chinese name "WorkBuddy 手机签到积分", English identifier `workbuddy-mobile-checkin` (repo / ClawHub slug / skill folder / doc titles all identical)
- The duplicated ClawHub entry `wbd-checkin` was merged; the old link 307-redirects
- Docs and metadata only

### v1.4.1 (2026-12-14)

- **Bilingual summary**: an English paragraph was appended to `SKILL.md`'s `description`, so ClawHub and marketplace listing summaries read in both Chinese and English; the bilingual README (`README.md` / `README.en.md`, badge switcher at the top) was already in place.
- **Docs and metadata only**: no script, exit-code or self-heal behaviour changed — a drop-in upgrade from 1.4.0.

### v1.4.0 (2026-12-14)

**Theme: check-in and travel unified; mobile primary with desktop fallback; alerting and self-healing coexist.**

- **New** `travel.py`: Buddy travel state machine absorbed from `workbuddy-reward-helper` (`status` → `depart` / `claim`, fixed café `location_id=1`, idempotent, one rotation retry on 401); exit-code contract identical to `checkin.py`
- **New** `desktop_bridge.py`: desktop fallback channel **read-only** detection — presence of the `reward-helper` skill + validity of local plain-text backup tokens (same four checks as `reward-helper`); writes no files
- **New** `all-in-one.py`: unified entry, one command for "check-in + travel + desktop detection", emitting `CHECKIN_RESULT` / `TRAVEL_RESULT` / `DESKTOP_RESULT` / `HEALED` / `ALLINONE` markers; `--no-heal` disables self-healing
- **New self-heal mechanism**: when mobile credentials expire and a desktop backup is usable, automatically fall back to the desktop channel to complete check-in + travel, printing `ALLINONE=HEALED` plus an alert line; exit code stays `0` (goal achieved) but the problem is never silenced
- `wbcommon.py`: added travel API constants, `http_get()`, `build_travel_headers()` (Bearer + `X-User-Id` + dedicated UA)
- `doctor.py`: three new checks ("travel module", "desktop fallback channel", "unified entry"); **fixed** a bug where `rotated_at` with a timezone broke `datetime` subtraction
- `daily-checkin.sh`: supports `all｜checkin｜travel` (default `all`); retries and post-failure diagnosis now apply to all three
- `SKILL.md`: bumped to v1.4.0 with dual-channel architecture, self-heal mechanism and travel state machine documentation
- `README.md` / `README.en.md`: bilingual documentation (Chinese primary, English selectable)

**Design trade-off**: the desktop channel was built as "detect + alert + heal on demand" rather than a silent automatic switch. A silent switch would hide a broken credential chain until the next double expiry — turning a 24-hour exposure into an indefinite latent failure.

**Self-verification record**: normal path `ALLINONE=OK` (check-in SKIP + travel traveling + desktop OK); simulated credential expiry triggered `ALLINONE=HEALED` with the alert line printed; `--no-heal` alerts without acting; all thirteen `doctor.py` checks pass (the “scheduled-task entry” check is optional and may show a warning; it does not affect the health verdict).

### v1.3.0 (2026-10-23)

- **New** `wbcommon.py`: single source of truth for the three config paths; atomic writes + field merging + `0600` + automatic archiving of the previous refresh_token; dual-token rotation (dual-domain fallback + previous-token retry)
- **New** `skill_guard.py`: scans all same-name skill copies, flags "old · PC-token only" by file fingerprint
- `checkin.py`: defaults to `--refresh-policy always`, rotating on every run; rotation carries `X-Domain`; RESULT line gains `rotated=yes/no`
- `sms-login.py`: refactored onto wbcommon; `refresh` gains dual-domain and previous-token backup
- `setup.py`: fixed refresh_token being silently discarded; added Windows `%LOCALAPPDATA%` candidate path
- `doctor.py`: three new checks — rotation freshness, previous-token backup, old copies
- `daily-checkin.sh`: post-failure `doctor.py` root-cause diagnosis
- **New** `USAGE.md` (user guide)

### v1.2.0

- Introduced SMS-code login; mobile no longer depends on a PC
- Passive renewal + three config locations

### v1.0.0

- Initial version, desktop login-state only

---

## Credits

Maintained by [@windcool18-maker](https://github.com/windcool18-maker). The original failure post-mortems and design trade-offs are written up in this article (Chinese):
[《每天领积分总忘记？不用PC，手机自动签到 workbuddy》](https://mp.weixin.qq.com/s/g9eyb029Q2XrRdDSk7HBzA).

## License

[MIT](LICENSE)
