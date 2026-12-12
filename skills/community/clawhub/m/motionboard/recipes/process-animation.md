# Process Animation

Motionboard shot name: Step Ring

A large ring has four labels at its quarter points: Draft, Segment, Send and Measure. A dot with a short trail travels from step to step, and at each stop a card pops out: a draft email, an audience filter, a scheduled send, an open rate. After the last card the ring closes in the accent colour, then the Relay lockup.

- Position in a launch film: Transitions
- Slug: process-animation
- Preview video: https://media.motionboard.app/process-ring.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/process-animation/
- Film length: 11s, 1920x1080
- Original reference: Webflow Campaigns (YouTube, 0:11) https://www.youtube.com/watch?v=MWbSTVGM-Ws&t=11s
- Original reference: Webflow Campaigns (YouTube, 1:12) https://www.youtube.com/watch?v=MWbSTVGM-Ws&t=72s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `process-ring`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A dot travels a ring from step to step and a card pops out at each stop
- The ring closes in one colour after the last step
- Draft, segment, send, measure as four stops on a loop

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Ring draws on and labels fade in 0–0.45s; the dot lands on Draft at 0.3s, Segment 2.2s, Send 4.1s, Measure 6.0s; each card pops 0.1s before the dot lands and holds 1.45s from landing; legs 1.75–2.2s, 3.65–4.1s, 5.55–6.0s and 7.45–7.9s (0.45s each); every card collapses over 0.24s, starting 0.25s into the next leg; draft body types in 0.5–1.04s; Segment count 2.4–3.15s; Send button pressed 4.72s; Measure count 6.1–6.9s with bars from 6.2s; ring completes 7.6–8.0s; ring group clears 8.1–8.4s; lockup 8.4–8.8s and held 2.2s to the end |
| Easing | Legs and the ring completion ease in and out with a quad curve (2p² then 1−(2−2p)²/2, GSAP power1.inOut shape); card pop `expo.out` 0.42s with a 0.16s power1.out fade; collapse power2.in; card content power2.out; ring draw-on and the Segment count power2.out; open-rate count and ripples power3.out; bars back.out(1.5); button press power2.out then back.out(3); lockup expo.out |
| Camera | Locked frame, no camera move. The whole ring group scales 1 to 1.03 at 7.9s (0.25s, power2.out), then to 0.96 while fading out over 8.1–8.4s (power2.in) |
| Subject | Ring 640px across, centred at (960, 540), 4px stroke #cdd1dd; the travelled arc is a 6px line in the accent at 40%, and the completed ring is the accent, growing from 6px to 10px. Four 14px nodes at 12, 3, 6 and 9 o'clock (white with a grey outline) fill with the accent and a 5px white centre when the dot lands. The dot is 19px with a 7.5px white core and a 26px accent glow; its trail is 32 segments from 3px to 14px wide, rising from 0 to full opacity; a 4px ripple ring grows from 16px to 70px over 0.7s while fading from 50%. Labels 56px weight 700 with 30px numbers 01–04: Draft above the ring, Segment right of its node at x 1332, Send below, Measure left of its node. Cards are 480px wide, 26px radius, white with a 1px #e3e6ee border and a soft shadow: Draft top right (1330, 70), Segment bottom right (1330, 610), Send bottom left (110, 610), Measure top left (110, 70), each scaling from 0.6 at the corner nearest the ring. Draft: subject 34px, two 26px body lines, a 64px Shop the drop button. Segment: six 26px filter chips and a 76px count from 12,480 down to 8,420. Send: date and time fields and a 70px button that flips to a green Scheduled. Measure: 48.2% at 116px, a +6.1 pts chip and nine 34px bars |
| Sync | The dot landing, the label lighting and the ripple share a frame at 0.3s, 2.2s, 4.1s and 6.0s (the label colour starts 0.05s early); the card pops 0.1s before the landing so it is rising as the dot settles; the Send button flips from Schedule send to Scheduled at 4.76s, on the press; the ring turns solid over 7.6–8.0s while the dot closes the loop at 7.9s, and the four labels turn the accent in order from 7.9s (0.05s apart) |
| Style | Light paper `#eceef1` lifting to `#f7f8fa` at the centre; one accent `#5a4df4`, ink `#14151c`, green `#159a5b` only for the saved, live and scheduled states; Inter weights 500–800 with tabular numbers; a static grain at 5% opacity and a 7% vignette; no camera, no 3D |

## Why it works

