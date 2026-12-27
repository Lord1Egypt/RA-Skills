# Tested examples

Each JSON below passed `validate_movie` and rendered on 2026-12-08. The media URLs are public JSON2Video samples;
replace them with the user's files. Start from the closest example and change as little as you can.

## 1. Narrated vertical reel from photos

The most common request: photos with a slow zoom, a voice-over line per photo, music underneath and word-by-word
subtitles. Each scene lasts as long as its voice line. About 10 seconds, 10 credits.

```json
{
  "resolution": "instagram-story",
  "scenes": [
    {
      "elements": [
        { "type": "image", "src": "https://cdn.json2video.com/assets/images/london-01.jpg",
          "resize": "cover", "position": "center-center", "zoom": 3, "pan": "right" },
        { "type": "voice", "voice": "en-US-AndrewMultilingualNeural",
          "text": "Three London views you should not miss. Big Ben, from across the river." }
      ]
    },
    {
      "transition": { "style": "fade", "duration": 0.4 },
      "elements": [
        { "type": "image", "src": "https://cdn.json2video.com/assets/images/london-02.jpg",
          "resize": "cover", "position": "center-center", "zoom": 3, "pan": "left" },
        { "type": "voice", "voice": "en-US-AndrewMultilingualNeural",
          "text": "The dome of Saint Paul's, from the top of the escalators." }
      ]
    },
    {
      "transition": { "style": "fade", "duration": 0.4 },
      "elements": [
        { "type": "image", "src": "https://cdn.json2video.com/assets/images/london-03.jpg",
          "resize": "cover", "position": "center-center", "zoom": -3, "pan": "top" },
        { "type": "voice", "voice": "en-US-AndrewMultilingualNeural",
          "text": "And Tower Bridge, just before the lights come on.", "extra-time": 0.5 }
      ]
    }
  ],
  "elements": [
    { "type": "audio", "src": "https://cdn.json2video.com/assets/audios/uplifting-corporate.mp3",
      "volume": 0.15, "duration": -2, "fade-out": 1 },
    { "type": "subtitles",
      "settings": {
        "style": "classic-progressive", "position": "bottom-center", "max-words-per-line": 3,
        "all-caps": true, "font-size": 90, "font-weight": "800",
        "line-color": "#FFFFFF", "word-color": "#FFD400", "outline-color": "#000000", "outline-width": 6
      } }
  ]
}
```

Adapting it:

- Another language: an Azure voice for that locale (`es-ES-ElviraNeural`, `fr-FR-DeniseNeural`…) or an
  ElevenLabs multilingual voice; subtitles detect the language by themselves (or set `"language": "es"`).
- Landscape: `"resolution": "full-hd"` and a smaller subtitle `font-size` (around 60).
- 30 seconds: 6 to 8 scenes of one sentence each.

## 2. One design, many videos (template with variables)

Everything that changes per video is a `{{variable}}`, with a default in `variables`. Render it once to check the
design, save it as a template, then send only the values for each video. About 9 seconds per video.

```json
{
  "resolution": "instagram-story",
  "variables": {
    "address": "12 Oak Street, Springfield",
    "price": "$450,000",
    "photo_1": "https://cdn.json2video.com/assets/images/sample-house-front.jpg",
    "photo_2": "https://cdn.json2video.com/assets/images/sample-house-living.jpg",
    "photo_3": "https://cdn.json2video.com/assets/images/sample-house-kitchen.jpg",
    "line_1": "Welcome to 12 Oak Street, a bright family home.",
    "line_2": "The living room gets the sun all afternoon.",
    "line_3": "And the kitchen is ready for big family dinners.",
    "brand_color": "#1E3A8A"
  },
  "scenes": [
    {
      "elements": [
        { "type": "image", "src": "{{photo_1}}", "resize": "cover", "position": "center-center", "zoom": 2 },
        { "type": "text", "text": "{{address}}", "style": "001",
          "position": "custom", "x": 0, "y": 1400, "width": 1080, "height": 180,
          "settings": { "font-size": "60px", "font-weight": "800", "color": "#FFFFFF",
                        "background-color": "{{brand_color}}" } },
        { "type": "voice", "voice": "en-US-EmmaMultilingualNeural", "text": "{{line_1}}" }
      ]
    },
    {
      "transition": { "style": "slideleft", "duration": 0.5 },
      "elements": [
        { "type": "image", "src": "{{photo_2}}", "resize": "cover", "position": "center-center",
          "zoom": 2, "pan": "left" },
        { "type": "voice", "voice": "en-US-EmmaMultilingualNeural", "text": "{{line_2}}" }
      ]
    },
    {
      "transition": { "style": "slideleft", "duration": 0.5 },
      "elements": [
        { "type": "image", "src": "{{photo_3}}", "resize": "cover", "position": "center-center",
          "zoom": 2, "pan": "right" },
        { "type": "text", "text": "{{price}}", "style": "001",
          "position": "custom", "x": 0, "y": 1400, "width": 1080, "height": 180,
          "settings": { "font-size": "100px", "font-weight": "900", "color": "#FFFFFF",
                        "background-color": "{{brand_color}}" } },
        { "type": "voice", "voice": "en-US-EmmaMultilingualNeural", "text": "{{line_3}}", "extra-time": 1 }
      ]
    }
  ]
}
```

