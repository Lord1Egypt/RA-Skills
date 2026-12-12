# Observation, OCR, Media, SMS, and Reports

Read this reference when using Set-of-Mark screenshot overlays, local OCR, file exports, screen recording, SMS reads, or offline inspection artifacts.

## Set-of-Mark screenshots (`--som`)

```bash
harmony-pilot screenshot --device harmony-01 --out .state/screen.png --som --max-width 720 --json
```

- `--som` requires the optional `vision` extra (`harmony-pilot[vision]`) and returns the annotated image alongside its matching compact snapshot.
- When the layout changes during capture, the command returns `layout_changed`. Capture again before acting on any mark.

## Local OCR

```bash
harmony-pilot ocr --backend auto --max-width 1280 --json
```

- Requires an installed local OCR extra (`vision-macos` on macOS or `vision-rapidocr`). `auto` selects macOS Vision first when available, falling back to RapidOCR.
- Returned bounds use resized-image pixels, accompanied by original image dimensions and x/y scale factors.
- Treat sensitive image or OCR observations as requiring human takeover. Keep all images and recognized text local.

## Files and screen recording

- `files.query`, `files.export`, `record.start`, `record.status`, and `record.stop` are internal `local_only` plugins declared with `side_effect=readonly`, indicating device reads that still create host-side files or recording sessions.
- Require explicit user authorization before exporting files or starting screen recordings, and invoke them with their declared action parameters (`plugins describe <id> --json`).
- Recording sessions can run concurrently with business actions without holding the device lock across the whole session.
- When stopping a recording is interrupted or times out, the session stays active. Inspect it with `record.status` (or `record status`) and issue another stop call to recover and finalize the MP4.

## System SMS reading

- `sms.open` and `sms.read` require explicit user authorization and handle private content.
- Direct SMS bodies stay inside `ActionOutcome.data` (returned by local CLI and explicitly authorized private MCP entry points via `to_dict(include_data=True)`). Never copy SMS bodies into summaries, metrics, logs, ledgers, or remote reports.
- Bridge rejects `private_content` plugins outright, including child calls.
- Verification-code entry forms and other authentication challenges require human takeover.

## Local visual inspection and reports

- `harmony-pilot inspect --out PRIVATE.html` generates a local visual inspection artifact.
- `harmony-pilot ledger report` and `harmony-pilot report --input RESULT.json` emit execution reports.
- Keep all generated HTML, JSON, image, and media artifacts private inside local ignored directories such as `.state/`.
