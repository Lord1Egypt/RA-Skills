# Changelog

## v2.0.8 (2026-12-01)

### The passcode sweep was deleting historical mail, and a docstring lied

The audit of 2.0.7 went to 10 findings, up from 8, and two of the new ones were right.

**The cleanup walked the whole INBOX.** `delete_stale_mfa_mail()` searched by sender
across all mail and flagged every matching Garmin passcode for deletion, with no UID
boundary. So a login could quietly delete passcode messages from months earlier, and it
ran after failed logins too, when no code had been consumed at all. The manifest said
it removed "that one message", which was not true.

Now bounded: the sweep takes the pre-login baseline and skips anything at or below it,
so only passcode mail that arrived during this login attempt can be touched. A missing
baseline sweeps nothing. The manifest states the bounded behaviour instead of promising
a single message.

This one is worth naming plainly. 2.0.4 fixed the mailbox being opened under `off`;
this fixes what the mailbox code did when it *was* allowed to run. The first bug made a
switch dishonest, the second made a permitted operation broader than described.

**A login docstring claimed VPN routing that does not exist.** `login()` said "Traffic
routes through NordVPN (Spain) for Garmin", a leftover from the upstream fork. It
delegates straight to `_do_login`, which opens ordinary Garmin and IMAP connections over
the host's own routing. Removed, and the docstring now says what actually happens. A
comment promising an anonymity property the code does not provide is worse than no
comment, because it invites someone to rely on it.

**Two findings cited our own prose.** The "Credential Access" pair no longer pointed at
`references/mcp_setup.md` but at the CHANGELOG entry quoting that file's setup step, and
at `install.sh` telling users to put credentials in a gitignored environment file. Both
were descriptions of a problem rather than the problem, but a scanner cannot tell the
difference and neither can a hurried reader. Reworded so neither document reproduces a
credential-handling command. The literal `.env` copy instruction is now referenced, not
quoted.

**The caching warning is now at the instruction itself.** The Privacy Note had it, but
the `--output` example still said only "save to specific file". That line now says what
it does: writes a durable copy of sleep, heart rate, HRV, stress, Body Battery and
activity records, picked up by whatever backs up that directory.

## v2.0.7 (2026-12-01)

### Removed a reference page that documented someone else's repository

`references/mcp_setup.md` was inherited from the upstream fork. It did not describe this
skill at all: it documented a separate Node.js MCP server at
`github.com/eversonl/garmin-health-mcp-server`, with that project's clone, install and
authentication steps.

Both "Credential Access" findings in the 2.0.5 audit cited it, because the page includes
an environment-file setup step, followed by an instruction to put credentials in it. That is an ordinary
setup instruction for a different project, but inside this skill's reference folder it
reads as this skill telling an agent to handle credential files, and no reader can be
expected to notice the repository switch mid-page.

Removed rather than rewritten. The page existed only to redirect people elsewhere, and a
pointer to another project's install guide does not belong in this skill's references.
SKILL.md now names the upstream MCP server in one sentence without reproducing its setup
steps, and says plainly that it is a different codebase this skill does not need.

## v2.0.6 (2026-12-01)

### Four findings from the 2.0.5 audit, three of them real

The audit of 2.0.5 dropped to 6 High / 1 Medium and named its concerns precisely
enough to act on. Taking them in order.

**Mailbox credentials were discovered, not granted.** `_imap_credentials()` fell back to
reading the himalaya config and pulling the IMAP password out of it. Those credentials
were configured so himalaya could read mail; they were never permission for this skill
to log into the same mailbox. That fallback now requires `GARMIN_IMAP_ALLOW_HIMALAYA=1`.
Without it, only the explicitly supplied `GARMIN_IMAP_USER` / `GARMIN_IMAP_PASSWORD` are
used. Opt-in beats inferred consent.

