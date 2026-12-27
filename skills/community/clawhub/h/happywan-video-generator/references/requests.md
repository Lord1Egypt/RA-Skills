# Request examples

Each command is one paid call that produces one video. On Windows PowerShell, run commands containing non-ASCII characters inside `cmd /c "…"` (escape inner quotes as `\"`). On Windows Command Prompt, replace the `\` line continuations below with `^`.

Media always uses **publicly accessible http(s) links**: the tokenra.io video API does not accept local files or base64. The script exits with an error if it receives a local path.

## Text to video — `generate`

Use when there is only a text description. `--prompt` is required; `--ratio` accepts `16:9`, `9:16`, `1:1`, `4:3`, `3:4`, `21:9`, `adaptive` (default `16:9`).

```text
python scripts/happywan.py generate \
  --prompt "A small bakery in the early morning. The camera moves from the street through the open shop door and pushes in on a tray of freshly baked croissants. Steam rises, and the pastry crust glows in the warm light. Sound: the oven door, a faint crackle of crust, a quiet street outside." \
  --duration 5 --resolution 480p --ratio 9:16 \
  --output ./bakery.mp4
```

## Image to video (opening frame) — `animate`

`--image` is the opening frame. `--prompt` is optional; describe what moves. No aspect ratio is passed: the video keeps the image's shape. A single image link is the first frame by upstream default.

```text
python scripts/happywan.py animate \
  --image https://example.com/opening.png \
  --prompt "A small dog looks up, blinks, and runs toward the camera through tall grass. The camera stays low. Sound: wind, panting, paws brushing through grass." \
  --duration 5 --resolution 480p --output ./dog.mp4
```

## First and last frame video — `frames`

`--last` is required, `--first` is optional. Use two images with the same aspect ratio. No aspect ratio is passed.

```text
python scripts/happywan.py frames \
  --first https://example.com/room-empty.png \
  --last https://example.com/room-furnished.png \
  --prompt "Furniture appears piece by piece in the empty room as daylight slowly turns to dusk. The camera stays still." \
  --duration 6 --resolution 480p --output ./room.mp4
```

Ending frame only:

```text
python scripts/happywan.py frames \
  --last https://example.com/room-furnished.png \
  --prompt "The camera pushes in slowly and settles on this image." \
  --duration 5 --resolution 480p --output ./room.mp4
```

## Reference to video — `reference`

Up to 50 images, 10 videos, and 10 audio clips. Number the media by type in the prompt and give each one a clear job ("image 1 is…", "the camera movement of video 1…", "the rhythm of audio 1…"). The reference route accepts an aspect ratio (`--ratio`); reference video seconds are billed, while images and audio are free.

```text
python scripts/happywan.py reference \
  --images https://example.com/woman.png https://example.com/kettle.png \
  --videos https://example.com/move.mp4 \
  --audios https://example.com/rhythm.mp3 \
  --prompt "The woman in image 1 unpacks the blue kettle from image 2 in a sunlit kitchen and pours tea. The camera moves like video 1, and the pacing follows audio 1." \
  --duration 8 --resolution 480p --ratio 16:9 --output ./kitchen.mp4
```

## Video editing — `edit`

`--video` is the source video to edit; `--prompt` is the editing instruction: say what to change and what to keep. The output duration follows the source video, so there is no `--duration`; the script always sends `duration=-1` and `ratio=adaptive` (as the upstream requires). `--images`, `--videos`, and `--audios` are extra reference media: up to 50 images, 9 extra videos, and 10 audio clips. The source video's seconds and the extra reference videos' seconds are both billed.

```text
python scripts/happywan.py edit \
  --video https://example.com/source.mp4 \
  --prompt "Replace the coat with the red coat from image 1. Keep the person, action, background, and camera unchanged." \
  --images https://example.com/jacket.png \
  --resolution 480p --output ./edited.mp4
```

## Video extension — `extend`

Continue past the end of the source video. Only the source video is passed (`--video`); no other media is accepted.

`--duration` is the **total duration of the returned file** and must be longer than the source video: round the source seconds up and add the seconds to add (5 seconds if unspecified), up to 45 seconds. You can also pass only `--source-seconds` (the source video's duration) and let the script compute "round up + 5, max 45". The source video's seconds are billed as well.

```text
python scripts/happywan.py extend \
  --video https://example.com/clip.mp4 --source-seconds 5 --duration 15 \
  --prompt "The boat reaches the island. Passengers step onto the beach, look up at the lighthouse, and the lighthouse lights up." \
  --resolution 480p --output ./extended.mp4
```

Pass only the source seconds and let the script compute the total duration (5-second source → 10 seconds):

```text
python scripts/happywan.py extend \
  --video https://example.com/clip.mp4 --source-seconds 5 \
  --prompt "The boat reaches the island." --resolution 480p --output ./extended.mp4
```

## Submit only / continue later

```text
python scripts/happywan.py generate --prompt "…" --no-wait
python scripts/happywan.py status task_xxxxxxxx
python scripts/happywan.py status task_xxxxxxxx --wait --output ./out.mp4
```

## Common parameters

| Parameter | Description |
|---|---|
| `--resolution` / `-r` | `480p` (default), `720p`, `1080p` |
| `--duration` / `-d` | Whole seconds `2`–`45`, or `auto` (smart duration, pre-charged as 45 seconds); default 5. The edit route has no such parameter; on the extend route it is the total duration of the returned file |
| `--ratio` | `generate` and `reference` only: `16:9` (default), `9:16`, `1:1`, `4:3`, `3:4`, `21:9`, `adaptive` |
| `--no-audio` | Do not generate an audio track (audio is on by default; same price either way) |
| `--watermark` | Add a watermark (off by default) |
| `--format` | `mp4` (default) or `mov` |
| `--return-last-frame` | Also return the last-frame image link (to continue into the next video) |
| `--seed` | Random seed (optional) |
| `--output` / `-o` | Where to save the video (default `output.mp4` / `output.mov` according to `--format`) |
| `--last-frame-output` | Save the returned last-frame image to this path (optional) |
| `--timeout` | Maximum wait in seconds (default 1800) |
| `--no-wait` | Submit the task without waiting for the result |
| `--api-key` | Temporarily override the API key (not saved) |

## How the price is calculated

Run `python scripts/happywan.py price --resolution 480p --seconds 5` (free, no key needed). The script reads the tokenra.io live price table and prints:

- the per-second unit price for 480p / 720p / 1080p (USD, with CNY when available);
- this job's estimated cost = per-second price × billed seconds;
- the pre-charge amount at submission.

Billed seconds:

- Text, image, first-and-last-frame: the finished video's seconds.
- Reference route: finished video seconds + reference video seconds (images and audio are free).
- Edit route: finished video seconds (equal to the source video) + source video seconds + extra reference video seconds.
- Extend route: total duration of the returned file + source video seconds.

Pass the total input video seconds as `--input-seconds` to include them in the estimate. With input video, submission reserves up to an extra 45 input seconds as a pre-charge; billing settles on actual seconds after completion (refund any excess, charge any shortfall). Quote prices on the production card from the `price` output; never quote numbers from memory.
