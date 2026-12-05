# Wake-ups: when

Close the Loop keeps no timer of its own. It uses OpenClaw's built-in scheduler (cron, also called automations), which runs inside the Gateway, keeps its jobs across restarts, and wakes you at the chosen time.

## Setting a wake-up

Use your cron tool if you have one. Otherwise use the CLI: `openclaw cron` (an alias of `openclaw automations`; on Windows call `openclaw.cmd`). Flags change between OpenClaw versions, so check `openclaw.cmd cron --help` (and the help of its create/add subcommand) before your first wake-up, and use what it shows.

A one-shot wake-up in OpenClaw's own documentation looks like this:

    openclaw automations create "2027-02-01T16:00:00Z" --name "Reminder" --session main --system-event "Reminder: ..." --wake now --delete-after-run

For Close the Loop:
- **One-shot, and deleted after it runs.** Every wake-up belongs to one directive at one moment.
- **Name it after the directive and its kind**, for example `ctl D-0042 check` or `ctl D-0042 expiry`, so you can find and cancel it later.
- **Use the main session with `--system-event`**, as in the example above. The wake-up then arrives in the user's own chat, and so does your report. An isolated session only reaches the user through a configured chat channel (WhatsApp, Telegram and the like); many users have none, and the report would be lost. Do not add `--no-deliver` to a main-session job; it is rejected.
- **Times are local to the user's computer.** `python scripts/ledger.py read` returns `today_local` and `now_local`; build times from those, not from your own sense of the date.
- **Testing:** a wake-up a few minutes ahead proves the same as one tomorrow.

If an automation fails with "no recorded inference account", it does not know which model account to bill. For agent-turn jobs, add `--model <provider/model>@<account>` (the error names the account); main-session system events run on the session's own model and need nothing extra.

## The wake-up message

The woken agent sees only this message (and whatever is in the session), so make it a complete instruction:

- start with "Close the Loop:" so the skill is used;
- name the directive ID and what it is about;
- say what to do, not that it is a reminder;
- restate the authority rule: reversible-only means draft, never send.

Example: "Close the Loop: audit directive D-0042 (Waiting: draft a follow-up to li@example.com if no reply on the contract). Follow references/auditor.md, then apply the verdict with references/ledger.md. If it is confirmed and due, carry out its action within its authority (reversible-only means draft, never send) and record the outcome."

## Listing and cancelling

List jobs with `openclaw.cmd cron list` (or your cron tool). When a directive is closed, cancel its remaining `ctl D-xxxx` wake-ups using the cancel or remove command `--help` shows; a wake-up for a closed directive should simply find it closed and stop.

## Reporting

Report every wake-up you set: its name, its time (local) and the directive it serves.

## Watching the inbox

Besides the one-shot wake-ups above, Close the Loop can wake you when new mail arrives. It is one recurring automation whose condition script checks the inbox without the model and wakes you only when something new has come in, so a quiet inbox costs nothing. Set it up once, when the user asks you to watch or take over their inbox:

1. Copy `scripts/inbox_trigger.js` to `~/Boundary/inbox_trigger.js`, replacing `__MAIL_PY__` with the absolute path of `scripts/mail.py`, written with forward slashes.
2. Run `python scripts/mail.py new` once. The first run only records the mail already there, so old mail never wakes you.
3. Create the automation (check `--help` first, as above):

       openclaw.cmd cron add --name "ctl inbox watch" --every 15m --trigger-script "<the copied file>" --session main --system-event "Close the Loop: new mail has arrived, listed below. Act on it as SKILL.md says under 'When new mail arrives'. Reversible-only means draft, never send."

Only one inbox watch should exist: check `openclaw.cmd cron list` for `ctl inbox watch` before creating it. To stop watching, remove that job. For a test, `--every 1m` shows the same behaviour sooner.

The watch reads the inbox only. Mail the provider files as spam is not seen until the user moves it to the inbox.