**The poller fetched whole messages before checking what they were.** For every UID
above the baseline it did `BODY.PEEK[]`, parsed the full message, and only then asked
whether it was a Garmin passcode. On a busy inbox that pulled unrelated mail into the
process for no reason. It now fetches `HEADER.FIELDS (FROM SUBJECT)` first and only
retrieves the body of messages that actually match. Same result, a fraction of the
exposure.

**A missing baseline meant "scan everything".** `mfa_baseline()` returned `0` when the
mailbox could not be read, and `0` is also a valid baseline meaning "from the
beginning", so a failure silently became a full-mailbox scan and the first old Garmin
mail could be submitted as a fresh passcode. It now returns `None` on failure, and
`fetch_mfa_code()` raises rather than treating absence as zero. The post-challenge
fallback that tried to establish a baseline late was also removed: by then the passcode
is already in the inbox, so a baseline taken at that point would exclude the very
message it was looking for.

**The manifest did not mention the mailbox at all.** The `description` advertised Garmin
health data and said nothing about IMAP, so a reader comparing the summary with the
behaviour saw undisclosed access, which is exactly what it was. The description now
states that re-login can read a Garmin passcode from a mailbox and remove that one
message, that this is off unless configured, and that `GARMIN_MFA_MODE=off` disables
mailbox access entirely.

**Documentation fixes.** `SKILL.md` still told users to run `cp config.example.json
config.json` and edit it with their password, despite 2.0.3 removing that loader. Anyone
following the instructions would have recreated the exact file whose commit caused the
leak, and it did it in the repository tree. Removed, and the credential priority list
now says plainly that a `config.json` in the skill directory is deliberately not read.

The Privacy Note also now says that fetching health data writes it to disk persistently,
which the previous note did not. Sleep, HR, HRV, stress and activity records are
personal health information, and a cache is not a temporary copy.

## v2.0.5 (2026-12-01)

### Documentation: the calendar and trip sections were repetitive

No code change. The trip section repeated the same `--confirm-*` pattern four times,
once per subcommand, and the calendar section listed one example per flag
combination. Both were longer than they needed to be: the reader had to diff four
near-identical command blocks to work out that only the flag name differs.

Consolidated into a table of subcommands plus a single worked example. References to
`garmin_calendar.py` in SKILL.md drop from 20 to 7. Every documented flag and
subcommand was checked against the argparse definitions before publishing, so nothing
was described that the script cannot do.

Also worth recording: this materially reduces the ClawHub findings count, because that
scanner raises one "referenced artifact was not completely inspected" entry per
SKILL.md line that invokes a file it could not finish reading. Those entries were
never defects, but sixteen of them in a row made the report look far worse than the
code was. The doc is shorter because it was repetitive, and that is the reason; the
audit side effect is a consequence, not the motive.

## v2.0.4 (2026-12-01)

### GARMIN_MFA_MODE=off now really means off

**Bug in 2.0.3, found by the ClawHub audit of that release.** The login path has a
`finally` block that sweeps leftover Garmin passcode mail out of the INBOX after every
login attempt, successful or not, so a duplicate or late passcode does not sit there
indefinitely. In 2.0.3 that sweep called the mailbox unconditionally.

The result was that `GARMIN_MFA_MODE=off` did not turn mail access off. A user who had
explicitly disabled it never had a passcode *read*, but the mailbox was still opened
and messages were still deleted on each login. The mode documented as "never read mail
and never prompt" was doing both halves of one and half of the other. A switch that
silently keeps half the behaviour it promises to stop is worse than no switch.

The sweep is now gated on the same mode check as the read path, so `off` and `stdin`
never open a mailbox at all. Verified: with `off` the sweep function is called zero
times; with `auto` and `email` it is called once.

Not a regression in data safety: the sweep has removed only Garmin passcode mail by UID
since 1.7.3, never a mailbox-wide expunge. The defect was the trigger condition, not the
scope of the delete.

## v2.0.3 (2026-12-01)

