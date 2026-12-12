# MirrorSMS Agent Skill

Lets an AI agent read the SMS and one-time verification codes that arrive on **your own phone**,
through [MirrorSMS](https://mirrorsms.com). Read-only, talks only to `https://mirrorsms.com`.

Works with any agent that loads [Agent Skills](https://agentskills.io) (Claude Code, Codex,
OpenClaw, …). Needs `bash` and `curl`; no MCP server required.

## Install

```bash
npx skills add MirrorSMS/mirrorsms-mcp --skill mirrorsms-sms
```

Or copy this folder into your agent's skills directory (for Claude Code: `~/.claude/skills/mirrorsms-sms`).

## Set up your API key

1. Connect your phone at <https://mirrorsms.com> (Android app or iPhone Shortcut).
2. Open <https://mirrorsms.com/app#/api> and click **Create API Key** (starts with `sfk_`,
   read-only, shown once).
3. Save it as the first line of `~/.config/mirrorsms/api_key` (`chmod 600`), or set
   `MIRRORSMS_API_KEY` in your shell profile. Don't paste it into the chat.

Then ask your agent: *"Sign me in, and grab the code from the SMS."*

The free plan allows 20 reads a day; paid plans are unlimited. License: MIT.
