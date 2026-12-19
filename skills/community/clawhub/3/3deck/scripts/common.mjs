// Shared helpers for the 3deck scripts. Node.js 22+, no packages.
import fs from 'node:fs';

// ---------- files ----------
// Text files are read with their line endings made \n, so a deck saved on Windows builds the same as one saved elsewhere.
export const readText = p => fs.readFileSync(p, 'utf8').replace(/\r\n?/g, '\n');
export const isFile = p => { try { return fs.statSync(p).isFile(); } catch { return false; } };

export const die = (who, msg) => { process.stderr.write(`${who}: ${msg}\n`); process.exit(1); };

// ---------- plain values ----------
export const isObj = v => v !== null && typeof v === 'object' && !Array.isArray(v);
// a key that is present (even when its value is null) wins over the default
export const get = (o, k, dflt) => (isObj(o) && Object.prototype.hasOwnProperty.call(o, k) ? o[k] : dflt);
// empty lists, empty objects, 0 and "" count as "nothing", as they do in a config written by hand
export const truthy = v => !(v === undefined || v === null || v === false || v === 0 || v === '' ||
  (Array.isArray(v) && !v.length) || (isObj(v) && !Object.keys(v).length));

// A value as it reads in a message: strings in single quotes, lists in brackets.
export const repr = v => {
  if (typeof v === 'string') {
    const q = v.includes("'") && !v.includes('"') ? '"' : "'";
    let s = '';
    for (const ch of v) {
      const c = ch.codePointAt(0);
      if (ch === '\\') s += '\\\\';
      else if (ch === q) s += '\\' + q;
      else if (ch === '\n') s += '\\n';
      else if (ch === '\r') s += '\\r';
      else if (ch === '\t') s += '\\t';
      else if (c < 0x20 || c === 0x7f) s += '\\x' + c.toString(16).padStart(2, '0');
      else s += ch;
    }
    return q + s + q;
  }
  if (v === null || v === undefined) return 'None';
  if (v === true) return 'True';
  if (v === false) return 'False';
  if (Array.isArray(v)) return '[' + v.map(repr).join(', ') + ']';
  if (isObj(v)) return '{' + Object.entries(v).map(([k, x]) => repr(k) + ': ' + repr(x)).join(', ') + '}';
  return String(v);
};

// JSON on one line with a space after "," and ":" (the runtime config embedded in a built deck)
export const dumps = v => {
  if (Array.isArray(v)) return '[' + v.map(dumps).join(', ') + ']';
  if (isObj(v)) return '{' + Object.entries(v).filter(([, x]) => x !== undefined).map(([k, x]) => JSON.stringify(k) + ': ' + dumps(x)).join(', ') + '}';
  if (v === undefined) return 'null';
  return JSON.stringify(v);
};

// ---------- HTML ----------
const ENT = {
  amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', ensp: ' ', emsp: ' ', thinsp: ' ',
  ndash: '–', mdash: '—', hellip: '…', lsquo: '‘', rsquo: '’', sbquo: '‚', ldquo: '“',
  rdquo: '”', bdquo: '„', laquo: '«', raquo: '»', lsaquo: '‹', rsaquo: '›', middot: '·',
  bull: '•', copy: '©', reg: '®', trade: '™', times: '×', divide: '÷', deg: '°',
  plusmn: '±', minus: '−', le: '≤', ge: '≥', ne: '≠', asymp: '≈', infin: '∞',
  larr: '←', rarr: '→', uarr: '↑', darr: '↓', harr: '↔', lArr: '⇐', rArr: '⇒',
  hArr: '⇔', para: '¶', sect: '§', dagger: '†', Dagger: '‡', permil: '‰', prime: '′',
  Prime: '″', euro: '€', pound: '£', yen: '¥', cent: '¢', frac12: '½', frac14: '¼',
  frac34: '¾', sup1: '¹', sup2: '²', sup3: '³', micro: 'µ', check: '✓', cross: '✗',
  star: '☆', starf: '★', hearts: '♥', iexcl: '¡', iquest: '¿', shy: '­', zwj: '‍',
  zwnj: '‌', lrm: '‎', rlm: '‏', sum: '∑', prod: '∏', radic: '√', alpha: 'α',
  beta: 'β', gamma: 'γ', delta: 'δ', Delta: 'Δ', pi: 'π', mu: 'μ', sigma: 'σ',
  Omega: 'Ω', omega: 'ω', lambda: 'λ', theta: 'θ', eacute: 'é', egrave: 'è',
  aacute: 'á', agrave: 'à', uuml: 'ü', ouml: 'ö', auml: 'ä', szlig: 'ß', ccedil: 'ç',
  ntilde: 'ñ',
};
export const unescape = s => s.indexOf('&') < 0 ? s : s.replace(/&(#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);?/g, (m, e) => {
  if (e[0] === '#') {
    const c = e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
    return c > 0 && c <= 0x10ffff && !(c >= 0xd800 && c <= 0xdfff) ? String.fromCodePoint(c) : '�';
  }
  return Object.prototype.hasOwnProperty.call(ENT, e) && (m.endsWith(';') || /^(amp|lt|gt|quot|nbsp|copy|reg)$/.test(e)) ? ENT[e] : m;
});