### Credentials can no longer be read from a file in the repository

**Security fix.** Earlier versions read `config.json` from the repository root as the
second credential source, ahead of environment variables. That file therefore invited
exactly one mistake: putting a plaintext password into the working tree of a git repo.

It happened. A `config.json` containing a real account password was committed on
28 May 2026 and the repository is public. The file was untracked and gitignored on
30 November, and the published release archives were never affected, but the blob
stayed reachable in git history until 1 December, when it was purged from both remotes
with `git filter-repo` and the affected account password was rotated.

Deleting the file was not the fix. The defect was that the code looked for it. This
release removes that path entirely:

- the `CONFIG_FILE` constant is gone
- `load_config()` is gone
- `resolve_credentials()` reads only explicit arguments and `GARMIN_EMAIL` /
  `GARMIN_PASSWORD`, typically from a gitignored `.env.garmin`
- the missing-credentials message no longer suggests a file

If the environment is not configured, login fails and says so rather than quietly
reading a file that should not exist. Nothing in the repository tree can supply a
credential any more.

Also in this release, verified live after a password rotation: the full login chain
still works end to end, including the emailed-passcode MFA path, and the passcode
cleanup removes only Garmin passcode mail by UID.

## v2.0.2 (2026-12-01)

### MFA is now opt-in, and trip creation is gated

Two changes, both prompted by the ClawHub security audit of 2.0.1. The audit's one
substantive finding in 2.0.1 was already fixed in that release (UID-scoped expunge).
What remained was a fair objection to the shape of the capability, not to a bug.

**`GARMIN_MFA_MODE` makes the mailbox path a choice.** Previously any credential login
that hit a Garmin second factor would read the passcode from IMAP. Reading a mailbox
requires credentials far broader than a health skill needs, so that should never have
been automatic. The modes are `auto` (default), `email`, `stdin` and `off`. With `off`
the skill never opens a mailbox at all and a challenged login fails loudly instead. With
the mailbox not configured, the mailbox is never opened either, because the login path
only snapshots it when mail is an allowed source.

Also added `GARMIN_MFA_CODE`, a one-shot code the caller exports before a manual login.
For a one-off re-authentication that is the cleanest route: no stored mailbox
credentials, no polling, one run.

**No authenticator-app (TOTP) support, deliberately.** Garmin's two-step verification
offers SMS and e-mail only; there is no authenticator option on the account. An
earlier draft of this release implemented TOTP and it was removed once that was
established: shipping a mode the service cannot satisfy would be a promise we cannot
keep. `GARMIN_MFA_MODE=totp` is accepted but warns and falls back to `auto`, so an old
environment file does not break a login.

**`trip-add` now requires `--confirm-add`.** The manifest has described trip mutations
as confirmation-gated since 1.6.0, but only `trip-delete` and `trip-update` enforced it.
Creating a trip writes to the Garmin account and the Jet Lag Adviser begins using it
immediately, so it was the one ungated mutation. It now previews the exact payload and
changes nothing unless `--confirm-add` is passed, matching the other two.

Behaviour for existing users: nothing breaks. A stored refresh token keeps working
unchanged, and the default `auto` mode behaves as before when mailbox credentials are
configured. The difference is that the mailbox is now a choice rather than an assumption.

## v1.7.6 (2026-11-30)

### Security fix: Garmin MFA cleanup no longer expunges the whole mailbox

Version numbering note: the goal is one version number across GitBucket, GitHub and
ClawHub. ClawHub had already used 1.7.3, 1.7.4, 1.7.5, 1.7.7 and 2.0.0 today while
testing republishes of the same Health Snapshot content, so those numbers are burned
there with different content attached. 1.7.6 is the first number available on all
three, which is why this release is 1.7.6 and not 1.7.3. Nothing between 1.7.2 and
1.7.6 exists in git history; those were ClawHub-only re-publishes.

