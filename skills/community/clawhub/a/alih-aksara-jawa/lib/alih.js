'use strict';
// Alih aksara Latin <-> Aksara Jawa (Unicode U+A980-U+A9DF). Tanpa dependensi.

const PANGKON = '\uA9C0', CECAK = '\uA981', LAYAR = '\uA982', WIGNYAN = '\uA983';
const PENGKAL = '\uA9BE', CAKRA = '\uA9BF', KERET = '\uA9BD', REKAN = '\uA9B3';

const CONS = {
  h: '\uA9B2', n: '\uA9A4', c: '\uA995', r: '\uA9AB', k: '\uA98F', d: '\uA9A2', t: '\uA9A0', s: '\uA9B1',
  w: '\uA9AE', l: '\uA9AD', p: '\uA9A5', dh: '\uA99D', j: '\uA997', y: '\uA9AA', ny: '\uA99A', m: '\uA9A9',
  g: '\uA992', b: '\uA9A7', th: '\uA99B', ng: '\uA994',
};
const MURDA = { n: '\uA99F', k: '\uA991', t: '\uA9A1', s: '\uA9AF', p: '\uA9A6', g: '\uA993', b: '\uA9A8', ny: '\uA998' };
const REKAN_MAP = { kh: 'k', f: 'p', z: 'j', v: 'w', sy: 's', dz: 'd', gh: 'g' };
const VOWEL_SIGN = { a: '', i: '\uA9B6', u: '\uA9B8', 'é': '\uA9BA', 'è': '\uA9BA', o: '\uA9BA\uA9B4', e: '\uA9BC', 'ê': '\uA9BC' };
const SWARA = { a: '\uA984', i: '\uA986', u: '\uA988', 'é': '\uA98C', 'è': '\uA98C', o: '\uA98E' };
const DIGIT0 = 0xA9D0;
const PUNCT = { ',': '\uA9C8', '.': '\uA9C9' };

const DIGRAPHS = ['ng', 'ny', 'dh', 'th', 'kh', 'sy', 'dz', 'gh'];
const VOWELS = 'aiueoéèê';

function norm(s) { return String(s).normalize('NFC'); }

function tokenize(word) {
  // word: string tanpa spasi. kembalikan token {t:'c'|'v'|'o', s, cap}
  const out = [];
  let i = 0;
  while (i < word.length) {
    const ch = word[i];
    const low = ch.toLowerCase();
    const two = word.slice(i, i + 2).toLowerCase();
    if (DIGRAPHS.includes(two)) {
      out.push({ t: 'c', s: two, cap: ch !== low }); i += 2; continue;
    }
    if (VOWELS.includes(low)) { out.push({ t: 'v', s: low }); i++; continue; }
    if (CONS[low] !== undefined || REKAN_MAP[low] !== undefined) {
      out.push({ t: 'c', s: low, cap: ch !== low }); i++; continue;
    }
    out.push({ t: 'o', s: ch }); i++;
  }
  return out;
}

function consLetter(tok, opt) {
  const s = tok.s;
  if (REKAN_MAP[s] !== undefined) return CONS[REKAN_MAP[s]] + REKAN;
  if (opt.murda && tok.cap && MURDA[s]) return MURDA[s];
  return CONS[s];
}

function convertWord(word, opt) {
  const toks = tokenize(word);
  let out = '';
  let prevVowelSyl = false; // suku kata bervokal sebelumnya dalam kata ini
  for (let i = 0; i < toks.length; i++) {
    const tk = toks[i];
    if (tk.t === 'o') { out += convertOther(tk.s); prevVowelSyl = false; continue; }
    if (tk.t === 'v') {
      // vokal tanpa konsonan di depannya
      const atStart = i === 0;
      if (opt.swara && atStart && SWARA[tk.s]) out += SWARA[tk.s];
      else out += CONS.h + VOWEL_SIGN[tk.s];
      prevVowelSyl = true; continue;
    }
    const nx = toks[i + 1], nx2 = toks[i + 2];
    if (nx && nx.t === 'v') {
      out += consLetter(tk, opt) + VOWEL_SIGN[nx.s];
      i++; prevVowelSyl = true; continue;
    }
    // gugus dengan y / r (pengkal, cakra, keret)
    if (nx && nx.t === 'c' && nx2 && nx2.t === 'v' && tk.s !== 'r' && tk.s !== 'y') {
      if (nx.s === 'y' && tk.s !== 'ng') {
        out += consLetter(tk, opt) + PENGKAL + VOWEL_SIGN[nx2.s]; i += 2; prevVowelSyl = true; continue;
      }
      if (nx.s === 'r' && tk.s !== 'ng') {
        if (nx2.s === 'e' || nx2.s === 'ê') out += consLetter(tk, opt) + KERET;
        else out += consLetter(tk, opt) + CAKRA + VOWEL_SIGN[nx2.s];
        i += 2; prevVowelSyl = true; continue;
      }
    }
    // konsonan akhir suku kata
    const coda = prevVowelSyl;
    if (coda && tk.s === 'ng') out += CECAK;
    else if (coda && tk.s === 'r') out += LAYAR;
    else if (coda && tk.s === 'h') out += WIGNYAN;
    else out += consLetter(tk, opt) + PANGKON;
    prevVowelSyl = false;
  }
  return out;
}

