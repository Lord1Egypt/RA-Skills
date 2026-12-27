# Request examples

Each command is one paid call that produces one video. On Windows PowerShell, run commands containing non-ASCII characters inside `cmd /c "…"` (escape inner quotes as `\"`). On Windows Command Prompt, replace the `\` line continuations below with `^`.

Media always uses **publicly accessible http(s) links**: the tokenra.io video API does not accept local files or base64. The script exits with an error if it receives a local path.

Every route requires `--prompt` (non-empty). Add `--dry-run` to a command to see the request body that would be sent, free of charge.

## Text to video — `generate`

Use when there is only a text description. `--prompt` is required; `--ratio` accepts `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, `adaptive` (default `16:9`); `--duration` is 4–30 seconds or `auto` (default 5).

```text
python scripts/seedance26.py generate \
  --prompt "A small bakery in the early morning. The camera moves from the street through the open shop door and pushes in on a tray of freshly baked croissants. Steam rises, and the pastry crust glows in the warm light. Sound: the oven door, a faint crackle of crust, a quiet street outside." \
  --duration 5 --resolution 720p --ratio 9:16 \
  --output ./bakery.mp4
```

## Image to video — `animate`

`--image` is the opening frame, sent as the first frame (`first_frame` in `image_with_roles`). The aspect ratio is fixed to `adaptive` and follows the image. `--prompt` is required: say what moves and how the camera moves.

```text
python scripts/seedance26.py animate \
  --image https://example.com/opening.png \
  --prompt "A small dog looks up, blinks, and runs toward the camera through tall grass. The camera stays low. Sound: wind, panting, paws brushing through grass." \
  --duration 5 --resolution 720p --output ./dog.mp4
```

## First and last frame video — `frames`

`--first` and `--last` are both required and are sent as `first_frame` and `last_frame`. Use two images with the same aspect ratio. The aspect ratio is fixed to `adaptive`. First-and-last-frame cannot be mixed with video or audio references.

```text
python scripts/seedance26.py frames \
  --first https://example.com/room-empty.png \
  --last https://example.com/room-furnished.png \
  --prompt "Furniture appears piece by piece in the empty room as daylight slowly turns to dusk. The camera stays still." \
  --duration 6 --resolution 720p --output ./room.mp4
```

## Reference to video — `reference`

Up to 30 images, 10 videos, and 10 audio clips. Number the media in the prompt with `@Image1`, `@Video1`, `@Audio1` by category (starting at 1) and give each item a clear job. The reference route accepts an aspect ratio (`--ratio`).

```text
python scripts/seedance26.py reference \
  --images https://example.com/woman.png https://example.com/kettle.png \
  --videos https://example.com/move.mp4 \
  --audios https://example.com/rhythm.mp3 \
  --prompt "The woman in @Image1 unpacks the blue kettle from @Image2 in a sunlit kitchen and pours tea. The camera moves like @Video1, and the pacing follows @Audio1." \
  --duration 8 --resolution 720p --ratio 16:9 --output ./kitchen.mp4
```

Images only:

```text
python scripts/seedance26.py reference \
  --images https://example.com/a.png https://example.com/b.png \
  --prompt "The lead from @Image1 walks into the scene from @Image2 and turns to look at the camera." \
  --duration 5 --resolution 720p --ratio 9:16 --output ./ref.mp4
```

## Video editing — `edit`

`--video` is the source video to edit (4–30 seconds); `--prompt` is the editing instruction: say what to change and what to keep. The output duration follows the source video, so there is no `--duration`; the script always sends `duration=-1`, `ratio=adaptive`, and `omni_reference_task_type=edit`. `--images`, `--videos`, and `--audios` are extra reference media: up to 30 images, up to 10 videos including the source video, and up to 10 audio clips.

```text
python scripts/seedance26.py edit \
  --video https://example.com/source.mp4 \
  --prompt "Edit the video: replace the coat in @Video1 with the red coat from @Image1. Keep the person, action, background, and camera unchanged." \
  --images https://example.com/jacket.png \
  --format mov --resolution 720p --output ./edited.mov
```

The prompt must contain an editing intent such as "edit", "delete", or "replace"; `--format mov` offers higher color fidelity and is recommended for editing.

## Video extension — `extend`

`--video` is the source video to extend. `--prompt` is required: state the direction and what happens next ("extend forward", "extend backward", "continue"). The aspect ratio is fixed to `adaptive`, with `omni_reference_task_type=extend`. `--duration` is the duration parameter for the extension task: 4–30 seconds or `auto`, default 5; the actual output follows the upstream result.

```text
python scripts/seedance26.py extend \
  --video https://example.com/clip.mp4 \
  --prompt "Extend @Video1 forward: the boat reaches the island. Passengers step onto the beach, look up at the lighthouse, and the lighthouse lights up." \
  --duration 5 --format mov --resolution 720p --output ./extended.mov
```

## Submit only / continue later

```text
python scripts/seedance26.py generate --prompt "…" --no-wait
python scripts/seedance26.py status task_xxxxxxxx --wait --output ./out.mp4
```

Without `--wait`, `status` queries once: if finished it prints the result (and downloads it when `--output` is given), if failed it exits with status code 1, and if still running it exits with status code 3.

## Other common switches

| Switch | Effect |
|---|---|
| `--no-audio` | Do not generate an audio track (audio is on by default) |
| `--watermark` | Add an "AI generated" watermark (off by default) |
| `--format mov` | Output MOV (recommended for editing and extension) |
| `--seed N` | Fix the random seed |
| `--return-last-frame` | Make the result include a last-frame image link |
| `--last-frame-output ./last.png` | Save the last-frame image to a file (with `--return-last-frame`) |
| `--timeout 3600` | Maximum wait in seconds, default 1800 |
| `--dry-run` | Only validate and print the request body; no submit, no charge, no key needed |
| `--api-key sk-…` | Video routes and `status`: temporarily override the key (not saved); `init --api-key sk-…`: validate and save the key (see First-time setup in SKILL.md) |

## PowerShell tip

On Windows PowerShell, run commands containing non-ASCII prompt text inside `cmd /c "…"` and escape inner quotes as `\"`:

```text
cmd /c "python scripts/seedance26.py generate --prompt \"A kitten runs across a moonlit rooftop — café lights glow below\" --duration 5 --resolution 720p --output ./cat.mp4"
```

## Parameter cheat sheet

| Route | Required | Optional media | Aspect ratio | Duration |
|---|---|---|---|---|
| `generate` | `--prompt` | — | `--ratio` (default 16:9) | `--duration` (default 5) |
| `animate` | `--image`, `--prompt` | — | fixed `adaptive` | `--duration` (default 5) |
| `frames` | `--first`, `--last`, `--prompt` | — | fixed `adaptive` | `--duration` (default 5) |
| `reference` | `--prompt`, plus at least one of `--images` / `--videos` / `--audios` | images ≤ 30, videos ≤ 10, audio ≤ 10 | `--ratio` (default 16:9) | `--duration` (default 5) |
| `edit` | `--video`, `--prompt` | `--images`, `--videos`, `--audios` | fixed `adaptive` | fixed `auto` (follows the source video) |
| `extend` | `--video`, `--prompt` | — | fixed `adaptive` | `--duration` (default 5) |

Common to all routes: `--resolution 720p|1080p|4k` (default 720p), `--output`, `--timeout`, `--no-wait`, `--dry-run`, `--api-key`, plus `--no-audio`, `--watermark`, `--format mp4|mov`, `--seed`, `--return-last-frame`, and `--last-frame-output`.
