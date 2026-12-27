---
name: happywan-video-generator
description: "HappyWan video generator (Happy Wan) on tokenra.io: generate AI videos with Alibaba's HappyWan model from text, an image, first and last frames, or reference images, videos and audio. Edit or extend existing videos. 2-45 seconds with sound, 480p/720p/1080p."
version: 1.0.0
metadata:
  openclaw:
    emoji: "🎬"
    homepage: "https://tokenra.io/"
    primaryEnv: TOKENRA_API_KEY
    requires:
      anyBins:
        - python3
        - python
    envVars:
      - name: TOKENRA_API_KEY
        required: false
        description: "tokenra.io API key for the paid HappyWan video API. Optional: `python scripts/happywan.py init` saves the key to ~/.tokenra/config.json instead. The environment variable takes precedence."
---

# HappyWan Video Generator

Use Alibaba's HappyWan video model through tokenra.io to make a 2 to 45 second video with sound. Start from a sentence, a single image, first and last frames, a set of reference media, or a video the user already has: pick the route, write the scene, confirm with the user, generate, and hand the video back.

The user gets:

- A video file in MP4 or MOV format.
- The finished prompt; for longer videos, a shot list as well, so they can reuse and adjust it later.
- A last-frame image when requested, which can be the opening frame of the next video.

## Choose a route

Look at what the user has and pick one route. Each route is one paid call and produces one video.

| The user has | Route | Command |
|---|---|---|
| Only an idea or a script | Text to video | `generate` |
| An image that must be the opening frame | Image to video | `animate --image URL` |
| An image for the ending frame, with or without an opening image | First and last frame | `frames --last URL [--first URL]` |
| Images, videos, or audio whose subject, product, style, motion, or rhythm to borrow | Reference to video | `reference --images / --videos / --audios` |
| A video whose content should be changed | Video editing | `edit --video URL --prompt …` |
| A video that should continue past its ending | Video extension | `extend --video URL --duration N` |

When one image could be either the opening frame or just a reference, ask: "Should the video start from this image, or should it just look like it?"

Always use the model `happywan`. tokenra.io currently offers only the standard `happywan`; there is no `happywan-prime`.

Media requirements: the tokenra.io video API accepts only **publicly accessible http(s) URLs**, not local files or base64. If the user gives a local file or local path, tell them it must first be uploaded to a publicly accessible URL (object storage, image host, CDN, etc.) and continue once they share the link. If you cannot see or hear a file, say so plainly; never describe it from guesswork. Format, size, and duration limits are in [Media requirements](references/media-requirements.md).

Two kinds of requests are outside this skill. To make a portrait speak lines in sync with an audio track, use a digital-avatar / lip-sync tool; HappyWan does not accept lip-sync driving audio. To join finished clips into one video with subtitles or music, use the user's video editor; deliver each clip and say so.

## Defaults

- **Duration:** 5 seconds, unless the user names a duration or the story needs more. HappyWan supports any whole number of seconds from 2 to 45; `--duration auto` is smart duration (pre-charged as 45 seconds).
- **Resolution:** start with 480p the first time to validate the idea at the lowest price. Switch to 720p or 1080p as soon as the user asks for higher quality, or says this is the final video.
- **Aspect ratio:** `9:16` for short-video platforms, otherwise `16:9`. Only text-to-video (`generate`) and reference-to-video (`reference`) accept `--ratio`; image-to-video, first-and-last-frame, editing, and extension keep the aspect ratio of their source media.
- **Audio:** on, with the sounds to hear written into the prompt. Add `--no-audio` only when the user wants a silent video.
- **Watermark:** off. **Format:** MP4; use `--format mov` when the user's editor needs it.

Ask at most one question before presenting the plan, and only for something the defaults cannot settle: what to make (when the user said nothing at all), which image plays which role, what to change, or which end to extend.

## When the API key is not configured

Check that the key is configured before running the script. When it is missing, the script exits with status code 2 and tells the user to get an API key at https://tokenra.io/.

In that case, tell the user to sign up or sign in at **https://tokenra.io/**, get an API key, and then run the setup command at most once per turn:

```text
python scripts/happywan.py init
```

The script walks the user through:

1. Open https://tokenra.io/ (or the API Keys page at https://tokenra.io/keys)
2. Sign up or sign in
3. Open the **API Keys** page and create a new key
4. Copy the key and paste it at the terminal prompt

After the user pastes it, the script validates the key and saves it to `~/.tokenra/config.json`. The key can also be set as the environment variable `TOKENRA_API_KEY`, which takes precedence over the config file.

