---
name: seedance-2-6-video-generator
description: "Seedance 2.6 video generator on tokenra.io: AI videos with ByteDance's Seedance 2.6 model (doubao-seedance-2-6-261215) from text, an image, frames or references; edit or extend. 4-30s with sound. Paid: sign up, top up and get an API key at https://tokenra.io/zh/, paste it into your agent."
version: 1.0.0
metadata:
  openclaw:
    emoji: "🎥"
    homepage: "https://tokenra.io/zh/"
    primaryEnv: TOKENRA_API_KEY
    requires:
      anyBins:
        - python3
        - python
    envVars:
      - name: TOKENRA_API_KEY
        required: false
        description: "tokenra.io API key (starts with sk-) for the paid Seedance 2.6 video API. Get one after signing up and topping up at https://tokenra.io/zh/ (a top-up is required before use). Optional: `python scripts/seedance26.py init --api-key sk-...` saves the key to ~/.tokenra/config.json instead. The environment variable takes precedence."
---

# Seedance 2.6 Video Generator

Use ByteDance's Seedance 2.6 video model through tokenra.io (model ID: `doubao-seedance-2-6-261215`) to make a 4 to 30 second video with sound from a sentence, a single image, first and last frames, a set of reference media, or a video the user already has. Pick the route, write the scene, confirm with the user, generate, and hand the video back.

The user gets:

- A video file in MP4 or MOV format.
- The finished prompt; for longer videos, a shot list as well, so they can reuse and adjust it later.
- A last-frame image when requested, which can be the opening frame of the next video.

## First-time setup: sign up, top up, and get an API key

This skill calls the paid tokenra.io video API. **You must top up first — videos can only be generated once the account has a balance.** There is no sign-up credit; with no top-up or a zero balance the request is rejected (HTTP 403), nothing is charged, and no video is made.

The first time you use this skill, check whether an API key is configured (one of the `--api-key` flag, the `TOKENRA_API_KEY` environment variable, or `~/.tokenra/config.json`). When no key is configured, the script exits with code 2, submits nothing, and charges nothing. **When that happens (or when the user is using this skill for the first time), stop first** and give the user the steps below. Continue only after the user pastes the API key into the chat (or configures it themselves in a terminal):

1. **Sign up / sign in**: open https://tokenra.io/zh/ and click "Sign up" to create an account (or "Sign in" if they already have one).
2. **Top up**: after signing in, open the console at https://tokenra.io/dashboard/overview and go to the **Wallet** page in the left menu to add funds (minimum top-up is $10). **Only a topped-up account can use the API**; once the top-up arrives, the balance can be spent on videos.
3. **Get an API key**: in the console's left menu open **API Keys**, click **Create API Key**, and copy the key that starts with `sk-`.
4. **Paste it into your own agent**: paste the API key directly into the chat of the agent the user is working with (for example WorkBuddy, Claude Code, or Codex) so the agent can save it. Do not post the key in public chats, screenshots, or front-end code.

Once the user pastes the key into the chat, validate and save it with the setup command (at most once per turn), and do not echo the full key back in the reply:

```text
python scripts/seedance26.py init --api-key sk-...
```

The script validates the key and saves it to `~/.tokenra/config.json`. Multiple TokenRa skill instances on the same machine share this config file, so there is no need to set it up again. The user can also run `python scripts/seedance26.py init` in their own terminal and paste the key at the prompt (that way the key stays out of shell history). The key can also be set as the environment variable `TOKENRA_API_KEY`, which takes precedence over the config file.

After setup succeeds, if the user says they have not topped up yet or the balance is zero, remind them to do step 2 before continuing with the video request.

On HTTP 401 (invalid key), have the user create a new key on the console's API Keys page and run `init --api-key sk-...` to overwrite the old one. HTTP 429 (rate limit or saturated upstream load), 500, and 503 are temporary errors: do not rerun `init`; retry later.

## Choose a route

Look at what the user has and pick one route. Each route is one paid call and produces one video. Every route requires a non-empty prompt (`--prompt`).

