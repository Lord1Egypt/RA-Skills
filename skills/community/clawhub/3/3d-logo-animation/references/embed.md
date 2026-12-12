# Embedding a 3D logo export

`scripts/embed_snippet.py <file>` writes these with the file's real width, height and duration. The patterns:

## Contents

1. Video (MP4)
2. Reduced motion
3. React and Next.js
4. GIF
5. PNG still
6. GLB and USDZ (3D and AR)
7. WordPress and Markdown

## 1. Video (MP4)

A muted, looping, inline hero video. `muted` and `playsinline` let it start by itself on phones; the poster shows while
it loads.

```html
<video autoplay muted loop playsinline preload="metadata" width="1920" height="1080"
       poster="/media/acme-logo.png" aria-label="Acme logo animation" style="max-width:100%;height:auto">
  <source src="/media/acme-logo-16x9.mp4" type="video/mp4">
</video>
```

- Use the 16:9 export (1920 x 1080) for a wide hero and the 1:1 export (1080 x 1080) for a card or sidebar.
- The Loop motion repeats without a seam; other motions end on the logo and restart.
- Take the poster from the same tool as a PNG still, so the first frame and the poster match.

## 2. Reduced motion

Respect people who ask their system for less motion: show the poster instead of the loop.

```html
<script>
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
    document.querySelectorAll('video[autoplay]').forEach((v) => { v.removeAttribute('autoplay'); v.pause(); });
  }
</script>
```

## 3. React and Next.js

```jsx
export function LogoHero() {
  return (
    <video autoPlay muted loop playsInline preload="metadata" width={1920} height={1080}
           poster="/media/acme-logo.png" aria-label="Acme logo animation" style={{ maxWidth: '100%', height: 'auto' }}>
      <source src="/media/acme-logo-16x9.mp4" type="video/mp4" />
    </video>
  );
}
```

In Next.js, put the files in `public/media/` and reference them as `/media/...`.

## 4. GIF

```html
<img src="/media/acme-spin.gif" alt="Acme logo turning in 3D" width="320" height="320" loading="lazy" decoding="async">
```

- The GIF is 640 px wide; show it at 320 px or smaller so it stays crisp on high-resolution screens.
- Email signature: upload the GIF to a public address and use that address; email cannot embed a local file. Keep it
  light; `embed_snippet.py --use email` prints an `ffmpeg` command for a smaller copy when the file is heavy.
- For the sharpest, lightest result on a web page, the MP4 as a muted looping video beats the GIF.

## 5. PNG still

```html
<img src="/media/acme-3d.png" alt="Acme logo in 3D" width="1280" height="720" loading="lazy" decoding="async"
     style="max-width:100%;height:auto">
```

Export with the background None for a transparent PNG that sits on any page color. The 16:9 still is 2560 x 1440;
set `width` and `height` to the size it shows at, keeping that ratio.

## 6. GLB and USDZ (3D and AR)

`<model-viewer>` pinned to an exact version, so the page never changes by itself:

```html
<script type="module" src="https://cdn.jsdelivr.net/npm/@google/model-viewer@4.4.0/dist/model-viewer.min.js"></script>
<model-viewer src="/media/acme-logo.glb" ios-src="/media/acme-logo.usdz" alt="Acme logo in 3D"
              camera-controls auto-rotate ar ar-modes="webxr scene-viewer quick-look"
              shadow-intensity="1" style="width:100%;height:420px;background:transparent"></model-viewer>
```

- The GLB shows on the page and opens in AR on Android; the USDZ opens in AR Quick Look on iPhone and iPad.
- Serve `.glb` as `model/gltf-binary` and `.usdz` as `model/vnd.usdz+zip` if the host does not already.
- In React, load the script once (for example in the page head) and render `<model-viewer>` as a custom element.

## 7. WordPress and Markdown

- WordPress: upload the MP4 to the Media Library and use the Video block with Autoplay, Loop, Muted and Playback
  inline switched on; for the GIF, the Image block.
- Markdown (a README): `![Acme logo turning in 3D](media/acme-spin.gif)`. GitHub plays GIFs inline.
