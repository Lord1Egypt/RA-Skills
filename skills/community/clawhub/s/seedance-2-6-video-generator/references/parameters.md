# Parameters and limits

This page lists the allowed values and defaults for every script parameter, plus the rules the tokenra.io gateway validates. Errors the script can catch before submitting (out-of-range values, local paths, count limits, missing prompt) exit with status code 1 directly, send no request, and charge nothing; the remaining rules are enforced by the gateway with HTTP 400, and the error message is shown as returned.

## Common parameters (all video routes)

| Parameter | Allowed values | Default | Notes |
|---|---|---|---|
| `--prompt` / `-p` | Any non-empty text | none (required) | Every route requires a non-empty prompt; when missing, the script errors out |
| `--resolution` / `-r` | `720p`, `1080p`, `4k` | `720p` | No 480p. Values outside the list are rejected by argparse |
| `--duration` / `-d` | Whole seconds 4–30, or `auto` (also accepts `smart`, `-1`) | `5` | The `edit` route has no such parameter and always sends `-1`; `auto` serializes to `duration: -1` |
| `--ratio` | `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, `adaptive` | `16:9` | Only `generate` and `reference` provide it; the other routes are fixed to `adaptive` |
| `--no-audio` | flag | off (audio is generated) | Sends `generate_audio: false`; the default is `generate_audio: true` |
| `--watermark` | flag | off (no watermark) | Sends `watermark: true`; the default is `false` |
| `--format` | `mp4`, `mov` | `mp4` | Sends `output_format`. `mov` is recommended for editing and extension (higher color fidelity) |
| `--seed` | integer | not sent | Sends `seed`; when omitted, the upstream picks a random seed |
| `--return-last-frame` | flag | not sent | Sends `return_last_frame: true`; the result includes a last-frame image link |
| `--output` / `-o` | file path | `output.mp4` (or `output.mov`) | The finished video is downloaded to this path; with `--no-wait` nothing is downloaded |
| `--last-frame-output` | file path | none | Saves the last-frame image to this path; requires `--return-last-frame` at submission, otherwise the result has no last frame and the script says so |
| `--timeout` | seconds | `1800` (30 minutes) | Maximum wait; on timeout the script exits with status code 3 while the task keeps running in the background |
| `--no-wait` | flag | off | Return the task ID right after submitting, without polling or downloading |
| `--dry-run` | flag | off | Only validates and prints the request body; calls nothing, charges nothing, needs no key |
| `--api-key` | string starting with `sk-` | none | Video routes and `status`: applies to this call only and is not written to the config file; `init --api-key sk-...`: validates and saves the key to the config file (see First-time setup in SKILL.md) |

`--resolution`, `--ratio`, and `--format` use argparse `choices`, so a value outside the list is rejected while parsing arguments (exit code 2, argparse's usage-error code — different from the exit code 2 for "key not configured"; tell them apart by the printed text).

## Route-specific parameters

### `generate` (text to video)

Besides the common parameters it only has `--ratio` and `--duration`. It sends no media fields.

### `animate` (image to video, opening frame)

| Parameter | Required | Notes |
|---|---|---|
| `--image` / `-i` | yes | URL of the opening-frame image, a public http(s) link. Sent as `image_with_roles: [{"url": …, "role": "first_frame"}]` |

The aspect ratio is fixed to `adaptive` (the script does not offer `--ratio` on this route). Common parameters such as `--duration`, `--resolution`, and `--format` work as usual.

### `frames` (first and last frame)

| Parameter | Required | Notes |
|---|---|---|
| `--first` | yes | First-frame image URL, `role: first_frame` |
| `--last` | yes | Last-frame image URL, `role: last_frame` |

Both frames are sent in one `image_with_roles` array. The aspect ratio is fixed to `adaptive`.

### `reference` (reference to video)

| Parameter | Notes |
|---|---|
| `--images` / `-i URL [URL …]` | Reference images, up to 30; sent in `image_urls` |
| `--videos URL [URL …]` | Reference videos, up to 10 clips; sent in `video_urls` |
| `--audios URL [URL …]` | Reference audio, up to 10 clips; sent in `audio_urls` |

At least one of the three kinds of media is required, otherwise the script errors out. Sends `omni_reference_task_type: "reference"`. The aspect ratio can be chosen (`--ratio`).

### `edit` (video editing)

| Parameter | Required | Notes |
|---|---|---|
| `--video` / `-v` | yes | URL of the source video to edit; becomes the first entry of `video_urls` |
| `--images` / `-i URL [URL …]` | no | Extra reference images, up to 30 |
| `--videos URL [URL …]` | no | Extra reference videos, not counting the source video; up to 10 with the source video |
| `--audios URL [URL …]` | no | Reference audio, up to 10 clips |

Always sends `omni_reference_task_type: "edit"`, `ratio: "adaptive"`, and `duration: -1`. There are no `--ratio` or `--duration` options; the output duration follows the source video (the source video must be 4–30 seconds).

### `extend` (video extension)

| Parameter | Required | Notes |
|---|---|---|
| `--video` / `-v` | yes | URL of the source video to extend; `video_urls` contains only this entry |

Always sends `omni_reference_task_type: "extend"` and `ratio: "adaptive"`. `--duration` is the duration parameter for the extension task (4–30 or auto, default 5); the actual output follows the upstream result.

## Gateway validation rules (sources of HTTP 400)

tokenra.io validates requests for `doubao-seedance-2-6-261215` as follows:

- **Model**: always use `doubao-seedance-2-6-261215`. The model name goes through alias resolution; there is no need and no reason to write any other name by hand.
- **Draft**: `draft` and `draft_task_id` are not supported; sending them returns `draft_not_supported`.
- **Resolution**: `720p`, `1080p`, `4k`, default `720p`; an invalid value returns `invalid_resolution`.
- **Aspect ratio**: `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, `21:9`, `adaptive`; an invalid value returns `invalid_size`.
- **Duration**: `-1` (auto) or a whole number from 4 to 30; any other value returns `invalid_duration`.
  - `edit` tasks do not allow `duration > 0` (the script already sends `-1`).
  - First-frame (`first_frame`), last-frame (`last_frame`), `edit`, and `extend` tasks must use `adaptive`: if any of these carries a non-empty aspect ratio other than `adaptive`, the request is rejected. The script already sends `adaptive` for these routes.
