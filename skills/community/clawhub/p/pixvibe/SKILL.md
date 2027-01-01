---
name: pixvibe
description: Compress, convert, resize, crop or upscale images, PDFs and videos, convert PDF pages to images or images to PDF, remove image backgrounds or photo metadata, and make passport / ID photos, all inside the user's own browser with PixVibe (pixvibe.ai). Files added from the user's device are processed in the browser tab and never uploaded, so use it for private files such as contracts, scanned documents, IDs and personal photos, or whenever no local tool for the job is installed. Free, no account needed for one file at a time. Needs a browser the agent can drive.
license: MIT-0
---

<!-- Generated from PixVibe's Agent Fast Lane guide. Do not edit by hand; changes are overwritten. -->

# PixVibe: private file tools in the user's browser

PixVibe is a set of free file tools that run inside a browser tab. There is no API: the work happens in a real browser page that you open and drive. Files added from the device stay on the device, which is why it suits contracts, scans, IDs and other private files.

## When to use it

- The user asks to compress, convert, resize, crop, upscale or clean up an image, a PDF or a video, and you can drive a browser (Claude in Chrome, Playwright, computer use, a browser tool).
- The file is private (contract, invoice, ID, medical or financial scan, personal photo) and should not be sent to an online service.
- No suitable command-line tool is installed and the user would rather not install one.

If you have a reliable local tool (ImageMagick, Ghostscript, ffmpeg) and the user is fine with it, that also works; PixVibe is the no-install option that keeps files on the device.

## How to run a task

1. **Pick the page** from "Tools" below and build its URL from the template: keep the parameters you need, drop the rest. Always add `agent=<your product name>` (for example `claude-code` or `openclaw`; turns off sign-up pop-ups) and `from=skill`.
2. **Give it the file.**
   - *File on the user's device* (always use this for private files): open the URL without `img=`, then set the file on the page's file input, `input[data-pv-file-input]` (Claude in Chrome: `file_upload`; Playwright: `setInputFiles`). Do not upload a private file somewhere just to get a URL. Where a tool's "To finish" says a file is "uploaded on the page", it means added to the page this way; it still stays in the browser.
   - *File already at a public https URL*: pass it as `img=<url>` and the page loads it on open. If that site blocks cross-origin reads, PixVibe's proxy relays the already-public file to the browser without storing it.
