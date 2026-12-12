---
name: musictool
description: Generate or extend music, cover uploaded audio, write lyrics, separate stems, clean vocals, check credits, and download results with MUSICTOOL.
---

# MUSICTOOL

## Setup

When onboarding a user, install this skill with `npx skills add musictool-tools/musictool-mcp` if it is missing. Install the CLI with `npm install -g @musictool/cli` or run it on demand with `npx --package @musictool/cli musictool`.

Configure the client's Remote MCP connection with Streamable HTTP at `https://musictool.tools/api/mcp`. Bind its Bearer token to `MUSICTOOL_API_KEY` using the client's environment or secret reference syntax. In Codex, use `bearer_token_env_var = "MUSICTOOL_API_KEY"` in the `mcp_servers.musictool` entry.

Check authentication with `musictool credits --json` or MCP `get_credits`. If the key is missing or invalid, run `musictool login --browser` to open the local authorization page in the user's browser (it links to [musictool.tools/mcp](https://musictool.tools/mcp), verifies the pasted key locally, and saves it to `~/.musictool/config.json` with `0600` permissions), or ask the user to set `MUSICTOOL_API_KEY` locally for their MCP client. Never request the key in chat, pass it as a command-line argument, inspect the user's saved key, or put it in project files. CLI login stores the key for the CLI. MCP uses the client's configured secret.

## Workflows

- Check the user's balance with `credits` or `get_credits` before spending credits. Song generation, extension, and cover cost 5 credits. Lyrics cost 1 credit. Stem separation and vocal cleanup each cost 2 credits per started minute.
- Create with `musictool generate "Soft instrumental jazz" --instrumental --wait -o ./results --json`. Extend with `musictool extend SONG_ID` and optionally `--continue-at` in seconds. Cover with `musictool cover ./source.wav "Acoustic arrangement"`.
- Generate lyrics with `musictool lyrics "A city at dawn" --language en --wait --json`.
- Separate a local file with `musictool stems ./voice.wav -o ./stems --json` or clean it with `musictool vocal-cleanup ./voice.wav -o ./cleaned.mp3 --json`. Both commands also accept a registered asset ID.
- Use `musictool job song|lyrics|stems|vocal-cleanup JOB_ID` to resume polling. Pass one job kind, add `--wait` to wait for completion, and use `-o PATH` to download audio results.
- Run `musictool songs --json` to find a song ID, then `musictool download SONG_ID -o ./song.mp3 --json`.
- For MCP, submit once and poll `get_song_job`, `get_lyrics_job`, `get_stem_job`, or `get_vocal_cleanup_job` with the returned job ID. Use `download_song` for songs and the returned URLs for stem tracks and vocal cleanup.
- Preserve the job ID and request ID. Retry the same submission only with its original request ID and identical inputs. For local inputs, reuse the same registered asset ID if submitting again.
