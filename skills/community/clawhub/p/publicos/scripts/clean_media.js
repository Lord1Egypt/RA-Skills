// What a phone or a camera writes about a picture or a video beside the picture itself (the place, the date, the
// device, its owner, a thumbnail of the uncropped original) does not belong in a public file: upload.js passes every
// file through here first. Pixels and sound are not touched or encoded again; what is kept is what is needed to draw
// it: size, colours, animation, and which way is up. The PublicOS apps do the same.
//   const { cleanMedia, cleanMediaName } = require('./clean_media.js');
//   cleanMedia(buffer)  -> a clean copy. JPEG, PNG, WebP, GIF, HEIC, AVIF, MP4, MOV, M4A, WebM; anything else comes back as it is.
// Throws when one of these is broken in a way that hides what is in it. No dependencies beyond Node.
const zlib = require('node:zlib');

const at = (b, i, s) => i >= 0 && i + s.length <= b.length && b.toString('latin1', i, i + s.length) === s;
const u64 = (b, i) => b.readUInt32BE(i) * 0x100000000 + b.readUInt32BE(i + 4);
const cut = (b, from, to) => b.subarray(from, Math.min(to, b.length));
const blank = (b, from, to, v = 0) => { if (from < b.length && from < to) b.fill(v, from, Math.min(to, b.length)); };

function cleanMedia(bytes) {
  const b = Buffer.from(bytes); // a copy: some formats are emptied in place
  if (b.length < 16) return b;
  try {
    if (b.readUInt16BE(0) === 0xffd8 && b[2] === 0xff) return jpeg(b);
    if (b.readUInt32BE(0) === 0x89504e47) return png(b);
    if (at(b, 0, 'GIF8')) return gif(b);
    if (at(b, 0, 'RIFF') && at(b, 8, 'WEBP')) return webp(b);
    if (at(b, 4, 'ftyp')) return boxes(b);
    if (b.readUInt32BE(0) === 0x1a45dfa3) return webm(b);
    return b;
  } catch (e) { throw new Error(`this file is damaged and its metadata could not be removed, so it is not sent (${e.message})`); }
}

