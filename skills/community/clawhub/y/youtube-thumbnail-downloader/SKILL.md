---
name: youtube-thumbnail-downloader
description: "Download the thumbnail (cover image) of a YouTube video or Short in the largest size available, with no API key. Use when the user wants a YouTube thumbnail, cover image or preview picture as a file or link, for one video or several."
compatibility: "Needs curl. No API key."
metadata: {"openclaw":{"requires":{"bins":["curl"]},"homepage":"https://youtubetranscript.net/skills"}}
---

# YouTube thumbnail downloader

Save a video's thumbnail in the largest size YouTube has. Free, no key.

## Download

```bash
URL='https://www.youtube.com/watch?v=jNQXAC9IVRw'   # the user's link or bare video id
VIDEO_ID=$(printf '%s' "$URL" | sed -E 's#.*(youtu\.be/|[?&]v=|shorts/|embed/|live/)([A-Za-z0-9_-]{11}).*#\2#')
for SIZE in maxresdefault sddefault hqdefault; do
  if curl -sSf -o "$VIDEO_ID.jpg" "https://i.ytimg.com/vi/$VIDEO_ID/$SIZE.jpg" 2>/dev/null; then
    echo "$VIDEO_ID.jpg ($SIZE)"; break
  fi
done
```

`VIDEO_ID` must be 11 characters. Many older videos have no `maxresdefault`, so the loop falls back to the next size. If nothing was saved, the video does not exist.

| Name | Pixels | |
|---|---|---|
| `maxresdefault` | 1280 x 720, sometimes larger | Not on every video |
| `sddefault` | 640 x 480 | Black bars above and below a 16:9 picture |
| `hqdefault` | 480 x 360 | On every video; black bars too |
| `mqdefault` | 320 x 180 | Small, no bars |

To crop the bars from `sddefault` or `hqdefault`, keep the middle 16:9 part, for example with `ffmpeg -i in.jpg -vf "crop=iw:iw*9/16" out.jpg`.

For a readable file name, get the title (free, no key):

```bash
curl -sS -G "https://www.youtube.com/oembed" --data-urlencode "url=https://youtu.be/$VIDEO_ID" --data-urlencode "format=json"
```

## Tell the user

Give the path and the size you got, and the image link if they want to embed it. Look at the picture before you describe it. The thumbnail belongs to the video's owner; mention that when the user plans to publish it.
