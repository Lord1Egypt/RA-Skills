// Writes a numbered proof of an episode: a page with the real lettering, and the same as text.
// Pictures are copied under a name made from their contents, so an old proof keeps showing
// what its reader saw after a panel is drawn again.

const fs = require('fs');
const path = require('path');
const { createHash } = require('crypto');
const { GAP_WIDTHS, textBox, tailOf } = require('./lettering');

const STYLE = path.join(__dirname, 'lettering.css');
const PAGE_STYLE = `
  :root { --ink: #1f1b16; --paper-raised: #fdfbf7; --font-ui: "Barlow Semi Condensed", "Arial Narrow", system-ui, sans-serif; --font-display: "Barlow Condensed", "Arial Narrow", system-ui, sans-serif; }
  body { margin: 0; background: #f3f0ea; color: var(--ink); }
  h1 { margin: 2.5rem 1rem; font: 600 2rem/1.1 var(--font-display); text-align: center; }
  figure { margin: 0; }
  img { display: block; width: 100%; height: auto; }
  p { margin: 0; }
  .number { position: absolute; left: 0; top: 0; padding: 2px 6px; font: 12px/1.4 monospace; background: #fff; opacity: 0.75; }`;

const escapeHtml = (text) => text.replace(/[&<>"]/g, (char) => `&#${char.charCodeAt(0)};`);
const hashOf = (bytes) => createHash('sha256').update(bytes).digest('hex').slice(0, 12);

function tailShape(text, ratio) {
  const tail = tailOf(text, ratio);
  if (!tail) return '';
  if (tail.kind === 'speech') return `<path d="${tail.path}"/>`;
  return tail.dots.map(({ x, y, r }) => `<circle cx="${x}" cy="${y}" r="${r}"/>`).join('');
}

function lettering(text) {
  const { left, top, maxWidth, long } = textBox(text);
  return `<p class="comic-text" data-kind="${text.kind}" data-long="${long}" style="left:${left}%;top:${top}%;--widest:${maxWidth}cqw">${escapeHtml(text.text)}</p>`;
}

function figure({ picture, size, gap, text }, i) {
  const ratio = size.height / size.width;
  const letters = `<div class="comic-letters"><svg viewBox="0 0 100 ${100 * ratio}">${text.map((t) => tailShape(t, ratio)).join('')}</svg>${text.map(lettering).join('')}</div>`;
  return `<figure class="comic-panel" style="margin-top:${i === 0 ? 0 : GAP_WIDTHS[gap]}cqw"><img src="${picture}" alt="Panel ${i + 1}" width="${size.width}" height="${size.height}">${text.length ? letters : ''}<span class="number">${i + 1}</span></figure>`;
}

function pageOf(title, panels) {
  return `<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escapeHtml(title)}</title>
<style>${PAGE_STYLE}
${fs.readFileSync(STYLE, 'utf8')}</style>
<h1>${escapeHtml(title)}</h1>
<main style="overflow-x:clip"><div class="comic-strip">
${panels.map(figure).join('\n')}
</div></main>
`;
}

function describeText({ kind, speaker, text, x, y, off, tail }) {
  const who = speaker ? `${speaker} (${kind}${off ? ', outside the picture' : ''})` : kind;
  return `- ${who} at ${x}% across, ${y}% down${tail ? `, points at ${tail.x}% across, ${tail.y}% down` : ''}: ${text}`;
}

function textOf(title, panels, page) {
  const sections = panels.map(({ picture, gap, text }, i) => {
    const words = text.length ? text.map(describeText) : ['- no words'];
    return [`## Panel ${i + 1}`, `Picture: ${picture}`, ...(i ? [`Space above: ${gap}`] : []), ...words].join('\n');
  });
  return `# ${title}\n\nPage with the lettering in place: ${page}\n\n${sections.join('\n\n')}\n`;
}

function latestVersion(dir, name) {
  const versions = fs.readdirSync(dir).map((file) => file.startsWith(`${name}-v`) && Number(file.match(/-v(\d+)\.html$/)?.[1]));
  return Math.max(0, ...versions.filter(Boolean));
}

function writeProof(file, { title, panels }) {
  const dir = path.join(path.dirname(file), 'proofs');
  const name = path.basename(file, '.json');
  fs.mkdirSync(path.join(dir, 'pictures'), { recursive: true });
  const copied = panels.map((panel) => {
    const bytes = fs.readFileSync(panel.file);
    const picture = `pictures/${hashOf(bytes)}${path.extname(panel.file).toLowerCase()}`;
    if (!fs.existsSync(path.join(dir, picture))) fs.writeFileSync(path.join(dir, picture), bytes);
    return { ...panel, picture };
  });

  const page = pageOf(title, copied);
  const latest = latestVersion(dir, name);
  const same = latest > 0 && fs.readFileSync(path.join(dir, `${name}-v${latest}.html`), 'utf8') === page;
  const base = `${name}-v${same ? latest : latest + 1}`;
  const paths = Object.fromEntries(['html', 'md'].map((ext) => [ext, path.resolve(dir, `${base}.${ext}`)]));
  fs.writeFileSync(paths.html, page);
  fs.writeFileSync(paths.md, textOf(title, copied, `${base}.html`));
  return { page: paths.html, text: paths.md, notes: path.resolve(dir, `${base}-notes.md`) };
}

module.exports = { writeProof };