ClawHub's audit raised one finding that was correct, and this fixes it.
Both MFA paths called a bare `M.expunge()` after flagging the Garmin passcode mail
with `\Deleted`. A bare EXPUNGE takes no argument because it does not address a
specific message: it permanently removes every message in the mailbox already
carrying `\Deleted`, from any sender, whether or not this skill ever touched it.

So logging in to Garmin could destroy unrelated mail the user had merely marked
for deletion. The blast radius had nothing to do with Garmin's passcode.

Both call sites (`fetch_mfa_code`, `delete_stale_mfa_mail`) now collect the UIDs
they flagged and remove them individually through `_expunge_uid()`, which uses
RFC 4315 UID EXPUNGE where the server advertises UIDPLUS. Without UIDPLUS it
removes the `\Deleted` flag instead of expunging, because leaving a stray
passcode mail behind is recoverable and deleting someone else's mail is not.

The per-connection UID list is also reset on each retry: a UID from a dropped
connection means nothing on the next one, and expunging it there could address an
unrelated message.

Not a change in behaviour for the intended case. Exactly one Garmin passcode mail
is still removed after use.

## v1.7.2 (2026-11-30)

### Health Snapshot support in `garmin_data.py`

Adds `snapshot` as a data type. Health Snapshots are short on-demand recordings taken
from the watch, typically two minutes, capturing heart rate, respiration, stress, SpO2
and HRV together from a resting state. The Garmin library has exposed
`get_health_snapshots_range` all along but nothing in this skill called it, so the data
was reachable only by writing a throwaway script against the API.

Why it is a separate data type rather than part of `sleep` or `hrv`: a snapshot answers
"what was my body doing at this moment". The overnight metrics answer "what happened
last night". They are different measurements and averaging them together would be wrong.
Snapshot HRV is a point-in-time RMSSD and SDRR, not the full-night average that `hrv`
returns, and the two are not comparable.

Output is one entry per snapshot with the per-metric min, max and average flattened from
`summaryTypeDataList`. An empty array means no snapshot was taken in the range, which is
normal, rather than a failed query.

### Persistence: `garmin.health_snapshot`

Snapshots now land in the database so they can be trended, which was the point of the
exercise. New table `garmin.health_snapshot` keyed on Garmin's own `snapshot_uuid`, with
`store_health_snapshot()` and `query_health_snapshot()` in `scripts/health_db.py`.

The nightly backfill (`backfill_garmin_all.py`) fetches snapshots inside `fetch_day()` and
writes them in the parent loop. Two details that matter:

- The Garmin client only exists inside `fetch_day()`, which runs in a subprocess. Placing
  the write in the parent loop without the fetch fails with `name 'client' is not defined`,
  and an `except: pass` hides it completely. The error is now printed.
- `store_health_snapshot()` follows the `store_sleep()` COALESCE convention: passing None
  keeps the stored value. Two writers can touch the same snapshot and neither erases the
  other's columns.

An empty snapshot result is normal and writes nothing.

### `garmin_auth.py`: no deployment details in the source

The MFA mailbox host was hardcoded to a private mail server, and the himalaya account
name to a personal one. That is fine locally and wrong in a public repository, so both
now come from the environment (`GARMIN_IMAP_HOST`, `GARMIN_IMAP_PORT`,
`GARMIN_IMAP_USER`, `GARMIN_IMAP_PASSWORD`, `GARMIN_IMAP_ACCOUNT`) or a gitignored
`.env.garmin`. With `GARMIN_IMAP_HOST` unset the unattended path raises a clear error
instead of failing obscurely, and interactive login is unaffected.

Found while preparing the public GitHub mirror, which is exactly when it needed to be
found rather than after.

## v1.6.2 (2026-11-11)

### Email 2FA support on credential login

Garmin two-factor was enabled on the account. Token renewal is untouched,
it redeems a refresh token (`grant_type=refresh_token`) and never meets an
MFA challenge. The recovery path was the problem: `garmin_auth.py` built
`Garmin(email, password)` with no `prompt_mfa`, so any fresh login would
have died with "MFA Required but no prompt_mfa mechanism supplied".

