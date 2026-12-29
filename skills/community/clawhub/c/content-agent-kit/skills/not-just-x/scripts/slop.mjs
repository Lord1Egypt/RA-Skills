#!/usr/bin/env node
// Points at the sentences that read as machine-made, says why, and gives a slop score from 0 to 100.
//   node slop.mjs draft.md                      report for a person
//   node slop.mjs draft.md --mode academic      general (default), content, product, career, academic, code, ux, docs, prompt, data, education, formal
//   node slop.mjs draft.md --json               the same as JSON
//   node slop.mjs draft.md --lang id            force en, id or zh instead of auto-detecting
//   node slop.mjs before.md after.md            both scores side by side
//   cat draft.md | node slop.mjs -              reads standard input (also --stdin)
// A .notjustx.json in the working directory or a parent can set mode, lang and failOn.
// It never changes the text. A low score means that none of the known patterns were found, not that the text is good,
// and a high score is no proof that a machine wrote it. People write like this too.
import { existsSync, readFileSync } from "node:fs";
import { extname, join } from "node:path";
import { isMain } from "./cli.mjs";
import { LANGUAGES, loadConfig } from "./config.mjs";
import { languages, sentences } from "./voice.mjs";
import shared from "../rules/shared.mjs";
import en from "../rules/en.mjs";
import id from "../rules/id.mjs";
import zh from "../rules/zh.mjs";

