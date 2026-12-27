# Media requirements

## Links first

The tokenra.io video API accepts only **publicly accessible http(s) URLs**. When the address passed to the script does not start with `http://` or `https://` (a local path, `file://`, base64), the script exits with an error and sends no request. Upload local files to a publicly accessible address first: object storage (S3, OSS, COS, R2), an image host, a CDN, or any anonymously reachable static hosting.

The link must:

- be downloadable anonymously — no login, cookies, or auth headers beyond temporary signatures;
- stay valid while the task runs (generation can take ten to twenty minutes; an expired link can fail the task);
- be a direct link where possible — not a page URL with redirects or that needs JavaScript to render.

In addition, the upstream gives the finished video a **temporary download URL**; save it locally with `--output` as soon as possible (see [Tasks and results](tasks-and-results.md)).

## Count limits

| Media | Limit | Notes |
|---|---|---|
| Images | 30 | `image_urls` and `image_with_roles` combined |
| Videos | 10 clips | Includes the `edit` source video; on `edit`, `--videos` and `--video` combined |
| Audio | 10 clips | |

The script checks these counts before submitting and errors out when exceeded. Per-file duration and size requirements are below.

## Images

Routes: `animate` (opening frame), `frames` (first and last frame), `reference`, and extra images on `edit`.

- Formats: JPEG, PNG, WebP, BMP, TIFF, GIF, HEIC, HEIF.
- Dimensions: 300–6000 pixels per side.
- Aspect ratio: between 0.4 and 2.5.
- Size: under 30 MB.
- First/last frame (`animate`, `frames`): the two images should share the same aspect ratio and composition baseline so the subject can transition naturally; `frames` takes at most one of each, and `last_frame` requires `first_frame`.
- First-and-last-frame and first-frame tasks cannot include videos or audio at the same time (the script's `animate` and `frames` routes never send those fields).
- **Real human faces**: the upstream has extra requirements for real-person portraits (it may require a consented face-asset ID instead of an ordinary image link); the TokenRa documentation does not list the details. If a task is rejected because of face media, switch to media without a real person's front-facing face, or AI-generated characters. Do not claim a link will pass face validation without confirming it.

## Videos

Routes: `--videos` on `reference`, `--video` and extra `--videos` on `edit`, `--video` on `extend`.

- Formats: MP4, MOV.
- Codecs: H.264 or H.265; when there is an audio track, AAC or MP3.
- Duration: 2–30 seconds per clip; the source video for `edit` and `extend` must be 4–30 seconds.
- Size: no more than 200 MB.
- Dimensions: 300–6000 pixels per side.
- Aspect ratio: 0.4–2.5.
- Total pixels: 409,600–8,295,044.
- Frame rate: 24–60 FPS.
- Reference videos in total: ≤ 10 clips.

## Audio

Routes: `--audios` on `reference` and `edit`.

- Formats: WAV, MP3.
- Duration: 2–30 seconds.
- Size: no more than 15 MB.
- Count: ≤ 10 clips.

## Duration and output specs

| Route | Output duration | Aspect ratio | Resolution |
|---|---|---|---|
| `generate` | `--duration`: 4–30 seconds, or `auto` | 7 choices (default 16:9) | 720p / 1080p / 4k |
| `animate` | `--duration`: 4–30 seconds, or `auto` | fixed `adaptive` | same |
| `frames` | `--duration`: 4–30 seconds, or `auto` | fixed `adaptive` | same |
| `reference` | `--duration`: 4–30 seconds, or `auto` | 7 choices (default 16:9) | same |
| `edit` | follows the source video (source video 4–30 seconds) | fixed `adaptive` | same |
| `extend` | `--duration` is the duration parameter for the extension task (4–30 or auto, default 5); the actual output follows the upstream result | fixed `adaptive` | same |

The output container is `mp4` (default) or `mov` (`--format mov`, recommended for editing and extension for higher color fidelity). There is no 480p. With `adaptive`, the aspect ratio is set by the media and the tokens cannot be estimated in advance (see [Pricing](pricing.md)).

## What to note when checking media

When looking at the user's media, note the duration, size, and dimensions of each image, video, and audio file and check them against the requirements above one by one. If it is unclear whether a file can be used directly, tell the user first; do not let them upload a file that is bound to be rejected only to find out afterward.
