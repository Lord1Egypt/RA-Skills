#!/usr/bin/env node
// Checks a paper, thesis or report for things that go wrong in research writing, whoever wrote it.
//   node paper.mjs draft.md             offline: citations, reference list, p-values, percentages, abstract against body
//   node paper.mjs draft.md --lookup    also asks doi.org, Crossref and DataCite about each DOI. Sends only the DOI, never your text
//   node paper.mjs draft.md --json
// Every line is a question to look into, not a verdict: statcheck-style tests cannot see one-tailed or corrected tests,
// and many real sources, most of all Indonesian books, theses and regulations, have no DOI.
import { readFileSync } from "node:fs";
import { isMain } from "./cli.mjs";
import { assertFlags } from "./config.mjs";
import { toNumber } from "./facts.mjs";

// --- p-values -----------------------------------------------------------------------------------------------------------------
function logGamma(x) {
  const c = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
  let y = x, sum = 1.000000000190015; const t = x + 5.5 - (x + 0.5) * Math.log(x + 5.5);
  for (const k of c) sum += k / ++y;
  return -t + Math.log((2.5066282746310005 * sum) / x);
}
function beta(x, a, b) { // regularised incomplete beta function, by continued fraction
  if (x <= 0) return 0; if (x >= 1) return 1;
  if (x > (a + 1) / (a + b + 2)) return 1 - beta(1 - x, b, a);
  const tiny = 1e-300; let c = 1, d = 1 - ((a + b) * x) / (a + 1); d = 1 / (Math.abs(d) < tiny ? tiny : d); let h = d;
  for (let m = 1; m <= 500; m++) {
    for (const k of [(m * (b - m) * x) / ((a + 2 * m - 1) * (a + 2 * m)), (-(a + m) * (a + b + m) * x) / ((a + 2 * m) * (a + 2 * m + 1))]) { d = 1 + k * d; d = 1 / (Math.abs(d) < tiny ? tiny : d); c = 1 + k / c; if (Math.abs(c) < tiny) c = tiny; h *= d * c; }
    if (Math.abs(d * c - 1) < 1e-12) break;
  }
  return (Math.exp(logGamma(a + b) - logGamma(a) - logGamma(b) + a * Math.log(x) + b * Math.log(1 - x)) * h) / a;
}
function gammaUpper(a, x) { // regularised upper incomplete gamma function
  if (x <= 0) return 1;
  const front = Math.exp(-x + a * Math.log(x) - logGamma(a));
  if (x < a + 1) { let sum = 1 / a, term = sum; for (let n = a + 1; Math.abs(term) > sum * 1e-14; n++) sum += term *= x / n; return 1 - sum * front; }
  let b = x + 1 - a, c = 1e300, d = 1 / b, h = d;
  for (let i = 1; i <= 500; i++) { const k = -i * (i - a); b += 2; d = 1 / (k * d + b); c = b + k / c; h *= d * c; if (Math.abs(d * c - 1) < 1e-13) break; }
  return front * h;
}
export const pValue = {
  t: (t, df) => beta(df / (df + t * t), df / 2, 0.5),
  f: (f, d1, d2) => beta(d2 / (d2 + d1 * f), d2 / 2, d1 / 2),
  r: (r, df) => (Math.abs(r) >= 1 ? 0 : pValue.t(r * Math.sqrt(df / (1 - r * r)), df)),
  chi: (x, df) => gammaUpper(df / 2, x / 2),
  z: (z) => gammaUpper(0.5, (z * z) / 2),
};

