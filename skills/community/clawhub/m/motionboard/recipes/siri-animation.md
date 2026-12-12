# Siri Animation

Motionboard shot name: Assistant Glow

A dark device screen shows a dimmed calendar. A small glowing orb pulses as if listening, stretches into a wide capsule with a rotating rainbow edge, types Move my 3pm with Dana to tomorrow, and grows into an answer card reading Done. Moved to Thu 3:00 PM before the Iris lockup.

- Position in a launch film: Product reveal
- Slug: siri-animation
- Preview video: https://media.motionboard.app/siri-glow.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/siri-animation/
- Film length: 11s, 1920x1080
- Original reference: Apple iPad mini (YouTube, 0:27) https://www.youtube.com/watch?v=3pQYJ_Um7YI&t=27s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `siri-glow`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A glowing orb stretches into a long pill with a rainbow edge and starts typing
- The voice assistant listens, then the request appears inside a pill and turns into an answer card
- A rainbow light runs around the edge of the pill and then around the whole screen

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Device rises 0–0.7s and the screen dims 0.4–1.2s; orb appears 0.3–0.85s; listening pulses 0.9–1.9s with ripple rings at 0.95s and 1.45s; orb morphs into the capsule 2.0–2.7s (0.7s); request types in 2.75–about 4.0s (33 characters) and holds to 5.5s; capsule grows into the answer card 5.5–6.2s (0.7s); headline appears 6.0s, calendar row 6.2s, check badge 6.5s; screen-edge glow traces the display 5.5–7.3s; scene fades out 8.0–8.3s; lockup settles 8.25–8.75s and holds to the end (2.25s) |
| Easing | Orb entrance back.out(1.7); listening pulses sine.inOut; ripple rings power2.out; morph and card growth power3.inOut; swirl fade power2.in; headline, row and lockup expo.out; check badge back.out(2.4); screen-edge trace power1.inOut; rainbow rotation, orb swirl and the bottom glow scroll are linear (none) |
| Camera | Locked framing with a slow push, scale 1→1.04 over 0–8s (power1.inOut); the whole stage fades out 8.0–8.3s (power2.in) before the lockup |
| Subject | Device 1620x960px (66px corner radius) with a 1560x900px screen (40px radius) showing a week calendar, Mon–Fri, 9 AM–5 PM, 15 events, under a 62% dark scrim. Orb 170px with seven blurred colour blobs in two counter-rotating layers (+1500° and −1100° over 2.8s), a dark edge gradient, a 34% white highlight and a blurred streak. Capsule 1100x150px (75px radius) with a 4px rainbow ring, a 30px-blur halo and a 70px blurred glow strip along the bottom edge; request at 52px, weight 500, with a white 4px caret. Answer card 1100x420px (56px radius): headline Done. Moved to Thu 3:00 PM at 68px, weight 650, and a 980x200px row with a 128x134px date tile, Q1 planning with Dana (40px), Thu, Dec 3 · 3:00 – 4:00 PM (32px), Moved from Wed 3:00 PM (28px) and a 72px check badge |
| Sync | The orb pulse and its halo rise and fall together at 0.9s, 1.25s and 1.6s; the swirl fades while the capsule is still widening (2.0–2.55s), so the colour stretches into the border; the bottom glow brightens while characters arrive; the request lifts away as the card starts to grow (5.5–5.8s); the headline starts 0.2s before the card reaches full height, the row follows 0.2s later and the check badge pops 0.3s after the row; the screen-edge glow starts with the card growth at 5.5s |
| Style | Background `#09090b` with soft violet, pink and blue light blobs; one rainbow of `#ff3d8b`, `#ff8a3d`, `#9a5cff`, `#3d8bff` and `#35d0ff` turning once every 5s; dark glass capsule `#0b0b10` to `#11111a`; Inter throughout, request weight 500, headline 650, wordmark 700; vignette reaching 50% at the edges, no film grain |

## Why it works

The orb, the capsule and the answer card are one element whose width, height and corner radius are tweened, so the viewer sees one object change shape, with no swap between three objects. The small orb pulses twice with two ripple rings, which reads as an assistant waiting for a voice, and the morph at 2.0s is the first large change, so it is easy to see in a contact sheet. All the colour sits on the edge: a conic rainbow rotates behind a 4px opaque ring with a blurred copy behind it, so the glow stays saturated and never blows out to white. The capsule interior stays dark, so the white 52px request is the brightest thing on screen. The request types in for about 1.3s and holds about 1.5s before the capsule grows, so the question is readable before the answer arrives. The answer comes in two steps, the headline and then a calendar row with the new time, and the screen-edge glow traces the display once while the card grows. A dimmed calendar behind the assistant gives the screen a real task. Five colours (pink, orange, violet, blue, cyan) are the only colour in the film.