- **Output format**: `mp4` or `mov` (an empty value equals the default `mp4`).
- **`omni_reference_task_type`**: one of `auto`, `reference`, `edit`, `extend`, or empty; the script sends the matching value explicitly for each route.
- **Image roles**: `image_with_roles` allows at most one `first_frame` and one `last_frame`, and `last_frame` must appear together with `first_frame`.
  - When `first_frame` / `last_frame` is present, `video_urls` and `audio_urls` cannot be included (the script's first-frame and first-and-last-frame routes never send those fields).
  - `image_with_roles` and `image_urls` are mutually exclusive in the gateway: when `image_with_roles` is present, only it is read. The script's `animate` and `frames` use only `image_with_roles`, and `reference` and `edit` use only `image_urls`, so they are never mixed.
- **Count limits**: images in total (`image_urls` + `image_with_roles`) ≤ 30, videos ≤ 10, audio ≤ 10; exceeding them returns `too_many_images`, `too_many_videos`, and `too_many_audios` respectively. The script already performs the same count checks before submitting.
- **`edit` / `extend`**: at least one video is required (`video_urls` non-empty); when missing, the gateway returns `missing_video`.
- **Prompt**: every request must carry a non-empty prompt (a general gateway rule; Seedance 2.6 has no "media only, no text" exemption).

## About the `content` array

The request example in the tokenra.io documentation uses the form `content: [{"type": "text", …}, {"type": "image_url", …}]`, but the current gateway only maps the first `content` item with `type == "text"` to `prompt`; image, video, and audio items are **not** mapped. The script therefore always sends top-level fields (`prompt`, `image_with_roles`, `image_urls`, `video_urls`, `audio_urls`); do not build a `content` array yourself. See [API reference](api.md) for details.

## How parameters interact

- Changing `--resolution`, `--duration`, or `--ratio` changes the estimated tokens and cost; rerun `price` before showing a new production card (see [Pricing](pricing.md)).
- `--output` defaults to `output.mp4` in the current directory; rerunning the same route overwrites the same file. Use a different `--output` path when redoing with changed parameters.
- With `--no-audio`, the "Sound: …" part of the prompt has no effect.
- With `--format mov` and the default `--output`, the default file name becomes `output.mov`.
