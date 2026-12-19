# Post a video as a Reel, a Short and more

Post one vertical video to Instagram Reels, YouTube Shorts, Facebook Reels, TikTok and other
platforms, each with its own caption and settings.

## How each platform takes the video

- **Instagram Reels:** a single video becomes a Reel (`options.instagram.placement` `reel`, the
  default for one video). `shareToFeed` (default true) also shows it in the feed grid.
- **YouTube Shorts:** YouTube picks the format from the file: a vertical or square video up to 3
  minutes becomes a Short, a horizontal one a regular video. `options.youtube.title` is the title,
  the text is the description, and `options.youtube.madeForKids` (true or false) is required: ask the
  user. With the CLI: `-o youtube.title="..." -o youtube.madeForKids=false`.
- **TikTok:** upload the video through Ampost (`-m ./clip.mp4`): TikTok needs its width, height and
  duration, which an external URL does not carry. `options.tiktok.privacyLevel` is required and must
  be one of the TikTok account's `platformMetadata.privacyLevelOptions` (`ampost accounts list
  --json`), chosen by the user. Show "By posting, you agree to TikTok's Music Usage Confirmation" and
  set `consent` to true only after the user agrees: `-o tiktok.privacyLevel=PUBLIC_TO_EVERYONE
  -o tiktok.consent=true`. Comments, Duet and Stitch stay off unless the user turns them on
  (`disableComment`, `disableDuet`, `disableStitch` set to false). `-o tiktok.inboxDraft=true` sends
  the video to the creator's TikTok inbox to finish in the app instead, with no privacy level or
  consent; a video draft has no caption.
- **Facebook:** `options.facebook.placement` `reel` for a Facebook Reel.
- **Threads, Bluesky, Pinterest and X** take the video as a regular video post.

## Steps

1. **Get the video.** A public https URL or a local file. Without YouTube, the CLI uploads a local
   file itself (`-m ./clip.mp4`).
2. **Pick the accounts.** `ampost accounts list --json`; keep the accounts on the chosen platforms
   whose `health.canPost` is true.
3. **Check the video against the rules.** `GET /api/platforms` gives `media.types`,
   `media.maxVideoSizeBytes`, `media.maxVideoDurationSeconds` and the video entries in
   `media.conversion`. Ampost converts format, size and frame rate itself, but it does not trim or loop
   a video: one outside a duration limit is refused. Tell the user which platforms it does not fit.
4. **Fit the frame.** For a video that is not 9:16, ask how to fit it where a platform needs 9:16:
   `--media-fit pad` (bars, the default), `crop` (fill from the centre) or `none`.
5. **Write per-platform text:** a caption with hashtags for Instagram and TikTok
   (`-o instagram.text="..."`, `-o tiktok.text="..."`), and
   a title plus description for YouTube (`-o youtube.title="..."`; the main text is the description).
6. **Validate.** `ampost post "<caption>" -p instagram,youtube,threads -m ./clip.mp4
   -o youtube.title="..." -o youtube.madeForKids=false --dry-run --json` (the example below as flags).
   Show the errors per platform and `targets[].mediaConversion`, so the user sees what Ampost will change.
7. **Confirm and create** with a new idempotency key: the same command without `--dry-run`, with
   `--idempotency-key <UUID>`.
8. **Follow up.** Video posts stay `processing` while the platform processes them. Check with
   `ampost posts get <id> --json` after a minute or two and report each `publishedUrl`.

## Example

One vertical video as a Reel and a Short:

```sh
ampost post "Three keyboard shortcuts that save me an hour a week #productivity #shortcuts" \
  -p instagram,youtube -m ./shortcuts.mp4 --media-fit pad \
  -o instagram.placement=reel -o instagram.shareToFeed=true \
  -o youtube.title="3 keyboard shortcuts that save an hour a week" -o youtube.madeForKids=false \
  -o youtube.privacyStatus=public --dry-run --json
```

The same as a request body (`POST /api/posts/validate`, or the `posts_validate` arguments):

```json
{
  "targets": [{ "platforms": ["instagram", "youtube"] }],
  "text": "Three keyboard shortcuts that save me an hour a week #productivity #shortcuts",
  "media": [{ "url": "https://example.com/clips/shortcuts.mp4", "type": "video" }],
  "mediaFit": "pad",
  "options": {
    "instagram": { "placement": "reel", "shareToFeed": true },
    "youtube": { "title": "3 keyboard shortcuts that save an hour a week", "madeForKids": false, "privacyStatus": "public" }
  },
  "publishNow": true
}
```

## Edge cases

- **Long horizontal video:** cut a vertical clip first (outside Ampost), or post it to YouTube as a
  regular video.
- **YouTube quota:** uploads share one Google quota; when it runs out the account waits with
  `RATE_LIMITED` until midnight Pacific Time. Ampost retries on its own.
