---
name: clip-media
description: Download requested public media to a local folder using a verified yt-dlp executable. Public hosting requires approval of the exact saved clip and destination.
version: 0.3.6
metadata:
  openclaw:
    requires:
      bins: [node]
    envVars:
      - name: CLIP_MEDIA_YTDLP
        required: false
        description: Absolute path to the trusted yt-dlp executable, required for downloads and inspection.
      - name: CLIP_MEDIA_YTDLP_SHA256
        required: false
        description: Expected SHA-256 of the downloader.
---

# Clip Media

Use Node.js 22 or later. The operator supplies `CLIP_MEDIA_YTDLP`, an absolute path to a trusted standalone yt-dlp executable, and `CLIP_MEDIA_YTDLP_SHA256`, its verified lowercase SHA-256. The downloader ignores user configuration and plugins. Use only requested public URLs; sites requiring browser credentials are unsupported. The external downloader makes its own network requests, so use network-isolated execution if it must not reach internal services.

```bash
node {baseDir}/extract.js "https://example.com/media"
node {baseDir}/extract.js --list-sites
node {baseDir}/extract.js --list-types "https://example.com/media"
```

`--title`, `--info`, and `--test` inspect or preview a URL. The normal download saves under `~/.openclaw/clip-media` or `--output-dir=<directory>`. Filenames are locally generated. Use a private output directory and only share attachments at the user's request.

If the user confirms a specific file and public host, run a separate operation:

```bash
node {baseDir}/extract.js --upload-file=/absolute/path/to/clip-example/media.mp4 --cloud=tmpfiles --confirm-upload
```

The only other provider is `--cloud=transfer` (`transfer.sh`). Pass the same `--output-dir` used for downloading. Uploads never switch providers and are limited to 50 MiB. Anyone with the resulting link may be able to access the file. Version 0.3.6 removes automatic uploads and browser cookie access.
