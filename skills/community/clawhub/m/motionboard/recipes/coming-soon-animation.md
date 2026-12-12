# Coming Soon Animation

Motionboard shot name: Coming Soon Card

On black with a faint dot grid, a monospace teaser types NEW KESTREL and COMING 2027, each letter flickering through random glyphs before it settles. After a pause the text glitches once, the Kestrel mark appears above it and the line kestrel.app/waitlist types underneath.

- Position in a launch film: Ending
- Slug: coming-soon-animation
- Preview video: https://media.motionboard.app/coming-soon-card.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/coming-soon-animation/
- Film length: 11s, 1920x1080
- Original reference: Raycast (YouTube, 0:33) https://www.youtube.com/watch?v=Mi173xGb0ZA&t=33s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `coming-soon-card`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A teaser line types itself onto a black screen with a blinking cursor
- The letters flicker through random characters before they settle
- The text glitches once and then the logo appears

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Grid fades in 0–0.7s; cursor starts blinking at 0.3s; NEW KESTREL types 0.9–2.3s; cursor hops to line 2 at 2.55s; COMING 2027 types 2.85–5.09s (the final 7 settles at 5.09s); cursor blinks until 5.8s; 3-frame glitch 5.8–5.9s; mark flickers on 6.1–6.37s and settles by 6.97s; kestrel.app/waitlist types 6.85–7.93s; the small cursor stops at 8.43s and the card holds still to 11s |
| Easing | Typing, flicker, glitch and cursor are frame steps (tl.set on 1/30s boundaries, no easing); the grid fade uses power2.out; the mark scale and the lower chevron drop use expo.out |
| Camera | Locked camera, no push-in or drift. The only movement in the frame is the text itself |
| Subject | Two lines in a monospace stack at 144px, weight 500, uppercase, in 96px cells (1056px wide, left 432px, tops 400px and 560px); a 70x110px block cursor; a 150px mark of two stacked chevrons centred at x 960, top 190px; the line kestrel.app/waitlist at 36px in 24px cells (480px wide, left 720px, top 790px) with an 18x36px cursor; dots of 1.6px radius on a 48px grid |
| Sync | The cursor steps one cell on every key and leads the glyph flicker; the glitch lands 0.7s after the last digit settles; the mark starts 0.2s after the glitch ends and the URL starts typing 0.48s after the mark appears, so each beat has its own moment |
| Style | Background `#050506`, ink `#f4f4f2`, grey `#6c6c78` and `#b4b4be`, one accent amber `#ffb020`; monospace stack JetBrains Mono, SF Mono, Menlo; a faint glow on the big letters and a vignette reaching 55% black at the edges; no grain |

## Why it works

A monospace teaser reads as a message typed live, so the two lines NEW KESTREL and COMING 2027 carry the film for about four seconds and the viewer reads them as they appear. Every key flashes a few wrong glyphs before the real letter settles, and the last digit cycles through seven glyphs before it lands on 7, which puts the weight of the announcement on the date. The block cursor leads the text by one cell and blinks while it waits, so the pauses read as the typist thinking. The glitch lasts only three frames, so it marks a change of state without becoming the subject: after it the mark and the URL arrive and the screen stops moving. Fixed-width cells keep every letter in place while glyphs swap, and a dim dot grid gives the black frame a surface without competing with the text. The picture is white and grey with one accent, amber #ffb020, used for the cursor, the last flicker glyph, the lower chevron and the word waitlist. The final card (mark, two lines, URL) holds still for 2.6s.

## Prompt

