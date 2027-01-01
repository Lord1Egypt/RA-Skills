#!/usr/bin/env node
// Suggests which reference domain core and sub-medium fit a request or draft.
//   node scripts/route.mjs "request text" [--top 3] [--json] [--draft draft.txt]
// Reads references/manifest.json and ranks domains and sub-mediums with a small BM25 index over titles, "Use when", aliases and body.
// This is a suggestion helper, not a gate: read the chosen reference files before editing. No dependencies, no network.
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { isMain } from "./cli.mjs";
import { assertFlags } from "./config.mjs";

const SKILL_ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
export const DEFAULT_REFS = join(SKILL_ROOT, "references");

const WORD_RE = /[\p{L}\p{N}]+/gu;
const STOPWORDS = new Set(`
a about above after again against all am an and any are aren as at be because been before being below between both but by
can couldn could did didn do does doesn doing don down during each few for from further had hadn has hasn have haven having
he her here hers herself him himself his how i if in into is isn it its itself just me more most my myself no nor not now
of off on once only or other our ours ourselves out over own same she should shouldn so some such than that the their theirs
them themselves then there these they this those through to too under until up very was wasn we were weren what when where
which while who whom why will with won would wouldn you your yours yourself yourselves please let lets like unlike whether less ve
ada adalah agar akan aku anda apa apabila apakah atas atau ataupun bagaimana bagi bahwa beberapa begini begitu belum
berapa bersama bisa boleh bukan buat cuma dalam dan dapat dari daripada demi demikian dengan di dia dong dulu engkau gue
gw hanya harus hendak hingga ini itu jadi juga justru kalau kalo kapan karena ke kenapa kita lagi lah lain lalu lebih
melalui memang mereka merupakan meski meskipun mungkin namun nanti oleh pada padahal paling para pasti per perlu pernah
pula pun punya saat saja saling sama sambil sampai sana sangat saya sebagai sebagaimana sebaliknya sebenarnya sebuah
sedang sedangkan sedikit segala segera sehingga sejak sejauh sekadar sekali sekarang sekitar selain selalu selama seluruh
semakin semua sendiri seperti sering serta sesudah setelah setiap sini situ sudah supaya tadi tak tanpa tapi telah tentang
tentu terhadap termasuk tersebut tetapi tiap tidak untuk walau walaupun yaitu yakni yang ya yah sih kok deh kah tolong
mohon aja banget jangan nggak ngga gak ga enggak engga mau ingin pengen pengin coba tetap
`.trim().split(/\s+/));
const TASK_WORDS = new Set(`
ask asks add change check clean correct edit edits fix fixes help improve keep keeps look looks make makes need needs
polish read reads rewrite sound sounds tighten want wants write writes wrote writing written humanize humanise
try tries give gives tell tells say says said use used uses using work works worked working get gets got text texts
draft drafts teks draf kalimat kata tulis tulisin tuliskan baca bacain cek periksa lihat kasih beri ubah diubah sunting
rapikan rapiin benerin betulin perbaiki bikin bikinin bikinlah go goes going
ai chatgpt gpt llm robot bot template templates wordy generic buzzwords stiff corporate
buatan dibuat dibaca dibikin ringkas ringkasin dikit know knows knew direct directly
`.trim().split(/\s+/));

function lightPlural(token) {
  if (token.length <= 3 || /\d/.test(token)) return token;
  if (token.endsWith("ies") && token.length > 4) return `${token.slice(0, -3)}y`;
  if (/(?:ches|shes|xes|zes|sses)$/.test(token)) return token.slice(0, -2);
  if (token.endsWith("s") && !/(?:ss|us|is)$/.test(token)) return token.slice(0, -1);
  return token;
}
/**
 * Split a query into lower-case content tokens, dropping stopwords, task words and light plurals.
 * @param {string} text
 * @returns {string[]}
 */
export function tokenize(text) {
  const out = [];
  for (const m of String(text ?? "").normalize("NFKC").toLowerCase().matchAll(WORD_RE)) {
    const raw = m[0];
    if (raw.length < 2 || STOPWORDS.has(raw) || TASK_WORDS.has(raw)) continue;
    const token = lightPlural(raw);
    if (token.length >= 2 && !TASK_WORDS.has(token)) out.push(token);
  }
  return out;
}

