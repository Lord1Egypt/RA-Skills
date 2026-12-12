# Workflow Animation

Motionboard shot name: Node Pipeline

A thin line draws across a pale blue frame. A prompt pill types Rain on a tin roof, distant thunder, a coral pulse runs to a dark Echo v3 card, the Generate button presses, a second pulse reaches an output card whose waveform rises, and two more output cards branch off it before the Echo lockup.

- Position in a launch film: Transitions
- Slug: workflow-animation
- Preview video: https://media.motionboard.app/node-pipeline.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/workflow-animation/
- Film length: 11s, 1920x1080
- Original reference: ElevenLabs SFX v3 (YouTube, 0:27) https://www.youtube.com/watch?v=O4662zuKj2A&t=27s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `node-pipeline`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A line runs across the screen and a prompt, a generator and an output sit on it one by one
- A glowing dot carries the prompt along the line into the generator and out to the result
- The result card branches into more outputs like a node graph

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Line draws 0–3.0s; prompt pill appears 0.05s; prompt types 1.0–2.3s; generator card appears 1.42s; Loop toggle flips 2.1s; output card appears 1.86s; pulse 1 from prompt to generator 2.5–3.15s; Generate pressed 3.4s, label Generating… until 4.6s; pulse 2 from generator to output 3.8–4.45s; output wakes 4.45s (bars rise 4.45–5.0s, time 4.8s, playhead sweep from 5.05s); branch connectors draw at 5.15s and 5.4s, branch cards scale in 5.43s and 5.68s; row holds to 7.6s and fades 7.6–8.15s; lockup rises 8.2s, settled by 8.7s and holds to the end |
| Easing | Line draw power1.inOut; node and card pop-ins expo.out; both pulses power2.inOut, with the dot fading out on power1.in; button press power2.out then back.out(3); waveform bars back.out(1.4) with 0.025s stagger; connectors power2.inOut; branch cards expo.out; row fade-out power2.in; lockup expo.out and mark back.out(2); typing and the background drift are driven by time (typing linear with a slight wobble, drift sine.out) |
| Camera | Locked camera, no zoom or pan. The background layer (2080x1200px) drifts 40px left and 18px up over the 11s, sine.out. The whole row scales to 0.97 as it fades out at 7.6–8.15s |
| Subject | Grey line 3px at y 540 across the full width; prompt pill 560x160px at x 70–630 with 44px text in two lines; generator card 440x320px at x 720–1160 with a 38px title, a Loop toggle (72x40px) and a coral Generate button 372x84px with a 36px label; output card 530x150px at x 1250–1780 with a 100px thumbnail, a 60px play button, 20 waveform bars 6px wide and a 30px time; two branch cards of the same size at x 1310–1840, centred at y 290 and 790, on elbow connectors 3px wide with a 22px corner; pulse dot 38px with a 16px white core; lockup mark 150px, wordmark Echo 148px, tagline 46px |
| Sync | The first pulse leaves 0.2s after the last letter is typed (2.3s to 2.5s); the button presses 0.25s after the pulse lands (3.15s to 3.4s); the second pulse leaves 0.4s after the press; the output bars and thumbnail change on the same frame the second pulse arrives (4.45s); branch cards follow their connectors by 0.28s and the two branches are 0.25s apart; the row clears before the lockup starts, with 0.05s between the end of the fade and the first lockup frame |
| Style | Pale blue-cream background (`#e8edf6` with light blue and cream blobs) and a 7% vignette; one accent coral `#ff5b3a`; ink `#14161d`, dark cards `#17181f` with a 1px border and a large soft shadow, line grey `#9ba3b6`; Inter throughout, weights 500–700; no grain |

## Why it works

