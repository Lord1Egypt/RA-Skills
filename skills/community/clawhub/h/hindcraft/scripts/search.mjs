// Keyword ranking (BM25) over the record files. Built on each call; a few thousand records take well under a second.
import { everything } from './store.mjs';

const STOP = new Set(('a an and are as at be been but by can could did do does for from get got had has have how i if in into is it its just like make me my need '
  + 'not now of on or our please should so some that the their them then there these they this to up us use was we were what when where which why will with would you your about after again all also any back before let lets want using work working').split(' '));

function stem(word) {
  if (word.length < 5 || !/^[a-z]+$/.test(word)) return word;
  return word.replace(/ies$/, 'y').replace(/(?:ational|ation|ing|ment|ed|ly|es|s)$/, '').replace(/([b-df-hj-np-tv-z])\1$/, '$1').replace(/e$/, '') || word;
}

export function words(text, { stop = true } = {}) {
  const out = [];
  const split = String(text ?? '').replace(/(\p{Ll}|\d)(\p{Lu})/gu, '$1 $2').toLowerCase();
  for (const run of split.match(/[\p{L}\p{M}\p{N}]+/gu) || []) {
    if (/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Thai}]/u.test(run)) {
      const chars = [...run]; // scripts written without spaces: index pairs of characters
      if (chars.length === 1) out.push(run);
      for (let i = 0; i + 1 < chars.length; i += 1) out.push(chars[i] + chars[i + 1]);
    } else if (!stop || !STOP.has(run)) out.push(stem(run));
  }
  return out;
}

export function buildIndex(records) {
  const docs = records.map((record) => {
    const counts = new Map();
    const add = (text, weight) => { for (const w of words(text)) counts.set(w, (counts.get(w) || 0) + weight); };
    add(record.title, 3); add(record.files.join(' '), 2); add(record.body, 1); add(record.kind || '', 1); add(record.branch || '', 1);
    let size = 0;
    for (const n of counts.values()) size += n;
    return { record, counts, size };
  });
  const seenIn = new Map();
  for (const d of docs) for (const w of d.counts.keys()) seenIn.set(w, (seenIn.get(w) || 0) + 1);
  return { docs, seenIn, average: docs.reduce((s, d) => s + d.size, 0) / (docs.length || 1) };
}

export function rank(index, query, { limit = 8 } = {}) {
  const terms = [...new Set(words(query))];
  const { docs, seenIn, average } = index;
  const weight = (n) => Math.log(1 + (docs.length - n + 0.5) / (n + 0.5));
  const hits = [];
  for (const { record, counts, size } of docs) {
    let score = 0;
    const matched = [];
    for (const term of terms) {
      let tf = counts.get(term) || 0, scale = 1, df = seenIn.get(term) || 0;
      if (!tf && term.length >= 4) { // half credit for a longer word that starts the same way
        for (const [w, n] of counts) if (w.startsWith(term) && n > tf) { tf = n; scale = 0.5; df = seenIn.get(w); }
      }
      if (!tf) continue;
      matched.push(term);
      score += scale * weight(df) * (tf * 2.2) / (tf + 1.2 * (0.25 + 0.75 * size / average));
    }
    if (!score) continue;
    score *= matched.length / terms.length;                 // prefer records that cover the whole question
    if (record.type === 'note') score *= 1.25;
    if (record.replaced_by) score *= 0.3;
    const age = (Date.now() - Date.parse(record.when)) / 864e5;
    score *= 1 + 0.2 * Math.exp(-(age > 0 ? age : 0) / 30); // a slight lean toward recent work
    hits.push({ record, score, matched, terms: terms.length });
  }
  return hits.sort((a, b) => b.score - a.score).slice(0, limit);
}

export function search(projects, query, { limit = 8, kind, file, since } = {}) {
  let records = projects.flatMap((p) => everything(p));
  if (kind) records = records.filter((r) => (kind === 'session' ? r.type === 'session' : r.kind === kind));
  if (file) records = records.filter((r) => r.files.some((f) => f.toLowerCase().includes(file.toLowerCase())));
  if (since) records = records.filter((r) => Date.parse(r.when) >= since);
  if (!words(query).length) return records.sort((a, b) => (a.when < b.when ? 1 : -1)).slice(0, limit).map((record) => ({ record, score: 0, matched: [] }));
  return rank(buildIndex(records), query, { limit });
}

// The line of the record that best shows why it matched.
export function snippet(record, matched) {
  let best = '', most = 0;
  for (const line of record.body.split('\n')) {
    if (/^#/.test(line)) continue;
    const has = new Set(words(line));
    const n = matched.filter((m) => has.has(m) || [...has].some((w) => w.startsWith(m))).length;
    if (n > most) { most = n; best = line; }
  }
  return best.replace(/^- /, '');
}

export function parseWhen(text) {
  const rel = /^(\d+)\s*([hdwm])$/i.exec(String(text).trim());
  if (rel) return Date.now() - rel[1] * { h: 36e5, d: 864e5, w: 6048e5, m: 2592e6 }[rel[2].toLowerCase()];
  const at = Date.parse(text);
  if (Number.isNaN(at)) throw new Error(`Can't read "${text}" as a date. Use 12h, 7d, 3w or 2026-01-31.`);
  return at;
}