// Tokens of an HTML document in order: {type: 'start', tag, attrs, pos, end} | {type: 'end', tag, pos, end} |
// {type: 'text', text, pos}. Tag and attribute names are lowercase; attribute values are unescaped; text is raw.
// Script and style bodies are one text token; comments, doctypes and processing instructions are dropped.
export function* tokens(src) {
  const n = src.length;
  let i = 0, txt = 0;
  const flush = function* (upto) { if (upto > txt) yield { type: 'text', text: src.slice(txt, upto), pos: txt }; };
  while (i < n) {
    const lt = src.indexOf('<', i);
    if (lt < 0) break;
    const c = src[lt + 1] || '';
    if (src.startsWith('<!--', lt)) {
      yield* flush(lt);
      const e = src.indexOf('-->', lt + 4);
      i = txt = e < 0 ? n : e + 3;
    } else if (c === '!' || c === '?') {
      yield* flush(lt);
      const e = src.indexOf('>', lt + 2);
      i = txt = e < 0 ? n : e + 1;
    } else if (c === '/' && /[A-Za-z]/.test(src[lt + 2] || '')) {
      yield* flush(lt);
      const m = /^<\/([A-Za-z][^\t\n\r\f />]*)/.exec(src.slice(lt, lt + 200));
      const e = src.indexOf('>', lt);
      const end = e < 0 ? n : e + 1;
      yield { type: 'end', tag: m[1].toLowerCase(), pos: lt, end };
      i = txt = end;
    } else if (/[A-Za-z]/.test(c)) {
      yield* flush(lt);
      const m = /^<([A-Za-z][^\t\n\r\f />\x00]*)/.exec(src.slice(lt, lt + 200));
      const tag = m[1].toLowerCase();
      let j = lt + m[0].length;
      const attrs = {};
      for (;;) {
        while (j < n && /[\s/]/.test(src[j]) && src[j] !== '>') { if (src[j] === '/' && src[j + 1] === '>') break; j++; }
        if (j >= n) break;
        if (src[j] === '>') { j++; break; }
        if (src[j] === '/' && src[j + 1] === '>') { j += 2; break; }
        const nm = /^[^\s/>][^\s/=>]*/.exec(src.slice(j, j + 400));
        if (!nm) { j++; continue; }
        const name = nm[0].toLowerCase();
        j += nm[0].length;
        let k = j;
        while (k < n && /\s/.test(src[k])) k++;
        let val = null;
        if (src[k] === '=') {
          k++;
          while (k < n && /\s/.test(src[k])) k++;
          const q = src[k];
          if (q === '"' || q === "'") {
            const e = src.indexOf(q, k + 1);
            val = src.slice(k + 1, e < 0 ? n : e);
            j = e < 0 ? n : e + 1;
          } else {
            const v = /^[^>\s]*/.exec(src.slice(k, k + 4000))[0];
            val = v; j = k + v.length;
          }
        }
        attrs[name] = val === null ? null : unescape(val);
      }
      yield { type: 'start', tag, attrs, pos: lt, end: j };
      i = txt = j;
      if (tag === 'script' || tag === 'style') {
        const re = new RegExp('</' + tag + '(?=[\\s/>])', 'ig');
        re.lastIndex = j;
        const e = re.exec(src);
        const stop = e ? e.index : n;
        yield* flush(stop);
        i = txt = stop;
      }
    } else {
      i = lt + 1;   // a bare "<" is text
    }
  }
  yield* flush(n);
}

