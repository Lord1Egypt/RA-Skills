---
name: upgrade-check
description: Read-only check of an OpenClaw install before upgrading, with a plain-words report of what could break. If there is no backup, it gives the user the backup command to run themselves and never runs it
---

# Upgrade Check

Use this when the user is about to upgrade OpenClaw, asks "is it safe to update?",
had a previous upgrade go wrong, or wants to know what state their install is in
before touching it.

Most broken upgrades are predictable. The install was already unhealthy, a plugin
was half-updated, the config carried keys the new version no longer reads, the
disk or memory was too tight for the migration, or there was no way back. This
skill looks for each of those and tells the user, in plain words, before anything
changes.

## The one rule: this skill changes nothing

Every command below only reads. Do not upgrade, repair, restart, delete or edit
anything while running this skill, even if a finding suggests a fix. Report the
fix and let the user decide. The commands make no config, install, service or
migration changes; OpenClaw may still write its own logs and caches while they
run.

Never print secret values. When a finding names a config path that holds a key
or token, report the path only.

Never run these during the check, because they write:

- `openclaw doctor`, `openclaw doctor --non-interactive`, `openclaw doctor --fix`.
  Ordinary doctor can copy legacy config and migrate state even without `--fix`.
  `--non-interactive` only suppresses prompts, it still writes.
- `openclaw update` in any form except `openclaw update status`. Even
  `openclaw update --dry-run` can replace the latest entry in the update history,
  which is the record you need if a past update went wrong.
- `openclaw update repair`, `openclaw plugins update`, `openclaw backup create`.

## Step 0: confirm each flag exists on this install

Older OpenClaw versions do not have every flag used here. Before each command,
check that the flag appears in that command's help:

```bash
openclaw --version
openclaw doctor --help
openclaw plugins list --help
openclaw gateway status --help
openclaw config validate --help
openclaw update status --help
```

If a flag is missing, skip that check and say so in the report. Never fall back
to a different command. In particular, if `--lint` is not listed under
`openclaw doctor --help`, skip the doctor check entirely. Bare `doctor` writes, so it
never stands in for it.

The CLI can be slow to start on a busy host. Give each command a couple of
minutes before treating it as hung, and run them one at a time.

## Step 1: what is installed

```bash
openclaw --version
openclaw update status --json
```

`update status` shows the update channel, whether a newer version is available,
and the most recent update run. If that run did not succeed (for example it
shows `pending`, `rolled-back`, `error` or `failed`), look at its `reason`, its
date and its candidate version, then compare with `openclaw --version`:

- Same version as now, or a run still in progress: a previous upgrade did not
  finish. Stop here and tell the user. Starting a new one on top of it is a
  reliable way to make things worse. Point them to the update recovery docs.
- An older failed run, with a newer version installed since: the install moved
  on by another route. Mention it as history and continue.

On one measured install, `update status` still showed a run from six weeks
earlier as `failed` with reason `managed-service-stop-failed`, while a later
version had since been installed another way.

The same output says which version is newest (`availability.latestVersion`).
Tell the user how far they are jumping.

## Step 2: is it healthy right now

An install that is unhealthy before the upgrade will still be unhealthy after
it, and the upgrade will get the blame.

```bash
openclaw gateway status --deep
openclaw config validate --json
openclaw doctor --lint --json
```

- `gateway status --deep` shows whether the gateway is running, whether the CLI
  and the service are the same version, and on recent versions a
  "Plugin version drift" list. A gateway that is already stopped or failing its
  connectivity check is the first thing to report: fix that before upgrading,
  or the user cannot tell afterwards what the upgrade broke.
- `doctor --lint` is the read-only doctor. It can exit with code 1 when it has
  findings; that is its normal way to report them. Read `ok` and `findings`.
- `doctor --lint` is slow. On one measured desktop install the default run took
  about four minutes. `openclaw doctor --lint --all --json` adds the deeper
  checks, among them legacy config and plugin manifest residue, and on the same
  machine it ran past five minutes without finishing. Run the default first and
  offer `--all` as an optional extra when the user has time.
- `config validate` names the exact key that is wrong. An invalid config makes
  the updater refuse before it even starts.

Report every finding with severity `warning` or higher, in the user's words:
what is wrong, and the fix doctor suggests. Do not apply the fix.

## Step 3: plugins, the usual suspects

```bash
openclaw plugins list --json
```

For each plugin, read `id`, `version`, `origin`, `enabled`, `status` and
`dependencyStatus`:

- `origin: "bundled"` plugins ship inside OpenClaw and move with it.
- Any other origin (for example `global`, installed separately) is updated on
  its own schedule. These are the ones most likely to lag behind a new release.
  List them by name with their version next to the core version. On one measured
  install, OpenClaw itself was 2026.10.8 while its four separately installed
  plugins were still 2026.10.5.
- `dependencyStatus.missing` that is not empty, or `requiredInstalled: false`,
  means the plugin is already broken before the upgrade.
- An enabled plugin whose `status` is not `loaded` deserves a line in the report.

