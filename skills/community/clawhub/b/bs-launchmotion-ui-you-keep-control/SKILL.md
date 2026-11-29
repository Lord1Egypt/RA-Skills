---
name: bs-launchmotion-ui-you-keep-control
description: "Statements land word by word, a glass switch throws its knob from Ask first to Autopilot, and a glowing orb fans out into the jobs it now runs. Rewrite every line, pick a blue, black-and-white, orange or brand-color theme, and render a 11-second MP4 in 1080p or 4K on your own machine."
---

# Autopilot Switch

Statements land word by word, a glass switch throws its knob from Ask first to Autopilot, and a glowing orb fans out into the jobs it now runs. One editable HyperFrames project, 11 s, 1920×1080 canvas, renders at 1080p (default) or 4K, 30 fps, dark scene.

## 1. Start from the user's own material

Before writing any text, collect what the user already has. Their real product always beats a default.

- **Website link.** Open the site first, in a browser tool if you have one (otherwise fetch the HTML). Collect:
  the product name and one-line pitch; three to five features in the site's own words; real numbers
  (users, speed, price) only as stated; the logo (SVG or PNG, else `apple-touch-icon` or the favicon);
  the main brand color (primary buttons, links, logo); and screenshots of the hero and the key product
  sections at 1920 px wide (2x if you can). Save everything in `./brand/` with a short `brand.json`
  (name, pitch, features, numbers, colors, file list). Never invent numbers, customers or quotes.
- **Reference video.** Extract one frame per shot (`ffmpeg -i ref.mp4 -vf "select='gt(scene,0.3)'" -vsync vfr ref-%03d.png`),
  transcribe any speech, and write down what each shot says, how long it holds and which words it uses.
  Match its message, order and pacing. If it shows the user's own product, cut short clips for footage slots.
- **Nothing given.** Ask for the product name and one sentence about it, or keep the defaults.

Then fill the text slots from that material, put the user's logo and screenshots into the picture slots,
and offer the brand color as the theme.

## 2. Theme and font

Ask which look the user wants unless they already said:

- `--theme blue` (default), `--theme mono` (black and white), `--theme orange`, or
- `--accent "#RRGGBB"` for the brand color (for example the one collected from their website).

Backgrounds stay white or clear glass in every theme; the accent only colors buttons, highlighted words,
icons and selection rings. This is a dark scene: it stays black with a fine grid in every theme.
Headlines use Smiley Sans (Deyi Hei) and small interface text uses Inter. `--font inter` keeps Inter
everywhere; `--font path/to/font.woff2` (or .ttf/.otf) uses the user's own headline font.

## 3. Text slots

All visible text is in named slots. Defaults live in `references/defaults.json`; keep each value within its character limit.

| Slot | Default | Max chars |
| --- | --- | --- |
| `intro` | Your agent clears the busywork. | 34 |
| `done-1` | Inbox sorted | 18 |
| `done-2` | Invoices filed | 18 |
| `done-3` | Meetings booked | 18 |
| `claim` | You still make the final call. | 32 | second phrase wrapped in span.blue; breaks after 'make'
| `claim-sub` | Nothing goes out without your rules. | 44 |
| `switch-title` | You choose how much it does. | 32 |
| `mode-1` | Ask first | 10 |
| `mode-2` | Co-pilot | 10 |
| `mode-3` | Autopilot | 10 |
| `headline` | Always your rules. | 24 | last phrase wrapped in span.blue
| `orb-label` | Autopilot on | 16 |
| `task-1` | Reply to routine emails | 26 |
| `task-2` | Book meetings | 26 |
| `task-3` | File receipts | 26 |
| `task-4` | Pay invoices over $500 | 26 |

## 4. Picture slots

This scene has no picture slots: its interface is drawn in HTML, so change it through the text slots.

## 5. Create and render

```bash
node scripts/create.mjs --out ./launch-scene --theme blue --set "intro=Your line here"
npx hyperframes preview ./launch-scene
npx hyperframes render ./launch-scene --output ./launch-scene.mp4 --fps 30 --quality high --resolution 1080p
# 4K: --resolution 4k
```

`--set key=value` can repeat; wrap one phrase in `[[ ]]` to keep the slot's highlight style. `--data content.json` accepts an object of slot values. `node scripts/create.mjs --help` lists every slot.

## Resolution

Before rendering, ask the user whether they want 1080p or 4K. If they do not say, render 1080p. For 4K add
`--resolution 4k` (3840×2160): the scene and its timing stay the same, Chrome renders it at twice the pixel
density, and the render takes longer.

## Style rules

- Never add large color areas: no full-screen color washes, colored panels or tinted backgrounds.
- Cards follow a frosted-glass system: floating controls are glass, large content cards use a thicker
  material, and only the main button is tinted with the accent. Do not add more glass.
- Third-party logos come from the LobeHub icon set in their original colors. Never recolor a logo.
  When the user features their own product, put their logo in the logo slot instead.
- Keep the timeline intact: change words, pictures and the theme, not timings. Keep each value within
  its character limit.

## Check

Inspect the frames at the start, the middle and the final hold. Fix any clipped or wrapping line by shortening the text, and any badly cropped picture by choosing a closer aspect ratio, then render again.

---

## Part of Skillry · LaunchMotion

This skill is a free individual launch-video scene from **LaunchMotion** on [Skillry](https://skillry.dev).

- Looking for the full **LaunchMotion** master library (end-to-end storyboard planning, multi-scene assembly, and beat-synced soundtrack)? Explore [skillry.dev](https://skillry.dev).
- Connect Skillry MCP or browse all 87 free skills: `npx --yes skillry-cli@latest mcp` · [github.com/yihui-dev/skillry-skills](https://github.com/yihui-dev/skillry-skills)
