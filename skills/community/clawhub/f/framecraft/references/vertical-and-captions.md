# Vertical clips and captions

## Frame and safe zones (9:16)

`<html data-width="1080" data-height="1920" data-fps="30">`

YouTube Shorts, TikTok and Reels draw buttons and captions over the edges. Keep text and faces inside:

- top 12 % (230 px) clear of key text (account name, search bar)
- bottom 20 % (385 px) clear (description, music line, progress bar)
- right 12 % (130 px) clear (like, comment, share buttons)
- left 6 % margin

So the safe text area is roughly `x 65-950, y 230-1535`. Size headlines to the width (90-130 px for a few words),
body at least 52 px. The hook must be on screen by 1.5 s.

## Word-by-word captions from a transcript

Most speech-to-text tools (faster-whisper, whisper.cpp, Deepgram, AssemblyAI, ElevenLabs) can give word timings.
Save them as `words.json`: `[{ "word": "Bridges", "start": 0.12, "end": 0.48 }, ...]`, then build the captions with
a script. Elements created before the page loads become clips like written HTML.

```html
<div id="captions"></div>
<style>
  #captions { position: absolute; left: 65px; right: 130px; top: 1180px; text-align: center; }
  .cap { position: absolute; left: 0; right: 0; font: 900 92px/1.05 Inter, Arial, sans-serif; color: #fff;
         -webkit-text-stroke: 10px #000; paint-order: stroke fill; text-transform: uppercase; }
  .cap .now { color: #ffd23f; }
</style>
<script>
  // words.json pasted inline, or loaded with a synchronous request in a <script> tag you generate
  const words = [{ word: 'Bridges', start: 0.12, end: 0.48 }, { word: 'can', start: 0.48, end: 0.62 } /* ... */];
  // group 1-3 words per caption, break on pauses > 0.35 s or punctuation
  const groups = [];
  for (const w of words) {
    const g = groups[groups.length - 1];
    if (g && g.length < 3 && w.start - g[g.length - 1].end < 0.35 && !/[.!?,]$/.test(g[g.length - 1].word)) g.push(w);
    else groups.push([w]);
  }
  const box = document.getElementById('captions');
  groups.forEach((g, gi) => {
    const next = groups[gi + 1];
    const start = g[0].start, end = next ? Math.min(next[0].start, g[g.length - 1].end + 0.6) : g[g.length - 1].end + 0.6;
    const cap = document.createElement('div');
    cap.className = 'cap';
    cap.dataset.start = start.toFixed(3);
    cap.dataset.dur = (end - start).toFixed(3);
    cap.dataset.in = 'pop 0.18';
    g.forEach((w, i) => {
      const s = document.createElement('span');
      s.textContent = w.word + (i < g.length - 1 ? ' ' : '');
      cap.appendChild(s);
      // the word being said turns yellow
      s.dataset.hl = (w.start - start).toFixed(3);
    });
    box.appendChild(cap);
  });
  fc.onFrame((t) => {
    for (const cap of box.children) {
      const local = t - Number(cap.dataset.start);
      for (const s of cap.children) s.classList.toggle('now', local >= Number(s.dataset.hl));
    }
  });
</script>
<audio src="voice.wav"></audio>
```

Without word timings, split the script evenly over the voice's length as a draft and tell the user the captions
are approximate.

## Vertical layout patterns

- **Stacked**: hook headline at the top of the safe area, visual in the middle, captions below the middle.
- **Big number**: one giant figure centred, label above, source line small at the bottom of the safe area.
- **Split**: top half "before", bottom half "after", a wipe between them.

Check vertical videos with `framecraft check`: the frame-edge and small-text checks still apply; look at the contact
sheet for anything in the bottom fifth.