// ---------- difflib ----------
// The longest-common-block matcher of Python's difflib (Ratcliff/Obershelp), on arrays of characters or items.
export class SequenceMatcher {
  constructor(a, b, autojunk = true) {
    this.a = Array.from(a); this.b = Array.from(b);
    const b2j = new Map();
    this.b.forEach((x, i) => { if (!b2j.has(x)) b2j.set(x, []); b2j.get(x).push(i); });
    const nb = this.b.length;
    if (autojunk && nb >= 200) {
      const ntest = Math.floor(nb / 100) + 1;
      for (const [x, idx] of [...b2j]) if (idx.length > ntest) b2j.delete(x);
    }
    this.b2j = b2j; this.blocks = null;
  }
  longest(alo, ahi, blo, bhi) {
    const { a, b, b2j } = this;
    let besti = alo, bestj = blo, bestsize = 0, j2len = new Map();
    for (let i = alo; i < ahi; i++) {
      const nj = new Map();
      for (const j of b2j.get(a[i]) || []) {
        if (j < blo) continue;
        if (j >= bhi) break;
        const k = (j2len.get(j - 1) || 0) + 1;
        nj.set(j, k);
        if (k > bestsize) { besti = i - k + 1; bestj = j - k + 1; bestsize = k; }
      }
      j2len = nj;
    }
    while (besti > alo && bestj > blo && a[besti - 1] === b[bestj - 1]) { besti--; bestj--; bestsize++; }
    while (besti + bestsize < ahi && bestj + bestsize < bhi && a[besti + bestsize] === b[bestj + bestsize]) bestsize++;
    return [besti, bestj, bestsize];
  }
  matchingBlocks() {
    if (this.blocks) return this.blocks;
    const la = this.a.length, lb = this.b.length, queue = [[0, la, 0, lb]], found = [];
    while (queue.length) {
      const [alo, ahi, blo, bhi] = queue.pop();
      const x = this.longest(alo, ahi, blo, bhi), [i, j, k] = x;
      if (k) {
        found.push(x);
        if (alo < i && blo < j) queue.push([alo, i, blo, j]);
        if (i + k < ahi && j + k < bhi) queue.push([i + k, ahi, j + k, bhi]);
      }
    }
    found.sort((p, q) => p[0] - q[0] || p[1] - q[1] || p[2] - q[2]);
    const out = [];
    let [i1, j1, k1] = [0, 0, 0];
    for (const [i2, j2, k2] of found) {
      if (i1 + k1 === i2 && j1 + k1 === j2) k1 += k2;
      else { if (k1) out.push([i1, j1, k1]); [i1, j1, k1] = [i2, j2, k2]; }
    }
    if (k1) out.push([i1, j1, k1]);
    out.push([la, lb, 0]);
    return (this.blocks = out);
  }
  opcodes() {
    let i = 0, j = 0;
    const out = [];
    for (const [ai, bj, size] of this.matchingBlocks()) {
      const tag = i < ai && j < bj ? 'replace' : i < ai ? 'delete' : j < bj ? 'insert' : '';
      if (tag) out.push([tag, i, ai, j, bj]);
      i = ai + size; j = bj + size;
      if (size) out.push(['equal', ai, i, bj, j]);
    }
    return out;
  }
  ratio() {
    const m = this.matchingBlocks().reduce((s, x) => s + x[2], 0), t = this.a.length + this.b.length;
    return t ? 2 * m / t : 1;
  }
}

// up to n of the candidates that look most like word (similarity of at least cutoff), best first
export const closeMatches = (word, candidates, n = 3, cutoff = 0.6) => candidates
  .map(x => [new SequenceMatcher(x, word).ratio(), x])
  .filter(([r]) => r >= cutoff)
  .sort((p, q) => q[0] - p[0] || (q[1] < p[1] ? -1 : q[1] > p[1] ? 1 : 0))
  .slice(0, n).map(([, x]) => x);
