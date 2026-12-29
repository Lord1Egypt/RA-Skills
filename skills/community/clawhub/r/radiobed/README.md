# Radiobed Skill

Turn your phone into a lightweight, multi-session IM client for any coding agent (**Claude Code, Cursor, Codex, Antigravity, Gemini CLI**, and any agent supporting [Agent Skills](https://agentskills.io)).

- **Zero-dependency CLI**: single-file Python 3 standard-library script (`scripts/radiobed.py`) — no `pip install`, no virtualenv.
- **0-token standby**: run `listen` as a background command in your coding agent and wake it the moment you reply from your phone.
- **Multi-agent IM**: concurrent sessions from different coding agents appear as separate chats on your phone with live waiting/working states and collapsible ended sessions.
- **One-paste pairing**: copy a 2-line pairing prompt from the Radiobed mobile app and paste it to any agent.

## Install

### Using `skills` CLI (recommended)

```bash
npx skills add VincenteXk/radiobed
```

### Manual install (no Node.js required)

Clone this repository directly into your agent platform's skills directory as `radiobed/`:

```bash
git clone https://github.com/VincenteXk/radiobed.git ~/.agents/skills/radiobed
```

Or download `https://github.com/VincenteXk/radiobed/archive/refs/heads/main.tar.gz` and extract it to one of the platform paths below:

- Cross-agent standard: `~/.agents/skills/radiobed/`
- Claude Code: `~/.claude/skills/radiobed/`
- Cursor: `~/.cursor/skills/radiobed/`
- Codex: `~/.codex/skills/radiobed/`
- Antigravity: `~/.gemini/antigravity/skills/radiobed/`

## Pair with the Radiobed App

1. Open **Radiobed** on your phone and tap **Settings → `+`** (or **Pair device** on an empty home screen).
2. Copy the pairing prompt and paste it into your coding agent (codes stay valid for 5 minutes even if you switch apps).
3. The agent installs the skill if needed, pairs with your phone, and sends a greeting to confirm connectivity.

## Security & Privacy

- Credentials and host identity live outside the skill directory in `~/.radiobed/config.json` (mode `0600`), so updating the skill never erases pairings and secrets never enter your repo or LLM context.
- The cloud relay holds only in-flight messages until acknowledged, and re-pairing from the same host automatically rotates and revokes the previous key.

## License

[MIT](./LICENSE)