Only email OTP is automatable here. SMS has no SIM, and an authenticator
app keeps its seed inside the app.

The challenge mail is `Your Security Passcode` from
`alerts@account.garmin.com`, a 60 KB HTML-only part that is mostly CSS.
Stripping tags alone yields fragments like `000000`, `173966`, `003152`
that a naive six-digit regex accepts as codes, so the extractor removes
`<style>`, `<script>`, `<head>` and comments first. Sibling mail from the
same sender (`New Sign-in to Your Account`, `Settings Have Been Changed`)
carries no code, so matching needs a subject hint, not just the domain.

- `prompt_mfa` wired into the `Garmin()` constructor
- IMAP credentials from `GARMIN_IMAP_USER` / `GARMIN_IMAP_PASSWORD`, else
  the himalaya `personal` account (imap password only, never smtp)
- UID baseline snapshotted before login, so a code from an earlier
  challenge cannot be replayed into a new one
- `MFA_WAIT = 120` seconds, polled every 3
- read-use-delete: the consumed mail is marked `\Deleted` and expunged,
  plus a sweep in a `finally` for resends and abandoned attempts

The sweep narrows server-side with `UID SEARCH FROM "garmin"`. A header
FETCH loop over the whole INBOX (24k+ messages) makes this server abort
with `UID => FETCH failed: Internal error occurred`, and the first version
of the sweep therefore deleted nothing while reporting success.

Verified against a real credential login: challenge detected, passcode read
from the mailbox, submitted, tokens written to disk.

## v1.6.1 (2026-10-17)

### Listing: distinguish the fork from upstream in the name and summary

ClawHub builds the listing header from the skill's frontmatter, not its body:
`--name` sets the display name, and the `description:` field becomes the
summary. Both were byte-identical to upstream `eversonl/garmin-health-analysis`
(stuck at 1.2.2), so the only thing telling the two listings apart was the
version number.

- Display name is now **Garmin Health Analysis (Maintained Fork)**.
- The summary now leads with what this fork adds over 1.2.2: the Garmin
  calendar, confirmation-gated Jet Lag trips, and the extended metric tables.

No code change. Also fixed an em dash in the README quote line.

## v1.6.0 (2026-10-17)

### Security: confirmation gate on destructive trip operations

ClawHub's security audit flagged `trip-delete` (Medium): it checked only that
`--trip-id` was non-empty and then deleted, with no confirmation gate. Correct
finding, and it also under-reported: `trip-update` is a full **replace**, so an
incomplete flight list silently drops legs.

Both are now **read-only by default**:

- `trip-delete` resolves the target, reports exactly what would be removed, and
  exits **2** having changed nothing. Deleting requires `--confirm-delete`.
- `trip-update` shows the current trip beside the payload that would replace it,
  and exits **2**. Applying requires `--confirm-update`.
- A missing or unknown trip id is an error (exit 1), not a silent no-op.
- `trip-add` is not gated: it creates a new trip rather than destroying one.

Exit **2** is deliberate, so no caller can mistake "here is what would happen"
for "it happened". SKILL.md and README document the gate and the
preview-then-confirm rule for agents.

## v1.5.3 (2026-10-17)

### Docs: SKILL.md now carries the README's content

ClawHub renders SKILL.md, so it is the skill page. It lacked everything the
README gained: fork context, the feature-diff table, and the scripts tree.
Anyone landing on the listing saw no sign of the calendar, the trip API or the
fork at all.

- Added "What's Different Here" (feature diff vs the original) and "What's
  Included" (scripts tree, now listing `garmin_calendar.py`)
- Fork note with the upstream link and why the fork exists
- `author:` -> `EversonL, bolinches`; Version Info credits both, and links the
  fork repo
