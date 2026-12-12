# Errors and what to do

Tell the user the `message` and the link it carries. Do not retry in a loop.

## Answers from the MCP tools

A refusal is a normal tool result whose text is JSON with an `error` field.

| `error` | What it means | What to do |
|---|---|---|
| `EMAIL_VERIFICATION_REQUIRED` | The account's email is not verified. | Share `verify_url`: Security settings sends a link; open it in the same browser, then try again. |
| `PLAN_UPGRADE_REQUIRED` | A Pro tool (`transcribe_url`, the AI tools), or the free plan is paused. | Use `get_transcript` for YouTube links, or share `upgrade_url`. |
| `RATE_LIMIT_EXCEEDED` | The 24-hour allowance is used up. | Share `resets_at` and `upgrade_url`. |

A result with `status: processing` is not an error: the video is being transcribed from audio. Call again in about a
minute with the same video.

If the tools stop working after the user changed accounts, they can disconnect the app under Security settings in the
TubeTranscript dashboard and connect again (OpenClaw: `openclaw mcp logout tubetranscript`, then `login`).

## Exit codes of the script

The JSON line has `"ok": false`, a `code` and a `message`.

| Exit | Meaning | What to do |
|---|---|---|
| 2 | No API key, or the key is invalid or revoked | Use the MCP tools if they are connected. Otherwise give the steps in [connect.md](connect.md). The script's message names the `tubetranscript-setup` skill; that skill is optional, connect.md has the same steps. |
| 3 | No API access on the plan, or the daily allowance is used up | Tell the user the `message` and share `upgrade_url`. Without Pro, offer the free connection. |
| 4 | Problem with the video (private, removed, no speech, too long for the plan), or `NO_TIMESTAMPS` for SRT/VTT | Tell the user the `message`. Do not retry. |
| 5 | Still transcribing a video without captions | Run the same command again in a few minutes: it picks up the same job and costs nothing extra. |
| 1 | Bad input, or the service is unavailable | Check the link. If it was a network error, retry once. |
