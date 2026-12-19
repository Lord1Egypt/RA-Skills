# Running the local compositor

Resolve scripts relative to the installed skill root. Use Python 3.10+, Pillow and a trusted local FFmpeg with H.264/AAC support. Set `VIDEO_FFMPEG` to its full executable path if not on PATH. Set `VIDEO_FONT` to a local font file that covers the script being drawn (and verify the intended licensing). The public build uses explicit environment overrides or system discovery. It does not read a host-specific config file. Keep machine settings outside the package. No runtime download or remote service is required. Pass explicit input files; never scan the entire computer. For other executable locations use absolute script arguments. Keep working files apart from files to distribute.

```text
python scripts/studio.py index --out new-index product-notes.txt capture.mp4 still.png
python scripts/example.py --out new-demo-project
python scripts/studio.py check new-demo-project/project.json --aspect wide
python scripts/studio.py render new-demo-project/project.json --aspect wide --out new-wide-cut
python scripts/studio.py render new-demo-project/project.json --aspect tall --out new-tall-cut
python scripts/voice.py narration.txt --model locally-licensed-voice.onnx --out new-take.wav
```

`example.py` is an executable project example: it actually runs a small SQLite deduplication query, retains the trace and output, and creates an explicitly labelled visual replay, not a filmed user interaction. The sample is intentionally caption-led. Inspect its resulting `project.json` for a complete three-shot mixed-media example. For a plain-text explainer start with the small manifest below. Change the text and claims to describe the source on hand.

```json
{
  "schema": 1, "intent": "explainer", "title": "How a list is cleaned", "description": "A simple illustration of grouping repeated identifiers.", "brand": "DATA NOTES", "audience": "operations staff", "fps": 25, "sound_mode": "caption-led",
  "assets": {"notes": {"file": "product-notes.txt", "usage": "reference-only"}},
  "shots": [{"id": "S01", "kind": "diagram", "title": "Keep one copy per identifier", "seconds": 4, "steps": ["Read", "Group", "Return"], "evidence": [{"asset":"notes", "where":"paragraph 2"}], "cues": [[0,3.92,"Repeated identifiers form one group."]]}]
}
```

- `intent`: `intro`, `scenario`, `explainer`, `demo`. `seconds` align to integer frames at `fps`. `evidence` points to concrete locators, not just filenames. The application verifies asset presence but the producer interprets the cited evidence. A checked manifest is not a certification of truth.
- `assets`: project-relative filenames or explicitly supplied local absolute paths. For visual and voice inputs use `usage: usable` only if permitted for the intended output. Optional `sha256` detects changed inputs. For `demo`, the `input`, `operation` and `result` role shots each refer to visual assets with `origin: capture` or `actual-output` and the same nonempty `sample`. Only use `actual-output` for faithful presentations of real output or an actual trace, with explicit onscreen labels; use `capture` for real images/video captured from the running product. A reconstruction is not UI footage.
- `kind`: `image` and `video` need `asset`; for video, `in` is seconds into the source. Every shot has `title`, `seconds`, and a short `label` where needed. Optional `crop: {"tall":[left,top,right,bottom]}` uses normalized source coordinates. Unspecified assets are fit without stretching. Pre-rotate phone footage when it depends on rotation metadata; the decoder expects display-oriented pixels. Provide a pre-normalized cut for variable frame-rate or nonstandard source timing if frame checks fail.
- `diagram`: two to four labelled steps, progressively highlighted. For a clip-selection or sequence-extraction explanation use `layout: interval`: an animated range is picked from a continuous strip, labelled with the first and last steps. This graphic is illustrative, not measured telemetry. Use a rendered original graphic or video for more specific animation. Do not tell all stories as labelled cards. For `image`/`video`, pick a frame where the decisive change is visible and allow time for it. `cover_shot` selects a zero-based shot for a still cover; inspect cover crop. For a different cover design make an original asset rather than repurposing a cluttered screen.
- `cues`: `[start,end,text]` in seconds local to the shot. No overlapping or overrun; the compiler emits absolute SRT times. Match cues to actual speech with enough time to read. For narration, specify `voice` as the asset ID of one final mixed audio file; provide cues in each shot. The encoder pads brief silence and refuses to cut an overlong voice. For a deliberate silent production declare `sound_mode: caption-led`.
- Optional local voice generation: `voice.py` uses a preinstalled Piper command compatible with `--model` and `--output_file`, plus ONNX/config supplied by the user. It does not choose or license a voice or install a model. Listen before committing the timing. External TTS is not part of the scripts. For an intentionally silent file, avoid terms implying a voice track.
- `wide` and `tall` use 1280×720 and 720×1280 design canvases, not platform requirements. Optional `sizes` defines an even output size per aspect, for example `{"wide":[1920,1080]}`. The output scales the design uniformly and pads to a different ratio. For intentional reframing set per-aspect crops or produce a tailored timeline; padding is not creative adaptation. A valid manifest never guarantees that a published version will match simulated crop/safe areas.
- Keep `index.json` and media previews private. Do not package them as public assets. `render` writes an MP4, SRT, JPEG cover, title/description, contact sheet and technical QC with final hashes. The manifest remains in the editable project, untouched. Save feedback as a revised manifest in the same project or adjust relative paths; render a new cut and compare the result. All exports refuse an existing output directory. Never replace the original to retry a failed run.
