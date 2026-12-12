# Lower Third Animation

Motionboard shot name: Name Strap

A founder talks to camera in a studio. A coral bar grows at the bottom left, the name Maya Lindqvist reveals from behind a mask and the title Founder & CEO, Tessel rises under it. The strap leaves, a white topic pill slides in at the bottom right, and the footage dims behind the Tessel lockup.

- Position in a launch film: Opening
- Slug: lower-third-animation
- Preview video: https://media.motionboard.app/name-strap.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/lower-third-animation/
- Film length: 11s, 1920x1080
- Original reference: Claude Fable 5.1 (YouTube, 0:01) https://www.youtube.com/watch?v=ROF2Nv_KjOM&t=1s
- Original reference: Cursor 3 (YouTube, 0:02) https://www.youtube.com/watch?v=UxbULt_hCdA&t=2s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `name-strap`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The name slides out of a mask next to a coral bar, then the job title rises under it
- A caption strap in the bottom corner of an interview, then a second strap for the episode topic
- The name tag leaves the way it came and the footage dims behind the logo

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Gradient fades in 0.3–0.9s; bar grows 0.5–0.85s; name reveals 0.65–1.35s; rule draws 0.95–1.45s; title rises 1.15–1.75s; strap holds readable 1.75–4.1s (2.35s); exit 4.1–4.7s (title 4.1–4.4s, rule 4.15–4.55s, name 4.15–4.65s, bar 4.4–4.7s, gradient 4.3–4.8s); pill slides in 4.75–5.45s, holds to 6.85s (1.4s settled) and slides out 6.85–7.3s; plate dims and blurs 7.0–8.2s; mark 7.55–8.15s, tiles 7.7–8.5s, wordmark 7.8–8.5s, tagline 8.15–8.7s; lockup holds still from 8.7s to the end (2.3s) |
| Easing | Bar, name, title and tagline use power3.out; the rule uses power3.inOut; strap exits use power2.in (title) and power3.in (rule, name, bar); the pill enters with back.out(1.25) and leaves with power3.in; plate dim and blur use power2.inOut; the mark and wordmark use expo.out; the logo tiles use back.out(1.6); the plate push-in and drift are linear (none) |
| Camera | Locked frame over a still photo drawn 2000x1125px at (−40, −22) so drift and blur never show an edge. Linear push-in from scale 1.00 to 1.06 with a drift of x −26px and y −8px over the full 11s, origin (960, 540). Plate filter goes from blur 0 and brightness 1 to blur 14px and brightness 0.45 over 7.0–8.2s |
| Subject | Name strap block at left 150px, top 756px, 128px tall: coral bar 8x128px with 4px corners, text column at x 188px; name Maya Lindqvist at 76px weight 600 with −0.025em tracking on a 72px line, 2px white rule at 88% opacity as wide as the name, title Founder & CEO, Tessel at 38px weight 500 in white at 82%. Topic pill 88px tall with 44px corners, right edge at x 1770px and top at 794px, 22px coral dot and Episode 1 · Why we built Tessel at 36px weight 600 in #15161c. Lockup centred: 140px white mark with a 2x2 grid of 27px tiles (three dark, one coral), wordmark Tessel at 140px weight 700, tagline Design together, ship faster. at 44px |
| Sync | The name starts 0.15s after the bar starts, the rule starts while the name is still revealing (0.95s), and the title starts 0.5s after the name; the pill enters 0.05s after the name strap has fully left; the plate begins to dim at 7.0s while the pill is still leaving and the mark enters 0.55s after the dim begins, so no caption overlaps the lockup |
| Style | Photo plate with a vignette (clear to 58%, 42% black at the edges) and a radial gradient 1300x640px centred at (100, 1080) running from 90% to 0% of `#06080c`; one accent coral `#ff6b4a`; white text on the plate, `#15161c` text on the white pill; Inter throughout; the pill carries a soft shadow of 16px offset and 44px blur at 38% black |

## Why it works

The strap sits in the bottom-left corner, clear of the speaker's face and hands, and a dark gradient behind it gives white text enough contrast on a bright wall. The order of the build tells the eye what to read: the coral bar grows first as a marker, the name reveals from behind a mask that slides with it, a rule draws under the name and the title slides up last, each 0.15–0.5s after the one before. The strap holds about 2.35s fully readable, long enough to read a name and a title and still watch the speaker, then leaves by the same route in reverse so the footage is clean again before the next element. The second strap is a different form: a white pill at the bottom right with a coral dot, carrying a topic where the first carried a person, so the shot shows two styles of lower third. The slight overshoot on the pill gives it weight against the quiet footage. A slow push-in from 1.00 to 1.06 keeps the photo alive under the text. The only accent colour is coral #ff6b4a, and the shot ends with the plate dimmed and blurred behind the Tessel lockup.

