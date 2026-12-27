---
name: zebracat-swap
description: |
  Zebracat Character Swap: put a character from a picture (or a saved character) in place of
  the main person in a clip, keeping the motion, the camera and the sound. Same engine and
  prices as the dashboard's Swap page; the result is a normal project you can edit. Needs a
  paid plan or API dollars, and the user's consent.
  Use when the user says "put me / my mascot / this character in this video", "swap the person
  in this clip", "replace the person in the video with ...", "make this TikTok with my character
  instead of them", or "character swap".
  Not for: a new video from a brief or cloning a video's style onto a new topic
  (zebracat-video), designing a reusable character first (zebracat-avatar), voices
  (zebracat-voice).
allowed-tools: Bash, WebFetch, Read, Write, mcp__zebracat__*, mcp__plugin_zebracat_zebracat__*, mcp__claude_ai_Zebracat__*
metadata:
  version: "1.4.2"
  homepage: https://zebracat.ai
  argument-hint: "[video url] [character picture]"
  openclaw:
    requires:
      env: [ZEBRACAT_API_KEY]
    primaryEnv: ZEBRACAT_API_KEY
---

# Zebracat Character Swap 🦓

Put a character in place of the main person in a clip. Read the full guide when a field is unclear:
https://api.zebracat.ai/docs/guides/character-swap.md

## Availability (check first)

Character Swap is listed where the server has it switched on, the same switch as the dashboard's Swap page. Before
anything else, check that `swap_character` is in your tool list (MCP); with the CLI / REST, `GET character-swap/options`
answering 404 means the same. If it is missing, tell the user once: *"Character Swap isn't available on this Zebracat
server right now. I can make a new video with your character in it with zebracat-video instead."* Then stop; don't try
another transport.

## Skill Announcement

> 🦓 **Using: zebracat-swap** — swapping in your character

## Try this first

> Put the character in this picture in place of the person in my clip: <clip link> <picture link>

You get back who is in the clip and the price. Nothing is swapped or charged before the user's yes and consent.

## Hard rules

1. **Consent is the user's to give.** Ask, in plain words: "Is this you, or do you have the person's permission to
   use their likeness?" Only a clear yes becomes `consent: true`. Never assume it, never fill it in for them.
2. **Price before spending.** Show the quote (credits per second × seconds) and wait for a yes.
3. **Refusals are final.** Public figures, minors and explicit content are refused (`refused`): say so and stop. Do
   not retry with another crop or wording.
4. One transport, picked silently: `ZEBRACAT_API_KEY` set ⇒ the CLI (or REST without it); no key ⇒ MCP
   when the Zebracat MCP tools are available (a tool named `create_video` from the Zebracat server, under any prefix); else a CLI with a saved key. Full ladder: https://github.com/zebracatai/skills/blob/main/CLAUDE.md

## Steps

| Step | MCP | REST (`/api/v1/public/…`) | CLI |
|------|-----|---------------------------|-----|
| 1. Can this account swap? price, length cap, consent text | `get_character_swap_options()` | `GET character-swap/options` | `zebracat swap options` |
| 2. Find the people in the clip | `analyze_character_swap(video_url)` | `POST character-swap/analyze {video_url}` | (inside `zebracat swap`) |
| 3. Price | `swap_character(…)` without `confirmed` | `POST character-swap {…, "dry_run": true}` | `zebracat swap … --dry-run` |
| 4. Swap (after yes) | `swap_character(…, confirmed=true)` | `POST character-swap {…}` → `202 {job_id, project_id}` | `zebracat swap --video <url> --character <image-url> --consent --yes --wait` |
| 5. Result | `get_character_swap(job_id)` | `GET character-swap/{job_id}` | (`--wait`) |

`swap_character` / `POST character-swap` fields: `analysis_id` (step 2), `person` (a `people[].id`; the main person
when omitted), `character_image_url` **or** `character_id` (a saved AI character), `consent`, optional
`quoted_credits` (from the quote; a moved price answers `price_changed`), `trim_to_cap`.

The analysis lists `people` with `is_main`, `selectable` and a `reason` when one cannot be picked. Default to the
main person; ask only when the user meant someone else.

## Limits

- **Who can swap:** a signed-in (MCP/OAuth) user on a paid plan (`upgrade_required` otherwise), as on the dashboard;
  an API key pays from its dollar balance on any plan.
- **The clip must be on Zebracat storage** (`cdata.zebracat.ai`). A file or a link elsewhere: get a one-time upload
  link (`create_upload_link` / `POST /uploads/link`), have the file sent there, and use the final URL it gives.
- **Length:** the plan's video length (`max_seconds`); longer clips are refused unless the user agrees to trim
  (`trim_to_cap: true`).
- Credits are held at start, settled for the seconds delivered, and released in full on any failure.

## Deliver

`status` runs `queued` → `swapping` → `done` (`result.video_url`, `result.credits_charged`) or `failed` (`error`,
`refunded: true`). Send the video link. For the editor link, read the project: `get_video(project_id=<project_id>)`
answers `editor_url`; never build a link yourself. CLI / REST: the answer has no editor link; say the video is
in the user's Zebracat projects.

## Errors

| `code` | Action |
|--------|--------|
| `upgrade_required` | Swap needs a paid plan: say so. |
| `refused` | The safety check said no: say why (`message`) and stop. |
| `insufficient_credits` | Show `required` vs `available` and the `topup_url` or `upgrade_url` the 402 carries. |
| `api_key_billing_pending` | This server has not switched API-key billing on: use the MCP/OAuth path. |
| `price_changed` | Re-quote and ask again. |
| `invalid` on `analysis_id` | The analysis expired: analyze again. |