| The user has | Route | Command |
|---|---|---|
| Only an idea or a script | Text to video | `generate` |
| An image that must be the opening frame | Image to video | `animate --image URL` |
| An opening image and an ending image | First and last frame | `frames --first URL --last URL` |
| Images, videos, or audio whose subject, product, style, motion, or rhythm to borrow | Reference to video | `reference --images / --videos / --audios` |
| A video whose content should be changed | Video editing | `edit --video URL --prompt …` |
| A video that should continue past its ending | Video extension | `extend --video URL --prompt …` |

When one image could be either the opening frame or just a reference, ask: "Should the video start from this image, or should it just look like it?"

Always use the model `doubao-seedance-2-6-261215` (the standard Seedance 2.6 model on tokenra.io). Do not use dotted forms such as `seedance-2.6`, and do not pass `draft`.

Media requirements: the tokenra.io video API accepts only **publicly accessible http(s) URLs**, not local files or base64. If the user gives a local file or local path, tell them it must first be uploaded to a publicly accessible URL (object storage, image host, CDN, etc.) and continue once they share the link. If you cannot see or hear a file, say so plainly; never describe it from guesswork. Format, size, duration, and count limits are in [Media requirements](references/media-requirements.md).

Two kinds of requests are outside this skill. To make a portrait speak lines in sync with an audio track, use a digital-avatar / lip-sync tool. To join finished clips into one video with subtitles or music, use the user's video editor; deliver each clip and say so.

## Defaults

- **Duration:** 5 seconds, unless the user names a duration or the story needs more. Any whole number of seconds from 4 to 30 is supported; `--duration auto` lets the model decide the length (billed on actual tokens after completion).
- **Resolution:** start with 720p the first time to validate the idea at the lowest price. Switch to 1080p as soon as the user asks for higher quality, or says this is the final video; for 4K pass `--resolution 4k`. There is no 480p.
- **Aspect ratio:** `9:16` for short-video platforms, otherwise `16:9`. Only text-to-video (`generate`) and reference-to-video (`reference`) accept `--ratio`; image-to-video, first-and-last-frame, editing, and extension are fixed to `adaptive` (follow the source media).
- **Audio:** on, with the sounds to hear written into the prompt. Add `--no-audio` only when the user wants a silent video.
- **Watermark:** off. **Format:** MP4; use `--format mov` when editing or extending needs higher color fidelity.

Ask at most one question before presenting the plan, and only for something the defaults cannot settle: what to make (when the user said nothing at all), which image plays which role, what to change, or which end to extend.

## Standard workflow

1. **Make sure the API key is configured** (see First-time setup). If it is not, walk the user through sign-up, top-up, and getting the key first; do not move on or run a generation command until the key is saved.
2. **Look at the user's media first.** Open everything you can. Note the duration, size, and dimensions of each image, video, and audio file, and check them against [Media requirements](references/media-requirements.md). Media must be publicly accessible http(s) links; for local files, first ask the user to upload them and share the links.
3. **Write the scene — free.** Turn the request into a prompt following [Prompt guide](references/prompt-guide.md). For videos longer than 10 seconds, first show a short shot list with seconds so the user can revise the story before paying.
4. **Check the live price — free.** Run `python scripts/seedance26.py price --resolution 720p --duration 5` (add `--ratio` when changing the aspect ratio). Quote the live price and estimate printed by the command; never quote a number from memory.
5. **Show the production card and wait for the user's confirmation** (see below).
6. **Submit once with the script.** Follow the examples for the chosen route in [Request examples](references/requests.md). On PowerShell, wrap commands that contain non-ASCII characters in `cmd /c "…"` to avoid encoding problems.
7. **Follow the same task.** The script polls automatically until the task finishes (intervals 2 → 5 → 10 → 15 seconds, default wait up to 30 minutes). A 5-second video usually takes a few minutes; a 30-second one takes about ten to twenty minutes; mention this once at submission. Queued and generating are normal progress — never submit again because it is slow.
8. **Deliver.** Give the video first, then in plain language state the duration, aspect ratio, resolution, and actual usage (the actual tokens printed by the script; if absent, use the final duration — do not invent numbers). Review the result per [Tasks and results](references/tasks-and-results.md), and suggest at most one next step.

