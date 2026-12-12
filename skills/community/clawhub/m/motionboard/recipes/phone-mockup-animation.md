# Phone Mockup Animation

Motionboard shot name: Phone Pull-back

The film opens on a keyboard close-up as Draft a reply to Maya is typed and each key lights up. One long pull-back reveals a phone standing on a flat apricot field while the sent bubble lifts, a reply streams in and a draft email card appears. The phone turns a few degrees, slides left and the Tern lockup lands.

- Position in a launch film: Features
- Slug: phone-mockup-animation
- Preview video: https://media.motionboard.app/phone-pullback.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/phone-mockup-animation/
- Film length: 10.6s, 1920x1080
- Original reference: Notion AI (YouTube, 0:44) https://www.youtube.com/watch?v=S92KX8-Hmlc&t=44s
- Original reference: ElevenLabs Captions (YouTube, 0:04) https://www.youtube.com/watch?v=tEOMPQ5xFUs&t=4s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `phone-pullback`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The camera starts on the keyboard as the prompt is typed, then pulls back to show the whole phone
- The phone stands on a bright colour field while the chat answers with a draft email
- The screen turns a few degrees at the end and the phone slides aside for the logo

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.6s. Prompt typed 0.2–1.6s, one letter every 0.06–0.08s; close-up drifts 3.1x→3.16x over 0–1.8s; pull-back 1.8–3.8s (2.0s); shadow fades in 2.5–3.4s; send tap 3.3s; bubble lifts 3.4–4.1s; keyboard and composer slide down 3.55–4.15s; thinking dots 3.75–4.3s; reply lines at 4.2s and 4.4s; email card rises 4.65–5.25s, rows at 4.95s and 5.1s, four body lines from 5.3s every 0.17s, buttons from 6.0s; 3D turn 3.6–6.8s with a glare sweeping across the glass 3.7–6.6s; phone slides left and the turn eases back 7.15–8.15s; lockup 7.8–8.4s and holds still to the end (2.2s) |
| Easing | Pull-back uses power3.inOut on the progress, mapped to an exponential zoom (scale = 3.16 × (0.82 / 3.16)^progress) with x and y linear in scale; the close-up drift is linear (none); bubble lift, email card rise and lockup use expo.out; keyboard and composer slide use power3.inOut; reply lines, rows, body lines, buttons and tagline use power3.out; 3D turn uses power2.inOut and the glare sweep uses power1.inOut; the phone slide uses expo.inOut; key flashes use power2.out (0.03s down, 0.06s up) |
| Camera | One camera element scaled and translated, with perspective 1500px at the phone centre. Close-up 3.1x with the point 194px below the phone centre at the frame centre, so the phone body (600px × 3.16 = 1896px) fills the frame with about 12px of field at each side; pull-back to 0.82x with the phone centred at (960, 540), about 1000px tall; then the camera moves so the phone centre sits at x = 570. Phone turn: rotationY 0°→−18° and rotationX 0°→4° over 3.6–6.8s, then −6° and 1° at 8.15s |
| Subject | Generic phone built in CSS: 600x1220px body with 100px corners, a black bezel with a 5px silver rim, 12 slabs 4px apart behind the face for thickness, graded from rgb(224, 224, 230) at the face to rgb(147, 147, 153) at the back so the edge reads as lit metal, four 12px side buttons in #cfd0d6, a 572x1192px screen with 86px corners and a 160x46px camera pill. Screen: 9:41 status bar, Tern header, an empty state (What are we writing today? and two chips), a 524x96px composer with the placeholder Message Tern and a send circle, a 440px keyboard with 84px keys and 40px letters. Chat after sending: bubble Draft a reply to Maya at 38px, reply Here's a short, warm draft / you can send as is: at 35px, a 524px email card (To Maya Lindqvist, Subject Friday follow-up, four body lines at 33px, Copy, Edit and Send buttons). A 560x1200px shadow with a 46px blur sits behind the phone, and an 800x1192px glare band (100° gradient, white at 24% in the middle) sits over the glass. Lockup: a 150px ink mark with a white T, Tern at 176px and Your words, finished. at 52px |
| Sync | Each key flashes on the same frame its letter and cursor appear; the pull-back ends 0.5s after the send tap, and the bubble lifts 0.1s after the tap; the thinking dots start at 3.75s as the bubble settles and the first reply line arrives 0.45s later; the email card starts 0.25s after the second reply line, and its rows, body lines and buttons follow in order; the phone starts its turn at 3.6s, before the pull-back ends, with the glare band crossing the glass from 3.7s, and slides left at 7.15s, and the lockup enters at 7.8s only after the phone has cleared the right half of the frame |
| Style | One flat apricot field (radial gradient `#ffb36a` → `#fba14f` → `#f28f3c`), one orange accent `#f27a22` with a tint `#ffc891` for key flashes and a deeper `#c9560c` where white text sits on it; ink `#24160c`; white screen with a light keyboard; Inter throughout, wordmark weight 800; grain at 7% opacity re-rolled every 3 frames and a vignette reaching 26% at the edges |

## Why it works

