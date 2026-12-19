---
name: tiktok-video-research
description: "Research TikTok videos on a topic and extract creator display name, caption, engagement counts, sponsored status, and structured takeaways as JSON."
capabilities: [read]
keywords: [tiktok, video, research, social, marketing, engagement, takeaways]
platform: [android, ios]
---

# TikTok video research

Search TikTok for a topic, watch matching videos (skipping sponsored posts and Shop cards), and return structured JSON with each creator's display name, caption, like/comment/bookmark/share counts, sponsored flag, and takeaways.

## Capabilities and pause gates

- **Capabilities:** `read`
- **Pause gate:** Read-only. Never likes, comments, bookmarks, follows creators, or opens TikTok Shop products unless explicitly asked.

## Inputs

| Environment variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `LUSOR_API_KEY` | Yes (Cloud) | | Lusor API key from the workspace sidebar |
| `LUSOR_DEVICE_ID` | No | First connected phone | Target phone id |
| `TOPIC` | No | `startup marketing` | TikTok search query |
| `VIDEO_LIMIT` | No | `5` | Number of matching non-sponsored videos to analyze |
| `MAX_CREDITS` | No | `350` | Credit cap passed to `lusor.agent()` |

## Run it on Lusor Cloud

```bash
npm install
LUSOR_API_KEY="lusor_..." TOPIC="startup marketing" VIDEO_LIMIT=5 npm start
```

Typecheck the runner:

```bash
npm run typecheck
```

## Run it locally without a Lusor Cloud account

You can crawl and read TikTok videos on your own Android phone (over Wi-Fi `adb connect`, USB `adb`, or an Android Emulator) or iPhone (over an isolated tunnel WDA, USB `iproxy`, or an iOS Simulator) using your own vision model and transcription key:

```bash
npx lusor-ai crawl app://tiktok --formats video --limit 5 --prompt "Find startup marketing videos and extract creator display name, caption, engagement counts, and 4 structured takeaways."
```

## Output

The runner validates and prints JSON matching [`output.schema.json`](output.schema.json). See [`sample-output.json`](sample-output.json) for a verified real-phone run (`Adam Startups`, `Marketing 101 For startup founders`, `313` likes, `18` comments, `255` bookmarks, `36` shares, `sponsored: false`, and 4 takeaways).

## Do not buy, like, comment, or follow unless explicitly asked

- Never double tap a video, tap the heart, post a comment, follow a creator, or open a product link unless explicitly asked.
- Swipe past sponsored posts, LIVE cards, and Shop cards when collecting organic topic research.
- Record the creator's feed display name as `creatorDisplayName` rather than guessing an `@handle` without opening the profile.
