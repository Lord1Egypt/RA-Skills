# Movie JSON cheat sheet

The properties an agent needs most. The full reference is at
https://json2video.com/docs/v2/reference/json-syntax (append `.md` to any page for Markdown), and the JSON Schema
at https://json2video.com/docs/v2/movie-schema.json. With the MCP server, `get_help` returns the same reference by
topic (`movie`, `scene`, `image`, `text`, `voice`, `subtitles`, `transitions`, `variables`, `text-styles`,
`components`, `ai-voices`, `music`).

## Movie (root)

| Property | What it does |
|---|---|
| `scenes` | **Required.** Array of scenes, played one after another. |
| `elements` | Elements over the whole movie: background music, logo, `subtitles`. |
| `resolution` | `sd`, `hd`, `full-hd`, `squared`, `instagram-story` (1080x1920), `instagram-feed`, `twitter-landscape`, `twitter-portrait`, `custom`. |
| `width`, `height` | Only with `resolution: "custom"`, both required (50–3840 px). |
| `quality` | `low`, `medium`, `high` (default). |
| `variables` | Default values for `{{variables}}` used anywhere in the movie. |
| `exports` | Delivery: webhook, S3, FTP/SFTP, email. See `api.md`. |
| `client-data` | Your own metadata, returned in the status and webhook. |
| `comment` | Free text, ignored by the renderer. |
| `cache` | Default `true`. Leave it. |

Movie-level fields (`resolution`, `quality`, `variables`, `exports`, `client-data`) never go inside a scene.
`fps` is accepted but renders at 25 fps today. `draft` is ignored.

## Scene

| Property | What it does |
|---|---|
| `elements` | The scene's elements. |
| `duration` | Seconds. Omit it (or `-1`) to last as long as the longest element, e.g. the voice. |
| `background-color` | Hex colour or `transparent`. Default black. |
| `transition` | How this scene enters: `{ "style": "fade", "duration": 0.5 }`. Ignored on the first scene. It overlaps the previous scene, so it shortens the movie by its duration. |
| `condition` | The scene is dropped if the expression is false or empty. |
| `iterate` | Name of a movie variable holding an **array of objects**: the scene is repeated once per item, and each item's fields become `{{variables}}` (plus `{{iteration}}`). Array items that are plain strings produce no scene. |

Transition styles: `fade`, `fadeblack`, `fadewhite`, `dissolve`, `pixelize`, `radial`, `hblur`, `wipeleft`,
`wiperight`, `wipeup`, `wipedown`, `slideleft`, `slideright`, `slideup`, `slidedown`, `smoothleft`, `smoothright`,
`smoothup`, `smoothdown`, `circlecrop`, `rectcrop`, `circleopen`, `circleclose`, `vertopen`, `vertclose`,
`horzopen`, `horzclose`, `diagtl`, `diagtr`, `diagbl`, `diagbr`, `hlslice`, `hrslice`, `vuslice`, `vdslice`,
`squeezeh`, `squeezev`, `none`. Anything else is rejected.

## Properties shared by elements

| Property | What it does |
|---|---|
| `type` | **Required.** `image`, `video`, `text`, `audio`, `voice`, `subtitles`, `audiogram`, `component`, `html`. |
| `start` | Seconds from the start of the scene (or the movie, for movie-level elements). |
| `duration` | Seconds; `-1` = the file's own length (default); `-2` = as long as the scene or movie. |
| `extra-time` | Seconds added after the element ends (e.g. a pause after a voice line). |
| `fade-in`, `fade-out` | Seconds. |
| `x`, `y`, `width`, `height` | Pixels from the top-left corner, like CSS. |
| `position` | `center-center`, `top-center`, `bottom-center`, the corners (`top-left`…) or `custom` (default, uses `x`/`y`). Edge positions keep a 5% margin. |
| `resize` | `cover` (fill, crop) or `contain` (fit, bars). Ignores `width`/`height`. **Add `position: "center-center"`**, or the crop is anchored top-left. |
| `zoom` | Integer -10 to 10. Slow zoom in (positive) or out (negative) over the element's duration. |
| `pan` | `left`, `right`, `top`, `bottom`, `top-left`, `top-right`, `bottom-left`, `bottom-right`. With or without `zoom`. |
| `z-index` | Stacking order. By default, later elements are on top. |
| `condition` | Element dropped if false or empty. |
| `id`, `comment` | For you. |

## Elements

