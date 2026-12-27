# Media: sound, clips, images, fonts

## Sound

Every `<audio src>` in the page is mixed into the render by ffmpeg. It plays from its clip's start.

```html
<audio src="assets/music.mp3" data-volume="0.6" data-fade-in="0.5" data-fade-out="2"></audio>   <!-- whole video -->
<audio src="assets/voice.wav"></audio>
<audio src="assets/whoosh.wav" data-start="2.3" data-volume="0.8"></audio>                      <!-- sound effect -->
<section class="scene" data-dur="4"><audio src="assets/tick.wav" data-start="1.2"></audio></section>  <!-- relative to the scene -->
```

| Attribute | Meaning |
|---|---|
| `data-start`, `data-dur` | When it starts / how long it may play (clips like any element) |
| `data-trim` | Skip the first seconds of the file |
| `data-volume` | 1 = as recorded, 0.5 = half, 2 = double |
| `data-fade-in`, `data-fade-out` | Fades in seconds; fade-out ends at the clip's end or the video's end |
| `loop` | Repeats to fill its clip |

Tips: put a whoosh 0.05-0.1 s before a transition, a soft tick or pop on each item landing, music at 0.4-0.7 under a
voice. Time cuts to the music: if the track is 120 BPM, a beat is 0.5 s, so scene lengths of 2, 4 or 8 s land on the
bar. `render --mute` skips audio.

Free sound sources (check each file's licence and credit it in `CREDITS.md`): Pixabay Music and Sound Effects,
Freesound (CC0 filter), the YouTube Audio Library (for YouTube), or make simple tones and noise sweeps with ffmpeg
(`-f lavfi -i "anoisesrc=d=0.5:c=pink"` + filters). For a voice-over, the user's own recording is best; free local
text-to-speech engines such as Kokoro or Piper work too (check the voice's licence for monetised videos).

## Video clips

```html
<video src="assets/broll.mp4" data-start="3" data-dur="4" data-trim="1.5" style="width:100%;height:100%;object-fit:cover"></video>
```

The renderer seeks the video to the exact time on each frame (muted). Add `data-loop` to loop, `data-rate="0.5"` for
slow motion. To use the clip's own sound, add `data-audio` to the `<video>` (it is mixed like an `<audio>`). Use
H.264 MP4 or WebM; Chrome cannot decode every codec (convert with `ffmpeg -i in.mov -c:v libx264 -crf 18 out.mp4`).

## Images and SVG

Local files next to the HTML: `<img src="assets/logo.svg">`. Prefer SVG for logos and icons (sharp at any scale,
and `draw` works on its paths when inlined). Inline the SVG (paste the `<svg>` into the HTML) to animate its parts.
`check` flags images that don't load.

## Fonts

System font stacks differ between computers, so a render on another machine can look different. For anything that
must match, put the font files in `assets/fonts/` and load them:

```css
@font-face { font-family: "Brand"; src: url("assets/fonts/Brand-Bold.woff2") format("woff2"); font-weight: 700; }
body { font-family: "Brand", sans-serif; }
```

framecraft waits for fonts to load before the first frame. Free families with open licences: Inter, Space Grotesk,
Manrope, DM Sans, Playfair Display, JetBrains Mono, Bebas Neue (SIL Open Font License; download from the family's
own site or Google Fonts).

## Offline and identical renders

- Keep every file local; `check` notes anything loaded from the internet.
- Randomness is seeded (`data-seed`), clocks are virtual, so the same file gives the same frames.
- Draw from `t` in `fc.onFrame`, never from state kept between frames: renders split frames across several workers.
- Web fonts, emoji and colour fonts come from the computer that renders. Bundle fonts for brand work.
