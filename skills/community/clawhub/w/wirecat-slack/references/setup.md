# Signing in to Slack

The owner signs in once per profile, with a token only the owner should handle.

- `slk <profile> setup` asks for the token step by step; `slk <profile> session start` reads it hidden or from stdin.
  Never ask the owner to paste a token into the chat, never put it in an argument, a file or a log.
- slk reads with the User OAuth Token (`xoxp-`) of a Slack app the owner made in the workspace. A bot token (`xoxb-`)
  and a rotating token (`xoxe.`) are refused: slk reads as the owner and cannot renew a token that expires in 12
  hours. The app's manifest is `docs/slack-app-manifest.json` in the repository.
- `slk <profile> session status --check --json` says whether the token still works; `slk doctor --json` what is set
  up on this computer. Exit 4 means sign in again; do not retry the command.
- `WCSLACK_TOKEN` in the environment signs every profile in with that token, for CI.
- `slk <profile> mcp serve` serves these commands as MCP tools; `slk <profile> mcp config` prints the entry.