After setup succeeds, continue with the user's video request. Multiple HappyWan skill instances on the same machine share the same config file; there is no need to set it up again.

On HTTP 401 (invalid key), rerun `init` to overwrite the old key. HTTP 429 (rate limit or saturated upstream load), 500, and 503 are temporary errors: do not rerun `init`; retry later.

## Standard workflow

1. **Look at the user's media first.** Open everything you can. Note the duration, size, and dimensions of each image, video, and audio file, and check them against [Media requirements](references/media-requirements.md). Media must be publicly accessible http(s) links; for local files, first ask the user to upload them and share the links.
2. **Write the scene — free.** Turn the request into a prompt following [Scene craft](references/scene-craft.md). For videos longer than 10 seconds, first show a short shot list with seconds so the user can revise the story before paying.
3. **Check the live price — free.** Run `python scripts/happywan.py price --resolution 480p --seconds 5` (add `--input-seconds` for editing, extension, or reference videos). Quote the live unit price printed by the command; never quote a number from memory.
4. **Show the production card and wait for the user's confirmation** (see below).
5. **Submit once with the script.** Follow the examples for the chosen route in [Request examples](references/requests.md). On PowerShell, wrap commands that contain non-ASCII characters in `cmd /c "…"` to avoid encoding problems.
6. **Follow the same task.** The script polls automatically until the task finishes (intervals 2 → 5 → 10 → 15 seconds, default wait up to 30 minutes). A 5-second video usually takes a few minutes; a 45-second one takes about a quarter of an hour; mention this once at submission. Queued and generating are normal progress — never submit again because it is slow.
7. **Deliver.** Give the video first, then in plain language state the duration, aspect ratio, resolution, and actual usage (the input/output seconds printed by the script; if absent, use the final duration — do not invent numbers). Review the result per [Review and recovery](references/review-and-recovery.md), and suggest at most one next step.

## Production card (required before every paid call)

Drafting, prompts, shot lists, and live prices are all free, but none of them means the user has agreed to pay. Before every paid call, show a fresh production card and wait for the user's confirmation:

1. **What will be made**: in the user's terms — route, duration, resolution, aspect ratio, and whether there is sound.
2. **Cost**: the live price just fetched with `price`: the per-second unit price (USD) times the billed seconds. For reference, editing, and extension routes, the user's input video seconds are billed as well, at the same rate as the output, so list both parts. If a video's duration cannot be read, ask the user and say the price is an estimate. Also state how much will be pre-charged at submission (with input video, input duration is reserved as up to 45 seconds, so the pre-charge is higher than the estimate) and that the final charge is settled on actual seconds, with any excess refunded and any shortfall charged after completion. Never quote numbers from memory.
3. **Count**: one paid call makes one video. Several videos mean several calls; price the whole job on one card with [Price a whole job](references/price-a-whole-job.md).
4. **If they stop now**: the shot list and prompt are theirs to keep and reuse.
5. **If the balance is too low**: ask the user to top up in the tokenra.io console at https://tokenra.io/ and retry once topped up.

When the user says it is too expensive, offer two concrete options: shorten the duration, or lower the resolution. Both change the price, so show a new production card.

## Longer videos

HappyWan generates up to 45 seconds per call, and one long generation is more coherent than several clips joined together. When the whole story fits in 45 seconds, prefer a single generation.

- For a first long video, suggest starting with a 5-second 480p test to see the look. This is only a suggestion — if the user wants the long video straight away, make it.
- Extension continues past the end of the original video: pass `--video`, and `--duration` is the **total duration of the returned file**, which must be longer than the original: round the original's seconds up, add the seconds the user wants to add (5 seconds if unspecified), up to 45 seconds; or pass `--source-seconds` and let the script calculate it. The original video's seconds are billed as well; regenerating a longer video is often cheaper, so quote both when the user is unsure.
- For a story longer than 45 seconds, make it in several videos. Ask for the last frame (`--return-last-frame`) and use the returned last-frame image link as the opening of the next video (`animate --image`).

## Changes and error handling

Changing the prompt, media, order, duration, resolution, aspect ratio, or audio makes it a new paid job: show a new production card and use a different `--output` path. Resend the exact same content (and keep the same `--output` path) only when the submission received no response at all (network interruption). After a task fails, do not redo it on your own. Read the failure reason returned by the script, explain it to the user in plain language, fix the problem, then ask whether they want to try again. The tokenra.io video API has no cancel function; a submitted task cannot be cancelled.

