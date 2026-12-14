---
name: pixmind-image-compress
description: "Compress, resize and convert images with Pixmind. Process a single file, URL or entire folder with web, email, thumbnail and WeChat presets."
metadata: {"openclaw":{"requires":{"env":["PIXMIND_API_KEY"],"bins":["node"]},"primaryEnv":"PIXMIND_API_KEY"}}
---

# Pixmind Image Compression

Confirm the intended files, output format, dimensions and upload scope. Pixmind processes images in the cloud and can charge per image. Explain the batch size and obtain approval for the upload and cost before processing. Avoid including unrelated subdirectories. Never replace the originals.

## Pixmind Builder

Use `pixmind_image_compress`. The native tool uses the credential stored in Settings → Providers → Pixmind. Do not run external scripts or request an API key when the native tool is present.

- Pass `input` for a single path, public URL or data URL. Omit it to use the latest image attachment.
- Pass `directory` instead for a batch. Use `recursive` only for requested subfolders.
- Pass `output` for a destination directory. Choose `preset`, `format`, `quality`, `width` or `height` as needed. Report the actual paths returned by the tool.

## Presets

| Preset | Quality | Format |
| --- | --- | --- |
| web | 75 | WebP |
| wechat | 65 | JPEG |
| email | 55 | JPEG |
| quality | 95 | Original |
| thumbnail | 60 | WebP |

Explicit settings override presets. Use one dimension to preserve the aspect ratio. For icons and diagrams inspect fine edges and transparency. Compare actual sizes before claiming savings.

## External hosts

Use Node.js 22.13+ and PIXMIND_API_KEY configured in the environment. Resolve {baseDir} to the installed directory. Each invocation below uploads the selected image or images. Pick one matching the approved request.

```sh
node "{baseDir}/compress.js" --file photo.png --preset web --width 1200
node "{baseDir}/compress.js" --url "https://example.com/photo.jpg" --quality 80 --format avif
node "{baseDir}/compress.js" --dir photos --recursive --preset thumbnail --output previews
```

Local inputs must be nonempty supported image files up to 20 MiB each. Run --help for supported output formats and flags. Default destination is ~/Downloads/compressed-images/YYYY-MM-DD. Recursive runs preserve relative folders. Existing filenames get numbered suffixes. A failed download or an empty response must not count as a saved image. On partial failure list successes and skipped or failed inputs separately. Do not rerun the entire paid batch.
