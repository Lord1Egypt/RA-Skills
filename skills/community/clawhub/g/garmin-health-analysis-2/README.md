# Garmin Health Analysis

> Talk to your Garmin data naturally. Sleep, HRV, Body Battery, training
> readiness, activity splits, and the Garmin calendar: trips, races and events.

**Forked from [eversonl/ClawdBot-garmin-health-analysis](https://github.com/eversonl/ClawdBot-garmin-health-analysis).**
The original was a solid start but had gone quiet for over six months
([issue 5](https://github.com/eversonl/ClawdBot-garmin-health-analysis/issues/5))
and did not cover what I needed: per-activity splits, auth resilience, extended
metrics, time-based queries, and the calendar. This fork adds all of that.

## What's Different Here

| Feature | Original | This Fork |
|---------|----------|-----------|
| Activity splits (per-km/lap HR + pace) | no | yes |
| Auth resilience (429 retry, token fallback, legacy migration) | no | yes |
| Time-based queries ("what was my HR at 3pm?") | no | yes |
| Extended metrics (VO2max, training readiness, endurance score) | no | yes |
| FIT/GPX file download and analysis | no | yes |
| Per-second activity detail queries | no | yes |
| Interactive HTML dashboards | no | yes |
| Calendar: trips, races/events, naps, weigh-ins | no | yes |
| Jet Lag Adviser trips: create / replace / delete | no | yes |
| Health Snapshot fetch (on-demand 2-min resting recording) | no | yes |
| Health Snapshot persistence (`garmin.health_snapshot`, one row per recording) | no | yes |

## Installation

```bash
pip3 install 'garminconnect>=0.3.18' curl_cffi fitparse gpxpy
python3 scripts/garmin_auth.py login
```

`garminconnect >= 0.3.18` is required for the Jet Lag Adviser trip API. That
release also dropped the old `garth` dependency.

Destructive trip operations (`trip-delete`, `trip-update`) are **read-only by
default**: they preview the change and exit 2, and only act when passed
`--confirm-delete` / `--confirm-update`.

### Optional: unattended re-login with email 2FA

If Garmin challenges a fresh credential login with a second factor and you want re-login
to work without a human, tell the script how to answer it. Normal token renewal
(`grant_type=refresh_token`) never touches MFA, so this matters only when a stored token
dies.

**Garmin's two-step verification offers SMS and e-mail only. There is no authenticator-app
/ TOTP option on the account, so this skill does not implement one.** The practical
second factor for an unattended run is the emailed passcode.

Choose the source with `GARMIN_MFA_MODE`:

| Mode | Behaviour |
|---|---|
| `auto` (default) | `GARMIN_MFA_CODE` if set, else the mailbox if credentials are configured, else an interactive prompt |
| `email` | mailbox passcode only |
| `stdin` | prompt on the terminal |
| `off` | never read mail, never prompt; a challenged login fails loudly |

`GARMIN_MFA_CODE` accepts a one-shot code, which is the cleanest option for a manual
re-login: export it and run the login once.

Mailbox settings, used only when the mailbox is the chosen source. Everything here is
deployment-specific, so it lives in environment variables or a gitignored `.env.garmin`
file beside the workspace root, never in the source:

| Variable | Meaning |
|---|---|
| `GARMIN_IMAP_HOST` | IMAP server for the mailbox that receives the passcode |
| `GARMIN_IMAP_PORT` | defaults to 993 |
| `GARMIN_IMAP_USER` / `GARMIN_IMAP_PASSWORD` | explicit mailbox credentials |
| `GARMIN_IMAP_ACCOUNT` | which himalaya account holds the Garmin address, if credentials come from himalaya |
| `GARMIN_IMAP_ALLOW_HIMALAYA` | set to `1` to permit reading mail credentials out of your himalaya config. Off by default: those credentials were configured for himalaya, not for this skill. |

With `GARMIN_MFA_MODE=off`, or with no mailbox configured, the skill never opens a
mailbox at all. When the mailbox is in use, exactly one message is removed after its code
is read, identified by UID, never a mailbox-wide expunge.

Full setup guide in [SKILL.md](SKILL.md).

## What You Can Do

- "How did I sleep last night?", sleep hours, stages, score
- "Show me my last run with splits", per-km pace, HR, cadence
- "What's my recovery like this week?", Body Battery, HRV, readiness
- "What trips do I have coming up?", future trips from the Garmin calendar
- "Add a trip", create a Jet Lag Adviser trip from the CLI
- "Delete that trip", gated: the CLI previews first and needs `--confirm-delete`
- "What races did I run?", races/events with dates and links
- "Is my VO2max improving?", trend over time
- "Download the GPX for Sunday's run", route data
- "What was my heart rate at 3pm yesterday?", time-based queries

## What's Included

```text
scripts/
├── garmin_auth.py              # Login, token refresh, credential resolution
├── garmin_data.py              # Core metrics: sleep, HRV, Body Battery, activities
├── garmin_data_extended.py     # VO2max, training readiness, endurance score
├── garmin_calendar.py          # Calendar: trips, races, events + trip create/update/delete
├── garmin_activity_files.py    # FIT/GPX download and analysis
├── garmin_query.py             # Time-based queries
└── garmin_chart.py             # HTML dashboard generation
```

## License

Apache 2.0. See [LICENSE](LICENSE).

## Credits

Original by EversonL. Extended by bolinches.
