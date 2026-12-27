# Media requirements

## Solve the link problem first

The tokenra.io video API accepts **only publicly accessible http(s) URLs**. It does not accept local files, and there is no upload endpoint. When the user sends a local image, video, or audio file:

1. Tell the user the file must first be uploaded to a publicly accessible location (object storage, image host, CDN — for example Alibaba Cloud OSS, Tencent Cloud COS, or any image hosting service).
2. Continue once you have the link; if the script receives a local path or a non-http(s) value it exits with an error (status code 1) and says why.
3. Do not resort to localhost, LAN addresses, or temporary tunnels: the upstream servers cannot reach them.

Links must open directly (no login required, no hotlink protection), and must stay valid while the upstream downloads them (a few minutes).

## File limits

Files that do not meet these requirements are rejected by the upstream and usually produce no video. Check before submitting:

| | Images | Videos | Audio |
|---|---|---|---|
| Formats | JPEG, PNG, WebP, BMP, TIFF, GIF | MP4 or MOV, H.264 or H.265 | MP3 or WAV |
| File size | up to 30 MB | up to 50 MB | up to 15 MB |
| Width and height | 240 to 8000 px each | 240 to 4096 px each | — |
| Shape | long side no more than 8× the short side | long side no more than 8× the short side | — |
| Duration | — | 2 to 45 seconds, 24 to 60 fps | 2 to 45 seconds |

- Reference videos total no more than 45 seconds, and reference audio totals no more than 45 seconds; on the edit route, those 45 seconds include the source video.
- Count limits: 50 images, 10 videos (on the edit route: the source video + 9 extra), 10 audio clips; the extension route takes only the source video.
- First-and-last-frame roles (`first_frame` / `last_frame`) cannot be mixed with reference media.

## Picking the right images

- **Opening frame:** crop to the shape the video should have before uploading, because the video keeps the image's shape. Clear, well-lit images with room for motion work best.
- **First and last frames:** same aspect ratio, and the same person, product, or place in both frames. Two images that differ too much produce more of a cross-fade than motion.
- **A person or product to preserve:** two or three clear angles beat one; pass them as reference images.

## How to fix files that do not qualify

- Too long: trim to the seconds that actually matter. On edit, extend, and reference routes, input seconds are billed too, so trimming also saves money.
- Video over 50 MB: trim it, or re-export as a lower-bitrate MP4 (H.264).
- Wrong format: re-export as MP4 (H.264), JPEG, or MP3.
- iPhone HEIC photos: convert to JPEG first.
- Too small: ask the user for the original image. Upscaling a small image does not add detail.