| Exit code | Cause | What to do |
|---|---|---|
| 2 | API key not configured | Tell the user to get a key at https://tokenra.io/ and run `python scripts/happywan.py init` |
| 1 (HTTP 401) | Invalid or expired key | Rerun `init` to overwrite the old key |
| 1 (HTTP 403) | Insufficient permission or balance | Top up in the console if the balance is low; otherwise check the key and group |
| 1 (HTTP 429) | Rate limit or saturated upstream load | Retry later |
| 1 (HTTP 503) | Upstream channel error or upstream balance exhausted | Retry later |
| 3 | Wait timed out, task still running | Continue with `python scripts/happywan.py status <task id> --wait --output ./out.mp4` |

On failure, do not retry on your own. Explain the error message to the user in plain language and submit again only after they confirm.

## Command examples

**Text to video (5 seconds, 480p, vertical)**
```text
python scripts/happywan.py generate \
  --prompt "A small bakery in the early morning. The camera moves from the street through the open shop door and pushes in on a tray of freshly baked croissants. Steam rises, and the pastry crust glows in the warm light. Sound: the oven door, a faint crackle of crust, a quiet street outside." \
  --duration 5 --resolution 480p --ratio 9:16 \
  --output ./bakery.mp4
```

**Image to video (the first image is the opening frame)**
```text
python scripts/happywan.py animate \
  --image https://example.com/opening.png \
  --prompt "A small dog looks up, blinks, and runs toward the camera through tall grass. The camera stays low. Sound: wind, panting, paws brushing through grass." \
  --duration 5 --resolution 480p --output ./dog.mp4
```

**First and last frame video**
```text
python scripts/happywan.py frames \
  --first https://example.com/room-empty.png \
  --last https://example.com/room-furnished.png \
  --prompt "Furniture appears piece by piece in the empty room as daylight slowly turns to dusk. The camera stays still." \
  --duration 6 --resolution 480p --output ./room.mp4
```

**Reference to video (image + video + audio)**
```text
python scripts/happywan.py reference \
  --images https://example.com/woman.png https://example.com/kettle.png \
  --videos https://example.com/move.mp4 \
  --audios https://example.com/rhythm.mp3 \
  --prompt "The woman in image 1 unpacks the blue kettle from image 2 in a sunlit kitchen and pours tea. The camera moves like video 1, and the pacing follows audio 1." \
  --duration 8 --resolution 480p --ratio 16:9 --output ./kitchen.mp4
```

**Video editing**
```text
python scripts/happywan.py edit \
  --video https://example.com/source.mp4 \
  --prompt "Replace the coat with the red coat from image 1. Keep the person, action, background, and camera unchanged." \
  --images https://example.com/jacket.png \
  --resolution 480p --output ./edited.mp4
```

**Video extension (original 5 seconds, extended to 15 seconds)**
```text
python scripts/happywan.py extend \
  --video https://example.com/clip.mp4 --source-seconds 5 --duration 15 \
  --prompt "The boat reaches the island. Passengers step onto the beach, look up at the lighthouse, and the lighthouse lights up." \
  --resolution 480p --output ./extended.mp4
```

**Submit without waiting / continue later**
```text
python scripts/happywan.py generate --prompt "…" --no-wait
python scripts/happywan.py status task_xxxxxxxx --wait --output ./out.mp4
```

In Windows Command Prompt, replace `\` line continuations with `^`. In Windows PowerShell, wrap commands that contain non-ASCII prompt text in `cmd /c "…"` and escape inner quotes as `\"`:

```text
cmd /c "python scripts/happywan.py generate --prompt \"A kitten runs across a moonlit rooftop — café lights glow below.\" --duration 5 --resolution 480p --output ./cat.mp4"
```

## Account balance

When the user asks about balance or charges, point them to the tokenra.io console at https://tokenra.io/ (usage logs are under https://tokenra.io/usage-logs). Do not look it up on their behalf.

## Reference documents

- [Request examples](references/requests.md): full commands for all six routes, parameter cheat sheet
- [API reference](references/api.md): endpoints, fields, responses, statuses, billing rules
- [Authentication and configuration](references/auth.md): key management, environment variables, multi-machine setup
- [Scene craft](references/scene-craft.md): prompts, camera, sound, dialogue, reference media, editing, extension, and shot lists up to 45 seconds
- [Media requirements](references/media-requirements.md): accepted images, videos, and audio, and the public link requirement
- [Tasks and results](references/tasks-and-results.md): task status, polling, timeouts and recovery
- [Review and recovery](references/review-and-recovery.md): reviewing the result, next steps, failures and missing tasks
- [Price a whole job](references/price-a-whole-job.md): several videos on one card
- [Errors and recovery](references/errors-and-recovery.md): error codes, charges and recovery