Then, per video (MCP `render_video` with `template_id` and `variables`, or HTTP):

```json
{
  "template": "YOUR_TEMPLATE_ID",
  "variables": {
    "address": "8 Pine Road, Shelbyville",
    "price": "$389,000",
    "photo_1": "https://…/front.jpg", "photo_2": "https://…/living.jpg", "photo_3": "https://…/kitchen.jpg",
    "line_1": "…", "line_2": "…", "line_3": "…"
  }
}
```

Variables you leave out keep their defaults (`brand_color` here). Saving the template: see `automation.md`.

## 3. Slideshow from a list (`iterate`)

When the number of photos changes from video to video, pass them as an array of objects and let one scene repeat
itself once per item. 3 seconds per photo.

```json
{
  "resolution": "instagram-story",
  "variables": {
    "slides": [
      { "photo": "https://cdn.json2video.com/assets/images/sample-house-front.jpg", "caption": "A quiet street" },
      { "photo": "https://cdn.json2video.com/assets/images/sample-house-living.jpg", "caption": "Bright living room" },
      { "photo": "https://cdn.json2video.com/assets/images/sample-house-kitchen.jpg", "caption": "Room for the family" }
    ]
  },
  "scenes": [
    {
      "iterate": "slides",
      "duration": 3,
      "transition": { "style": "fade", "duration": 0.3 },
      "elements": [
        { "type": "image", "src": "{{photo}}", "resize": "cover", "position": "center-center", "zoom": 2 },
        { "type": "text", "text": "{{caption}}", "style": "003",
          "position": "custom", "x": 90, "y": 1450, "width": 900, "height": 250,
          "settings": { "font-size": "76px", "font-weight": "800", "color": "#FFFFFF",
                        "text-shadow": "2px 2px 10px rgba(0,0,0,0.6)" } }
      ]
    }
  ],
  "elements": [
    { "type": "audio", "src": "https://cdn.json2video.com/assets/audios/uplifting-corporate.mp3",
      "volume": 0.5, "duration": -2, "fade-out": 1 }
  ]
}
```

The array items must be objects. An array of plain URLs (`["a.jpg", "b.jpg"]`) produces no scenes.

## 4. Landscape clip with a title, music and webhook delivery

A muted video clip, an animated title, music, and a webhook that receives the result. `client-data` comes back in
the webhook so the receiver knows which record the video belongs to.

```json
{
  "resolution": "full-hd",
  "scenes": [
    {
      "elements": [
        { "type": "video", "src": "https://cdn.json2video.com/assets/videos/sample-house-drone.mp4",
          "resize": "cover", "position": "center-center", "volume": 0, "duration": 6 },
        { "type": "text", "text": "Springfield, from above", "style": "002",
          "position": "center-center", "width": 1600, "height": 300,
          "settings": { "font-family": "Montserrat", "font-size": "96px", "font-weight": "800",
                        "color": "#FFFFFF", "text-shadow": "0 4px 16px rgba(0,0,0,0.5)" } }
      ]
    }
  ],
  "elements": [
    { "type": "audio", "src": "https://cdn.json2video.com/assets/audios/uplifting-corporate.mp3",
      "volume": 0.6, "duration": -2, "fade-out": 1 }
  ],
  "client-data": { "listing_id": "A-1042" },
  "exports": [
    { "destinations": [ { "type": "webhook", "endpoint": "https://example.com/json2video-webhook" } ] }
  ]
}
```

More examples (quote video, audiogram, slideshow, subtitles) with explanations:
https://json2video.com/docs/v2/guides/examples. With the MCP server, `get_example` returns ready-made movies.
