'use strict';

const fs = require('node:fs/promises');
const sharp = require('sharp');

async function inspect(file) {
  const { format, width, height, orientation, pages } = await sharp(file).metadata();
  if (!['png', 'jpeg', 'webp', 'avif', 'heif'].includes(format) || !width || !height || pages > 1) {
    throw Error('Expected a single still image in ' + file);
  }
  const rotated = orientation >= 5 && orientation <= 8;
  return { format, width: rotated ? height : width, height: rotated ? width : height };
}

function title(label, w, h) {
  const safe = label.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  const size = Math.min(Math.round(h * 0.5), Math.floor(w * 1.35 / label.length));
  return Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="' + w + '" height="' + h + '">' +
    '<text x="50%" y="' + Math.round((h + size * 0.68) / 2) + '" text-anchor="middle" ' +
    'font-family="Arial, Helvetica, sans-serif" font-weight="600" font-size="' + size +
    '" fill="#17191c">' + safe + '</text></svg>');
}

// Scale only the preview. A short final row is centered, never filled with repeats.
async function sheet(items, out) {
  if (items.length < 2 || items.length > 8) throw Error('Choose 2 to 8 images.');
  for (const { label } of items) {
    if (!label || label.length > 52 || /[\x00-\x1f]/.test(label)) throw Error('Invalid model label.');
  }
  const sizes = await Promise.all(items.map(i => inspect(i.file)));
  const ratios = sizes.map(s => s.width / s.height).sort((a, b) => a - b);
  const ratio = Math.max(0.52, Math.min(2.4, ratios[Math.floor(ratios.length / 2)]));
  const n = items.length;
  const cols = n <= 3 ? (ratio > 1.45 ? 1 : n) : (n === 4 || ratio > 1.45 ? 2 : 3);
  const rows = Math.ceil(n / cols);
  const w = Math.min(cols === 1 ? 1400 : 1000, Math.floor(2800 / cols), Math.floor(4200 * ratio / rows));
  const h = Math.round(w / ratio);
  const labelH = Math.round(w * 0.085);
  const gap = Math.round(w * 0.018);
  const width = cols * (w + gap) - gap;
  const height = rows * (h + labelH + gap) - gap;
  const layers = [];
  for (const [index, { label, file }] of items.entries()) {
    const row = Math.floor(index / cols);
    const missing = Math.max(0, (row + 1) * cols - n);
    const left = Math.round((index % cols + missing / 2) * (w + gap));
    const top = row * (labelH + h + gap);
    const input = await sharp(file).rotate().resize(w, h, { fit: 'contain', background: 'white' })
      .flatten({ background: 'white' }).png().toBuffer();
    layers.push({ input: title(label, w, labelH), left, top }, { input, left, top: top + labelH });
  }
  const jpeg = await sharp({ create: { width, height, channels: 3, background: 'white' } })
    .composite(layers).jpeg({ quality: 92, chromaSubsampling: '4:4:4' }).toBuffer();
  await fs.writeFile(out, jpeg, { flag: 'wx', mode: 0o600 });
  return { file: out, width, height, originals: items.map((i, n) => ({ ...i, ...sizes[n] })) };
}

module.exports = { inspect, sheet };