/** A phone's own file name tells the date, the device or the app it came from. A document or a song keeps its name. */
function cleanMediaName(name, mime) {
  if (!/^(image|video)\//.test(mime)) return name;
  const ext = /\.([A-Za-z0-9]{1,5})$/.exec(name);
  return ext ? `media.${ext[1].toLowerCase()}` : 'media';
}

// ---- which way is up: the orientation (2 to 8) in the EXIF block at t, or 1
function turnOf(b, t, end) {
  if (t + 8 > end) return 1;
  const le = at(b, t, 'II');
  const u16 = (i) => (le ? b.readUInt16LE(i) : b.readUInt16BE(i)), u32 = (i) => (le ? b.readUInt32LE(i) : b.readUInt32BE(i));
  if (u16(t + 2) !== 42) return 1;
  const ifd = t + u32(t + 4);
  if (ifd + 2 > end) return 1;
  for (let i = 0, n = u16(ifd); i < n; i++) {
    const e = ifd + 2 + 12 * i;
    if (e + 12 > end) return 1;
    if (u16(e) === 0x0112) { const v = u16(e + 8); return v >= 1 && v <= 8 ? v : 1; }
  }
  return 1;
}
// an EXIF block that says which way is up, and nothing else
const onlyTurn = (turn) => Buffer.from([0x4d, 0x4d, 0, 42, 0, 0, 0, 8, 0, 1, 1, 0x12, 0, 3, 0, 0, 0, 1, 0, turn, 0, 0, 0, 0, 0, 0]);

function jpeg(b) {
  const head = [b.subarray(0, 2)], rest = [];
  let turn = 1, i = 2;
  while (i + 4 <= b.length) {
    if (b[i] !== 0xff) { i++; continue; }              // between two segments; readers skip it too
    const m = b[i + 1];
    if (m === 0xff) { i++; continue; }
    if (m === 0xd9) break;                             // the end; phones add a second picture or a video after it
    if (m === 0 || m === 1 || (m >= 0xd0 && m <= 0xd8)) { i += 2; continue; }
    const body = i + 4, end = i + 2 + b.readUInt16BE(i + 2);
    if (end < body) throw new Error('not a JPEG');
    if (m === 0xe0 && at(b, body, 'JFIF\0')) head.push(cut(b, i, end)); // has to come first
    else if (m === 0xe1) { if (at(b, body, 'Exif\0\0') && turn === 1) turn = turnOf(b, body + 6, Math.min(end, b.length)); }
    else if ((m & 0xf0) === 0xe0 || m === 0xfe) {      // of the rest, only the colours
      if ((m === 0xe2 && at(b, body, 'ICC_PROFILE\0')) || (m === 0xee && at(b, body, 'Adobe'))) rest.push(cut(b, i, end));
    } else if (m === 0xda) {                           // the picture's own data, up to the next marker
      let k = end;
      while (k + 1 < b.length && !(b[k] === 0xff && b[k + 1] !== 0 && b[k + 1] !== 0xff && (b[k + 1] & 0xf8) !== 0xd0)) k++;
      if (k + 1 >= b.length) k = b.length;             // cut short: all there is
      rest.push(cut(b, i, k)); i = k; continue;
    } else rest.push(cut(b, i, end));
    i = end;
  }
  if (turn !== 1) { const t = onlyTurn(turn); head.push(Buffer.from([0xff, 0xe1, 0, t.length + 8]), Buffer.from('Exif\0\0', 'latin1'), t); }
  return Buffer.concat([...head, ...rest, Buffer.from([0xff, 0xd9])]);
}

const PNG_KEEP = new Set(['IHDR', 'PLTE', 'IDAT', 'IEND', 'tRNS', 'gAMA', 'cHRM', 'sRGB', 'iCCP', 'cICP', 'mDCV', 'cLLI', 'sBIT', 'bKGD', 'pHYs', 'acTL', 'fcTL', 'fdAT']);
function png(b) {
  const out = [b.subarray(0, 8)]; let turn = 1;
  // the turn may come after the picture, so it is looked for first
  for (let i = 8; i + 12 <= b.length; i += 12 + b.readUInt32BE(i)) if (at(b, i + 4, 'eXIf')) turn = turnOf(b, i + 8, Math.min(i + 8 + b.readUInt32BE(i), b.length));
  for (let i = 8; i + 12 <= b.length;) {
    const n = b.readUInt32BE(i), type = b.toString('latin1', i + 4, i + 8);
    if (PNG_KEEP.has(type)) out.push(cut(b, i, i + 12 + n));
    if (type === 'IHDR' && turn !== 1) {
      const body = Buffer.concat([Buffer.from('eXIf'), onlyTurn(turn)]), size = Buffer.alloc(4), crc = Buffer.alloc(4);
      size.writeUInt32BE(body.length - 4); crc.writeUInt32BE(crc32(body)); out.push(size, body, crc);
    }
    if (type === 'IEND') break;
    i += 12 + n;
  }
  return Buffer.concat(out);
}
function crc32(b) {
  if (zlib.crc32) return zlib.crc32(b); // Node 20.15 / 22.2 and later
  let c = 0xffffffff;
  for (const x of b) { c ^= x; for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xedb88320 : c >>> 1; }
  return (c ^ 0xffffffff) >>> 0;
}

const WEBP_KEEP = new Set(['VP8 ', 'VP8L', 'ALPH', 'ANIM', 'ANMF', 'ICCP']);
function webp(b) {
  const out = []; let first = null, turn = 1; // first = VP8X: says which parts there are
  for (let i = 12; i + 8 <= b.length;) {
    const n = b.readUInt32LE(i + 4), type = b.toString('latin1', i, i + 4), end = i + 8 + n + (n & 1);
    if (type === 'VP8X') first = Buffer.from(cut(b, i, end));
    else if (type === 'EXIF') turn = turnOf(b, i + 8 + (at(b, i + 8, 'Exif\0\0') ? 6 : 0), Math.min(end, b.length));
    else if (WEBP_KEEP.has(type)) out.push(cut(b, i, end));
    i = end;
  }
  if (first) {
    if (first.length < 9) throw new Error('not a WebP');
    first[8] &= ~0x0c; // no EXIF, no XMP
    if (turn !== 1) { const t = onlyTurn(turn); first[8] |= 0x08; out.push(Buffer.from('EXIF'), Buffer.from([t.length, 0, 0, 0]), t); }
    out.unshift(first);
  }
  const body = Buffer.concat(out), head = Buffer.from('RIFF\0\0\0\0WEBP', 'latin1');
  head.writeUInt32LE(4 + body.length, 4);
  return Buffer.concat([head, body]);
}

function gif(b) {
  const table = (flags) => ((flags & 0x80) === 0 ? 0 : 3 << ((flags & 7) + 1));
  const blocks = (i) => { while (i < b.length && b[i] !== 0) i += b[i] + 1; return i + 1; };
  let i = 13 + table(b[10]); const out = [cut(b, 0, i)];
  while (i + 1 < b.length && b[i] !== 0x3b) {
    let end, keep = true;
    if (b[i] === 0x2c) { if (i + 9 >= b.length) throw new Error('not a GIF'); end = blocks(i + 11 + table(b[i + 9])); }
    else if (b[i] === 0x21) {
      end = blocks(i + 2); const kind = b[i + 1];
      keep = kind === 0xf9 || kind === 0x01 ||         // timing, text
        (kind === 0xff && (at(b, i + 3, 'NETSCAPE2.0') || at(b, i + 3, 'ANIMEXTS1.0') || at(b, i + 3, 'ICCRGBG1012'))); // how many times it plays, and colours
    } else break;                                      // not part of the picture
    if (keep) out.push(cut(b, i, end));
    i = end;
  }
  return Buffer.concat([...out, Buffer.from([0x3b])]);
}

// ---- HEIC, AVIF, MP4, MOV, M4A: in boxes. What goes is emptied where it is, so every other part stays at the place the file says it is at
function list(b, from, to) {
  const out = [];
  for (let i = from; i + 8 <= to;) {
    let n = b.readUInt32BE(i), head = 8;
    if (n === 1 && i + 16 <= to) { n = u64(b, i + 8); head = 16; }
    else if (n === 0) n = to - i;                      // up to the end
    if (n < head) { blank(b, i, to); break; }          // not a box: nothing reads it
    const end = Math.min(i + n, to);
    out.push({ type: b.toString('latin1', i + 4, i + 8), at: i, body: i + head, end });
    i = end;
  }
  return out;
}
const empty = (b, x) => { b.write('free', x.at + 4, 'latin1'); blank(b, x.body, x.end); };
const noTimes = (b, x) => blank(b, x.body + 4, x.body + (b[x.body] === 1 ? 20 : 12)); // when it was made and changed
const PICTURES = new Set(['heic', 'heix', 'heim', 'heis', 'hevc', 'hevx', 'mif1', 'msf1', 'avif', 'avis']);
const TOP_KEEP = new Set(['ftyp', 'styp', 'mdat', 'moof', 'mfra', 'sidx', 'ssix', 'wide']);

function boxes(b) {
  const picture = PICTURES.has(b.toString('latin1', 8, 12));
  for (const x of list(b, 0, b.length)) {
    if (x.type === 'moov') {
      for (const y of list(b, x.body, x.end)) {
        if (y.type === 'mvhd') noTimes(b, y);
        else if (y.type === 'trak') track(b, y);
        else if (y.type !== 'mvex' && y.type !== 'iods') empty(b, y);
      }
    } else if (x.type === 'meta' && picture) items(b, x);
    else if (!TOP_KEEP.has(x.type)) empty(b, x);
  }
  return b;
}
function track(b, trak) {
  const parts = list(b, trak.body, trak.end);
  const media = parts.filter((x) => x.type === 'mdia').flatMap((x) => list(b, x.body, x.end));
  const hdlr = media.find((x) => x.type === 'hdlr');
  if (!hdlr || !['vide', 'soun', 'pict', 'auxv'].includes(b.toString('latin1', hdlr.body + 8, hdlr.body + 12))) {
    for (const x of media) if (x.type === 'minf') samples(b, x); // positions, faces, a drone's subtitles: the track and what it points at
    empty(b, trak); return;
  }
  for (const x of parts) { if (x.type === 'tkhd') noTimes(b, x); else if (!['edts', 'mdia', 'tapt'].includes(x.type)) empty(b, x); }
  for (const x of media) { if (x.type === 'mdhd') noTimes(b, x); else if (!['hdlr', 'minf', 'elng'].includes(x.type)) empty(b, x); }
}
function samples(b, minf) { // blanks the data of a track that goes
  const stbl = list(b, minf.body, minf.end).find((x) => x.type === 'stbl'); if (!stbl) return;
  const by = Object.fromEntries(list(b, stbl.body, stbl.end).map((x) => [x.type, x]));
  const sizes = by.stsz, runs = by.stsc, chunks = by.stco || by.co64; if (!sizes || !runs || !chunks) return;
  const same = b.readUInt32BE(sizes.body + 4), count = b.readUInt32BE(sizes.body + 8);
  const nRuns = b.readUInt32BE(runs.body + 4), nChunks = b.readUInt32BE(chunks.body + 4); if (!nRuns) return;
  for (let c = 0, k = 0, run = 0; c < nChunks && k < count; c++) {
    while (run + 1 < nRuns && b.readUInt32BE(runs.body + 8 + 12 * (run + 1)) <= c + 1) run++;
    const from = chunks.type === 'stco' ? b.readUInt32BE(chunks.body + 8 + 4 * c) : u64(b, chunks.body + 8 + 8 * c);
    let to = from;
    for (let i = b.readUInt32BE(runs.body + 12 + 12 * run); i > 0 && k < count; i--, k++) to += same || b.readUInt32BE(sizes.body + 12 + 4 * k);
    blank(b, from, to);
  }
}
function items(b, meta) { // a HEIC or AVIF keeps what is said about the picture as items beside it
  const parts = list(b, meta.body + 4, meta.end), about = new Map();
  for (const x of parts) if (x.type === 'iinf') for (const e of list(b, x.body + (b[x.body] === 0 ? 6 : 8), x.end)) {
    const v = b[e.body]; if (e.type !== 'infe' || v < 2) continue;
    const type = b.toString('latin1', e.body + (v === 2 ? 8 : 10), e.body + (v === 2 ? 12 : 14));
    if (['Exif', 'mime', 'uri '].includes(type)) about.set(v === 2 ? b.readUInt16BE(e.body + 4) : b.readUInt32BE(e.body + 4), type);
  }
  const inside = parts.find((x) => x.type === 'idat');
  for (const x of parts) {
    if (x.type === 'udta' || x.type === 'uuid') empty(b, x);
    if (x.type !== 'iloc' || !about.size) continue;
    const v = b[x.body]; let i = x.body + 6;
    const s = b.readUInt16BE(x.body + 4), offset = s >> 12, length = (s >> 8) & 15, base = (s >> 4) & 15, index = v === 0 ? 0 : s & 15;
    if ([offset, length, base, index].some((n) => n !== 0 && n !== 4 && n !== 8)) throw new Error('not a HEIC');
    const read = (n) => { const r = n === 0 ? 0 : n === 4 ? b.readUInt32BE(i) : u64(b, i); i += n; return r; };
    const small = (long) => { const r = long ? b.readUInt32BE(i) : b.readUInt16BE(i); i += long ? 4 : 2; return r; };
    for (let left = small(v === 2); left > 0; left--) {
      const id = small(v === 2), how = v === 0 ? 0 : small(false) & 15;
      i += 2;                                          // which file: always this one
      const start = read(base), type = about.get(id);
      for (let n = small(false), k = 0; k < n; k++) {
        read(index);
        const from = start + read(offset) + (how === 1 ? (inside ? inside.body : b.length) : 0), size = read(length);
        if (!type || how > 1) continue;
        blank(b, from, size === 0 ? b.length : from + size, type === 'Exif' ? 0 : 0x20);
        // an EXIF block with nothing in it, so that readers find one
        if (type === 'Exif' && k === 0 && size >= 18 && from + 18 <= b.length) Buffer.from([0, 0, 0, 0, 0x4d, 0x4d, 0, 42, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0]).copy(b, from);
      }
    }
  }
}

// ---- WebM: each part is its id, its size, then what it holds. A size of all ones is "not known" (a live recording): it goes on to the end
const lead = (v) => { for (let n = 1; n <= 8; n++) if (v & (0x100 >> n)) return n; return 9; };
const WEBM_GO = new Set([0x1254c367, 0x1941a469, 0x7ba9, 0x4461, 0x7384, 0x73a4, 0xec]); // tags, attachments, title, date, file name, id
function webm(b) {
  const walk = (from, to) => {
    for (let i = from; i + 2 <= to;) {
      const idLen = lead(b[i]); if (idLen > 4 || i + idLen >= to) return;
      const id = b.readUIntBE(i, idLen), s = i + idLen, n = lead(b[s]); if (n > 8 || s + n > to) return;
      let size = b[s] & (0xff >> n), unknown = size === 0xff >> n;
      for (let k = 1; k < n; k++) { size = size * 256 + b[s + k]; unknown = unknown && b[s + k] === 0xff; }
      const body = s + n, end = unknown || body + size > to ? to : body + size;
      if (id === 0x18538067 || id === 0x1549a966 || (id === 0x1f43b675 && unknown)) walk(body, end); // the file, about it, a live cluster
      else if (WEBM_GO.has(id)) nothing(b, i, end);
      else if (id === 0x4d80 || id === 0x5741) blank(b, body, end, 0x20); // the program that made it: has to be there
      i = end;
    }
  };
  walk(0, b.length);
  return b;
}
function nothing(b, from, end) {
  const n = end - from; blank(b, from, end); b[from] = 0xec;
  if (n < 9) { b[from + 1] = 0x80 | (n - 2); return; }
  b[from + 1] = 0x01;
  for (let k = 8, left = n - 9; k > 1; k--) { b[from + k] = left & 255; left = Math.floor(left / 256); }
}

module.exports = { cleanMedia, cleanMediaName };