> Build an 11-second, 1920x1080, 30 fps dark teaser card called Coming Soon Animation for a fictional product, Kestrel (a desktop launcher). Background #050506, ink #f4f4f2, grey #6c6c78 and #b4b4be, one accent amber #ffb020, a monospace stack (JetBrains Mono, SF Mono, Menlo). Draw every character as its own span inside a fixed cell, 96px wide for the two big lines and 24px wide for the small line, glyph centred in the cell, so spacing never depends on font metrics. Use one paused GSAP timeline and tl.set for every step; no CSS animations, no Math.random (use a seeded mulberry32). Background: a dot grid with 48px spacing and 1.6px dots, masked by a radial gradient so it fades toward the edges, fading in to 26% opacity over 0–0.7s (power2.out); add a vignette reaching 55% black at the edges. Type-in: two uppercase lines at 144px, weight 500, in 96px cells (1056px wide, left 432px): NEW KESTREL at top 400px and COMING 2027 at top 560px. Each key flashes 2–3 seeded random glyphs (from #%&@$*+=/<>01XZ7?!), 2 frames each, grey with the last one amber, then the real letter settles in ink; about 30% of keys also flash a dim stray glyph in the next cell for 2 frames. Line 1 types from 0.9s to 2.3s with gaps of 0.08–0.14s and a 0.24s beat before K. A 70x110px amber block cursor leads the text by one cell and blinks 0.4s on, 0.4s off while idle; it appears at 0.3s and hops to line 2 at 2.55s. Line 2 starts at 2.85s and slows down: the last digits 2, 0, 2 flicker through 3, 3 and 4 glyphs, and the final 7 through 7 glyphs, settling at 5.09s. The cursor blinks until 5.8s and then turns off. Glitch: at 5.8s hide the text for 3 frames and show three copies of both lines, each clipped to a horizontal band (y 380–470, 470–600, 600–730) and shifted sideways: top band −48, +36, 0px, middle band +72, −88, +24px, bottom band −30, +20, −16px. Turn the middle band amber on the second frame and flash the grid to 80% opacity for one frame. Then return to the normal text. Mark: a 150px geometric mark made of two stacked chevrons, white above and amber below, centred at x 960 with its top at 190px. At 6.1s it flickers on in 2-frame steps (on, off, on, off, on, x offsets 10, 0, −6, 0px), then scales from 0.92 to 1 over 0.6s (expo.out) from 6.37s; the amber chevron drops 16px into place over 0.5s (expo.out) from 6.62s. Small line: from 6.85s type kestrel.app/waitlist at 36px, weight 400, in 24px cells (left 720px, top 790px), one decoy glyph per key, gaps of 0.04–0.07s, ink grey #b4b4be with /waitlist in amber. An 18x36px amber cursor blinks from 6.5s and switches off at 8.43s. After 8.43s nothing moves; the card (mark, two lines, URL) holds to 11s. Hide every glyph span in CSS (opacity 0) and reveal it with tl.set, so frame 0 shows only the background. Replace the product name, the year, the URL, the mark and the accent color with your own, and keep each line to 11 characters or fewer so it fits 96px cells. Render with HyperFrames.

## Often confused with

- [Typing Animation (Typewriter Effect)](./typing-animation.md): Rhythmic Typing types one terminal line with a typo, backspaces and a delete-and-retype; Coming Soon Animation types two large teaser lines with glyph flicker, glitches once and ends on a mark and a URL.
- [Logo Wordmark Reveal](./logo-wordmark-reveal.md): Logo Wordmark Reveal ends on a mark that grows into the product name; Coming Soon Animation ends on a teaser date with the mark above it and a waitlist URL below it.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/coming-soon-card/hyperframes.json (318 B)
- https://motionboard.app/source/coming-soon-card/index.html (12.7 KB)
- https://motionboard.app/source/coming-soon-card/package.json (305 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "coming-soon-card/hyperframes.json" "https://motionboard.app/source/coming-soon-card/hyperframes.json"
curl -fsSL --create-dirs -o "coming-soon-card/index.html" "https://motionboard.app/source/coming-soon-card/index.html"
curl -fsSL --create-dirs -o "coming-soon-card/package.json" "https://motionboard.app/source/coming-soon-card/package.json"
```

Read `coming-soon-card/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