## Production card (required before every paid call)

Drafting, prompts, shot lists, and live prices are all free, but none of them means the user has agreed to pay. Before every paid call, show a fresh production card and wait for the user's confirmation:

1. **What will be made**: in the user's terms — route, duration, resolution, aspect ratio, and whether there is sound.
2. **Cost**: the live price and estimate just fetched with `price`: the per-million-token unit price (by resolution tier) times the estimated tokens gives the estimated cost (USD, optionally with CNY). The longer the duration and the higher the resolution, the more tokens; also state that submission pre-charges an amount by resolution (the pre-charge does not vary with duration) and that the final charge is settled on actual tokens, with any excess refunded and any shortfall charged after completion. Never quote numbers from memory.
3. **Count**: one paid call makes one video. Several videos mean several calls; list the whole job on every card.
4. **If they stop now**: the shot list and prompt are theirs to keep and reuse.
5. **If the balance is too low or the account has not been topped up**: ask the user to top up on the **Wallet** page of the console at https://tokenra.io/dashboard/overview (minimum $10; they can sign in at https://tokenra.io/zh/ first) and retry once the top-up arrives. With no top-up or a low balance, the request is rejected (HTTP 403) and nothing is charged.

When the user says it is too expensive, offer concrete options: shorten the duration, lower the resolution to 720p, or switch 4k to 1080p. Each changes the price, so show a new production card.

## Longer videos

Seedance 2.6 generates up to 30 seconds per call, and one long generation is more coherent than several clips joined together. When the whole story fits in 30 seconds, prefer a single generation.

- For a first long video, suggest starting with a 5-second 720p test to see the look. This is only a suggestion — if the user wants the long video straight away, make it.
- Video editing (`edit`) keeps the duration of the source video (the source video must be 4–30 seconds).
- Video extension (`extend`) continues past the end of the source video: pass `--video` and `--prompt`; `--duration` is the duration parameter for the extension task (4–30 seconds or auto, default 5; the actual output follows the upstream result).
- For a story longer than 30 seconds, make it in several videos. Ask for the last frame (`--return-last-frame --last-frame-output ./last.png`) and use the returned last-frame image link as the opening of the next video (`animate --image`).

## Changes and error handling

Changing the prompt, media, order, duration, resolution, aspect ratio, or audio makes it a new paid job: show a new production card and use a different `--output` path. Resend the exact same content (and keep the same `--output` path) only when the submission received no response at all (network interruption). After a task fails, do not redo it on your own. Read the failure reason returned by the script, explain it to the user in plain language, fix the problem, then ask whether they want to try again. The tokenra.io video API has no cancel function; a submitted task cannot be cancelled.

| Exit code | Cause | What to do |
|---|---|---|
| 2 | API key not configured | Stop first and walk the user through First-time setup: sign up / sign in at https://tokenra.io/zh/ → top up → create an API key → paste it into their own agent (WorkBuddy, Claude Code, Codex, etc.) → run `python scripts/seedance26.py init --api-key sk-...` |
| 1 (HTTP 400) | Invalid parameters or content blocked | Adjust per the error message (resolution, duration, media count or type, etc.), then show a new card |
| 1 (HTTP 401) | Invalid or expired key | Have the user create a new key on the console's API Keys page (https://tokenra.io/keys) and run `init --api-key sk-...` to overwrite the old one |
| 1 (HTTP 403) | Insufficient permission or balance | If the balance is low or the account has not been topped up, top up on the Wallet page at https://tokenra.io/dashboard/overview; otherwise check the key and group |
| 1 (HTTP 429) | Rate limit or saturated upstream load | Retry later |
| 1 (HTTP 503) | Upstream channel error or upstream balance exhausted | Retry later |
| 3 | Wait timed out, task still running | Continue with `python scripts/seedance26.py status <task id> --wait --output ./out.mp4` |

On failure, do not retry on your own. Explain the error message to the user in plain language and submit again only after they confirm. See [Errors and recovery](references/errors-and-recovery.md) for details.

