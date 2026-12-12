# Title Sequence

Motionboard shot name: Modernist Credit Sequence

Black, paper and orange cards cut on a steady beat: an orange bar and paper bars carry Fieldnote presents, a circle carries a release by the Fieldnote team, a black wedge splits the frame for three names and a pole carries design by. Columns of colour fill the frame, then the Fieldnote title lands and holds still.

- Position in a launch film: Opening
- Slug: title-sequence
- Preview video: https://media.motionboard.app/title-sequence.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/title-sequence/
- Film length: 10.8s, 1920x1080

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `title-sequence`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- Flat shapes slide in and the card cuts on the beat, one credit per card
- A circle wipes in, then a black wedge splits the frame and three names land on three beats
- The credits cut to a row of colour columns and the title lands and holds still

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.8s on a 0.4s beat (150 BPM); cards start at 0, 1.6, 3.2, 5.2, 6.8 and 7.6s. Card A 0–1.6s: orange bar 0–0.5s, three paper bars 0.08–0.72s, Fieldnote 0.3–0.85s, presents 0.42–0.97s. Card B 1.6–3.2s: circle 1.6–2.25s, dot 1.9–2.35s, rule 1.6–2.0s, a release by 1.7–2.2s, the Fieldnote team 1.82–2.37s. Card C 3.2–5.2s: wedge 3.2–3.75s, stripe 3.27–3.82s, dot 3.45–3.9s, with 3.3–3.75s, names at 3.6, 4.0 and 4.4s (0.4s each) with a bar each (0.45s). Card D 5.2–6.8s: pole 5.2–5.7s, bar 5.3–5.8s, design by 5.35–5.8s, Anika Rao 5.45–6.0s, circle 5.65–6.1s. Columns 6.8–7.4s. Title 7.6–10.8s: mark 7.6–8.1s, letters from 7.65s (0.5s each, 0.03s apart), rule 7.95–8.45s, tagline 8.0–8.45s, then still to the end (about 2.3s) |
| Easing | Card shapes, bars, columns and type slides use `expo.out`; the small dots and the mark's circle use back.out(1.8); the wedge and the paper stripe tween clip-path polygons; no linear motion |
| Camera | Locked frame with no camera move. Each card is its own clip, so every cut is a hard cut; a shape starts at the first frame of its card and the type follows 0.1–0.3s later |
| Subject | Card A: orange bar 1920x110px at y=700, paper bars 120, 28 and 28px wide at x=1480, 1640 and 1708, Fieldnote 190px weight 800, presents 100px weight 400 in orange. Card B: orange circle 800px (left 1200, top 380), black dot 170px, black rule 140x16px, a release by 80px weight 500, the Fieldnote team 112px weight 800. Card C: orange card, black wedge polygon(48% 0, 100% 0, 100% 100%, 66% 100%), paper stripe polygon(45% 0, 48% 0, 66% 100%, 63% 100%), three paper bars 100px wide and 520, 760 and 400px high, orange dot 130px, with 72px, names 112px (Maya Okafor, Daniel Reyes, Ines Laurent). Card D: paper pole 200px wide, orange bar 1100x36px at y=715, orange circle 200px, design by 72px, Anika Rao 220px. Columns: eight, 240px wide, alternating orange and black, rising from the bottom and the top. Title: black square mark 200px with an orange circle 76px and a paper bar 140x18px, wordmark Fieldnote 260px weight 800 with -0.04em tracking, orange rule 1070x14px, tagline Write down what you find. at 44px weight 500 |
| Sync | Every card starts on a beat; the three names land on 3.6, 4.0 and 4.4s and each raises its own paper bar in the wedge on the same frame; the columns are full before the cut at 7.6s; the mark, wordmark, rule and tagline are all settled by 8.45s, so the lockup holds still for about 2.3s |
| Style | Ink `#0c0b0a`, paper `#efe9dc`, one accent orange-red `#ff4a1f`; Inter throughout, weights 400–800 with -0.035em tracking on the large lines; flat shapes with no gradients or shadows; a static paper grain at 14% opacity (multiply) over every card |

## Why it works

Every card is its own clip with a hard start on a 0.4s beat, so the cut is the transition and nothing cross-fades. Each card has one shape move that lands first and one line of type that slides up from behind a mask 0.1–0.3s later: a bar sweep, a circle wipe, a diagonal wedge, a pole and a crossing bar, then a row of columns. The four credits are 72–220px, set in one family at two weights, so every line is readable on the frame where it lands. The three names on the wedge card come in on three beats and each one raises a paper bar in the black wedge on the same frame, so the cut rhythm is visible as well as heard. The palette is three flat colours, black ink, paper white and one orange-red, with no gradients or shadows, which is what makes it read as cut paper. The shot ends on a plain colour card before the title lockup, so the lockup lands on a clean frame and holds still for about 2.3s.

