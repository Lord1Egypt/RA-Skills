# Changelog

## 3.0.4 (2026-12-04)

- The paid check: ask the user before the upload whether Qualia may start it by itself, and, unless they said yes, switch it off as the first command after the upload. 3.0.3 read to ClawHub's scanner as if paid work could start before the user approved it.
- After a Task is edited, running `assign-task` again does not move its links to the new revision (found by the last agent of the test). The skill now says to settle the wording before linking, and names `relink-task`.
- VLM verdicts stand as soon as `checks findings` lists them, even while the run still reads RUNNING.
- Read an issue's `.blocks`, not its code: the same code can block or be a note.
- README: no `npx clawhub@latest` install line.

## 3.0.3 (2026-12-04)

Fixes from a blind test. Ten fresh agents, in two rounds, had only this skill and did real jobs on Qualia: a full curation, free checks only, a Hugging Face import on a budget, pinning and downloading a curated dataset, and a one-line request. Six fresh readers answered questions from the file alone.

- One command lists every problem on every episode, with why and when: `qualia dataset issues list <dataset> --filter 'state = OPEN'` (`.text`, `.timeSeconds`). The old line read only the VLM check's findings, so it came back empty on a free-only dataset and missed the blocking problems found at upload.
- The paid check: switch the automatic run off right after the upload or import unless the user agreed to it, link the user's own Task before preparation ends, then estimate, tell the user the number, and run once, capped. Without that, the automatic run judged episodes against similar Tasks from other datasets. The estimate is a ceiling; `--filter` and `--max-episodes` work on the estimate and the run.
- A keep is a verdict: keep only what passed (`--filter 'state = KEPT AND judged = true'` for the VLM passes) and leave unread episodes unruled. One agent had kept 44 episodes nothing had read.
- What a version holds, in plain words, with `.preview.episodeCount` to read before pinning: after one reject, a version takes only what someone kept.
- `download` names its format (`--format lerobot_v3`, `lerobot_v2_1`, `mcap_ros2`) and `--labels`; the folder must not exist yet; the video comes back AV1.
- Install the CLI exactly as the docs say, read from the docs first: a client that does not match the platform fails only at upload.
- Ask for success and failure in the user's words before the upload, and propose wording from the task string when they have none. A Task file example that works with the current and the next CLI; Task names are at most 32 characters and must differ from every raw task string.
- Waits are short polls (`.state`, `.freeChecksPending`, `.checkRuns[].state`), not one long blocking call; a missed automatic run can be cancelled.
- `QUALIA_BASE_URL` is no longer required by OpenClaw's gate: the skill sets it when it is missing.
- OpenClaw install uses the owner-qualified name, as OpenClaw's docs do: `openclaw skills install @fabbe1999/qualia-skill`.

## 3.0.2 (2026-12-04)

A shorter `SKILL.md` (about 11 KB, was 22 KB): ClawHub's security scanner did not finish on 3.0.0 or 3.0.1. Setup, the ask-first rules and the main command path stay; the long SDK reference, handheld setup, robots and drafts are now read from the live docs, which the skill links.

## 3.0.1 (2026-12-03)

The same skill as 3.0.0, published again: ClawHub's security scanner did not finish on 3.0.0.

## 3.0.0 (2026-12-03)

The new Qualia platform: robot-data curation before training.

- The skill drives the official `qualia` CLI (`qualia-cli`, with `qualia-sdk`) instead of its own script. `scripts/qualia.py` and `scripts/qualia.sh` are removed.
- `SKILL.md` keeps a short setup and ask-first part (before the paid check, before bulk rulings), then carries Qualia's own SDK and CLI skill as the platform ships it: upload, link Tasks, wait for the checks, read the verdicts, rule, pin a version, download; handheld (UMI) setup; robots and grippers; drafts.
- The paid VLM check starts by itself after preparation on the platform default: the skill asks the user before the first upload and shows how to switch it off for a dataset.
- Hosts are qualia.dev: the app at app.qualia.dev, the docs at docs.qualia.dev, and `QUALIA_BASE_URL=https://api.qualia.dev`, now required next to the key.
- Every command in the skill checked against `qualia-cli` 0.3.0, the current release on PyPI.
- Fine-tuning commands are removed: training isn't on plans yet.
- Requirements: the `qualia` binary instead of `python3`, with a uv install spec; `QUALIA_BASE_URL` required, `HF_TOKEN` optional.
- Exit codes are the CLI's own: 0 success, 1 failed or refused, 2 used wrongly, 3 (upload only) bytes kept but no episode derived.

## 2.1.1 (2026-06-29)

Install and setup documentation hardening.

- Documented the working OpenClaw install command: `openclaw skills install qualia-skill`
- Added warnings that owner-qualified slugs such as `@fabbe1999/qualia-skill` or `fabbe1999/qualia-skill` may fail on current installers
- Added explicit OpenClaw config example for `skills.entries.qualia.env.QUALIA_API_KEY`
- Clarified that the ClawHub slug is `qualia-skill` but the loaded skill name/config key is `qualia`
- Added post-install verification and troubleshooting steps so a silent inactive install is easier to diagnose

## 2.1.0 (2026-06-10)

Agent-native release. Built for AI agents driving the CLI programmatically.

- Global `--json` flag on all commands: exactly one JSON object/array on stdout, errors as `{"error": {"code", "message", "details"}}` with matching exit code
- Stable exit-code contract: 0 ok, 1 generic, 2 usage, 3 auth, 4 insufficient credits, 5 validation, 6 not found, 7 connection
- New `doctor` command: self-test for API key, auth/connectivity, and models endpoint
- Keyword-rich skill description for agent search (VLA, pi0, pi0.5, GR00T N1.5, ACT, SmolVLA, SARM, LeRobot)
- SKILL.md sections added: Verify your install, Machine-readable output, Exit codes
- Changelog introduced

## 1.x

Initial releases: pure-stdlib Python CLI wrapping the Qualia API (models, instances, credits, projects, dataset-keys, hyperparams, finetune, status, cancel), SKILL.md instructions for ClawHub/OpenClaw agents, human-readable output only.