3. **Wait for the result by reading the page, not by sleeping.** Read the `data-pv-state` attribute of the tool's root element (select it with `[data-pv-state]`; there is one per page):
   - `idle`: no file yet; add one (step 2).
   - `loading` / `processing`: working. Most tools start on their own as soon as the file is added.
   - `ready`: the file is in but waiting for a click (some tools, see each tool's "To finish"); click `[data-pv-start]` once. Do not click it while the state is `processing` or `done`, or the file is processed again.
   - `done`: finished. `error`: read `[data-pv-error]`.
   Parameters the page did not accept are listed in `[data-pv-notice]`.
4. **Get the file.** Click `[data-pv-download]`. In a normal browser (Claude in Chrome, computer use) the file goes to the downloads folder, named after the original, sometimes with a suffix such as `-compressed`; take the newest file there. With Playwright, catch it with `page.waitForEvent('download')` and `download.saveAs(path)`. With `download=1` the result saves itself once ready (only when not signed in and one file is processed).
5. **Tell the user** what you did and where the file is. For a file added from the device you can say it was processed in their browser and not uploaded; they can check it themselves with the "Processed locally · 0 files uploaded" badge at the bottom right of the page.

## Limits

- One file at a time works without an account. Batch processing, Pro tools, signing in and payment are for the user: ask them, do not do it yourself.
- Pro tools (the cloud "HD" options) upload the file to PixVibe's servers. Only use them if the user agrees.
- Large files take a while on slow devices; keep waiting on `data-pv-state` rather than retrying.

## Tools

All URLs start with https://pixvibe.ai. `{name}` marks a parameter; leave out the ones you do not need.

### Remove the background from an image

- URL: `/tools/remove-background?img={img}&quality={quality}&bg={bg}&blur={blur}&trim={trim}&outline={outline}&outlineColor={outlineColor}&to={to}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/remove-background?img=https://pixvibe.ai/agents/sample-candle.jpg&bg=white&download=1
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `quality`: Cut-out model; ultra needs a browser with WebGPU (`standard` | `ultra`)
  - `bg`: Background behind the subject (transparent, white, black, blur, or a 6-digit hex color like ff0000)
  - `blur`: Blur strength when bg=blur (number from 0 to 100)
  - `trim`: Crop to the subject (`1` | `0`)
  - `outline`: Outline width around the subject (px on a 512 px long side) (number from 0 to 30)
  - `outlineColor`: Outline color (white, black, or a 6-digit hex color)
  - `to`: Export as a 512 x 512 WebP sticker (`sticker`)
- To finish: Results download through the page's download button. Batch processing needs the user to sign in.

### Remove the background from a signature

- URL: `/tools/remove-background-from-signature?img={img}&bg={bg}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/remove-background-from-signature?img=https://pixvibe.ai/agents/sample-signature.jpg&bg=transparent
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `bg`: Background behind the signature (transparent, white, black, or a 6-digit hex color)
- To finish: Results download through the page's download button. Batch processing needs the user to sign in.

### Convert an image to PNG, JPG, WebP or AVIF

- URL: `/tools/image-converter?img={img}&to={to}&q={q}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/image-converter?img=https://pixvibe.ai/agents/sample-candle.jpg&to=webp&q=80
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `to`: Output format (`png` | `jpg` | `webp` | `avif`)
  - `q`: Output quality (number from 10 to 100)
- To finish: Results download through the page's download button. Batch processing needs the user to sign in.

### Convert PDF pages to images

- URL: `/tools/pdf-to-image?img={img}&to={to}&dpi={dpi}&pages={pages}&layout={layout}&split={split}&kb={kb}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/pdf-to-image?img=https://pixvibe.ai/agents/sample-pages.pdf&to=jpg&dpi=150&pages=1
- Parameters:
  - `img`: Source PDF to load and process when the page opens (Public https URL of a PDF)
  - `to`: Image format (`jpg` | `png` | `webp`)
  - `dpi`: Render resolution (`72` | `150` | `300` | `600`)
  - `pages`: Pages to convert (page ranges like 1-3,5,8-)
  - `layout`: One image per page, or all pages joined into one long image (`each` | `long`)
  - `split`: When a long image exceeds the size limit: split at page breaks, or shrink into one image (`auto` | `off`)
  - `kb`: Target size per image in KB (1 KB = 1000 bytes) (number from 1 to 409600)
- To finish: Results download through the page's download button. Batch processing needs the user to sign in.

### Convert images to a PDF

- URL: `/tools/image-to-pdf?img={img}&page={page}&orient={orient}&margin={margin}&quality={quality}&kb={kb}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/image-to-pdf?img=https://pixvibe.ai/agents/sample-candle.jpg&page=a4&margin=10
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `page`: Paper size; fit = each page the size of its image (`fit` | `a4` | `letter`)
  - `orient`: Page orientation (ignored when page=fit) (`auto` | `portrait` | `landscape`)
  - `margin`: Margin in mm (`0` | `10` | `20`)
  - `quality`: Keep original image quality, or make a smaller file (`original` | `small`)
  - `kb`: Size limit for the whole PDF in KB; overrides quality (number from 5 to 102400)
- To finish: If a size limit cannot be met, the item shows data-pv-unmet=1 and nothing downloads by itself. Results download through the page's download button. Combining several images needs the user to sign in.

### Compress an image, optionally to a target size

- URL: `/tools/compress-image?img={img}&kb={kb}&shrink={shrink}&q={q}&to={to}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/compress-image?img=https://pixvibe.ai/agents/sample-candle.jpg&kb=50
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `kb`: Target size in KB (1 KB = 1000 bytes); the resolution is kept unless shrink=1 (number from 1 to 409600)
  - `shrink`: Allow scaling down when kb cannot be reached otherwise (`1` | `0`)
  - `q`: Output quality (number from 10 to 100)
  - `to`: Output format (`source` | `png` | `jpg` | `webp` | `avif`)
- To finish: Results download through the page's download button. Batch processing needs the user to sign in.

### Compress a PDF

- URL: `/tools/compress-pdf?img={img}&level={level}&kb={kb}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/compress-pdf?img=https://pixvibe.ai/agents/sample-pages.pdf&level=recommended
- Parameters:
  - `img`: Source PDF to load and process when the page opens (Public https URL of a PDF)
  - `level`: Compression level; smallest turns pages into images, so text is no longer selectable (`recommended` | `smaller` | `smallest`)
  - `kb`: Target size in KB (1 KB = 1000 bytes) (number from 1 to 204800)
- To finish: Results download through the page's download button. Batch processing needs the user to sign in.

### Make a passport or ID photo

- URL: `/tools/passport-photo?img={img}&spec={spec}&bg={bg}&out={out}&sheet={sheet}&kb={kb}&caption={caption}&date={date}&datefmt={datefmt}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/passport-photo?img=https://pixvibe.ai/agents/sample-candle.jpg&spec=us-passport&bg=keep
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `spec`: Document size and rules (`passport-size` | `2x2` | `1x1` | `3x4` | `tamano-infantil` | `br-5x7` | `br-evisa` | `us-passport` | `us-visa` | `us-dv` | `ca-passport` | `ca-pr-card` | `uk-passport` | `ie-passport` | `schengen` | `fr-passport` | `it-passport` | `es-dni` | `nl-passport` | `be-passport` | `at-passport` | `pl-passport` | `fi-passport` | `bg-id` | `tr-passport` | `cn-passport` | `cn-visa` | `hk-passport` | `tw-passport` | `sg-visa` | `jp-passport` | `jp-my-number` | `jp-residence` | `jp-resume` | `kr-arc` | `au-passport` | `za-passport` | `in-passport` | `in-neet-ug` | `in-jee-main` | `in-cuet-ug` | `in-upsc` | `in-kerala-psc` | `dz-passport` | `de-passport` | `mx-visa` | `in-passport-upload` | `in-oci` | `in-evisa` | `in-visa-regular`)
  - `bg`: Background. auto uses the document's default: most documents get their usual color, US passport and Singapore visa keep the original. A hex color always replaces it, keep never does. US passport rules do not allow changing the background. Some other authorities also reject edited photos (`auto` | `keep` | `ffffff`; auto, keep, or a 6-digit hex color without #, e.g. cfe3f7)
  - `out`: One photo, or a print sheet of copies (`single` | `sheet`)
  - `sheet`: Print sheet paper size (implies out=sheet) (`4x6` | `10x15` | `l` | `2l` | `a4` | `letter`)
  - `kb`: Target size of the single photo in KB (number from 1 to 102400)
  - `caption`: Text strip printed under the photo: off, name and date, or a name tag with a signature line. The name itself is typed on the page; there is no URL parameter for it (`off` | `name` | `tag`)
  - `date`: Date printed on the name-and-date strip (YYYY-MM-DD)
  - `datefmt`: How the date is printed: dmy 31-12-2026, dmy-slash 31/12/2026, dmy-dot 31.12.2026, mdy 12/31/2026, ymd 2026-12-31 (`dmy` | `dmy-slash` | `dmy-dot` | `mdy` | `ymd`)
- To finish: Results download through the page's download button. Batch processing needs the user to sign in.

### Clean up and resize a signature photo for an online form

- URL: `/tools/signature-resizer?img={img}&preset={preset}&w={w}&h={h}&unit={unit}&dpi={dpi}&minkb={minkb}&maxkb={maxkb}&fmt={fmt}&ink={ink}&clean={clean}&lines={lines}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/signature-resizer?img=https://pixvibe.ai/agents/sample-signature.jpg&preset=ibps
- Parameters:
  - `img`: Photo or scan of a signature on paper, processed when the page opens (Public https URL of an image)
  - `preset`: Exam upload size: pixels, file size and format. w, h, minkb, maxkb and fmt in the same URL override it (`ibps` | `ssc` | `rrb` | `upsc` | `gate-2027` | `jee-main-2027` | `neet-ug-2026` | `ctet-2026` | `tnpsc` | `india-post-gds` | `ibps-thumb` | `ibps-declaration`)
  - `w`: Width in the unit set by unit (px: 20 to 4000; cm, mm, in: decimals allowed)
  - `h`: Height in the unit set by unit (px: 20 to 4000; cm, mm, in: decimals allowed)
  - `unit`: Unit of w and h (`px` | `cm` | `mm` | `in`)
  - `dpi`: Print resolution saved in the file; also turns cm, mm and in into pixels (number from 72 to 600)
  - `minkb`: Smallest file size in KB; blank data is added to reach it (number from 0 to 10240)
  - `maxkb`: Largest file size in KB (number from 0 to 10240)
  - `fmt`: Output format (`jpg` | `png`)
  - `ink`: Ink color (`original` | `black`)
  - `clean`: Paper cleanup strength; 0 leaves the paper as it is, higher gives whiter paper but can lose faint strokes (number from 0 to 100)
  - `lines`: Ruled lines on the paper (`remove` | `keep`)
- To finish: The page finds the signature by itself; if it finds none it says so, and the frame can be dragged on the page. If a size limit cannot be met, the item shows data-pv-unmet=1 and nothing downloads by itself. Batch processing needs the user to sign in.

### Resize an image

- URL: `/tools/resize-image?img={img}&w={w}&h={h}&unit={unit}&dpi={dpi}&pct={pct}&max={max}&fit={fit}&preset={preset}&trim={trim}&margin={margin}&to={to}&q={q}&minkb={minkb}&maxkb={maxkb}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/resize-image?img=https://pixvibe.ai/agents/sample-candle.jpg&w=800
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `w`: Width in the unit set by unit (px if left out); only w or only h keeps the aspect ratio (px: whole number from 1 to 16383; cm, mm, in: decimals allowed)
  - `h`: Height in the unit set by unit (px if left out) (px: whole number from 1 to 16383; cm, mm, in: decimals allowed)
  - `unit`: Unit of w and h (`px` | `cm` | `mm` | `in`)
  - `dpi`: Print resolution saved in the file; also turns cm, mm and in into pixels. On its own it leaves the pixels unchanged (number from 72 to 1200)
  - `pct`: Scale in percent (number from 1 to 1000)
  - `max`: Longest side in px (number from 1 to 16383)
  - `fit`: How the image fills w x h (`cover` | `contain` | `stretch` | `pad`)
  - `preset`: Platform size preset (`1920x1080` | `1280x720` | `ig-square` | `ig-portrait` | `ig-tall` | `ig-story` | `yt-thumb-4k` | `yt-thumb` | `yt-shorts-thumb` | `fb-cover` | `avatar-512` | `avatar-256` | `amazon` | `etsy` | `shopify` | `ebay` | `mercadolibre`)
  - `trim`: Crop away empty borders first (`1` | `0`)
  - `margin`: Margin kept around the subject after trim, in percent (number from 0 to 30)
  - `to`: Output format (`source` | `png` | `jpg` | `webp` | `avif`)
  - `q`: Output quality (number from 10 to 100)
  - `minkb`: Smallest file size in KB; blank data is added to reach it and the picture stays the same (number from 1 to 10240)
  - `maxkb`: Largest file size in KB; overrides q (number from 1 to 10240)
- To finish: If a size limit cannot be met, the item shows data-pv-unmet=1 and nothing downloads by itself. Results download through the page's download button. Batch processing needs the user to sign in.

### Crop an image to a ratio or platform size

- URL: `/tools/crop-image?img={img}&ratio={ratio}&preset={preset}&fit={fit}&bg={bg}&angle={angle}&rotate={rotate}&to={to}&q={q}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/crop-image?img=https://pixvibe.ai/agents/sample-candle.jpg&ratio=1:1
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `ratio`: Aspect ratio (`original` | `1:1` | `circle` | `4:3` | `3:4` | `4:5` | `16:9` | `9:16` | `3:2` | `2:3`)
  - `preset`: Platform size preset (`ig-square` | `ig-portrait` | `ig-tall` | `ig-story` | `yt-thumb-4k` | `yt-thumb` | `yt-shorts-thumb` | `yt-banner` | `li-cover` | `li-page-cover` | `discord-banner` | `discord-server-banner` | `whatsapp-dp` | `fb-cover` | `x-header` | `avatar` | `passport` | `amazon` | `etsy` | `shopify` | `ebay` | `mercadolibre`)
  - `fit`: How the image meets the chosen ratio or preset (`cover` | `pad`)
  - `bg`: Edge fill, seen only where the image does not cover the frame (fit=pad) (`white` | `transparent` | `black` | `blur`; one of the listed names, or a hex color without #, e.g. ffcc00)
  - `angle`: Straighten by this many degrees, clockwise; negative is counterclockwise. Edges are cropped so no empty corners show (fit=pad fills them instead) (number from -45 to 45, one decimal)
  - `rotate`: Quarter turn, clockwise, before cropping (`90` | `180` | `270`)
  - `to`: Output format (`source` | `png` | `jpg` | `webp` | `avif`)
  - `q`: Output quality (number from 10 to 100)
- To finish: Without ratio, preset, angle or rotate the crop box is set by hand on the page. Results download through the page's download button. Batch processing needs the user to sign in.

### Upscale an image 2x or 4x

- URL: `/tools/image-upscaler?img={img}&scale={scale}&to={to}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/image-upscaler?img=https://pixvibe.ai/agents/sample-candle.jpg&scale=2
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `scale`: Upscale factor (`2` | `4`)
  - `to`: Output format (`source` | `png` | `jpg` | `webp`)
- To finish: Results download through the page's download button. Batch processing needs the user to sign in.

### Remove photo metadata (location, device, time)

- URL: `/tools/metadata-remover?img={img}&mode={mode}&fmt={fmt}&ai={ai}&view={view}&agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/metadata-remover?img=https://pixvibe.ai/agents/sample-candle.jpg&mode=gps
- Parameters:
  - `img`: Source image to load and process when the page opens (Public https URL of an image)
  - `mode`: Remove all private metadata, or only location (`all` | `gps`)
  - `fmt`: Output format. source (default) keeps the original format; jpg and tif are also accepted (`source` | `jpeg` | `png` | `webp` | `avif` | `tiff` | `bmp` | `gif` | `ico`)
  - `ai`: Also remove the AI-generated label. The page asks the user to confirm before removing it; without confirmation the label is kept (`remove`)
  - `view`: How the before/after metadata table is shown: grouped by category (default) or listed by original field name (`category` | `fields`)
- To finish: Results download through the page's download button. Batch processing needs the user to sign in.

### Compress a video to a target size

- URL: `/tools/video-compressor?agent={agent}&download={download}`
- Example: https://pixvibe.ai/tools/video-compressor?agent=claude-code
- To finish: The video file is uploaded on the page, and compression starts with the Compress button. Results download through the page's download button. Batch processing needs the user to sign in.

## More

- Full guide with every shortcut page (presets such as "Compress PDF to 200KB"): https://webforagents.org/site/pixvibe.ai/agent-fast-lane.md
- Why files do not leave the device, and how to check: https://pixvibe.ai/local-processing