## Command examples

**Text to video (5 seconds, 720p, vertical)**
```text
python scripts/seedance26.py generate \
  --prompt "A small bakery in the early morning. The camera moves from the street through the open shop door and pushes in on a tray of freshly baked croissants. Steam rises, and the pastry crust glows in the warm light. Sound: the oven door, a faint crackle of crust, a quiet street outside." \
  --duration 5 --resolution 720p --ratio 9:16 \
  --output ./bakery.mp4
```

**Image to video (the image is the opening frame)**
```text
python scripts/seedance26.py animate \
  --image https://example.com/opening.png \
  --prompt "A small dog looks up, blinks, and runs toward the camera through tall grass. The camera stays low. Sound: wind, panting, paws brushing through grass." \
  --duration 5 --resolution 720p --output ./dog.mp4
```

**First and last frame video**
```text
python scripts/seedance26.py frames \
  --first https://example.com/room-empty.png \
  --last https://example.com/room-furnished.png \
  --prompt "Furniture appears piece by piece in the empty room as daylight slowly turns to dusk. The camera stays still." \
  --duration 6 --resolution 720p --output ./room.mp4
```

**Reference to video (image + video + audio)**
```text
python scripts/seedance26.py reference \
  --images https://example.com/woman.png https://example.com/kettle.png \
  --videos https://example.com/move.mp4 \
  --audios https://example.com/rhythm.mp3 \
  --prompt "The woman in @Image1 unpacks the blue kettle from @Image2 in a sunlit kitchen and pours tea. The camera moves like @Video1, and the pacing follows @Audio1." \
  --duration 8 --resolution 720p --ratio 16:9 --output ./kitchen.mp4
```

**Video editing**
```text
python scripts/seedance26.py edit \
  --video https://example.com/source.mp4 \
  --prompt "Edit the video: replace the coat in @Video1 with the red coat from @Image1. Keep the person, action, background, and camera unchanged." \
  --images https://example.com/jacket.png \
  --format mov --resolution 720p --output ./edited.mov
```

**Video extension**
```text
python scripts/seedance26.py extend \
  --video https://example.com/clip.mp4 \
  --prompt "Extend @Video1 forward: the boat reaches the island. Passengers step onto the beach, look up at the lighthouse, and the lighthouse lights up." \
  --duration 5 --format mov --resolution 720p --output ./extended.mov
```

**Submit without waiting / continue later**
```text
python scripts/seedance26.py generate --prompt "…" --no-wait
python scripts/seedance26.py status task_xxxxxxxx --wait --output ./out.mp4
```

**Preview the request without submitting (free)**
```text
python scripts/seedance26.py generate --prompt "…" --duration 5 --dry-run
```

In Windows Command Prompt, replace the `\` line continuations with `^`. In Windows PowerShell, wrap commands that contain non-ASCII prompt text in `cmd /c "…"` and escape inner quotes as `\"`:

```text
cmd /c "python scripts/seedance26.py generate --prompt \"A kitten runs across a moonlit rooftop — café lights glow below\" --duration 5 --resolution 720p --output ./cat.mp4"
```

## Account balance

When the user asks about balance or charges, point them to the console at https://tokenra.io/dashboard/overview (the **Wallet** page), signing in at https://tokenra.io/zh/ first. Do not look it up on their behalf.

## Reference documents

- [Request examples](references/requests.md): full commands for all six routes, parameter cheat sheet
- [API reference](references/api.md): endpoints, fields, responses, statuses, billing rules
- [Parameters and limits](references/parameters.md): allowed values, defaults, and validation rules for every parameter
- [Prompt guide](references/prompt-guide.md): prompts, camera, sound, reference media numbering, editing, extension, and shot lists
- [Media requirements](references/media-requirements.md): accepted images, videos, and audio, and the public link requirement
- [Tasks and results](references/tasks-and-results.md): task status, polling, timeouts, recovery, and checking the result
- [Pricing](references/pricing.md): live price lookup, token estimates, pre-charge and settlement
- [Errors and recovery](references/errors-and-recovery.md): error codes, exit codes, charges, and recovery