## Prompt

> Build an 11-second, 1920x1080, 30 fps dark product film called Siri Animation for a fictional product, Iris (an on-device voice assistant). Use invented names only and no Apple marks. Background #09090b, font Inter, palette pink #ff3d8b, orange #ff8a3d, violet #9a5cff, blue #3d8bff, cyan #35d0ff. Use one paused GSAP timeline and derive all state from it: no CSS animations, no requestAnimationFrame, no Math.random (use a seeded generator for the typing jitter).
>
> Scene: a 1620x960px device (66px radius, near-black, 1.5px hairline) with a 1560x900px screen (40px radius) showing a dimmed week calendar, Mon 30 to Fri 4, 9 AM to 5 PM in 80px rows, 15 events in violet, blue, pink and orange, with a Wed 3:00–4:00 PM event Q1 planning · Dana and Thursday 3–4 PM free. A dark scrim fades in to 62% over 0.4–1.2s.
>
> The assistant is one element centred at x=960 with its top at y=315. It has a blurred halo (filter blur 30px) behind a cap with overflow hidden that holds a 1500px conic-gradient rainbow square rotating 792° over the film (linear), and on top of that an inset-4px dark capsule. Halo and cap share width, height and radius. Orb state: 170x170px, radius 85, with two counter-rotating layers of radial-gradient colour blobs (+1500° and −1100° over 0.3–3.1s), an edge-darkening gradient, a 34% white highlight and a blurred streak; the rainbow ring at 50% opacity. The orb enters 0.3–0.85s (scale 0.5→1, back.out(1.7)). Listening 0.9–1.9s: scale 1.14, 1, 1.1 in 0.35s sine.inOut steps with halo opacity 0.95, 0.5, 0.9; two ripple rings (170px, 2px violet border) scale 1→2.5 and fade over 0.95s at 0.95s and 1.45s; a Listening… label at 30px fades out at 1.95s. Morph 2.0–2.7s with power3.inOut: width 170→1100, height 170→150, radius 85→75 (inner 81→71); the swirl fades with scaleX 2.6 over 0.55s, the ring goes to full opacity, the halo to 0.78, and a 70px blurred rainbow strip (opacity 0.5) along the bottom edge scrolls linearly. Request: the 33 characters of Move my 3pm with Dana to tomorrow type in from 2.75s to about 4.0s at 52px, weight 500, with a white 4px caret, and hold until 5.5s. Answer 5.5–6.2s: height 150→420, radius →56, the request fades and lifts 14px over 0.3s, the halo drops to 0.55. The headline Done. Moved to Thu 3:00 PM (68px, weight 650) rises in at 6.0s (expo.out, 0.55s); a 980x200px calendar row follows at 6.2s with a THU 3 date tile, Q1 planning with Dana (40px), Thu, Dec 3 · 3:00 – 4:00 PM (32px) and Moved from Wed 3:00 PM (28px); a 72px violet-to-pink check badge pops at 6.5s (back.out(2.4)). From 5.5s to 7.3s a rainbow arc traces the screen edge once: an 8px ring outside the screen plus a 26px-blur copy, rotated 360° over 1.7s with power1.inOut. Camera: scale 1→1.04 over 0–8s; everything fades out 8.0–8.3s. Lockup 8.25–8.75s (expo.out): a 156px mark (rainbow ring with a dark pupil), Iris at 176px weight 700 and the tagline Say it. It's done. at 44px, held still to 11s. Add a vignette reaching 50% and no film grain. Render an MP4 with HyperFrames or port the timeline to a web page.

## Often confused with

- [Shimmer Text Effect](./shimmer-text-effect.md): Shimmer Text Effect shows an AI chat reply with a light band sweeping through a status line; Siri Animation changes the shape of one assistant element, from orb to capsule to answer card, and puts the light on its edge.
- [Morph Transition](./morph-transition.md): Morph Transition replaces cuts by turning one element into the next across a whole sequence; Siri Animation morphs a single assistant element through three states and keeps the colour on its border.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/siri-glow/hyperframes.json (318 B)
- https://motionboard.app/source/siri-glow/index.html (25.2 KB)
- https://motionboard.app/source/siri-glow/package.json (298 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "siri-glow/hyperframes.json" "https://motionboard.app/source/siri-glow/hyperframes.json"
curl -fsSL --create-dirs -o "siri-glow/index.html" "https://motionboard.app/source/siri-glow/index.html"
curl -fsSL --create-dirs -o "siri-glow/package.json" "https://motionboard.app/source/siri-glow/package.json"
```

Read `siri-glow/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
