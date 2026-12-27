---
name: handup
description: Use handup to ask a person for approval with a preview, get a choice, or send a progress notice. Includes CLI setup, first request, and troubleshooting.
metadata:
  openclaw:
    homepage: https://gethandup.dev
    requires:
      bins:
        - handup
---

# handup

[Watch the 34-second demo](https://gethandup.dev/media/hero.mp4) · [Download](https://gethandup.dev/downloads) · [Quick start](https://docs.gethandup.dev/) · [CLI reference](https://docs.gethandup.dev/cli/)

handup puts requests from different agents in one inbox. Review a diff, answer a question or deny an action with a note from your terminal, desktop or paired phone.

**Already installed this skill? You only need the handup CLI running on the agent's machine.** No second skill, account or API key is needed for the local trial. This skill is free. The separate app has a 14-day trial, then a $30 one-time personal license plus applicable tax. The skill guides the agent. It does not install software or automatically intercept commands.

## Try your first request

Run `handup version` on the machine where the agent runs. If the command is missing, follow **Install** below first. If handup is already running, skip the server step.

1. Start the local server with `handup serve` in a separate terminal if needed. Leave it running. For a persistent user service on Linux with systemd or macOS, the person can use `handup service install` instead.
2. Open `handup inbox` in one terminal.
3. In another terminal, run:

```sh
handup ask --title "Test: can you see this request?" --wait --json
```

Choose Deny in the inbox and add a note. The requesting terminal should show `denied` and your feedback. Exit code 1 is expected for a denial. This test doesn't run a command.

## Install

These are instructions for the person setting up handup. Do not install software, enable services, pair devices or edit agent configuration without their permission.

- **macOS:** `brew install --cask gethandup/tap/handup`
- **Linux (glibc):** choose a package from [downloads](https://gethandup.dev/downloads), or save the installer in a new empty directory with `curl -fSLo handup-install.sh https://gethandup.dev/install.sh`. Read the file before deciding whether to run `sh handup-install.sh`. The script downloads and verifies the release archive and installs the CLI under `~/.local/bin`.
- **Alpine:** use the [musl APK instructions](https://docs.gethandup.dev/downloads/#alpine).
- **Windows x64:** use the [desktop installer or CLI ZIP](https://docs.gethandup.dev/downloads/#windows). The desktop app starts the server. For the ZIP, run `handup serve`.

Return to **Try your first request**. If OpenClaw doesn't see `handup`, check its PATH and restart the agent after installing the CLI.

## Choose the right request

**Approval:** show exactly what will change, where and under which account. Replace the sample file with the actual draft. Check previews for secrets and private data.

```sh
handup ask --title "Publish release notes on the project website?" \
  --preview markdown:release-notes.md --json
```

Add `--preview image:cover.png` or `--preview video:demo.mp4` for media. For code review, `--git-diff` snapshots a diff. For a command, `--command` shows the exact command and lets the person decide whether to run it. Only offer a command when execution is intended.

**Question:** when the person needs to choose, ask once and read their answer.

```sh
handup ask --kind question --title "Which format should I export?" \
  --option "pdf:PDF" --option "csv:CSV" --json
```

**Notice:** when no decision is needed, send the result and continue.

```sh
handup notify --title "Export finished" --summary "The local PDF is ready." --json
```

## Handle the response

- Save the request `id` and `content_hash`. If pending, follow the host's wake instructions or use one `handup wait ID --json` with that ID. After interruption, use `handup status ID --json` instead of submitting again.
- Check `run_result` first. If present, the desktop already attempted the action. Report its result and never repeat it.
- For approval, require `approved` for the same ID and hash. Read feedback and any edited `fields`. Verify the content, destination and account still match the reviewed request. Ask again if they changed outside the review. Execute once and report the result.
- For a question, read the selected option and any feedback. An answer or a notice reply does not approve a separate action. Never approve your own request. On denial, expiry, cancellation or error, stop.
- Never change the person's approval rules, mute requests or enable automatic approval. A timeout or unavailable daemon is not authorization. If the trial has ended, tell the person and leave the action on hold.

## Connect an agent or troubleshoot

If a request doesn't appear, run `handup doctor` where the agent runs. Check that the CLI and inbox reach the same daemon. A sandbox or remote host may not see your computer's local server. Don't expose it publicly to work around this.

For OpenClaw with shell access, use the CLI examples above. For a client with local stdio MCP support, configure `handup` as the command and `mcp` as its argument. Use `request_approval`, `ask_question` or `notify` for the same three workflows. Use `wait_requests` for pending decisions if the host has no native wake mechanism.

[MCP setup](https://docs.gethandup.dev/agents/mcp/) · [Custom agents](https://docs.gethandup.dev/agents/custom/) · [Phone pairing](https://docs.gethandup.dev/remote/) · [Documentation index for agents](https://docs.gethandup.dev/llms.txt)