The ring gives the film one fixed route, so the viewer always knows where the story is: one dot, four stops, a clockwise order. Each step label sits outside its stop and lights up when the dot lands, and the card that pops out sits in the next clockwise corner, so the four cards fill the four quadrants without touching the ring or each other. A card carries one idea in real content: a draft email, an audience built from filter chips, a scheduled send, an open rate. The dot's short comet trail is the arc between the dot and the position it held 0.12s earlier, so it stretches in the middle of a leg and is gone on arrival, which shows the easing with no extra motion. Every card collapses as the dot leaves, so only one UI is on screen at a time. The recap is the payoff: the ring closes in the accent colour #5a4df4 and all four labels turn the same colour before the lockup.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Step Ring for a fictional product, Relay (an email campaign tool). Background paper #eceef1 with a soft radial lift to #f7f8fa at the centre, ink #14151c, one accent #5a4df4, green #159a5b only for saved, live and scheduled states, font Inter. Draw a canvas 2D ring 640px across centred at (960, 540) with a 4px #cdd1dd stroke. Four white 14px nodes with a grey outline sit at 12, 3, 6 and 9 o'clock, each with a 56px weight-700 label next to it and a 30px number: 01 Draft above the ring, 02 Segment right of its node, 03 Send below, 04 Measure left of its node. Labels start grey #a7acbb and turn ink when the dot lands. Redraw the canvas from the timeline time every frame: the dot angle follows a quad ease-in-out over each 90 degree leg, the trail is 32 segments of the arc between the dot and its angle 0.12s earlier (3px to 14px wide, opacity rising 0 to 1), the travelled arc is a 6px accent line at 40% and the dot is a 19px accent disc with a 7.5px white core and a 26px glow. At each landing a 4px accent ripple grows from 16px to 70px over 0.7s while fading from 50% and the node fills with the accent and a 5px white centre. Timeline: the ring draws on and the labels fade up 0–0.45s; the dot lands on step 1 at 0.3s, step 2 at 2.2s, step 3 at 4.1s and step 4 at 6.0s; each leg takes 0.45s (1.75–2.2, 3.65–4.1, 5.55–6.0, 7.45–7.9 back to the top). Each step has a 480px-wide white card, 26px radius, 1px #e3e6ee border and a soft shadow, placed in the next clockwise corner so none touches the ring: step 1 top right at (1330, 70), step 2 bottom right (1330, 610), step 3 bottom left (110, 610), step 4 top left (110, 70). A card pops 0.1s before the dot lands (scale 0.6 to 1 over 0.42s with expo.out from the corner nearest the ring, opacity 0.16s), its rows rise 12px with a 0.045s stagger, and it collapses to scale 0.6 over 0.24s (power2.in) 0.25s into the next leg. Card 1 is a draft email: header with Saved chip, To Spring list · 12.4k, subject Spring drop is live at 34px, two body lines at 26px that type in with a clip from 0.5s, a 64px Shop the drop button. Card 2 is an audience: six 26px filter chips (Opened 30d, US only, Bought 2+ times, Mobile, Not unsubscribed, + Add) and a 76px count that falls from 12,480 to 8,420 over 2.4–3.15s. Card 3 is a schedule: Tue, Apr 14 and 9:00 AM fields and a 70px Schedule send button pressed at 4.72s (scale 0.95 then back.out) that flips to a green Scheduled. Card 4 is results: 48.2% at 116px counting up over 6.1–6.9s, a +6.1 pts chip and nine 34px bars growing from 6.2s. Recap: from 7.6 to 8.0s the whole ring turns solid accent and grows from 6px to 10px, every node fills, the four labels turn accent in order from 7.9s (0.05s apart) and the ring group scales to 1.03. Clear the group over 8.1–8.4s (scale 0.96 and fade), then the lockup rises 22px over 0.4s with expo.out from 8.4s: a 150px ring mark that draws its stroke with a dot at the top, the word Relay at 148px weight 700 and the tagline Email campaigns, start to finish. at 46px. Hold it still until 11s (2.2s). Add a static 5% grain and a 7% vignette. Use no CSS transforms on elements GSAP animates and no random values; one paused GSAP timeline drives everything.

## Often confused with

- [Focus Hop](./focus-hop.md): Focus Hop moves a highlight block cell by cell over one grid with the cursor; here a dot travels a fixed ring between four labelled steps and a different card opens at each one.
- [Match Cut Transition](./match-cut-transition.md): Match Cut Transition swaps one object for another at the same anchor so the gaze stays put; here the dot moves around the frame and each step brings its own card in a new corner.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/process-ring/hyperframes.json (318 B)
- https://motionboard.app/source/process-ring/index.html (21.1 KB)
- https://motionboard.app/source/process-ring/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "process-ring/hyperframes.json" "https://motionboard.app/source/process-ring/hyperframes.json"
curl -fsSL --create-dirs -o "process-ring/index.html" "https://motionboard.app/source/process-ring/index.html"
curl -fsSL --create-dirs -o "process-ring/package.json" "https://motionboard.app/source/process-ring/package.json"
```

Read `process-ring/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
