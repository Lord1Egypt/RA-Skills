---
name: voiceslab-tts
description: Turn a script into natural speech with Voiceslab. Use when the user wants a voiceover, narration, audiobook line, ad read, or multi-speaker dialogue as MP3, WAV, or Opus, or wants to hear a paragraph in a chosen, cloned, or library voice.
---

# Voiceslab text to speech

Voiceslab is an AI text-to-speech and voice cloning studio. This skill connects the assistant to the official Voiceslab MCP server so a script can become audio without leaving the chat.

## Connect

Remote MCP endpoint: `https://voiceslab.io/api/mcp`

- Chat apps with connectors (Claude, ChatGPT): add it as a custom connector, then approve access with a Voiceslab sign-in.
- Developer clients (Claude Code, Cursor, VS Code, Windsurf): add the server with a Voiceslab API key from the dashboard.

```bash
claude mcp add --transport http voiceslab https://voiceslab.io/api/mcp \
  --header "Authorization: Bearer $VOICESLAB_API_KEY"
```

## Tools the server exposes

- list voices: search the library by language, gender, or style; private cloned voices appear too
- text to speech: one speaker, up to 11,000 characters per request, MP3, WAV, or Opus
- dialogue: multi-speaker MP3 with up to 5 voices
- get generation: fetch a past generation
- credit balance: check remaining credits

Every generation returns a download link valid for one hour; audio stays in the account for seven days and failed generations are not charged.

## Working method

1. Confirm the target language, voice, and tone. If the user names no voice, search the library and offer two or three matches first.
2. Shorten run-on sentences, spell out numbers, and add punctuation for natural pauses before generating.
3. For long scripts, check the credit balance and render a short sample first.
4. Report the download link promptly and remind the user it expires in an hour.
5. Keep speeds and volumes near defaults unless asked; say which voice was used.

## Good prompts

- "Read this 30-second product intro in a warm, calm female voice and return an MP3."
- "Make a two-speaker dialogue from this script, one confident host and one curious guest."
- "Narrate this chapter in the cloned voice on my account, then give me the download link."

## Limits to mention when relevant

- Speech via MCP needs a paid plan or credit pack.
- Cloned voices require the user's own voice or explicit permission.
- Only voices the account can use are returned by the search.

## Links

- Product: https://voiceslab.io/
- MCP page: https://voiceslab.io/text-to-speech-mcp
- API docs: https://voiceslab.io/docs/api