## Prompt

> Build a 10.8-second, 1920x1080, 30 fps title sequence called Modernist Credit Sequence, in the style of 1950s–60s modernist film credits: flat cut-paper shapes, hard cuts on a steady beat, bold sans type. The fictional product is Fieldnote, a research notebook app. Use no real film's poster or credits. Palette: ink #0c0b0a, paper #efe9dc, one accent orange-red #ff4a1f, no gradients and no shadows; font Inter only. Use one paused GSAP timeline with no CSS animation, no requestAnimationFrame and no randomness. Make every card its own full-frame clip so the cut is a hard cut. Reveal type by sliding it up from yPercent 112 to 0 inside an overflow-hidden line box, 0.4–0.55s, expo.out; reveal shapes with scaleX or scaleY from an edge, or scale from the centre, 0.4–0.65s, expo.out; small dots use back.out(1.8). Beat is 0.4s, so cards start at 0, 1.6, 3.2, 5.2, 6.8 and 7.6s. Card A (0–1.6s, black): an orange bar 1920x110px at y=700 sweeps in from the left over 0.5s; three paper bars 120, 28 and 28px wide at x=1480, 1640 and 1708 drop from the top (0.5s, 0.07s apart, from 0.08s); Fieldnote at 190px weight 800 slides up at 0.3s and presents at 100px weight 400 in orange at 0.42s. Card B (1.6–3.2s, paper): an orange circle 800px (left 1200, top 380) grows from its centre over 0.65s; a black dot 170px pops at 1.9s; a black rule 140x16px draws at 1.6s; a release by (80px, weight 500) slides up at 1.7s and the Fieldnote team (112px, weight 800) at 1.82s. Card C (3.2–5.2s, orange): a black wedge, clip-path from a closed polygon at the right edge to polygon(48% 0, 100% 0, 100% 100%, 66% 100%), 0.55s from 3.2s, then a paper stripe polygon(45% 0, 48% 0, 66% 100%, 63% 100%) from 3.27s; with at 72px; the names Maya Okafor, Daniel Reyes and Ines Laurent at 112px slide up at 3.6, 4.0 and 4.4s, and each raises a paper bar 100px wide (520, 760 and 400px high) from the bottom of the wedge on the same frame. Card D (5.2–6.8s, black): a paper pole 200px wide drops from the top at 5.2s; an orange bar 1100x36px at y=715 sweeps in at 5.3s; an orange circle 200px pops on the pole at 5.65s; design by (72px, orange) and Anika Rao (220px, weight 800) slide up at 5.35 and 5.45s. Transition (6.8–7.6s): eight columns 240px wide, alternating orange and black, rise from the bottom and the top alternately, 0.35s each, 0.035s apart. Title (7.6–10.8s, paper): a black square mark 200px with an orange circle 76px and a paper bar 140x18px scales in at 7.6s; the wordmark Fieldnote at 260px, weight 800, tracking -0.04em, slides up letter by letter from 7.65s (0.03s apart); an orange rule 1070x14px draws at 7.95s; the tagline Write down what you find. at 44px slides up at 8.0s. Nothing moves after 8.45s. Add a static paper grain at 14% opacity over everything. Render an MP4 with HyperFrames.

## Often confused with

- [One Word per Cut](./one-word-per-cut.md): One Word per Cut sets a single line one word per shot over product screens; Title Sequence cuts flat colour cards on a 0.4s beat, each with its own shape move, and ends on a title lockup.
- [Logo Wordmark Reveal](./logo-wordmark-reveal.md): Mark-to-Wordmark Unfold builds one lockup from a mark; Title Sequence spends 7.6s on credit cards before the lockup, and every card is a hard cut between flat shapes.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/title-sequence/hyperframes.json (318 B)
- https://motionboard.app/source/title-sequence/index.html (14.0 KB)
- https://motionboard.app/source/title-sequence/package.json (303 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "title-sequence/hyperframes.json" "https://motionboard.app/source/title-sequence/hyperframes.json"
curl -fsSL --create-dirs -o "title-sequence/index.html" "https://motionboard.app/source/title-sequence/index.html"
curl -fsSL --create-dirs -o "title-sequence/package.json" "https://motionboard.app/source/title-sequence/package.json"
```

Read `title-sequence/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