function readRef(refsDir, rel) {
  try { return readFileSync(join(refsDir, rel), "utf8"); } catch { return ""; }
}
function countTokens(text, weight, tf) {
  let total = 0;
  for (const t of tokenize(text)) { tf.set(t, (tf.get(t) ?? 0) + weight); total += weight; }
  return total;
}
function subMeta(raw, subId) {
  const title = raw.match(/^#\s+(.+)$/m)?.[1]?.trim() || subId;
  const whenLine = raw.match(/^Use when:\s*(.+)$/m)?.[1]?.trim() || "";
  return { title, whenLine };
}

const CACHE = new Map();
/**
 * Build the BM25 index once per references directory and cache it for the process.
 * @param {string} [refsDir]
 * @returns {Record<string, any>}
 */
export function buildIndex(refsDir = DEFAULT_REFS) {
  const dir = resolve(refsDir);
  if (CACHE.has(dir)) return CACHE.get(dir);
  const manifest = JSON.parse(readFileSync(join(dir, "manifest.json"), "utf8"));
  const domainDocs = [], subDocs = [];
  for (const [domainId, d] of Object.entries(manifest.domains)) {
    const subDocsHere = [];
    for (const [subId, s] of Object.entries(d.subs ?? {})) {
      const raw = readRef(dir, s.file), meta = subMeta(raw, subId);
      const tf = new Map(); let len = 0;
      len += countTokens(meta.title, 4, tf);
      len += countTokens(`${s.when ?? ""} ${meta.whenLine} ${(s.aliases ?? []).join(" ")}`, 4, tf);
      len += countTokens(raw.replace(/^#.*$/gm, "").replace(/^Use when:.*$/gm, ""), 0.1, tf);
      const doc = { key: `${domainId}/${subId}`, domain: domainId, sub: subId, title: meta.title, file: s.file, tf, len };
      subDocs.push(doc); subDocsHere.push(doc);
    }
    const coreRaw = readRef(dir, d.core), tf = new Map(); let len = 0;
    len += countTokens(`${d.title ?? domainId} ${domainId}`, 4, tf);
    len += countTokens(subDocsHere.map((x) => `${x.title} ${manifest.domains[x.domain].subs[x.sub].when ?? ""} ${(manifest.domains[x.domain].subs[x.sub].aliases ?? []).join(" ")}`).join(" "), 4, tf);
    len += countTokens(coreRaw, 0.25, tf);
    domainDocs.push({ id: domainId, title: d.title ?? domainId, core: d.core, tf, len });
  }
  const avg = (docs) => docs.reduce((sum, d) => sum + d.len, 0) / (docs.length || 1);
  const index = { dir, manifest, domainDocs, subDocs, avgDomain: avg(domainDocs), avgSub: avg(subDocs) };
  CACHE.set(dir, index);
  return index;
}

function bm25(queryTokens, docs, avgLen) {
  const N = docs.length, k1 = 1.2, b = 0.75, unique = [...new Set(queryTokens)];
  const df = new Map();
  for (const t of unique) df.set(t, docs.filter((d) => d.tf.has(t)).length);
  return docs.map((d) => {
    let score = 0;
    for (const t of unique) {
      const tf = d.tf.get(t) ?? 0; if (!tf) continue;
      const n = df.get(t) ?? 0, idf = Math.log(1 + (N - n + 0.5) / (n + 0.5));
      score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + (b * d.len) / (avgLen || 1)));
    }
    return { doc: d, score };
  }).sort((a, b) => b.score - a.score || a.doc.id?.localeCompare?.(b.doc.id) || a.doc.key.localeCompare(b.doc.key));
}

const CHECK_ONLY = /(?:jangan\s+(?:diubah|diapa|disunting)|tandain\s+aja|check\s+only|only\s+tell\s+me|which\s+bits|bagian\s+mana|is\s+this\s+(?:ai|slop)|kerasa\s+ai|terdeteksi\s+ai)/iu;
const REGISTER_ONLY = /(?:(?:bikin|buat|make|ubah)\s+(?:ini\s+|it\s+|this\s+)?(?:lebih\s+)?(?:santai|kasual|formal|informal|casual)|(?:ganti|ubah|change)\s+(?:gaya|nada|tone|register))/iu;
// Everyday words that only cue product landing copy when the request carries a page/copy phrase.
const CONTEXT_TERMS = {
  hero: ["hero section", "hero copy", "landing page", "halaman landing", "sales page"],
  landing: ["landing page", "halaman landing", "landing page copy", "sales page"],
  statistic: ["statistical reporting", "statistics section", "research statistics", "statistical analysis", "academic statistics", "statistik penelitian", "analisis statistik", "pelaporan statistik", "p-value", "p value"],
  statistik: ["statistical reporting", "statistics section", "research statistics", "statistical analysis", "academic statistics", "statistik penelitian", "analisis statistik", "pelaporan statistik", "p-value", "p value"],
  disclosure: ["ai disclosure", "ai-use disclosure", "ai use disclosure", "funding disclosure", "financial disclosure", "conflict of interest disclosure", "disclosure statement", "disclosure of ai", "pengungkapan ai"],
};

/**
 * Return ranked domains and sub-mediums plus reference paths. `needsReview` is true when the query is empty, has no
 * medium cue, or the top two domains are close. The caller (a model or a person) decides; this is never a hard gate.
 * @param {string} text
 * @param {{ drafts?: string[], refsDir?: string, top?: number }} [options]
 * @returns {Record<string, any>}
 */
export function routeQuery(text, { drafts = [], refsDir = DEFAULT_REFS, top = 3 } = {}) {
  const index = buildIndex(refsDir);
  const joined = [text, ...drafts].join("\n"), lower = joined.normalize("NFKC").toLowerCase().replace(/\s+/g, " ");
  const queryTokens = tokenize(joined).filter((t) => !CONTEXT_TERMS[t] || CONTEXT_TERMS[t].some((phrase) => lower.includes(phrase)));
  const domains = bm25(queryTokens, index.domainDocs, index.avgDomain).filter((x) => x.score > 0);
  const subs = bm25(queryTokens, index.subDocs, index.avgSub).filter((x) => x.score > 0);
  const topDomain = domains[0], secondDomain = domains[1];
  const margin = topDomain ? topDomain.score - (secondDomain?.score ?? 0) : 0;
  const relative = topDomain?.score ? margin / topDomain.score : 0;
  const needsReview = !queryTokens.length || !topDomain || relative < 0.08;
  const topSubs = topDomain ? subs.filter((x) => x.doc.domain === topDomain.doc.id) : [];
  const subResult = topSubs.slice(0, top).map((x, i) => ({
    domain: x.doc.domain, sub: x.doc.sub, key: x.doc.key, title: x.doc.title,
    score: Number(x.score.toFixed(3)), margin: i === 0 && topSubs[1] ? Number((x.score - topSubs[1].score).toFixed(3)) : undefined,
    file: `references/${x.doc.file}`, core: `references/${index.manifest.domains[x.doc.domain].core}`,
  }));
  return {
    query: String(text ?? ""),
    domains: domains.slice(0, top).map((x, i) => ({ id: x.doc.id, title: x.doc.title, score: Number(x.score.toFixed(3)), margin: i === 0 ? Number(margin.toFixed(3)) : undefined, core: `references/${x.doc.core}` })),
    subs: subResult,
    chosen: topDomain && topSubs[0] ? { domain: topDomain.doc.id, core: `references/${topDomain.doc.core}`, sub: topSubs[0].doc.key, subFile: `references/${topSubs[0].doc.file}` } : null,
    needsReview,
    checkOnly: CHECK_ONLY.test(String(text ?? "")),
    registerOnly: REGISTER_ONLY.test(String(text ?? "")),
    tokens: [...new Set(queryTokens)],
  };
}

function main() {
  const argv = process.argv.slice(2); let top = 3, refsDir = DEFAULT_REFS, json = false; const drafts = [], words = [];
  try { assertFlags(argv, { value: ["--top", "--refs", "--draft"], flags: ["--json"] }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--json") json = true;
    else if (a === "--top") { const n = Number(argv[++i]); if (!Number.isFinite(n) || n < 1) { console.error("not-just-x: --top must be a positive number"); process.exit(1); } top = Math.floor(n); }
    else if (a === "--refs") refsDir = argv[++i];
    else if (a === "--draft") { const f = argv[++i]; try { drafts.push(readFileSync(f, "utf8")); } catch (e) { console.error(`not-just-x: cannot read ${f}: ${e.code ?? e.message}`); process.exit(1); } }
    else words.push(a);
  }
  const query = words.join(" ").trim();
  if (!query && !drafts.length) {
    console.error('Usage: node scripts/route.mjs "request text" [--draft file] [--top 3] [--json] [--refs dir]');
    process.exit(1);
  }
  const r = routeQuery(query, { drafts, refsDir, top });
  if (json) { console.log(JSON.stringify(r, null, 2)); return; }
  console.log(`domain: ${r.domains[0]?.id ?? "none"}${r.needsReview ? " (needs review)" : ""}`);
  if (r.domains[0]) console.log(`  core: ${r.domains[0].core}`);
  if (r.subs[0]) console.log(`sub: ${r.subs[0].key} - ${r.subs[0].title}`);
  if (r.subs[0]) console.log(`  file: ${r.subs[0].file}`);
  if (r.subs.length > 1) console.log("other subs: " + r.subs.slice(1).map((s) => `${s.key} (${s.score})`).join(", "));
  if (r.domains.length > 1) console.log("other domains: " + r.domains.slice(1).map((d) => `${d.id} (${d.score})`).join(", "));
  if (r.checkOnly) console.log("note: check-only request; do not edit the text");
  if (r.registerOnly) console.log("note: register or tone request; a style reference may fit better than a medium");
}

if (isMain(import.meta.url)) main();
