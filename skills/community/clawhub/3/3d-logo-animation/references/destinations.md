# Export settings by destination

Values as the Proofscene 3D Logo Studio exports them, checked against the live tool pages on 2026-11-30:
https://proofscene.com/tools/logo-animation-maker/?ref=skill-3d-logo,
https://proofscene.com/tools/spinning-logo-gif-maker/?ref=skill-3d-logo,
https://proofscene.com/tools/logo-intro-maker/?ref=skill-3d-logo,
https://proofscene.com/tools/logo-to-stl/?ref=skill-3d-logo and
https://proofscene.com/tools/3d-logo-maker/?ref=skill-3d-logo.

## Contents

1. Video shapes
2. Motions and length
3. Sound
4. Finishes, backgrounds, edges and thickness
5. GIF
6. Stills (PNG)
7. 3D files
8. One line per destination

## 1. Video shapes (MP4, Full HD)

| Shape | Size | For |
|---|---|---|
| Vertical 9:16 | 1080 x 1920 | Reels, Stories, TikTok, Shorts |
| Portrait 4:5 | 1080 x 1350 | Instagram, LinkedIn and Facebook feeds |
| Square 1:1 | 1080 x 1080 | Any feed, a sidebar, a card |
| Wide 16:9 | 1920 x 1080 | YouTube, websites, presentations, booth and lobby screens |

The 9:16 film keeps the logo clear of the buttons and captions the apps draw over the bottom, the right side and the
top. The intro maker offers all four shapes: 9:16, 4:5, 1:1 and 16:9.

## 2. Motions and length

Twelve motions, each 5 to 7 seconds; the ending card adds 3 seconds after the motion (keep it or leave it off).

| Motion | What it does | Suits |
|---|---|---|
| Spin reveal | Flies in spinning and lands on a hit | Launches, sports, gaming |
| Slam | Drops from above and crashes down | Gyms, events, trailers |
| Assemble | Every piece flies in and locks together | Tech, agencies, logos made of parts |
| Coin flip | Tossed up, flips and lands facing you | Finance, games, rewards |
| Bounce | Drops in and bounces to rest | Food, kids, retail |
| Spotlight | Rises out of the dark under a sweeping beam | Luxury, fashion, film; the intro maker opens on it |
| Float | Hovers and turns slowly | Wellness, beauty, hotels |
| Loop | One smooth turn that repeats without a seam | Website heroes, GIFs, lobby and booth screens |
| Push in | A held camera walks in while the logo makes one slow, full turn | Brand films, openers and anything that should feel filmed |
| Macro reveal | Glides close along the edges, then cuts to the whole logo in one fast turn | Luxury, jewelry, tech and premium launches |
| Orbit | The camera goes around it while it turns, and the light slides over its surface | Cars, architecture, trade shows and metal finishes |
| Crane shot | One long, smooth camera sweep between high and low while the logo turns once | Hotels, real estate, events and film openers |

## 3. Sound

Music written for each motion, sound effects on the motion's beats, the person's own track (MP3, WAV, M4A, AAC, OGG,
Opus or FLAC) or silence. Every film is mixed to -14 LUFS. A hero video on a website plays muted.

## 4. Finishes, backgrounds, edges and thickness

- Finishes: gloss, satin, matte, metallic, gold, silver, chrome, rose gold, glass (the MCP tool's `material`
  values: `gloss`, `satin`, `matte`, `metallic`, `gold`, `silver`, `chrome`, `rose`, `glass`).
- Backgrounds: dark, light, brand color, or none (transparent, for PNG stills).
- Edges: crisp, soft, round, puffy. Thickness: thin, standard, thick.

## 5. GIF

640 px wide in the shape chosen (640 x 1138, 640 x 800, 640 x 640 or 640 x 360), 25 frames a second, looping forever.
The Loop motion is made for GIFs. The GIF carries the stage (dark, light or brand color), so pick the one that matches
where it plays. In an email signature, show it 320 px wide or smaller (half its width) so it stays crisp.

## 6. Stills (PNG)

Up to 2560 px: 2048 x 2048 (1:1), 2048 x 2560 (4:5), 1440 x 2560 (9:16), 2560 x 1440 (16:9). Choose the background
None for a transparent PNG.

## 7. 3D files

| File | What it holds | For |
|---|---|---|
| STL | One solid in millimeters with a flat back | Any 3D printer and slicer |
| 3MF | One part per color, in millimeters | Multi-color printing |
| OBJ | The model with an MTL color file, in a ZIP | Any 3D app |
| GLB | The colored 3D logo in one file | Websites, 3D viewers, AR on Android |
| USDZ | The colored 3D logo for Apple's AR viewer | AR on iPhone and iPad |

Print width (the logo's longer side): 50, 80, 100 (default), 150 or 200 mm. Logos with fine lines or small text
print best at 100 mm and up. More in `3d-printing.md`.

## 8. One line per destination

| Destination | Tool | Pick |
|---|---|---|
| Reels, TikTok, Shorts | `logo-animation-maker` | 9:16, Spin reveal or Slam, dark, music |
| Instagram or LinkedIn feed | `logo-animation-maker` | 4:5, any motion, dark or brand color |
| YouTube intro | `logo-intro-maker` | 16:9, Spotlight, dark, keep the ending card |
| Website hero | `logo-animation-maker` | 16:9, Loop, the page's background, silent |
| Booth or lobby screen | `logo-animation-maker` | 16:9, Loop, dark |
| Email signature | `spinning-logo-gif-maker` | Square GIF, Loop, light, shown 320 px wide or smaller |
| Slack, Discord, Teams | `spinning-logo-gif-maker` | Square GIF, Loop |
| Slides or documents | `3d-logo-maker` | PNG still, background None |
| Award, sign, keychain | `logo-to-stl` | 3MF for several colors, STL for one; width by object |
| Web 3D or AR | `3d-logo-maker` | GLB plus USDZ |
| Card mockup | `3d-card-finish-visualizer` | Gold foil or spot UV on a 3D card |
