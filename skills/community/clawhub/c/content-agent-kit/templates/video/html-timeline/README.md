# HTML video timeline template

A generic, optional HTML/CSS starting point for a 1280 x 720 video scene. It is not tied to any video renderer. Use it with HyperFrames, any HTML-to-video capture flow, or a screen recorder that records a browser window.

The template has three scenes in one file. Each scene is a full 1280 x 720 frame with a scene number, a claim heading, one supporting line, and a source/caption line. No personal names, remote assets, remote fonts, or libraries are included.

## Pick a scene

Open `index.html` directly to show scene 1. Use the `scene` query parameter to select another frame for deterministic capture:

```text
index.html?scene=1
index.html?scene=2
index.html?scene=3
```

The page sets `data-scene` on the root element. A capture script can load each URL, wait for the page, and record or screenshot the 1280 x 720 stage. Nothing advances on a timer, so frames do not drift between runs.

## Check before recording

```text
node tools/design-lint.mjs templates/video/html-timeline/index.html --strict
node tools/render.mjs templates/video/html-timeline/index.html --check --width 1280 --height 720
node tools/render.mjs templates/video/html-timeline/index.html --out scene-01.png --width 1280 --height 720
```

Replace every `[fill in: ...]` marker, add real sources, and update the template text for the target language. Keep the source line visible or put the same credit in the video description. For licensed assets, record them in the video plan and generate the credit sheet with `tools/video.mjs`.

## HyperFrames or another renderer

This folder is an optional starting point, not a required dependency. If you use HyperFrames or another HTML-to-video tool, point it at `index.html`, keep the 1280 x 720 stage, and pass `?scene=N` per scene or adapt the scene sections into your renderer's timeline. Audio, voiceover, and timing stay outside this HTML file; keep voice recordings and model weights out of the repository.