function convertOther(ch) {
  if (ch >= '0' && ch <= '9') return String.fromCharCode(DIGIT0 + (ch.charCodeAt(0) - 48));
  if (PUNCT[ch]) return PUNCT[ch];
  return ch;
}

/** Latin -> Aksara Jawa. opsi: {murda:false, swara:false} */
function keAksara(teks, opsi) {
  const opt = Object.assign({ murda: false, swara: false }, opsi || {});
  const s = norm(teks);
  return s.replace(/[^\s]+/g, (w) => {
    // pisahkan tanda baca di ujung kata
    const m = /^([^A-Za-zÀ-ÿ0-9]*)(.*?)([^A-Za-zÀ-ÿ0-9]*)$/.exec(w);
    const [, a, mid, z] = m;
    return Array.from(a).map(convertOther).join('') + convertWord(mid, opt) + Array.from(z).map(convertOther).join('');
  });
}

// ---------- Aksara Jawa -> Latin ----------
const REV_CONS = {};
for (const k of Object.keys(CONS)) REV_CONS[CONS[k]] = k;
const REV_MURDA = {}; for (const k of Object.keys(MURDA)) REV_MURDA[MURDA[k]] = k;
const REV_SWARA = { '\uA984': 'a', '\uA986': 'i', '\uA988': 'u', '\uA98C': 'é', '\uA98E': 'o', '\uA985': 'i', '\uA987': 'i', '\uA989': 'pa cerek', '\uA98A': 'ngelet', '\uA98B': 'ngelet', '\uA98D': 'ai' };
const REV_SIGN = { '\uA9B6': 'i', '\uA9B8': 'u', '\uA9BC': 'e', '\uA9B4': 'â', '\uA9B7': 'ü', '\uA9B9': 'ü', '\uA9B5': 'o' };
const REV_PUNCT = { '\uA9C8': ',', '\uA9C9': '.', '\uA9CB': '', '\uA9CA': '', '\uA9CF': '', '\uA9C1': '', '\uA9C2': '' };

function rekanLatin(base) {
  return { k: 'kh', p: 'f', j: 'z', w: 'v', s: 'sy', d: 'dz', g: 'gh' }[base] || base;
}

/** Aksara Jawa -> Latin (e = pepet, é = taling). */
function keLatin(teks) {
  const cps = Array.from(norm(teks));
  const out = [];
  let i = 0;
  // sil: {c: konsonan latin, v: vokal latin, med: ''}
  let cur = null;
  function flush() {
    if (!cur) return;
    out.push(cur.c + (cur.med || '') + (cur.v === null ? '' : cur.v) + (cur.end || ''));
    cur = null;
  }
  while (i < cps.length) {
    const ch = cps[i];
    if (REV_CONS[ch] !== undefined || REV_MURDA[ch] !== undefined) {
      flush();
      const lat = REV_CONS[ch] !== undefined ? REV_CONS[ch] : REV_MURDA[ch];
      cur = { c: lat, v: 'a', med: '', end: '' };
      if (cps[i + 1] === REKAN) { cur.c = rekanLatin(lat); i++; }
      i++; continue;
    }
    if (REV_SWARA[ch] !== undefined) { flush(); cur = { c: '', v: REV_SWARA[ch], med: '', end: '' }; i++; continue; }
    if (cur === null && (ch === PANGKON)) { i++; continue; }
    switch (ch) {
      case PANGKON: if (cur) { cur.v = ''; } i++; continue;
      case CECAK: if (cur) cur.end += 'ng'; i++; continue;
      case LAYAR: if (cur) cur.end += 'r'; i++; continue;
      case WIGNYAN: if (cur) cur.end += 'h'; i++; continue;
      case '\uA980': if (cur) cur.end += 'm'; i++; continue;
      case PENGKAL: if (cur) { cur.med += 'y'; cur.v = 'a'; } i++; continue;
      case CAKRA: if (cur) { cur.med += 'r'; cur.v = 'a'; } i++; continue;
      case KERET: if (cur) { cur.med += 'r'; cur.v = 'e'; } i++; continue;
      case '\uA9BA': // taling
        if (cur) { if (cps[i + 1] === '\uA9B4') { cur.v = 'o'; i += 2; } else { cur.v = 'é'; i++; } } else i++;
        continue;
      case '\uA9BB': if (cur) cur.v = 'é'; i++; continue; // dirga mure
      default:
    }
    if (REV_SIGN[ch] !== undefined) { if (cur) cur.v = REV_SIGN[ch]; i++; continue; }
    const cp = ch.codePointAt(0);
    if (cp >= DIGIT0 && cp <= DIGIT0 + 9) { flush(); out.push(String(cp - DIGIT0)); i++; continue; }
    if (REV_PUNCT[ch] !== undefined) { flush(); out.push(REV_PUNCT[ch]); i++; continue; }
    flush(); out.push(ch); i++;
  }
  flush();
  return out.join('');
}

module.exports = { keAksara, keLatin, CONS, MURDA, VOWEL_SIGN, version: '1.0.0' };