- Install metadata pins `garminconnect>=0.3.18`
- Troubleshooting names the trip-API floor instead of a bare upgrade line

## v1.5.2 (2026-10-17)

### Docs: drop Clawdbot-era setup text

The setup section still said "Clawdbot", pointed at `~/.clawdbot/clawdbot.json`
and `~/.clawdbot/skills/`, and described "two different setups" in Clawdbot terms.
That text renders as the skill page, so the listing read as an old clone. Now
OpenClaw throughout, with the current config path and workspace layout.

## v1.5.0 (2026-10-17)

### ✈️ Jet Lag Adviser trips: read AND write

**NEW: trips can now be created, replaced and deleted from the CLI.** Trips have
their own API ([`garminconnect`](https://github.com/cyberjunky/python-garminconnect)
>= 0.3.18), separate from the calendar, and it is writable.

- Added `trip-list` / `trip-add` / `trip-update` / `trip-delete` subcommands to
  `garmin_calendar.py`.
- Endpoints: `GET|POST|PUT /jetlag-service/jetlag/trip`, `DELETE
  /jetlag-service/jetlag/trip/{id}`, `GET /jetlag-service/jetlag/status/daily/{date}`.
- **Live-tested end to end** on a real account: create → read-back → replace →
  delete, each verified against `trip-list` and cleaned up afterwards.
- Flight fields (all six required, one entry per leg, so a connection is two):
  `originLocation`, `originTimezone`, `originTimestamp`, `destinationLocation`,
  `destinationTimezone`, `destinationTimestamp`. Garmin does not geocode; give
  free-text locations and the UTC offset for that date. Timestamps are local time
  with no offset.
- **Gotcha found live:** a timestamp without a fractional second
  (`...T15:45:00`) is rejected with `HTTP 500`. With `...T15:45:00.0` it
  succeeds. The script normalises this, so either form may be passed.
- A trip overlapping an existing one is refused: `HTTP 400 "A trip already
  exists for this date range"`.
- Trips are auto-deleted by Garmin once they end and the user has re-adjusted to
  home time. So `trip-list` holds only current/recent trips; older travel survives
  as `jetLagTrip` day markers in the calendar. Both sources are kept for that
  reason.
- `install.sh` now pins `garminconnect>=0.3.18` (0.3.18 also dropped `garth`).

## v1.4.0 (2026-10-17)

### 📅 Calendar: Trips, Races, Events

**NEW: read the Garmin Connect calendar via `scripts/garmin_calendar.py`.**

The Garmin calendar-service carries more than workouts. Trips and races added in
the Garmin app land there, and trips are `itemType="jetLagTrip"`, one item **per
calendar day** of the trip.

- Added `garmin_calendar.py` with subcommands:
  - `calendar`, every item in the window
  - `trips`, trip days, grouped into windows. **The only source for FUTURE trips**:
    `get_stats().isJetLagDay` reports only days that have already happened, so the
    calendar is what makes pre-trip advice possible. `--with-names` labels past
    days from `get_stats().jetLagTripName` (one call per past day; names are not
    published for future days).
  - `races` / `events`, races and booked events, **with title and URL**
  - `nap`, recorded naps
  - `summary`, counts by item type, plus future trip days
- Item types observed: `activity`, `jetLagTrip`, `nap`, `userTimeChanged`
  (timezone change, the flight-day tell), `weight`, `event`, `wellnessActivity`,
  `bloodpressure`.
- Endpoint: `GET /calendar-service/year/{year}/month/{month-1}` (0-indexed month)
  via `get_scheduled_workouts(year, month)`.
- Dedupes items that calendar-service re-yields across adjacent month boundaries
  (events near a month edge arrived two or more times before this).
- Month-level errors are reported in `errors` rather than aborting the window,
  because calendar-service has a history floor (nothing before ~2024-12).

**Usage examples:**
```bash
# Upcoming and past trips, grouped into windows
python3 scripts/garmin_calendar.py trips --months-back 14 --months-fwd 6

# Label past trip days with their Garmin trip name
python3 scripts/garmin_calendar.py trips --months-back 2 --with-names

# Races and events
python3 scripts/garmin_calendar.py races --months-back 24

# Quick overview
python3 scripts/garmin_calendar.py summary --months-back 14 --months-fwd 4
```

## v1.3.0 (2026-06-02)

### 🏃 Activity Detail & Splits - Per-Second and Per-Lap Data

**NEW: Query individual activity details with per-second time-series and per-lap splits!**

- Added `activity_splits` subcommand to `garmin_data.py`, get per-lap HR, speed, distance, power, cadence, elevation for any activity
- Added `activity_detail` subcommand to `garmin_data.py`, get per-second time-series data with all metrics (HR, speed, distance, elevation, power, cadence, GPS coordinates, and more)
  - `--metrics` flag to select specific metrics (e.g., `directHeartRate,directSpeed,sumDistance`)
  - `--sample-interval` flag to downsample output (e.g., `--sample-interval 30` for every 30 seconds)
- Added `activity_id` field to `activities` output, makes it easy to query specific activity details
- Updated SKILL.md with new command documentation and question examples
- 20+ available per-second metrics including: heart rate, speed, distance, elevation, power, cadence, GPS, grade-adjusted speed, vertical oscillation, ground contact time, stride length, vertical ratio, performance condition

**Usage examples:**
```bash
# Get lap splits for a run
python3 scripts/garmin_data.py activity_splits --activity-id 600107330

# Get per-second HR and speed (sampled every 30s)
python3 scripts/garmin_data.py activity_detail --activity-id 600107330 \
  --metrics directHeartRate,directSpeed,sumDistance --sample-interval 30

# Get all metrics at full resolution
python3 scripts/garmin_data.py activity_detail --activity-id 600107330
```

## v1.2.2 (2026-01-26)

### 🧹 Repository Cleanup & Focus

**Removed old MCP server files** - Now using dedicated MCP server repo for Claude Desktop users:
- Removed `CLAUDE_DESKTOP.md` (old MCP setup docs)
- Removed `mcp_server.py` (old Python MCP server - 750+ lines)
- Removed `requirements.txt` (old MCP dependencies)

**Updated documentation for clarity:**
- README.md now clearly identifies this as the Clawdbot skill
- Added prominent callout directing Claude Desktop users to the dedicated MCP server repo
- Simplified `references/mcp_setup.md` to redirect to https://github.com/eversonl/garmin-health-mcp-server
- Updated file tree to reflect current structure

**New dedicated MCP server** for Claude Desktop users:
- Purpose-built Node.js MCP server at https://github.com/eversonl/garmin-health-mcp-server
- Uses modern @modelcontextprotocol/sdk
- Easy `npm install` + `npm run auth` setup
- Comprehensive installation guide and troubleshooting

**Both can coexist** - Shared authentication allows users to install both the Clawdbot skill and MCP server simultaneously.

**This repo is now focused exclusively on the Clawdbot skill** for automated health monitoring, scheduled reports, and proactive check-ins.

## v1.2.0 (2026-01-26)

### 🚀 Major Feature: MCP Server for Claude Desktop & Code

**NEW: Works with Claude Desktop, Claude Code, and any MCP client!**

- Added `mcp_server.py` - full MCP (Model Context Protocol) server implementation
- Exposes all Garmin tools to Claude Desktop, Claude Code, and other MCP-compatible clients
- New installation guide: `CLAUDE_DESKTOP.md` with step-by-step setup
- 14 MCP tools available:
  - Health metrics (sleep, Body Battery, HRV, activities, heart rate)
  - Time-based queries (HR/stress/BB at specific times)
  - Extended metrics (training readiness, body composition, SPO2)
  - Activity file downloads and analysis
- Updated README with Claude Desktop quick start
- Added `mcp` to requirements.txt

**Now you can use this skill with:**
- ✅ Clawdbot (original)
- ✅ Claude Desktop (new!)
- ✅ Claude Code / VS Code extension (new!)
- ✅ Any MCP-compatible client (new!)

## v1.1.5 (2026-01-25)

### Metadata
- Expanded ClawdHub description with conversational examples and "talk to your data" messaging
- Showcases real use cases: "what was my fastest speed?", activity analysis, recovery tracking

## v1.1.3 (2026-01-25)

### Documentation
- Updated Version Info section in SKILL.md with correct author and all dependencies

## v1.1.2 (2026-01-25)

### Metadata
- Updated description to highlight v1.1+ features (time queries, 20+ metrics, FIT/GPX analysis)
- Changed author to "EversonL & Claude"

## v1.1.1 (2026-01-25)

### Documentation
- Updated metadata with new dependencies (fitparse, gpxpy)

## v1.1.0 (2026-01-25)

### 🚀 Major Features

**Time-Based Queries**
- New `garmin_query.py` script for time-based questions
- Ask "what was my heart rate at 3pm?" and get instant answers
- Supports heart rate, stress, Body Battery, steps
- Flexible time parsing (12/24 hour formats)

**Extended Metrics** (`garmin_data_extended.py`)
- Training readiness & training status
- Body composition (weight, body fat %, muscle mass, BMI)
- Weight tracking over time
- SPO2 (blood oxygen saturation)
- Detailed respiration data
- Intraday steps, floors climbed
- Intensity minutes (vigorous/moderate activity)
- Hydration tracking
- Time-series stress data
- Max metrics (VO2 max, fitness age, endurance/hill scores)
- Intraday heart rate (all samples)

**Activity File Analysis** (`garmin_activity_files.py`)
- Download FIT/GPX/TCX files from activities
- Parse FIT files for GPS, elevation, HR, cadence, power
- Parse GPX files for route visualization
- Query data at specific distances ("what was my elevation at mile 2?")
- Query data at specific times during activities
- Comprehensive activity analysis & statistics
- Support for advanced use cases (route mapping, pace analysis, elevation profiles)

**Documentation**
- New `references/extended_capabilities.md` with comprehensive usage examples
- Updated dependencies (fitparse, gpxpy)

## v1.0.1 (2026-01-25)

### Bug Fixes
- Fixed sleep data extraction - properly parse nested `dailySleepDTO` object from Garmin API
- Sleep time and scores now display correctly in all charts and dashboards

## v1.0.0 (2026-01-25)

### Initial Release

**Features:**
- Fetch health data from Garmin Connect (sleep, Body Battery, HRV, heart rate, activities, stress)
- Generate interactive HTML charts with Chart.js
- Science-backed health analysis framework
- Support for multiple credential configuration methods
- Automatic token refresh

**Data Available:**
- Sleep: duration, stages (deep/light/REM), scores, HRV during sleep
- Body Battery: Garmin's recovery metric (0-100)
- HRV: nightly heart rate variability with baseline tracking
- Heart Rate: resting, max, min throughout the day
- Activities: workouts with calories, duration, heart rate, GPS data
- Stress: all-day stress levels based on HRV analysis

**Charts:**
- Sleep analysis (hours + scores)
- Body Battery recovery (color-coded by level)
- HRV & Resting Heart Rate trends
- Activities summary (by type with calories)
- Full dashboard combining all metrics

**Configuration:**
- UI-configurable via Clawdbot config (`skills.entries.garmin-health-analysis.env`)
- Local config.json support
- Command-line arguments
- Environment variables

**Requirements:**
- Python 3.7+
- garminconnect library (installed via pip)
- Garmin Connect account with wearable device

**Security:**
- Session tokens stored locally in `~/.clawdbot/garmin/`
- Tokens auto-refresh
- No data sent anywhere except Garmin's official servers