The first frame is a close-up of the keyboard and the input field, so the viewer watches a prompt being typed with each key lighting up as its letter appears, and learns what the product does before seeing any device. The single pull-back then reveals that the close-up was a phone, and the reveal is a true zoom about one fixed point, so the phone appears to stand still while the camera backs away. The pull-back ends 0.5s after the send tap, so the answer happens while the camera settles: the bubble lifts out of the field, the keyboard drops away, the reply arrives line by line and a draft email card fills the screen. Chat text is scaled to 32–38px at design size so it still reads at the final 0.82x camera. A flat apricot field is the only colour behind the black phone, so the shape reads at once and the single orange accent carries the key lights, the cursor and the Send button. The slow 3D turn after the settle gives the flat screen a physical edge. The lockup waits until the phone has slid left, so nothing overlaps it.

## Prompt

> Build a 10.6-second, 1920x1080, 30 fps light product film called Phone Pull-back for a fictional product, Tern (an AI writing assistant). The background is a flat apricot field (radial gradient #ffb36a at the centre, #fba14f at 55%, #f28f3c at the edge), the one accent colour is orange #f27a22 (tint #ffc891 for key flashes, deeper #c9560c where white text sits on it), ink is #24160c, font Inter. Draw a generic phone in CSS with no brand marks: a 600x1220px body with 100px corners, a black bezel with a 5px silver rim, 12 slabs spaced 4px apart behind the face for thickness, graded from rgb(224, 224, 230) at the face to rgb(147, 147, 153) at the back, four 12px side buttons in #cfd0d6, a 572x1192px screen with 86px corners and a 160x46px camera pill. Put it in one camera element (transform-origin 0 0, perspective 1500px, perspective-origin at the phone centre) animated with x, y and scale; the phone inside it takes rotationX and rotationY. Screen contents: a 9:41 status bar, a header with the Tern mark, an empty state (What are we writing today? and two chips), a 524x96px composer with the placeholder Message Tern and a send circle, and a 440px keyboard with QWERTY keys 84px high and 40px letters. Shot: open on an extreme close-up at 3.1x on the composer and the first two key rows (the point 194px below the phone centre at the frame centre), drifting linearly to 3.16x over 0–1.8s. From 0.2s type Draft a reply to Maya, one letter every 0.06–0.08s; each letter appears with a cursor and its key flashes #ffc891 and scales to 0.93 (0.03s down, 0.06s up, never overlapping on the same key). Pull back over 1.8–3.8s to 0.82x with the phone centred at (960, 540), about 1000px tall: ease the progress with power3.inOut, compute scale = 3.16 × (0.82 / 3.16)^progress and move x and y linearly in scale, written as one custom ease function, so it is a true zoom about a fixed point. Fade in a shadow (560x1200px, 46px blur, 42% brown, offset 26px and 54px) over 2.5–3.4s. At 3.3s tap send (scale 0.86 and back); the bubble Draft a reply to Maya (38px, ink with white text) lifts out of the field from 430px below over 0.7s with expo.out; the keyboard and composer slide down 440px and 420px over 0.6s with power3.inOut; thinking dots pulse over 3.75–4.3s; the reply Here's a short, warm draft / you can send as is: (35px) fades in line by line at 4.2s and 4.4s from a 6px blur; a draft email card (524px wide, 30px corners, To Maya Lindqvist, Subject Friday follow-up, four body lines at 33px, Copy, Edit and Send buttons) rises at 4.65s with expo.out, its rows follow at 4.95s and 5.1s, the body lines every 0.17s from 5.3s and the buttons from 6.0s. Keep all chat text at 32px or more so it is at least 26px on screen at 0.82x. Turn the phone to rotationY −18° and rotationX 4° over 3.6–6.8s with power2.inOut, and sweep an 800x1192px glare band (100° gradient, 24% white in the middle, above the screen) from x = −800 to x = 572 over 3.7–6.6s with power1.inOut. At 7.15s move the camera over 1.0s (expo.inOut) so the phone centre goes to x = 570 and ease the turn to −6° and 1°. Lockup on the right, each element starting 40px to the right of its final spot and fading in: a 150px ink mark with a white T and a forked #ffc891 stem at 7.8s, Tern at 176px weight 800 at 7.85s, and Your words, finished. at 52px at 7.95s, still until 10.6s. Finish with 7% grain re-rolled every 3 frames and a vignette. Use one paused GSAP timeline, no CSS animations.

## Often confused with

- [Macro Pull-out Reveal](./macro-pull-out-reveal.md): Macro Pull-out Reveal drifts over a surface at extreme close range and pulls out to a device or page with shallow depth of field; in Phone Mockup Animation the close-up is a typed prompt on the keyboard, the pull-back shows a whole phone on a colour field, and the chat answers while the camera settles.
- [Chat Animation](./chat-animation.md): Chat Animation keeps the camera on a chat panel inside a window with tool-call cards and a preview beside it; in Phone Mockup Animation the chat lives on a phone, the camera pulls back from the keyboard to the whole device, and the answer is one reply and a draft email card.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/phone-pullback/hyperframes.json (353 B)
- https://motionboard.app/source/phone-pullback/index.html (25.5 KB)
- https://motionboard.app/source/phone-pullback/package.json (303 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "phone-pullback/hyperframes.json" "https://motionboard.app/source/phone-pullback/hyperframes.json"
curl -fsSL --create-dirs -o "phone-pullback/index.html" "https://motionboard.app/source/phone-pullback/index.html"
curl -fsSL --create-dirs -o "phone-pullback/package.json" "https://motionboard.app/source/phone-pullback/package.json"
```

Read `phone-pullback/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