A pipeline reads left to right, so the film puts it on one straight line and lets the line carry the story. The line draws across the frame and each node appears as the line reaches it, so the viewer sees the chain being built before anything runs. The three nodes look different on purpose: a white prompt pill for the input, a dark card with a button for the step that does the work, and a dark output card with a waveform for the result. A bright dot carries the cause from one node to the next. The first pulse leaves the prompt as soon as the last letter is typed, the button presses on the next beat, and the second pulse carries the result to the output card, so each step has a visible cause. The output card waits flat and dim until the pulse lands, and then its bars rise and its thumbnail lights on the same frames. The last beat shows the point of a generator: two more output cards branch off node 3 on short elbow connectors, 0.25s apart, so one prompt gives several results. Every node stays on screen for at least 1.4s fully drawn before the row clears. The film has one accent colour, coral #ff5b3a, on a pale blue-cream background, which keeps the dark cards the heaviest objects in the frame. The ring version, Process Animation, goes around four steps; this film is a straight row where the dot moves only between neighbouring nodes.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Node Pipeline for a fictional product, Echo (an AI sound effects generator). Background: a pale blue-cream, a #e8edf6 base with soft radial blobs of light blue (rgb 190,208,240) at the top left and bottom right and cream (rgb 248,236,204) at the top and lower left, on a 2080x1200px layer that drifts 40px left and 18px up over the whole film (sine.out), plus a 7% vignette and no grain. One accent colour, coral #ff5b3a; ink #14161d; dark cards #17181f; line grey #9ba3b6; font Inter. A 3px grey line crosses the full width at y 540. It draws left to right from a 6% stub over 0–3.0s (power1.inOut, scaleX with a left origin). Three nodes sit on it, each with small white port circles (20px, 2px grey border) on its left and right edges. Node 1 is a white pill 560x160px at x 70–630 with a soft shadow; it fades in and scales 0.88→1 at 0.05s (expo.out, 0.5s). The prompt types in over 1.0–2.3s at 44px as two lines, Rain on a tin roof, then distant thunder, with a coral caret that blinks when idle (compute the character count and the caret from the timeline time in an onUpdate). Node 2 is a dark card 440x320px at x 720–1160 that appears at 1.42s: a small mark and the title Echo v3 at 38px, a Loop row with a toggle that flips to coral at 2.1s, and a coral Generate button 372x84px with a 36px label. Node 3 is a dark output card 530x150px at x 1250–1780 that appears at 1.86s: a 100px thumbnail drawn with gradients and dimmed, a 60px play button, 20 waveform bars (6px wide, seeded heights, flat at 7% height) and a 0:08 time. Pulse 1 runs 2.5–3.15s: a 38px coral dot with a white core travels along the line from node 1 to node 2 (90px, power2.inOut) while a coral segment grows behind it; the ports turn coral and a ring ripples at the arrival. At 3.4s the button presses (scale 0.94 in 0.08s, then back.out(3) over 0.3s) and its label becomes Generating… until 4.6s. Pulse 2 runs 3.8–4.45s from node 2 to node 3 the same way. At 4.45s the output thumbnail lights, the bars rise (0.5s, back.out(1.4), stagger 0.025), the time appears at 4.8s, and from 5.05s the play button and the bars turn coral one after another like a playhead. Then two more output cards of the same size branch off node 3, one up and one down. For each, an elbow connector (3px, rounded 22px corner, vertical at x 1280) draws in 0.34s at 5.15s and 5.4s, and the card scales 0.8→1 from its left edge 0.28s later (expo.out, 0.45s) at x 1310–1840, centred at y 290 and 790, with its own gradient thumbnail and rising bars. Hold everything until 7.6s, then fade the whole row out with a 0.97 scale over 0.55s (power2.in). The lockup starts at 8.2s: a 150px mark (a coral dot of radius 20 inside two dark rings of radius 44 and 67), the wordmark Echo at 148px and the tagline One prompt, every sound. at 46px, rising 22px with expo.out, settled by 8.7s and still until 11s. Drive every change from one paused GSAP timeline with a linear proxy tween that calls render(t); put hidden states in CSS, use no CSS animations and seed the waveforms with mulberry32.

## Often confused with

- [Process Animation](./process-animation.md): Process Animation goes around a ring of four labelled steps with a dot that circles back to the start; Workflow Animation is one straight line where a dot moves between neighbouring nodes from input to output, and the output branches into more outputs.
- [Branching Growth](./branching-growth.md): Branching Growth splits a single dot into a network of many nodes that fills the frame; Workflow Animation keeps three real UI nodes on one line, shows a prompt being typed and a button pressed, and branches only once at the end.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/node-pipeline/hyperframes.json (318 B)
- https://motionboard.app/source/node-pipeline/index.html (19.4 KB)
- https://motionboard.app/source/node-pipeline/package.json (302 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "node-pipeline/hyperframes.json" "https://motionboard.app/source/node-pipeline/hyperframes.json"
curl -fsSL --create-dirs -o "node-pipeline/index.html" "https://motionboard.app/source/node-pipeline/index.html"
curl -fsSL --create-dirs -o "node-pipeline/package.json" "https://motionboard.app/source/node-pipeline/package.json"
```

Read `node-pipeline/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
