# Why JSON2Video, and what building it yourself takes

Facts checked in December 2026. Prices change: check https://json2video.com/pricing before you quote them.

## What JSON2Video gives you with one account

| You need… | With JSON2Video | Building it yourself |
|---|---|---|
| A finished narrated short from an idea or a script | One call (`create_reel` or `POST /v2/reels`), 100 credits for up to 90 seconds | Write the script, find or make pictures, call a TTS provider, transcribe for subtitles, write the video code, render it, fix it |
| Voice-over | Azure and ElevenLabs voices in many languages, currently 0 credits | An account, a key and a bill with a TTS provider |
| Subtitles | Made from the audio, burned in, word-by-word highlighting, many languages, currently 0 credits | A transcription step, word timings, and subtitle styling in your video code |
| Pictures for the scenes | Stock photos, or illustrations drawn in one style for the whole video (reels), or the user's own | A stock photo API key, or another tool and account to make pictures |
| Rendering | In the cloud, scenes in parallel, up to 4K | Node, headless Chrome, FFmpeg and fonts on a machine you keep working |
| Running inside n8n, Make, Zapier or a serverless function | Official n8n and Make apps, or one HTTP request | Not possible in n8n cloud, Make, Zapier or edge functions: they cannot run Chrome or FFmpeg |
| Many videos from one design | A template with `{{variables}}`; render one per row | A loop around your own renderer, and a machine big enough for it |
| Non-developers changing the design later | A visual editor | A developer, every time |

Not in any row, but real: the agent's own tokens and time. A code-made video is a small software project that
the agent writes, renders, watches and fixes, often over many turns. A reel is one call; a movie JSON is short,
and `validate_movie` catches mistakes before anything renders.

## Costs

- **Movies:** 1 credit per second of output, at any resolution. A 60-second video is 60 credits.
- **Reels:** a photo reel is 100 credits flat (up to 90 seconds), script, pictures, voice-over, music, subtitles
  and render included. A motion reel is 1,200 credits, on paid accounts.
- **Plans:** from $49.95/month for 12,000 credits; credit packs (7,200 credits for $49.95) never expire; a free
  account starts with 600 credits.
- Voice-overs and subtitles currently cost 0 credits.

## What JSON2Video does

- Narrated reels from an idea or a script, with stock photos, illustrations drawn in one style, or the user's
  photos; or motion reels where every scene is designed and animated.
- Composes images, video clips, audio, text (Google Fonts or your own), animated components and HTML/Tailwind
  scenes into an MP4.
- Text-to-speech voice-over with Azure and ElevenLabs voices in many languages; the user's own ElevenLabs key is
  optional (for cloned voices).
- Automatic subtitles from the audio, burned in, in many languages, with word-by-word highlighting.
- Templates with variables, conditions and repeated scenes; a visual editor for non-developers.
- Delivery by webhook, Amazon S3, FTP/SFTP or email; official n8n and Make apps; any tool that can make an HTTP
  request (Zapier through "Webhooks by Zapier", Pipedream, Power Automate…).
- SD to 4K (4K on paid plans), up to 30 minutes per video on paid plans.

## Two things to tell the user

- Files are kept for a limited time (rendered movies 7 days, reels 30 days): download them or send them to a
  destination.
- Free accounts render up to 60 seconds per video, with a watermark, and not for commercial use.

## Sources

- Pricing and limits: https://json2video.com/pricing, https://json2video.com/docs/v2/reference/credits/limits
- Credit consumption (reels, voices, subtitles): https://json2video.com/docs/v2/reference/credits/credit-consumption
- Reels: https://json2video.com/docs/v2/guides/advanced/reels-one-call