export const MODES = ["general", "content", "product", "career", "academic", "code", "ux", "docs", "prompt", "data", "education", "formal"];
export const RULES = [...shared, ...en, ...id, ...zh];
const WEIGHTS = join(import.meta.dirname, "../rules/weights.json");
const SLASH = new Set([".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".java", ".c", ".h", ".cc", ".cpp", ".cs", ".go", ".rs", ".swift", ".kt", ".php", ".dart", ".scala", ".css", ".scss"]);
const HASH = new Set([".py", ".rb", ".sh", ".bash", ".yml", ".yaml", ".toml", ".r", ".pl", ".ps1", ".tf", ".ex", ".exs"]);
export const CODE_FILES = new Set([...SLASH, ...HASH]);
const spaces = (s) => s.replace(/[^\n]/g, " ");

// Everything that is not the author's prose becomes spaces, so that positions and line numbers stay right
export function clean(source, file = "") {
  let t = source.replace(/^\uFEFF/, " ").replace(/\r/g, " ");
  const ext = extname(file).toLowerCase();
  if (SLASH.has(ext) || HASH.has(ext)) {
    const strings = String.raw`"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'` + (SLASH.has(ext) ? "|`(?:\\\\.|[^`\\\\])*`" : "");
    const comments = SLASH.has(ext) ? String.raw`\/\*[\s\S]*?\*\/|\/\/[^\n]*` : String.raw`"""[\s\S]*?"""|'''[\s\S]*?'''|#[^\n]*`;
    let out = "", at = 0;
    for (const m of t.matchAll(new RegExp(`(${comments})|(?:${strings})`, "g"))) {
      out += spaces(t.slice(at, m.index)) + (m[1] ? m[1].replace(/^\s*(?:\/\*+|\*\/|\*|\/\/+|#+!?|"""|''')|\*\/$|"""$|'''$/gm, spaces) : spaces(m[0]));
      at = m.index + m[0].length;
    }
    return out + spaces(t.slice(at));
  }
  return t.replace(/^---\n[\s\S]*?\n---(?=\n)/, spaces).replace(/^(```|~~~)[\s\S]*?^\1/gm, spaces).replace(/<!--[\s\S]*?-->/g, spaces).replace(/`[^`\n]+`/g, (m) => "x".repeat(m.length)).replace(/(?<=\]\()[^)\s]+(?=[)\s])|https?:\/\/[^\s)>\]]+/g, (m) => "x".repeat(m.length)).replace(/^[ \t]*>.*$/gm, spaces);
}

const wordCount = (s) => (s.match(/\p{Script=Han}/gu)?.length ?? 0) + (s.replace(/\p{Script=Han}/gu, " ").match(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu) ?? []).length;
function document(source, file, mode) {
  const text = clean(source, file), body = text.replace(/^#{1,6} .*$/gm, spaces);
  const list = []; let from = 0;
  for (const s of sentences(body)) { const i = body.indexOf(s, from); list.push({ text: s, index: i < 0 ? from : i, words: wordCount(s) }); from = (i < 0 ? from : i) + s.length; }
  return { source, file, text, body, mode, languages: languages(body), sentences: list, words: wordCount(body), paragraphs: body.split(/\n\s*\n/).map((p) => p.trim()).filter((p) => /\p{L}/u.test(p)), headings: [...text.matchAll(/^#{1,6} (.*)$/gm)].map((m) => ({ text: m[1], index: m.index })) };
}

export function inspect(source, { file = "", mode = "general", lang } = {}) {
  const doc = document(source, file, mode), findings = [], features = {};
  if (lang) { if (!LANGUAGES.includes(lang)) throw new Error(`Unknown language: ${lang}`); doc.languages = [lang]; }
  const lineStarts = [0];
  for (let i = source.indexOf("\n"); i >= 0; i = source.indexOf("\n", i + 1)) lineStarts.push(i + 1);
  const lineOf = (i) => {
    let lo = 0, hi = lineStarts.length - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (lineStarts[mid] <= i) lo = mid; else hi = mid - 1; }
    return lo + 1;
  };
  // Quoted words are somebody else's, or an example. They are not to be edited, so they are not findings
  const quoted = mode === "code" ? [] : [...source.matchAll(/“[^”\n]{2,300}”|(?<![\p{L}\d])"[^"\n]{2,300}"(?![\p{L}\d])/gu)].map((m) => [m.index, m.index + m[0].length]).filter(([a, b]) => b - a < source.trim().length * 0.8);
  const own = (h) => h.index == null || !quoted.some(([a, b]) => h.index >= a && h.index + String(h.quote).length <= b);
  for (const rule of RULES) {
    if ((rule.lang && !doc.languages.includes(rule.lang)) || rule.notIn?.includes(mode) || (rule.onlyIn && !rule.onlyIn.includes(mode))) continue;
    let hits = rule.find ? [...(rule.headings ? doc.text : doc.body).matchAll(rule.find)].map((m) => ({ index: m.index + (m[0].length - m[0].trimStart().length), quote: m[0] })) : rule.measure(doc) ?? [];
    hits = hits.filter(own);
    if (!hits.length) continue;
    // A number that is normal in human text is neither reported nor counted, so that every point of the score can be explained
    if (rule.allow && hits.length <= rule.allow * Math.max(1, doc.words / 300)) continue;
    features[rule.id] = hits.length;
    const scored = weightOf(rule, doc.languages[0]) > 0.05;
    for (const h of hits) findings.push({ rule: rule.id, line: h.index == null ? null : lineOf(h.index), quote: String(h.quote).replace(/\s+/g, " ").trim().slice(0, 160), why: rule.why, fix: rule.fix, strength: rule.strength, scored });
  }
  return { language: doc.languages[0], mode, words: doc.words, score: mode === "code" ? null : score(features, doc), findings: findings.sort((a, b) => (a.line ?? 0) - (b.line ?? 0)), features };
}

// How often a pattern shows up per 250 words, flattened so that ten repeats do not count ten times as much as one
export const signal = (hits, words) => Math.log2(1 + (hits * 250) / Math.max(words, 120));
const table = existsSync(WEIGHTS) ? JSON.parse(readFileSync(WEIGHTS, "utf8")) : { rules: {}, bias: {}, unmeasured: { 1: 0.2, 2: 0.6, 3: 1.5 } };
const weightOf = (rule, language) => table.rules[rule.id]?.[language] ?? table.unmeasured[rule.strength];
// Code has no score: measured on 1,097 files from before 2022, comments by people and by models are too much alike.
// Weights come from tools/measure.mjs. A text without a single finding scores 0
export function score(features, doc, t = table) {
  const bias = t.bias[doc.languages[0]] ?? -1, base = 1 / (1 + Math.exp(-bias)); let z = bias;
  for (const [id, hits] of Object.entries(features)) z += (t.rules[id]?.[doc.languages[0]] ?? t.unmeasured[RULES.find((r) => r.id === id).strength]) * signal(hits, doc.words);
  return Math.round((100 * (1 / (1 + Math.exp(-z)) - base)) / (1 - base));
}

export const verdict = ({ score, findings }) => (findings.some((f) => f.strength === 3 && /leftover|chat-wrapper/.test(f.rule)) ? "fix first" : score >= 60 ? "strong" : score >= 25 ? "some" : "little");

// The findings as text, one entry per pattern with up to four quotes, so that the reader sees the habit and not a list of repeats
export function report(r, head = true) {
  const out = head ? [r.score == null ? `${r.findings.length} finding${r.findings.length === 1 ? "" : "s"} in ${r.words} words of comments and text. Code gets no score, see references/mediums/code/core.md` : `slop score ${r.score} of 100, ${verdict(r)} signs (${r.words} words, ${r.language}, ${r.mode} mode)`] : [];
  if (r.score != null && r.words < 80) out.push("Short text: the score is unreliable below about 80 words, so look at the findings instead.");
  const groups = new Map(); for (const f of r.findings) groups.set(f.rule, [...(groups.get(f.rule) ?? []), f]);
  const show = (list) => { for (const g of list) out.push(`  ${g[0].rule}${g.length > 1 ? ` (${g.length}x)` : ""}: ${g[0].why} ${g[0].fix}`, ...g.slice(0, 4).map((f) => `    ${f.line ? `line ${f.line}` : "whole text"}: "${f.quote}"`)); };
  const all = [...groups.values()], rest = r.score == null ? [] : all.filter((g) => !g[0].scored);
  show(all.filter((g) => !rest.includes(g)).sort((a, b) => b[0].strength - a[0].strength));
  if (rest.length) { out.push("  Clichés that people write as often as machines, so they are not in the score:"); show(rest); }
  return out.join("\n");
}

if (isMain(import.meta.url)) {
  let config = { file: null };
  try { config = loadConfig(process.cwd(), { modes: MODES }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  const args = process.argv.slice(2), json = args.includes("--json"), stdin = args.includes("--stdin");
  const at = args.indexOf("--mode"), langAt = args.indexOf("--lang"), failAt = args.indexOf("--fail-on");
  const cliMode = at >= 0 ? args[at + 1] : undefined, cliLang = langAt >= 0 ? args[langAt + 1] : undefined;
  const mode = cliMode ?? config.mode, lang = cliLang ?? config.lang;
  const failRaw = failAt >= 0 ? args[failAt + 1] : config.failOn;
  const failOn = failRaw === undefined || failRaw === null || failRaw === "" ? null : Number(failRaw);
  const files = args.filter((x, i) => !x.startsWith("--") && (at < 0 || i !== at + 1) && (langAt < 0 || i !== langAt + 1) && (failAt < 0 || i !== failAt + 1));
  if (stdin) { if (files.length) { console.error("not-just-x: --stdin cannot be combined with file paths"); process.exit(1); } files.push("-"); }
  if (!files.length || (mode && !MODES.includes(mode)) || (lang && !LANGUAGES.includes(lang)) || (failOn !== null && (!Number.isFinite(failOn) || failOn < 0 || failOn > 100))) {
    console.error(`Usage: node slop.mjs <file|-> [second file] [--mode ${MODES.join("|")}] [--lang ${LANGUAGES.join("|")}] [--stdin] [--json] [--fail-on 0..100]`); process.exit(1);
  }
  const results = files.map((f) => { const ext = extname(f).toLowerCase(); return { file: f, ...inspect(readFileSync(f === "-" ? 0 : f, "utf8"), { file: f, mode: mode ?? (SLASH.has(ext) || HASH.has(ext) ? "code" : "general"), lang }) }; });
  if (json) console.log(JSON.stringify(results.length === 1 ? results[0] : results, null, 2));
  else for (const r of results) console.log(`${results.length > 1 ? `${r.file}: ` : ""}${report(r)}`);
  if (failOn !== null && results.some((r) => r.score != null && r.score >= failOn)) process.exitCode = 2;
}