## Prompt

> Build an 11-second, 1920x1080, 30 fps film called Lower Third Animation for a fictional product, Tessel (a collaborative design tool). The plate is a photo of a founder talking in a studio; use your own interview footage or photo in its place. Draw it 2000x1125px at left -40px and top -22px inside the 1920x1080 frame so drift and blur never show an edge, with a linear push-in from scale 1.00 to 1.06 and a drift of x -26px, y -8px over all 11s (origin 960px 540px). Add a light vignette (clear to 58%, 42% black at the edges) and a bottom-left radial gradient 1300x640px centred at (100px, 1080px), 90% to 0% of #06080c, fading in 0.3-0.9s. Accent coral #ff6b4a, white text, font Inter. Beat 1 is a name strap, left edge x=150px, block 128px tall at top 756px. A coral bar 8x128px with 4px corners grows upward from its bottom, scaleY 0 to 1 over 0.5-0.85s (power3.out). The name Maya Lindqvist (76px, weight 600, letter-spacing -0.025em, 72px line) starts at x=188px and reveals left to right behind a clip-path mask, inset(-20% 100% -30% 0%) to inset(-20% -5% -30% 0%), while its text slides from x -90px to 0, both over 0.65-1.35s (power3.out). A 2px white rule at 88% opacity, as wide as the name, draws left to right under it over 0.95-1.45s (scaleX 0 to 1, power3.inOut). The title Founder & CEO, Tessel (38px, weight 500, white 82%) rises from 20px and fades in over 1.15-1.75s (power3.out). Hold to 4.1s, then reverse: title down 12px and fading 4.1-4.4s (power2.in), rule scaleX to 0 over 4.15-4.55s, name mask closing with the text sliding back over 4.15-4.65s, bar scaleY to 0 over 4.4-4.7s (power3.in), gradient out 4.3-4.8s. Beat 2 is a topic pill at the bottom right: white, 88px tall, 44px corners, padding 0 42px 0 34px, right edge x=1770px, top 794px, soft shadow, a 22px coral dot and Episode 1 · Why we built Tessel (36px, weight 600, #15161c). It slides in from 820px to the right over 4.75-5.45s (back.out(1.25), slight overshoot), holds to 6.85s, slides out over 6.85-7.3s (power3.in). Then the plate goes dark and soft: CSS filter blur 0 to 14px and brightness 1 to 0.45 over 7.0-8.2s (power2.inOut), plus a centred radial shade at 42% black fading in 7.3-8.3s. Lockup centred: a 140px white rounded mark with a 2x2 grid of 27px tiles (three #15161c, one coral) pops in at 7.55s (scale 0.7 to 1, expo.out, 0.6s) and the tiles scale 0.3 to 1 from 7.7s, 0.1s apart (back.out(1.6), 0.5s); the wordmark Tessel (140px, weight 700, letter-spacing -0.045em) rises 36px over 7.8-8.5s (expo.out); the tagline Design together, ship faster. (44px, weight 500) rises 18px over 8.15-8.7s (power3.out). Nothing moves on the lockup after 8.7s. Hide every element in CSS (opacity 0, clip-path for the name), set each baseline once with tl.set, and drive everything from one paused GSAP 3.14.2 timeline.

## Often confused with

- [Typing Animation (Typewriter Effect)](./typing-animation.md): Typing Animation writes monospace text one character at a time with a cursor; Lower Third Animation reveals a name with a sliding mask over live footage and adds a bar, a rule and a title line.
- [Title Sequence](./title-sequence.md): Title Sequence carries names on full-frame colour cards; Lower Third Animation keeps the footage on screen and puts the name and the topic in the bottom corners.

## Source files

Runnable HyperFrames project, 4 files.

- https://motionboard.app/source/name-strap/assets/founder.jpg (189.4 KB)
- https://motionboard.app/source/name-strap/hyperframes.json (318 B)
- https://motionboard.app/source/name-strap/index.html (10.2 KB)
- https://motionboard.app/source/name-strap/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "name-strap/assets/founder.jpg" "https://motionboard.app/source/name-strap/assets/founder.jpg"
curl -fsSL --create-dirs -o "name-strap/hyperframes.json" "https://motionboard.app/source/name-strap/hyperframes.json"
curl -fsSL --create-dirs -o "name-strap/index.html" "https://motionboard.app/source/name-strap/index.html"
curl -fsSL --create-dirs -o "name-strap/package.json" "https://motionboard.app/source/name-strap/package.json"
```

Read `name-strap/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