const NUM = String.raw`[-−]?\d*[.,]?\d+`, number = (s) => { const n = s.replace("−", "-"), neg = n.startsWith("-"); return (neg ? -1 : 1) * Number(n.replace("-", "").replace(",", ".")); };
const STAT = new RegExp(String.raw`(?<![\p{L}])(t|F|r|χ2|χ²|χ\^2|chi2|chi-square|X2|z|Z)\s?(?:\(\s?(\d+(?:[.,]\d+)?)\s?(?:[,;]\s?(\d+(?:[.,]\d+)?))?\s?(?:[,;]\s?N\s?=\s?\d+)?\s?\))?\s?=\s?(${NUM})\s?[,;]\s?(?:n\s?=\s?\d+\s?[,;]\s?)?(?:p(?:-value)?|Sig\.?(?:\s?\(2-tailed\))?)\s?([=<>≤≥])\s?(${NUM})`, "gu");
function statistics(text, add) {
  for (const m of text.matchAll(STAT)) {
    const [raw, name, d1, d2, value, sign, p] = m, kind = /^t$/.test(name) ? "t" : name === "F" ? "f" : name === "r" ? "r" : /^z$/i.test(name) ? "z" : "chi";
    const df = [d1, d2].filter(Boolean).map(number); if ((kind === "z" ? 0 : kind === "f" ? 2 : 1) !== df.length) continue;
    const x = Math.abs(number(value)), half = 0.5 * 10 ** -(value.split(/[.,]/)[1]?.length ?? 0), at = (v) => pValue[kind](Math.max(v, 0), ...df), high = at(x - half), low = at(x + half);
    const said = number(p), step = 0.5 * 10 ** -(p.split(/[.,]/)[1]?.length ?? 0);
    const fits = (lo, hi) => (sign === "=" ? hi >= said - step && lo <= said + step : /[<≤]/.test(sign) ? lo <= said : hi >= said);
    if (fits(low, high)) continue;
    const shown = at(x), exact = shown < 0.001 ? "< .001" : `= ${shown.toFixed(3)}`, crosses = (sign === "=" ? said < 0.05 : /[<≤]/.test(sign) && said <= 0.05) !== shown < 0.05;
    add(crosses ? "important" : "check", "p-value", `${raw.trim()}: the statistic gives p ${exact}${fits(low / 2, high / 2) ? ". It fits a one-tailed test, so say so if that is what was done" : ""}${crosses ? ". This moves the result across .05" : ""}`, m.index);
  }
}

// --- counts and percentages ---------------------------------------------------------------------------------------------------
function percentages(text, add) {
  const N = String.raw`(\d{1,3}(?:[.,]\d{3})+|\d+)`, P = String.raw`(\d+(?:[.,]\d+)?)\s?(?:%|persen|percent)`;
  const test = (m, part, whole, share) => {
    const [a, b] = [toNumber(part), toNumber(whole)], said = number(share), step = 0.5 * 10 ** -(share.split(/[.,]/)[1]?.length ?? 0);
    if (b && a <= b && Math.abs((100 * a) / b - said) > step + 1e-9) add("check", "percentage", `${m[0].trim()}: ${a} of ${b} is ${((100 * a) / b).toFixed(1)}%`, m.index);
  };
  for (const m of text.matchAll(new RegExp(String.raw`(?<![\d.,])(?:of|out of|among|dari)(?: the| total| sebanyak)? ${N}(?: [\p{L}-]+){1,4}, (?:[\p{L}-]+ ){0,2}${N} \(${P}\)`, "giu"))) test(m, m[2], m[1], m[3]);
  for (const m of text.matchAll(new RegExp(String.raw`(?<![\d.,])${P} \((?:n = )?${N} (?:of|out of|dari) ${N}\)`, "gu"))) test(m, m[2], m[3], m[1]);
  for (const m of text.matchAll(new RegExp(String.raw`(?<![\d.,])${N} (?:of|out of|dari)(?: the| total| sebanyak)? ${N}(?: [\p{L}-]+){0,4} ?[(,]\s?${P}`, "gu"))) test(m, m[1], m[2], m[3]);
}

