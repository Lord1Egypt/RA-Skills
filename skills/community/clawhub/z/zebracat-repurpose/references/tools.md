# Repurpose tools: fields, choices and example bodies

From the API guide https://api.zebracat.ai/docs/guides/media-tools.md and the live MCP tool list.
When this file and the guide disagree, the guide is right. Prices and daily limits are never
written here: the unconfirmed call (REST `dry_run`) answers them.

The bodies below are examples to read, not to run. Every tool takes **exactly one** source:
`task_id` (a finished Zebracat video), `upload_id` (a file in the user's library, `list_uploads`)
or `url` (a file in the user's library; for clips also a public video link).

## Clips from a long video (`create_clips`, `POST /videos/clips`)

| Field | |
|---|---|
| `url` or `upload_id` | A YouTube, TikTok, Instagram… link, or a long file brought in with an upload link |
| `count` | 1 to 10 (default 5) |
| `max_seconds` | 15 to 90 (default 60) |
| `aspect_ratio` | `9:16` or `1:1` |

The words are transcribed, a model picks moments that stand on their own, each is cut on word
boundaries, cropped following the speaker and captioned. Clips that are not made are not charged.
Paid plans (an API key pays dollars on any plan).

```json
{"url": "https://www.youtube.com/watch?v=...", "count": 5, "max_seconds": 60, "aspect_ratio": "9:16", "dry_run": true}
```

`result.clips[]`: `task_id`, `title`, `hook_line`, `why`, `video_url`, `virality`.

## Captions (`add_captions`, `POST /media/captions`)

| Field | Choices |
|---|---|
| `language` | a two-letter code (`en`, `es`, `de`…) or `auto` |
| `style` | `bold` (big white capitals, black outline), `clean` (white, thin outline), `box` (white on a dark box), `highlight` (each word turns yellow as it is spoken) |
| `position` | `bottom`, `middle`, `top` |

```json
{"upload_id": 318, "language": "auto", "style": "highlight", "position": "bottom"}
```

`result`: `url`, `srt_url`, `language`, `lines`, `words`, `duration_s`, `watermark`.

## Reframe (`reframe_video`, `POST /media/reframe`)

`aspect_ratio` `9:16` or `1:1`. Optional `speech_segments` (`[{start, end, speaker}]` in seconds):
the frame cuts to whoever speaks; without them it keeps the largest face in each shot. Nothing is
generated: the picture is cropped from the user's own, audio unchanged.

```json
{"task_id": "<a finished Zebracat video>", "aspect_ratio": "9:16"}
```

`result` adds `aspect_ratio`, `width`, `height`, `duration_s`, `follow` (`active_speaker`,
`largest_face` or `center`).

## Transcribe (`transcribe_media`, `POST /media/transcribe`)

`language`: a two-letter code or `auto`. A video or audio file.

```json
{"upload_id": 318, "language": "auto"}
```

`result`: `text`, `txt_url`, `srt_url`, `language`, `words`, `duration_s`.

## Remove filler words (`remove_filler_words`, `POST /media/remove-fillers`)

Cuts "um", "uh", stutters, false starts and long pauses; a word that carries meaning stays. Each
cut gets a short fade. Up to 30 minutes. `pauses`: `trim` (default) or `keep`. Paid plans.

```json
{"upload_id": 318, "pauses": "trim", "dry_run": true}
```

`result` adds `cut_words`, `cut_word_list`, `pauses_shortened`, `seconds_before`, `seconds_after`,
`nothing_cut`.

## Virality score (`score_virality`, `POST /virality`)

Any video: `task_id`, `url` or `upload_id`. Paid; quote first. A video made on Zebracat already
has its score from its first export: `GET /videos/{task_id}/virality`, free (`404 not_scored`
when it has none). Not open to every account yet (`404`).

`result`: `score` (0-100), `hook_score`, `pacing_score`, `caption_score`, `reasons` (3), `fixes`
(3), `best_hook_second`.

## Reaction video (`list_reactions`, `create_reaction_video`)

A vertical video that opens on a person reacting (a still with the hook line on it), then plays
the user's own product video with its sound. Nothing is generated.

1. `list_reactions()` (REST `GET /media/reactions`): `recipes` (each reaction, by kind: shocked,
   amused, skeptical…), `people` (Zebracat's library), `mine` (the user's own characters).
2. `create_reaction_video` (REST `POST /media/reaction`): `recipe_id`, `hook_line` (under 120
   characters, in the viewer's words), `person_id` or `character_id`, the product video
   (`upload_id`, `url` or `task_id`), optional `still_seconds` (1.5 to 5) and `music_url`
   (`list_music()`).

```json
{"person_id": "maya", "recipe_id": "hand-over-mouth", "upload_id": 318, "hook_line": "wait, it can do WHAT now??"}
```

## Upscale (REST only, `POST /media/upscale`)

A sharper, larger copy of a video or picture: `target` `1080p` or `4k` (at most 4x). Videos up to
3 minutes. Paid plans (an API key pays dollars on any plan); `409 already_sharp` when it is
already that size.

```json
{"task_id": "<a finished Zebracat video>", "target": "4k", "dry_run": true}
```

## Remove the background (REST only, `POST /media/remove-background`)

A picture becomes a transparent PNG, a video a transparent WebM. Videos up to 2 minutes. Paid
plans.

```json
{"upload_id": 812, "dry_run": true}
```

## Reading a job (`get_media`, `GET /media/{media_id}`)

`status`: `queued`, `running` (ask again after `poll_after_s`; MCP `wait_s` up to 45 waits in one
call), `done` (`result.url`), `failed` (`error`; nothing charged). Credits are held at the start,
charged when the file is made and released in full if it fails.