**`image`**: `src` (public URL of a JPG, PNG, WebP…). Usual pattern for full-screen photos:
`{ "type": "image", "src": "…", "resize": "cover", "position": "center-center", "zoom": 3, "pan": "right" }`.
Without a `duration`, an image in a scene lasts as long as the scene.

**`video`**: `src`, `volume` (0 to mute, 1 = original), `muted`, `seek` (start inside the clip), `loop`
(`-1` = forever), `speed`, `resize`, `position`, `crop`. Mute background footage under a voice.

**`text`**: `text` (use `\n` for line breaks), `style` (animation, below) and `settings` with **CSS properties
and CSS values**: `font-family` (any Google Font), `font-size` (`"64px"` or `"5vw"`), `font-weight`, `color`,
`text-align`, `background-color`, `text-shadow`, `letter-spacing`, `line-height`, `vertical-position`,
`horizontal-position`. Give the element a box with `width`/`height` and `x`/`y` (or `position`).
Styles: `001` static (default), `002` fade in, `003` word by word, `004` letter by letter, `005` jumping
letters, `006` revealing letters, `007` domino, `008` zoom with lines, `009`/`010` random letters in/out, `011`
text block with a background per line, `012` stretch, `013` pills (one pill per phrase; `pill-color`).

**`audio`**: `src`, `volume` (e.g. `0.15` for music under a voice), `duration: -2` to match the movie,
`fade-out`, `seek`, `loop`.

**`voice`**: text-to-speech. `text` (required), `voice`, `model`. Azure voices are locale names such as
`en-US-EmmaMultilingualNeural` or `es-ES-ElviraNeural`; ElevenLabs voices are names or voice IDs (`Rachel`,
`Daniel`). `model` is optional (inferred from the voice): `azure`, `elevenlabs` (= `elevenlabs-v2`),
`elevenlabs-flash-v2-5`, `elevenlabs-v3`, `elevenlabs-v4` (acts audio tags such as `[whispering]`). All currently
cost 0 credits. `connection` selects the user's own ElevenLabs key saved in the dashboard (only use an ID the user
gave you). Put one voice element per scene so each scene lasts as long as its line.

**`subtitles`**: automatic, burned-in captions from the movie's audio. **Movie-level `elements` only, one per
movie.** `language` (`auto` by default, or `en`, `es`, `fr`, `de`, `pt-BR`…), `captions` (your own SRT, VTT or ASS,
as a URL or inline, instead of transcribing), and `settings`, a closed list: `style` (`classic`,
`classic-progressive`, `classic-one-word`, `boxed-line`, `boxed-word`), `font-family`, `font-size` (integer
pixels, 70–150 for vertical video), `font-weight` (`"800"`), `all-caps`, `max-words-per-line`, `position`
(`bottom-center`, `center-center`, `top-center`… or `custom` with integer `x`/`y`), `word-color`, `line-color`,
`outline-color`, `outline-width`, `shadow-color`, `shadow-offset`, `box-color`, `replace` (fix words), `keywords`
(help the transcription). There is no `color` key.

**`component`**: animated pre-built pieces (lower thirds, counters, shapes…). `component` is the ID (e.g.
`basic/050`) and `settings` its options. List them with MCP `get_help` topic `components`, or at
https://json2video.com/docs/v2/reference/components.

**`html`**: renders a web page or HTML snippet as video. `html` (inline HTML) or `src` (URL), `tailwindcss: true`
to load Tailwind, `wait` (seconds to let the page load before capture, 0–5, default 2). Use it for custom layouts, charts or animation written in
HTML/CSS/JS.

**`audiogram`**: animated sound wave of the movie's audio, for podcasts and audio clips.

## Variables

- `{{name}}` anywhere in a string; names use letters, numbers and underscores only.
- Defaults go in the movie's `variables`; a template render sends only the values that change.
- Expressions and conditions are supported: https://json2video.com/docs/v2/tutorials/12-expressions and
  https://json2video.com/docs/v2/tutorials/14-conditions.

## Anti-patterns

- Nesting elements inside elements. All elements are siblings in an `elements` array.
- `subtitles` inside a scene, or two `subtitles` elements.
- A colour key in subtitles `settings` other than `word-color`, `line-color`, `outline-color`, `shadow-color`,
  `box-color`.
- Bare numbers for text `font-size` (`64` instead of `"64px"`); CSS strings for subtitles `font-size` (`"64px"`
  instead of `64`).
- `cache: false` everywhere "just in case": it slows every render.
- Voice IDs, template IDs, component IDs or connection IDs that you have not checked.
- The deprecated `template` element type.