A plugin left half-updated by an earlier run shows up at the next start. On one
measured upgrade from 2026.9.5 to 2026.9.6, the gateway log said the codex
plugin's "upgrade is unfinished, run openclaw update repair". After the first full start
the plugin listed as enabled on the new version and no repair was needed. Tell
the user that message can appear and to check `plugins list` before acting on it.

## Step 4: room to upgrade

An upgrade stages the new package next to the old one, and the first start can
keep copies of the databases before migrating them. A full disk halfway through
is a bad place to be.

```bash
df -h ~
du -sh ~/.openclaw
du -sh "$(npm root -g)/openclaw" 2>/dev/null
free -m
```

As a rule of thumb, free disk should comfortably exceed the size of
`~/.openclaw` plus the installed package. If it does not, suggest a disk cleanup
first (the `disk-doctor` skill covers that).

Memory matters too. On one measured host with a 3 GB memory limit and no swap,
the gateway alone used 1.8 to 2.5 GB and was killed by the out-of-memory killer
five times in one afternoon. If `free -m` shows little available memory and no
swap, say so: the post-upgrade doctor and the first start are the heaviest
moments.

## Step 5: is there a way back

This is the check that matters most. Ask the user directly, because you cannot
see all of it from inside the machine:

1. **A server snapshot.** On a VPS, a snapshot taken by the hosting provider
   right before the upgrade is the fastest way back. You cannot see it from the
   server. Ask: "Do you have a snapshot from today?"
2. **An OpenClaw backup.** Look for existing ones without creating any. Both
   the official archives and hand-made copies of the folder usually carry
   `openclaw-backup` in their name:

```bash
find ~ -maxdepth 3 -name '*openclaw-backup*' -printf '%TY-%Tm-%Td  %p
' 2>/dev/null | sort
```

   What counts is the date of the newest one compared with the date of the last
   upgrade. A backup taken before an earlier upgrade does not protect the
   current setup. On one measured install there were six backup folders. The
   newest was made before the upgrade to 2026.10.3, while 2026.10.8 was running.

   The folder `~/.openclaw/backups` holds OpenClaw's own migration leftovers.

A backup kept on the same disk as the install will not survive a dead disk.
Recommend storing a copy elsewhere.

If neither exists, the report must say so plainly and the user should make one
before upgrading. Give the user the official command,
`openclaw backup create --output ~/Backups/openclaw --verify`, to run
themselves. This skill never runs it. The archive can contain credentials, so
tell the user to store it with owner-only permissions.

## Step 6: known version traps

`doctor --lint` only knows the legacy keys of the version that is installed now.
It cannot predict what a future release will rename. These traps are documented
in the official OpenClaw docs and are worth matching against the user's version:

| If the user has | What happens | What the docs say to do |
|---|---|---|
| Retired sandbox registry files under `~/.openclaw/sandbox/` (`containers.json`, `browsers.json`, or those folders) | Newer doctor refuses to migrate them | Upgrade through 2026.9.7 first and run doctor there |
| An updater older than the fix that first shipped in 2026.7.2-beta.5, including 2026.6.34 to 2026.6.35 and 2026.7.33 to 2026.7.35 extended-stable | Update refuses with `plugins.load.paths: plugin path not found` when a configured plugin folder is missing | Restore the missing plugin folder or remove its configured path |
| Updater 2026.9.4 | Can refuse with `database-schema-preflight` or a database integrity error | Fix the config first; for the integrity error, install the corrective release manually |
| Model refs starting `codex/` or `openai-codex/` | Doctor rewrites them to `openai/` | Expect the change, check the agent still uses the intended login |
| Flat Talk keys such as `talk.voiceId` | Moved under `talk.provider` | Expect the change |
| Tool policy entries named `image` | Renamed to `view_image` | Expect the change |

To spot the sandbox case without changing anything:

```bash
ls ~/.openclaw/sandbox 2>/dev/null
```

## Step 7: the report

Write it for someone who is not technical. Start with the verdict, then the
reasons. Use this shape:

```text
Upgrade check for OpenClaw <version>

Verdict: <Ready to upgrade | Upgrade after fixing 2 things | Do not upgrade yet>

What I checked
- Version and update status: ...
- Health (gateway, doctor, config): ...
- Plugins: ...
- Disk and memory: ...
- Way back (snapshot or backup): ...
- Known version traps: ...

Before you upgrade
1. Take a snapshot or a backup (this one is not optional).
2. ...

Checks I could not run, and why: ...

No config, install or service was changed by this check.
```

"Do not upgrade yet" is the right verdict when there is no way back, when a
previous update is still pending or failed, or when config validation fails.

## After the upgrade

Tell the user what to expect so they do not panic. On one measured upgrade the
first start took 85 to 130 seconds to report ready, and later starts about 45
seconds. Then rerun Steps 1 to 3 of this skill and compare.

If the upgrade went wrong anyway, the guide
[OpenClaw update failed: what to check and how to roll back](https://oneclickclaw.io/guides/openclaw-update-failed?utm_source=clawhub&utm_medium=skill)
walks through recovery step by step.