// --- citations and the reference list -----------------------------------------------------------------------------------------
const HEADING = /^(?:#+\s*)?(?:\*\*|__)?(?:bab\s+[ivxlc\d]+[.:]?\s*)?(?:[\divx]+\.?\s*)?(?:references|bibliography|works cited|literature cited|daftar pustaka|daftar rujukan|referensi|daftar referensi)\s*:?(?:\*\*|__)?\s*$/gim;
const YEAR = String.raw`(?:1[89]|20)\d\d[a-z]?`, YEARS = String.raw`${YEAR}(?:,\s*(?:${YEAR}|[a-z]\b))*`, WORD = String.raw`\p{Lu}[\p{L}'’-]*\.?`, NAME = String.raw`(?:[\p{Ll}]{2,3} )*${WORD}(?: (?:(?:of|for|and|on|the|de|van|von|der|bin|binti) )*${WORD})*`;
const AUTHORS = String.raw`${NAME}(?:(?:,? (?:&|and|dan) |, )${NAME})*(?:,? (?:et al|dkk)\.?)?`;
const PART = new RegExp(String.raw`^\s*(?:(?:see|see also|e\.g\.|cf\.|lihat|lihat juga|misalnya|compare|also),? )?(${AUTHORS}),?\s+(${YEARS})(?:,\s*(?:p|pp|para|ch|hlm|hal)\.?\s*[\d–-]+)?\s*$`, "u");
const OPENER = String.raw`(?:\p{Lu}\p{Ll}+(?:ly|wise|ever|over|more)|Thus|Then|Also|Indeed|Later|First|Second|Third|Next|Again|Namun|Selanjutnya|Kemudian|Sebaliknya|Demikian pula|Sementara itu|Selain itu)`;
const NARRATIVE = new RegExp(String.raw`(?!${OPENER}, )(?<![\p{L}])(\p{Lu}[\p{L}'’-]+)(?:(?:,? (?:&|and|dan) |, )\p{Lu}[\p{L}'’-]+)*(?:,? (?:et al|dkk)\.?)?(?: \[\p{L}+\])? \((${YEARS})(?=[,:) ])[^()]*\)(\s+(?:dalam|as cited in|cited in|quoted in)\s)?`, "gu");
const SECOND_HAND = /^.*\b(?:as cited in|cited in|quoted in|dalam|dikutip dari)\s+/su, LAW = /\b(?:no\.?|nomor)\s*(\d+)\s*(?:tahun|\/|of)\s*(\d{4})/gi;
const NOT_A_SOURCE = /\b(?:January|February|March|April|May|June|July|August|September|October|November|December|Januari|Februari|Maret|Mei|Juni|Juli|Agustus|Oktober|Desember|Spring|Summer|Autumn|Fall|Winter|Corp|Inc|Ltd|LLC|Version|Versi)\b|^\s*\p{Lu}{2,} \d{4}\s*$/u;
const plain = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase(), yearsOf = (s) => s.replace(/(\d{4})([a-z])((?:,\s*[a-z]\b)+)/g, (_, y, a, more) => [a, ...more.match(/[a-z]/g)].map((x) => y + x).join(", ")).match(new RegExp(`\\b${YEAR}`, "g")) ?? [], lawsOf = (s) => [...s.matchAll(LAW)].map((m) => `${m[1]}/${m[2]}`);

// Is this author named in the entry? Whole words only, and "BPS" or "Kemenkes" also match the full name of the institution
function names(author, entry) {
  const text = plain(entry), has = (w) => new RegExp(`(?<!\\p{L})${w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?!\\p{L})`, "u").test(text), first = author.split(/,| & | and | dan /)[0].replace(/['’]s$/, "").replace(/\.$/, "").trim(), short = first.split(" ")[0];
  if (has(plain(first)) || (!/^\p{Lu}{2,}$/u.test(short) && has(plain(first.replace(/^(?:[\p{Ll}]{2,3} )+/u, "").split(" ")[0])))) return true;
  if (/^\p{Lu}{2,}$/u.test(short)) return (entry.match(/(?<!\p{L})\p{Lu}\p{Ll}+/gu) ?? []).map((w) => w[0]).join("").includes(short);
  const ministry = plain(short).match(/^(kemen|dep)(\p{L}{2,})$/u); return !!ministry && text.includes(ministry[1] === "dep" ? "departemen" : "kementerian") && new RegExp(`\\p{L}*${ministry[2].slice(0, 3)}\\p{L}{2,}`, "u").test(text.replace(/kementerian|departemen/g, ""));
}
// Lists come with blank lines, with numbers, or as plain lines that may be wrapped
function split(list) {
  const out = []; let at = 0;
  for (const block of list.split(/\n(?=\s*(?:[-*]\s|\[?\d+[\].]\s))|\n\s*\n/)) {
    const start = list.indexOf(block, at); at = start + block.length; let index = start, text = "";
    for (const line of block.split(/(?<=\n)/)) {
      if (yearsOf(text).length && /^(?:[\p{Ll}]{2,3} )*\p{Lu}[\p{L}'’-]+(?: \p{Lu}[\p{L}'’-]+)*, \p{Lu}[.\p{Ll}]|^\p{Lu}[^.\d]{3,80}\. \(?\d{4}/u.test(line)) { out.push({ text, index }); index += text.length; text = ""; }
      text += line;
    }
    out.push({ text, index });
  }
  return out;
}

function citations(text, add) {
  const h = [...text.matchAll(HEADING)].at(-1);
  if (!h) { if (text.split(/\s+/).length > 300 && /\(\p{Lu}[\p{L}'’-]+[^()]*\d{4}[a-z]?\)|\[\d+\]/u.test(text)) add("check", "references", "the text cites sources but has no reference list"); return { entries: [], dois: dois(text) }; }
  const offset = h.index + h[0].length, body = text.slice(0, h.index), rest = text.slice(offset), stop = rest.search(/^#+ \S/m), list = stop < 0 ? rest : rest.slice(0, stop);
  const entries = split(list).map(({ text: raw, index }) => { const t = raw.trim().replace(/^[-*]\s+/, "").replace(/\s+/g, " "); return { text: t.replace(/^\*[. ]*/, ""), studied: /^\*/.test(t), index: offset + index, number: t.match(/^\[?(\d+)[\].]\s/)?.[1], year: yearsOf(t)[0], laws: lawsOf(t), author: t.replace(/^\[?\d+[\].]\s*/, "").match(/^[^\p{L}]*((?:[\p{Ll}]{2,3} )*\p{Lu}[\p{L}'’-]+)/u)?.[1] }; }).filter((e) => e.text.length > 15);
  if (entries.filter((e) => e.number).length > entries.length / 2) {
    const used = new Set([...body.matchAll(/\[(\d+(?:\s?[-–,;]\s?\d+)*)\]/g)].flatMap((m) => m[1].split(/[,;]/).flatMap((x) => { const [a, b] = x.split(/[-–]/).map(Number); return b ? Array.from({ length: Math.min(b - a + 1, 200) }, (_, i) => a + i) : [a]; })));
    for (const n of used) if (!entries.some((e) => Number(e.number) === n)) add("important", "references", `[${n}] is cited but is not in the reference list`);
    if (used.size) for (const e of entries) if (e.number && !used.has(Number(e.number))) add("check", "references", `[${e.number}] is in the list but never cited: ${e.text.slice(0, 80)}`, e.index);
  } else {
    // An asterisk marks the studies a meta-analysis counts, which need no citation.
    // "sure" has the shape of a citation. The rest, such as "(PISA 2022)", counts as a mention but is never reported as missing
    const cited = [], laws = lawsOf(body), put = (author, years, index, sure) => { for (const y of years) if (!cited.some((c) => c.author === author && c.y === y)) cited.push({ author, y, index, sure }); };
    for (const m of body.matchAll(new RegExp(`\\(([^()]*\\b${YEAR}[^()]*)\\)`, "gu"))) for (const piece of m[1].split(";")) {
      const part = piece.replace(SECOND_HAND, ""), hit = NOT_A_SOURCE.test(part) || /\bNo(?:mor|\.)/.test(part) ? null : part.match(PART);
      if (hit) put(hit[1], yearsOf(hit[2]), m.index, true); else for (const w of part.match(/\p{Lu}[\p{L}'’-]+/gu) ?? []) put(w, yearsOf(part), m.index, false);
    }
    for (const m of body.matchAll(NARRATIVE)) put(m[1], yearsOf(m[2]), m.index, !m[3] && !NOT_A_SOURCE.test(m[1]) && !/^\p{Lu}{2,}$/u.test(m[1]));
    for (const c of cited.filter((x) => x.sure)) {
      const same = entries.filter((e) => names(c.author, e.text)), key = `${c.author.split(/,| & | and | dan | et al| dkk/)[0]} ${c.y}`;
      if (!same.length) add("important", "references", `${key} is cited but is not in the reference list`, c.index);
      else if (!same.some((e) => e.text.includes(c.y))) add("important", "references", `${key} is cited, but the list gives ${same.map((e) => e.year ?? "no year").join(", ")}`, c.index);
    }
    if (cited.length || laws.length) for (const e of entries) if (e.author && !e.studied && !e.laws.some((l) => laws.includes(l)) && !cited.some((c) => names(c.author, e.text) && (!e.year || e.text.includes(c.y)))) add("check", "references", `never cited in the text: ${e.text.slice(0, 80)}`, e.index);
  }
  const seen = new Set(), now = new Date().getFullYear();
  for (const e of entries) {
    const key = plain(e.text.replace(/^\[?\d+[\].]\s*/, "")).replace(/[^\p{L}\d]/gu, "").slice(0, 90); if (seen.has(key)) add("check", "references", `listed twice: ${e.text.slice(0, 80)}`, e.index); seen.add(key);
    if (e.year && Number(e.year.slice(0, 4)) > now + 1) add("important", "references", `the year ${e.year} is in the future: ${e.text.slice(0, 80)}`, e.index);
    if (/\bdoi\b/i.test(e.text) && !/10\.\d{4,9}\/\S+/.test(e.text)) add("check", "references", `the DOI is not in the form 10.xxxx/...: ${e.text.slice(0, 100)}`, e.index);
  }
  return { entries, dois: dois(text) };
}
const dois = (text) => [...new Set([...text.matchAll(/\b10\.\d{4,9}\/[^\s"<>]+/g)].map((m) => { let d = m[0].replace(/[.,;:\]]+$/, ""); while (d.endsWith(")") && (d.match(/\)/g) ?? []).length > (d.match(/\(/g) ?? []).length) d = d.slice(0, -1); return d; }))];

// --- structure ----------------------------------------------------------------------------------------------------------------
function structure(text, add) {
  const abstract = text.match(/^(?:#+\s*)?(?:abstract|abstrak)\s*:?\s*\n([\s\S]*?)(?=^\s*(?:#+ |\*{0,2}(?:keywords|kata kunci)))/im);
  if (abstract) {
    const body = text.slice(abstract.index + abstract[0].length), values = new Set([...body.matchAll(/\d+(?:[.,]\d+)*/g)].map((m) => toNumber(m[0])));
    if (body.split(/\s+/).length > 300) for (const m of new Set([...abstract[1].matchAll(/(?<![\p{L}\d.,-])\d+(?:[.,]\d+)*(?![\p{L}\d]|\s?%?\s?(?:CI|IK|confidence|credible))/gu)].map((x) => x[0]))) if (!values.has(toNumber(m)) && toNumber(m) > 3) add("important", "abstract", `${m} is in the abstract but nowhere in the body`, abstract.index);
  }
  for (const m of text.matchAll(/\[(?:citation needed|perlu sumber|butuh sumber|fill in[^\]]*|isi[^\]]*|todo[^\]]*|\?\??)\]|\(\?\?\)/gi)) add("check", "gap", `still open: ${m[0]}`, m.index);
  const opens = /^(?:(?:According to|Menurut|Penelitian(?: oleh)?|Studi(?: oleh)?) )?\p{Lu}[\p{L}'’-]+(?:(?:,? (?:&|and|dan) )\p{Lu}[\p{L}'’-]+)?(?: et al\.?,?| dkk\.?,?)? \((?:1[89]|20)\d\d/u;
  for (const p of text.matchAll(/[^\n]+(?:\n(?!\s*\n)[^\n]+)*/g)) { let run = 0; for (const s of p[0].split(/(?<!et al|dkk)(?<=[.!?])\s+(?=\p{Lu})/u)) { run = opens.test(s) ? run + 1 : 0; if (run === 3) { add("check", "synthesis", `three sentences in a row open with an author and a year. Group the sources by what they claim: "${p[0].slice(0, 70)}..."`, p.index); break; } } }
}

/**
 * Check a research draft for statistics, percentages, citations and structure problems.
 * @param {string} source
 * @returns {{ items: any[], references: any[], dois: string[] }}
 */
export function check(source) {
  const text = source.replace(/^\uFEFF/, "").replace(/\r/g, "").replace(/(?<=\p{L})\*{1,2}(?=\s?[(=])|\*{1,2}(?=(?:t|F|r|p|z)\*{1,2})/gu, ""), items = [];
  const add = (level, kind, message, index) => items.push({ level, kind, message, line: index == null ? null : text.slice(0, index).split("\n").length });
  statistics(text, add); percentages(text, add); const refs = citations(text, add); structure(text, add);
  return { items: items.sort((a, b) => (a.level === b.level ? (a.line ?? 0) - (b.line ?? 0) : a.level === "important" ? -1 : 1)), references: refs.entries, dois: refs.dois };
}

// --- opt-in lookup ------------------------------------------------------------------------------------------------------------
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
/**
 * Look up a DOI against Crossref or DataCite and compare the title, first authors and year with the reference entry.
 * @param {string} doi
 * @param {string} [entry]
 * @param {typeof fetch} [get]
 * @returns {Promise<Record<string, any>>}
 */
export async function lookup(doi, entry = "", get = fetch) {
  const id = String(doi ?? "").trim();
  if (!/^10\.\d+\/\S+$/.test(id)) throw new Error(`not a DOI: ${id || "(empty)"}`);
  const url = encodeURIComponent(id).replace(/%2F/g, "/"), hosts = new Set(["doi.org", "api.crossref.org", "api.datacite.org"]);
  const json = async (u) => {
    if (!hosts.has(new URL(u).hostname)) throw new Error(`unexpected DOI lookup host: ${u}`);
    const r = await get(u, { headers: { "user-agent": "not-just-x (reference check)" }, signal: AbortSignal.timeout(15000), redirect: "error" });
    if (r.status === 429) throw new Error("the service asks to slow down, try again later");
    return r.ok ? r.json() : null;
  };
  const agency = (await json(`https://doi.org/doiRA/${url}`))?.[0]?.RA;
  if (!agency) return { doi, level: "important", message: "this DOI is not registered. Check it by hand, it may be mistyped" };
  let title, year, authors = [], retracted = false;
  if (agency === "Crossref") { const w = (await json(`https://api.crossref.org/works/${url}`))?.message; if (w) { title = w.title?.[0]; year = (w.issued ?? w.published)?.["date-parts"]?.[0]?.[0]; authors = (w.author ?? []).map((a) => a.family ?? a.name).filter(Boolean); retracted = (w["updated-by"] ?? []).some((u) => /retract|withdraw/i.test(u.type)) || /^retracted/i.test(title ?? ""); } }
  else if (agency === "DataCite") { const w = (await json(`https://api.datacite.org/dois/${url}`))?.data?.attributes; if (w) { title = w.titles?.[0]?.title; year = w.publicationYear; authors = (w.creators ?? []).map((a) => a.familyName ?? a.name).filter(Boolean); } }
  if (!title) return { doi, level: "check", message: `registered with ${agency}, but no record to compare. Check it by hand` };
  const record = `${authors.slice(0, 3).join(", ") || "no author"} (${year ?? "no year"}). ${title}`;
  if (retracted) return { doi, level: "important", message: `RETRACTED: ${record}`, record };
  if (!entry) return { doi, level: "ok", message: record, record };
  const text = plain(entry), w = [...new Set(plain(title.replace(/<[^>]+>/g, "")).match(/[\p{L}\d]{4,}/gu) ?? [])], share = w.length ? w.filter((x) => text.includes(x)).length / w.length : 1, wrong = [];
  if (share < 0.6) wrong.push("title"); if (authors.length && !authors.slice(0, 3).some((a) => text.includes(plain(a)))) wrong.push("author"); if (year && ![year - 1, year, year + 1].some((y) => entry.includes(String(y)))) wrong.push("year");
  return wrong.length ? { doi, level: wrong.includes("title") ? "important" : "check", message: `the ${wrong.join(" and ")} differ${wrong.length > 1 ? "" : "s"} from the record: ${record}`, record } : { doi, level: "ok", message: record, record };
}

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2), files = args.filter((x) => !x.startsWith("--"));
  try { assertFlags(args, { flags: ["--lookup", "--json"] }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  if (files.length !== 1) { console.error("Usage: node paper.mjs draft.md [--lookup] [--json]"); process.exit(1); }
  const read = (f) => { try { return readFileSync(f, "utf8"); } catch (e) { console.error(`not-just-x: cannot read ${f}: ${e.code ?? e.message}`); process.exit(1); } };
  const r = check(read(files[0]));
  if (args.includes("--lookup")) { r.lookup = []; for (const d of r.dois) { try { r.lookup.push(await lookup(d, r.references.find((e) => e.text.includes(d))?.text)); } catch (e) { r.lookup.push({ doi: d, level: "check", message: `not checked: ${e.message}` }); } await wait(250); } }
  if (args.includes("--json")) console.log(JSON.stringify(r, null, 2));
  else {
    console.log(r.items.length ? `${r.items.length} to look into, ${r.references.length} references, ${r.dois.length} DOIs` : `Nothing found by the offline checks (${r.references.length} references, ${r.dois.length} DOIs).`);
    for (const x of r.items) console.log(`  [${x.level}] ${x.line ? `line ${x.line}, ` : ""}${x.kind}: ${x.message}`);
    for (const x of r.lookup ?? []) console.log(`  [${x.level}] ${x.doi}: ${x.message}`);
  }
  process.exitCode = [...r.items, ...(r.lookup ?? [])].some((x) => x.level === "important") ? 2 : 0;
}
