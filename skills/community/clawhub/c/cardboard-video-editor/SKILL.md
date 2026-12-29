---
name: cardboard-video-editor
description: "Edit your own videos by chatting, with Cardboard's hosted MCP server: cut, trim and reorder clips, remove silences, add captions, titles, music and sound effects, color grade, and export an MP4. Use when someone wants footage turned into a finished video, or names Cardboard."
version: 1.0.0
metadata:
  openclaw:
    emoji: "🎬"
    homepage: https://docs.cardboard.ai/mcp
---

# Cardboard video editor

Cardboard (https://www.cardboard.ai) is an AI video editor. Its hosted MCP server gives you tools to bring in footage, edit
a timeline, check the result and export an MP4. Edits run in Cardboard's cloud, so there is nothing to install.

## Before you start

- The person needs their own Cardboard account. They can sign up at https://www.cardboard.ai.
- Sign-in is OAuth in the browser. There is no API key: never ask for a password or a key.
- Cloud editing draws on the plan's usage credits, and exports count toward the plan's exports. Importing from links
  depends on the plan. Plans: https://www.cardboard.ai/pricing

## Connect

If Cardboard's tools are not available yet, ask the person before adding the server, then run:

```bash
openclaw mcp add cardboard \
  --url https://mcp.cardboard.ai/mcp \
  --transport streamable-http \
  --auth oauth
openclaw mcp login cardboard
```

The person opens the printed link, signs in and allows access. Call `list_projects` to check: a list of projects, or an
empty list on a new account, means it works.

Permissions: `cardboard:read` lists and looks at projects and media. `cardboard:edit` changes projects, exports, and
covers anything that uses credits.

## Edit a video

1. **Read the guide.** Call `docs` with topic `cardboard` before the first edit. It explains the timeline format.
2. **Open a project.** Use `create_project` for a new video, or `list_projects` to find one the person named. Do not
   change a project they did not name.
3. **Bring in footage.** `download_media` takes a link to a video, audio or image file, or to a post on a video site. Use
   links to media the person owns or may use. `upload_media` opens an upload card, which only shows in apps that can
   draw MCP cards. `search_footage` finds stock clips.
4. **Understand it.** `probe_media`, `filmstrip` and `detect_scenes` show what is in a clip. `transcribe_media` gives the
   speech with a time for each word, and `detect_silence` finds the pauses.
5. **Edit.** Read the timeline with `print_timeline`, preview a change with `check_timeline`, then make it with
   `apply_timeline`. Every edit is a version, and `undo_timeline` goes back.
6. **Finish it.** `caption_from_transcript` builds captions, `music_search` and `music_add` add licensed music, and
   `search_sfx` and `add_sfx` add sound effects.
7. **Check it.** Run `verify_timeline` for gaps, overlaps and text off screen, and `look` to see frames.
8. **Export when asked.** Only call `export_video` when the person wants the file. It runs as a job: call `job_status`
   until it finishes, then give them the download link. The link works for 6 hours.

A tool that runs for more than about 40 seconds returns a `job_id`. Pass it to `job_status` for the result.

## Good habits

- Say what changed in a sentence or two, and offer one next step.
- If a tool says the plan limit is reached, tell the person plainly. Their projects stay saved.
- `send_feedback` sends the person's name and email to Cardboard's team, so call it only with their yes.

## Things to ask for

- "Cut the pauses out of this interview and add captions: <link>"
- "Make a 30 second vertical teaser from this webinar: <link>"
- "Add calm background music under the voice and export it."

## Privacy and help

Cardboard sees the tool calls, not the conversation. Files and projects are kept while the account is open.
Data handling: https://docs.cardboard.ai/mcp/data. Docs: https://docs.cardboard.ai/mcp. Support: support@cardboard.ai
