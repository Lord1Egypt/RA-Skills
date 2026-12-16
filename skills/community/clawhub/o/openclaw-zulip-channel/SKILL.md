---
name: openclaw-zulip-channel
description: Install, update, and safely configure the OpenClaw Zulip channel plugin from ClawHub or npm; use for bot credentials, access policies, opt-in features, drain recovery, and setup verification.
---

# OpenClaw Zulip Channel

Setup guide version: **2026.12.1**. Plugin id: `zulip`. Ask for authorization before installing or changing config; inspect and merge existing settings rather than replacing them.

## Install or update

Before installing, check `openclaw --version` and `node --version`: the plugin requires OpenClaw **≥2026.9.6** and Node **≥24.16 <25 or ≥26.1.0**. Do not install on an unsupported host.

Review the publisher and capabilities on the [ClawHub plugin listing](https://clawhub.ai/ftlc-ian/plugins/openclaw-channel-zulip), then install:

```bash
openclaw plugins install clawhub:@ftlc-ian/openclaw-channel-zulip
```

Alternatively, from npm (the `npm:` prefix is required; current hosts look up bare package names on ClawHub and fail with "Package not found"):

```bash
openclaw plugins install npm:openclaw-channel-zulip --accept-capabilities --force
```

`--force` confirms the non-ClawHub source; review the package before using it. In a non-interactive shell, `--accept-capabilities` is required for either source. On OpenClaw 2026.12.10–2026.12.12 a ClawHub install shows trust reason `provenance-invalid`; that's how those hosts label every community ClawHub plugin, and the plugin still loads.

**Updating.** An install without a pinned version (`clawhub:@ftlc-ian/openclaw-channel-zulip` or `npm:openclaw-channel-zulip`) follows the latest release: after `openclaw update`, the gateway's plugin maintenance installs the new plugin version shortly after restart. A pinned install (`…@2026.12.0`) stays on its version; to move it, rerun the install command with the new version while the gateway is running. `openclaw plugins update zulip` only runs with the gateway stopped.

If install or update reports **"replacement not applied"**, wait until chat is quiet and complete drain recovery:

```bash
openclaw plugins reload zulip --wait
```

Do not restart the gateway or reinstall to recover a pending replacement. Check that reload completes before testing.

## Minimal safe config

Obtain the bot email and API key from Zulip bot settings. Make `ZULIP_API_KEY` available securely in the gateway service environment (not just your interactive shell), or configure an OpenClaw SecretRef as described in the README. Never paste the key into chat or logs. For the default account, merge:

```json
{
  "channels": {
    "zulip": {
      "enabled": true,
      "url": "https://your-org.zulipchat.com",
      "email": "yourbot@your-org.zulipchat.com",
      "streams": ["bot-testing"],
      "dmPolicy": "allowlist",
      "allowFrom": ["approver@your-org.example"],
      "groupPolicy": "allowlist",
      "groupAllowFrom": ["approver@your-org.example"],
      "requireMention": true
    }
  }
}
```

The API key is deliberately omitted above: the default account resolves `ZULIP_API_KEY`. Replace the approver placeholders with explicit trusted human Zulip emails. Never use a wildcard `allowFrom`; explicit account approver emails also authorize approval reactions. Stream access is controlled separately by `groupPolicy` and `groupAllowFrom`. For DM-only use, set `groupPolicy` to `"disabled"`. See the README for multi-account credentials and policy details.

## Opt-in features

Merge only the features you want into `channels.zulip` (or the relevant account); these are off by default:

```json
{
  "progressCard": { "enabled": true, "activeEmoji": "waiting" },
  "reactionTriggers": { "enabled": true, "emoji": "fast_forward", "message": "Go ahead." },
  "topicHistory": { "mode": "on-demand" },
  "engagement": { "enabled": true, "idleTtlMinutes": 30 },
  "questions": { "widget": "poll" }
}
```

Sticky engagement lets authorized follow-ups in a topic skip the mention for 30 idle minutes after the bot is addressed; a message that is exactly `/unlisten` ends it. Poll questions render `ask_user` choices as native Zulip polls, which the mobile app shows. Per-stream mention modes go in `streamOverrides`, for example `{ "bot-testing": { "chatmode": "onmessage" } }`.

Upload the `waiting` emoji to your Zulip realm first, or omit `activeEmoji` for the default ▶. Progress cards mirror agent progress updates. Reaction triggers let eligible humans trigger a turn by reacting to this bot's messages; existing access policies still apply. With the safe config above, use reaction triggers in allowed DMs: reactions do not count as mentions, so stream triggers require a deliberately scoped `requireMention: false` stream override (see README). On-demand topic history fetches earlier context when needed; review the README's privacy and limits before enabling it.

For CLI agents such as `claude-cli` that block on exec approval, merge this **top-level** core config, not into `channels.zulip`:

```json
{ "approvals": { "exec": { "enabled": true, "mode": "session" } } }
```

This forwards exec approval prompts to the originating session. Keep explicit Zulip `allowFrom` approver emails; no Zulip native-client configuration is required.

## Behavior to know

- Stream control commands are authorized only by `groupAllowFrom` (falling back to `allowFrom` without `"*"` when it's empty); DM pairing never grants stream command access.
- Group DMs with two or more other people get their own session, and replies go to the whole group.
- The plugin redacts its own configured Zulip API keys and the gateway token from outbound messages and appends "⚠️ A credential was removed from this message." when it does.

## Verify

```bash
openclaw doctor --non-interactive
```

Confirm Zulip health and no plugin errors. Test an allowed DM and a mentioned message in `bot-testing`; verify an unlisted sender cannot invoke the bot. If enabled, test a progress update, a reaction-triggered turn, on-demand history, and a harmless CLI exec approval in the originating session. Do not restart the gateway as a routine verification step.

## References

- [README: complete configuration and behavior](https://github.com/FtlC-ian/openclaw-channel-zulip/blob/main/README.md)
- [CHANGELOG](https://github.com/FtlC-ian/openclaw-channel-zulip/blob/main/CHANGELOG.md)
- [ClawHub plugin listing](https://clawhub.ai/ftlc-ian/plugins/openclaw-channel-zulip)
