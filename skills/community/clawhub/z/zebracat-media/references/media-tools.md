# Media tools: fields and example bodies

From the API guide https://api.zebracat.ai/docs/guides/media-tools.md and the live MCP tool list.
When this file and the guide disagree, the guide is right. Prices are never written here: the
unconfirmed call (REST `dry_run`) and `list_media_models()` answer them.

The bodies below are examples to read, not to run: each one, sent with `confirmed=true` (REST
without `dry_run`), spends.

## Models (`list_media_models`, `GET /media/models`)

- **Images:** the image models this plan may use, each with its price. Free plans draw on the
  cheaper model.
- **Clips:** the clip models the plan offers, each with its `seconds` range, how many reference
  images it reads (`max_refs`) and its price per 5 seconds. A clip model that reads no references
  starts from the one picture sent.

## One image (`generate_image`, `POST /images/generate`)

| Field | |
|---|---|
| `prompt` | What the picture shows |
| `model` | From `list_media_models`; left out, the default |
| `aspect_ratio` | `1:1`, `16:9`, `9:16`, … |
| `refs` | URLs of images in the user's library to draw from |

```json
{"prompt": "A sunlit kitchen at 6 am, steam over a coffee cup", "aspect_ratio": "1:1", "dry_run": true}
```

## One clip (`generate_clip`, `POST /clips/generate`)

| Field | |
|---|---|
| `prompt` | What is seen and how it moves, one shot |
| `model`, `seconds` | From `list_media_models` (each model has its own `seconds` range) |
| `aspect_ratio` | `9:16`, `16:9`, `1:1` |
| `refs` | Library image URLs; with refs the clip is priced at the model's reference rate |

```json
{"prompt": "Steam curls up from a coffee cup, slow push in", "seconds": 5, "aspect_ratio": "9:16", "dry_run": true}
```

## Music (`generate_music`, `POST /audio/music`)

`description` (the sound, never an artist or song), `seconds` (10 to 300), `instrumental` (true:
no vocals). The mp3 lands in the library.

```json
{"description": "Warm lo-fi beat with soft piano", "seconds": 45, "instrumental": true, "dry_run": true}
```

## Sound effect (`generate_sound_effect`, `POST /audio/sound-effects`)

`description`, `seconds` (1 to 22).

```json
{"description": "A heavy wooden door slams shut, short echo", "seconds": 3, "dry_run": true}
```

## A photo that speaks (`create_avatar_video`, `POST /avatars/talk`)

One photo of a person becomes a video of them saying a script or an audio; the face stays exactly
as in the photo. For a whole video with scenes in which the person appears, use zebracat-video
with the photo as a person upload instead.

| Field | |
|---|---|
| `image_url`, `upload_id` or `avatar_id` | The photo: a library URL, an upload id, or a character (`list_avatars()`) |
| `script` + `voice_id` | What they say, and the voice (`list_voices()` or the user's clone) |
| `audio_url` + `one_speaker` | Or an audio in the library, one speaker only |
| `quality` | `high` or `low` (about half the price) |
| `consent` | `true` only when the user says the person is them or gave permission |

```json
{"upload_id": 912, "script": "Hi, I'm Sam.", "voice_id": "<from list_voices>", "consent": true}
```

## New words in a video (`lipsync_video`, `POST /media/lipsync`)

The person in a video says new words; their mouth is synced to a script (voiced) or an audio.
Send one of `task_id` (a finished Zebracat video), `upload_id` or `url` (a video in the library),
plus `script` + `voice_id` or `audio_url` + `one_speaker`, and `consent`. A video with no clear
face fails before the paid step and costs nothing. For a whole new language use zebracat-translate.

## Reading a job (`get_media`, `GET /media/{media_id}`)

| `status` | |
|---|---|
| `queued`, `running` | Ask again after `poll_after_s`; MCP `wait_s` (up to 45) waits in one call |
| `done` | `result.url` is the file, `result.asset_id` its library id |
| `failed` | `error` says why; nothing was charged |

Credits are held when a job starts, charged when the file is made, and released in full if it
fails. The `studio.job.completed` and `studio.job.failed` webhooks also tell an API caller.
