#!/usr/bin/env node
// Points at the sentences that read as machine-made, says why, and gives a slop score from 0 to 100.
//   node slop.mjs draft.md                      report for a person
//   node slop.mjs draft.md --mode academic      general (default), content, product, career, academic, code, ux, docs, prompt, data, education, formal
//   node slop.mjs draft.md --json               the same as JSON
//   node slop.mjs draft.md --lang id            force en, id, zh, ja, ko or fr instead of auto-detecting
//   node slop.mjs draft.md --preset caption     pick a mode by job name; caption, email, listing, landing, cv, paper, code-comment and more
//   node slop.mjs draft.md --only en-*,id-*     run only matching rule ids or trailing-* prefixes (--rules is an alias)
//   node slop.mjs draft.md --skip en-triads     drop matching rules; both flags take a comma list
//   node slop.mjs --list-rules --preset paper   show which rules apply to a mode, preset and language
//   node slop.mjs before.md after.md            both scores side by side
//   cat draft.md | node slop.mjs -              reads standard input (also --stdin)
// A .notjustx.json in the working directory or a parent can set mode, preset, lang, failOn, only and skip.
// It never changes the text. A low score means that none of the known patterns were found, not that the text is good,
// and a high score is no proof that a machine wrote it. People write like this too.
import { existsSync, readFileSync } from "node:fs";
import { extname, join } from "node:path";
import { isMain } from "./cli.mjs";
import { LANGUAGES, PRESETS, assertFlags, flagValue, loadConfig, parseSelectors, positionals } from "./config.mjs";
import { languages, sentences } from "./voice.mjs";
import { redactText, redactValue } from "./redact.mjs";
import shared from "../rules/shared.mjs";
import en from "../rules/en.mjs";
import id from "../rules/id.mjs";
import zh from "../rules/zh.mjs";
import ja from "../rules/ja.mjs";
import ko from "../rules/ko.mjs";
import fr from "../rules/fr.mjs";

export const MODES = ["general", "content", "product", "career", "academic", "code", "ux", "docs", "prompt", "data", "education", "formal"];
export const RULES = [...shared, ...en, ...id, ...zh, ...ja, ...ko, ...fr];

const matchesSelector = (id, selector) => selector === id || (selector.endsWith("*") && id.startsWith(selector.slice(0, -1)));

// Resolve --only/--rules and --skip selectors against the rule list once, so a typo fails loudly instead of emptying the report.
/**
 * Resolve rule selectors (exact ids or trailing-* prefixes) into an allow/skip selection.
 * @param {{ only?: string | string[], skip?: string | string[] }} [selection]
 * @returns {{ rules: any[], only: string[], skip: string[] }}
 */
export function resolveSelection({ only, skip } = {}) {
  const allow = parseSelectors(only), deny = parseSelectors(skip);
  if (!allow.length && !deny.length) return { rules: RULES, only: allow, skip: deny };
  for (const [name, selectors] of [["only", allow], ["skip", deny]]) for (const selector of selectors) {
    if (!RULES.some((rule) => matchesSelector(rule.id, selector))) throw new Error(`Unknown rule selector in ${name}: ${selector}`);
  }
  let rules = allow.length ? RULES.filter((rule) => allow.some((selector) => matchesSelector(rule.id, selector))) : [...RULES];
  if (deny.length) rules = rules.filter((rule) => !deny.some((selector) => matchesSelector(rule.id, selector)));
  if (!rules.length) throw new Error("The only and skip selectors leave no rules");
  return { rules, only: allow, skip: deny };
}

// The rules that can fire for a mode and, when given, a language. Used by --list-rules.
/**
 * Rules that can fire for a mode and, when given, a language.
 * @param {{ mode?: string, lang?: string, only?: string | string[], skip?: string | string[] }} [options]
 * @returns {any[]}
 */
export function applicableRules({ mode = "general", lang, only, skip } = {}) {
  return resolveSelection({ only, skip }).rules.filter((rule) => (!rule.lang || !lang || rule.lang === lang) && !rule.notIn?.includes(mode) && (!rule.onlyIn || rule.onlyIn.includes(mode)));
}

/**
 * One line naming the active rule selection, or an empty string when all rules are in use.
 * @param {{ only: string[], skip: string[] } | undefined} selection
 * @returns {string}
 */
export function selectionNote(selection) {
  if (!selection) return "";
  const picked = selection.only.length ? `only ${selection.only.join(", ")}` : "all rules";
  const skipped = selection.skip.length ? `, skipping ${selection.skip.join(", ")}` : "";
  return `Rules limited: ${picked}${skipped}. The score counts only these rules.`;
}

const WEIGHTS = join(import.meta.dirname, "../rules/weights.json");
const SLASH = new Set([".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".java", ".c", ".h", ".cc", ".cpp", ".cs", ".go", ".rs", ".swift", ".kt", ".php", ".dart", ".scala", ".css", ".scss"]);
const HASH = new Set([".py", ".rb", ".sh", ".bash", ".yml", ".yaml", ".toml", ".r", ".pl", ".ps1", ".tf", ".ex", ".exs"]);
export const CODE_FILES = new Set([...SLASH, ...HASH]);
const spaces = (s) => s.replace(/[^\n]/g, " ");

/**
 * Blank everything that is not the author's prose (front matter, code fences, comments, link targets, quotes) with spaces
 * so that positions and line numbers stay right.
 * @param {string} source
 * @param {string} [file]
 * @returns {string}
 */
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

const CJK_CHAR = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/gu;
const wordCount = (s) => (s.match(CJK_CHAR)?.length ?? 0) + (s.replace(CJK_CHAR, " ").match(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu) ?? []).length;
function document(source, file, mode) {
  const text = clean(source, file), body = text.replace(/^#{1,6} .*$/gm, spaces);
  const list = []; let from = 0;
  for (const s of sentences(body)) { const i = body.indexOf(s, from); list.push({ text: s, index: i < 0 ? from : i, words: wordCount(s) }); from = (i < 0 ? from : i) + s.length; }
  return { source, file, text, body, mode, languages: languages(body), sentences: list, words: wordCount(body), paragraphs: body.split(/\n\s*\n/).map((p) => p.trim()).filter((p) => /\p{L}/u.test(p)), headings: [...text.matchAll(/^#{1,6} (.*)$/gm)].map((m) => ({ text: m[1], index: m.index })) };
}

/**
 * Inspect one text and return its language, mode, score, findings, feature counts and ruleHits.
 * @param {string} source
 * @param {{ file?: string, mode?: string, lang?: string, only?: string | string[], skip?: string | string[] }} [options]
 * @returns {{ language: string, mode: string, words: number, score: number | null, findings: any[], features: Record<string, number>, ruleHits: any[], selection?: { only: string[], skip: string[] } }}
 */
export function inspect(source, { file = "", mode = "general", lang, only, skip } = {}) {
  const selection = resolveSelection({ only, skip }), doc = document(source, file, mode), findings = [], features = {};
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
  for (const rule of selection.rules) {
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
  const ruleHits = Object.entries(features).map(([id, count]) => {
    const rule = RULES.find((item) => item.id === id);
    return { id, count, strength: rule.strength, scored: weightOf(rule, doc.languages[0]) > 0.05 };
  }).sort((a, b) => b.count - a.count || a.id.localeCompare(b.id));
  const limited = selection.only.length || selection.skip.length ? { selection: { only: selection.only, skip: selection.skip } } : {};
  return { language: doc.languages[0], mode, ...limited, words: doc.words, score: mode === "code" ? null : score(features, doc), findings: findings.sort((a, b) => (a.line ?? 0) - (b.line ?? 0)), features, ruleHits };
}

/**
 * How often a pattern shows up per 250 words, flattened so that ten repeats do not count ten times as much as one.
 * @param {number} hits
 * @param {number} words
 * @returns {number}
 */
export const signal = (hits, words) => Math.log2(1 + (hits * 250) / Math.max(words, 120));
const table = existsSync(WEIGHTS) ? JSON.parse(readFileSync(WEIGHTS, "utf8")) : { rules: {}, bias: {}, unmeasured: { 1: 0.2, 2: 0.6, 3: 1.5 } };
const weightOf = (rule, language) => table.rules[rule.id]?.[language] ?? table.unmeasured[rule.strength];
// Code has no score: measured on 1,097 files from before 2022, comments by people and by models are too much alike.
// Weights come from tools/measure.mjs. A text without a single finding scores 0
/**
 * Turn rule hit counts into the fitted 0-100 score for a document.
 * @param {Record<string, number>} features
 * @param {{ languages: string[], words: number }} doc
 * @param {{ rules: Record<string, Record<string, number>>, bias: Record<string, number>, unmeasured: Record<number, number> }} [t]
 * @returns {number}
 */
export function score(features, doc, t = table) {
  const bias = t.bias[doc.languages[0]] ?? -1, base = 1 / (1 + Math.exp(-bias)); let z = bias;
  for (const [id, hits] of Object.entries(features)) z += (t.rules[id]?.[doc.languages[0]] ?? t.unmeasured[RULES.find((r) => r.id === id).strength]) * signal(hits, doc.words);
  return Math.round((100 * (1 / (1 + Math.exp(-z)) - base)) / (1 - base));
}

/**
 * Short label for how strongly the findings read as machine habits.
 * @param {{ score: number | null, findings: any[] }} result
 * @returns {"fix first" | "strong" | "some" | "little"}
 */
export const verdict = ({ score, findings }) => (findings.some((f) => f.strength === 3 && /leftover|chat-wrapper/.test(f.rule)) ? "fix first" : score >= 60 ? "strong" : score >= 25 ? "some" : "little");

// The findings as text, one entry per pattern with up to four quotes, so that the reader sees the habit and not a list of repeats
/**
 * Format an inspect result as the human-readable report.
 * @param {ReturnType<typeof inspect>} r
 * @param {boolean} [head]
 * @returns {string}
 */
export function report(r, head = true) {
  const out = head ? [r.score == null ? `${r.findings.length} finding${r.findings.length === 1 ? "" : "s"} in ${r.words} words of comments and text. Code gets no score, see references/mediums/code/core.md` : `slop score ${r.score} of 100, ${verdict(r)} signs (${r.words} words, ${r.language}, ${r.mode} mode)`] : [];
  if (r.score != null && r.words < 80) out.push(`Short text: the score is unreliable below about 80 ${["zh", "ja"].includes(r.language) ? "characters" : "words"}, so look at the findings instead.`);
  if (r.selection) out.push(selectionNote(r.selection));
  const groups = new Map(); for (const f of r.findings) groups.set(f.rule, [...(groups.get(f.rule) ?? []), f]);
  const show = (list) => { for (const g of list) out.push(`  ${g[0].rule}${g.length > 1 ? ` (${g.length}x)` : ""}: ${g[0].why} ${g[0].fix}`, ...g.slice(0, 4).map((f) => `    ${f.line ? `line ${f.line}` : "whole text"}: "${f.quote}"`)); };
  const all = [...groups.values()], rest = r.score == null ? [] : all.filter((g) => !g[0].scored);
  show(all.filter((g) => !rest.includes(g)).sort((a, b) => b[0].strength - a[0].strength));
  if (rest.length) { out.push("  Clichés that people write as often as machines, so they are not in the score:"); show(rest); }
  return out.join("\n");
}

if (isMain(import.meta.url)) {
  const usage = `Usage: node slop.mjs <file|-> [second file] [--mode ${MODES.join("|")}] [--preset ${Object.keys(PRESETS).join("|")}] [--lang ${LANGUAGES.join("|")}] [--stdin] [--json] [--redact] [--fail-on 0..100] [--only ids] [--skip ids] [--list-rules]`;
  const fail = (message) => { if (message) console.error(`not-just-x: ${message}`); console.error(usage); process.exit(1); };
  let config = { file: null };
  try { config = loadConfig(process.cwd(), { modes: MODES }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  const args = process.argv.slice(2), json = args.includes("--json"), stdin = args.includes("--stdin"), list = args.includes("--list-rules"), redactOn = args.includes("--redact");
  try { assertFlags(args, { value: ["--mode", "--preset", "--lang", "--fail-on", "--only", "--rules", "--skip"], flags: ["--stdin", "--json", "--redact", "--list-rules"] }); } catch (e) { fail(e.message); }
  const cliMode = flagValue(args, "--mode"), cliPreset = flagValue(args, "--preset"), cliLang = flagValue(args, "--lang");
  const onlyFlag = flagValue(args, "--only", "--rules"), skipFlag = flagValue(args, "--skip"), failFlag = flagValue(args, "--fail-on");
  if (cliMode === null) fail("Missing value for --mode");
  if (cliPreset === null) fail("Missing value for --preset");
  if (cliLang === null) fail("Missing value for --lang");
  if (onlyFlag === null) fail("Missing value for --only");
  if (skipFlag === null) fail("Missing value for --skip");
  if (failFlag === null) fail("Missing value for --fail-on");
  if (cliMode !== undefined && cliPreset !== undefined) fail("Use either --mode or --preset, not both");
  if (cliMode !== undefined && !MODES.includes(cliMode)) fail(`Unknown mode: ${cliMode}`);
  if (cliPreset !== undefined && !(cliPreset in PRESETS)) fail(`Unknown preset: ${cliPreset}`);
  if (cliLang !== undefined && !LANGUAGES.includes(cliLang)) fail(`Unknown language: ${cliLang}`);
  const presetName = cliPreset ?? (cliMode === undefined ? config.preset : undefined);
  const mode = cliMode ?? config.mode ?? (presetName ? PRESETS[presetName].mode : undefined), lang = cliLang ?? config.lang;
  const onlyRaw = onlyFlag !== undefined ? onlyFlag : config.only, skipRaw = skipFlag !== undefined ? skipFlag : config.skip;
  let only, skip;
  try { ({ only, skip } = resolveSelection({ only: onlyRaw, skip: skipRaw })); } catch (e) { fail(e.message); }
  if (list) {
    const shownMode = mode ?? "general", rules = applicableRules({ mode: shownMode, lang, only, skip });
    if (json) console.log(JSON.stringify({ mode: shownMode, preset: presetName ?? null, lang: lang ?? null, total: RULES.length, rules: rules.map((r) => ({ id: r.id, language: r.lang ?? "shared", strength: r.strength, onlyIn: r.onlyIn ?? null, notIn: r.notIn ?? [] })) }, null, 2));
    else {
      console.log(`${rules.length} of ${RULES.length} rules apply to ${shownMode} mode${lang ? ` for ${lang}` : ""}${presetName ? ` (${presetName} preset)` : ""}. Pass --only ids or --skip ids to choose a subset; * at the end of a selector matches a prefix.`);
      for (const r of rules) console.log(`  ${r.id} [${r.lang ?? "shared"}] strength ${r.strength}: ${r.why}`);
    }
    process.exit(0);
  }
  const failRaw = failFlag !== undefined ? failFlag : config.failOn;
  const failOn = failRaw === undefined || failRaw === null || failRaw === "" ? null : Number(failRaw);
  if (failOn !== null && (!Number.isFinite(failOn) || failOn < 0 || failOn > 100)) fail(`--fail-on must be 0..100, got: ${failRaw}`);
  const files = positionals(args);
  if (stdin) { if (files.length && !(files.length === 1 && files[0] === "-")) fail("--stdin cannot be combined with file paths"); files.length = 0; files.push("-"); }
  if (!files.length) fail("No input file. Pass a file, - for stdin, or --list-rules.");
  const read = (f) => { try { return readFileSync(f === "-" ? 0 : f, "utf8"); } catch (e) { console.error(`not-just-x: cannot read ${f === "-" ? "stdin" : f}: ${e.code ?? e.message}`); process.exit(1); } };
  const results = files.map((f) => { const ext = extname(f).toLowerCase(); return { file: f, ...inspect(read(f), { file: f, mode: mode ?? (SLASH.has(ext) || HASH.has(ext) ? "code" : "general"), lang, only, skip }) }; });
  if (json) console.log(JSON.stringify(redactOn ? redactValue(results.length === 1 ? results[0] : results) : results.length === 1 ? results[0] : results, null, 2));
  else for (const r of results) { const line = `${results.length > 1 ? `${r.file}: ` : ""}${report(r)}`; console.log(redactOn ? redactText(line) : line); }
  if (failOn !== null && results.some((r) => r.score != null && r.score >= failOn)) process.exitCode = 2;
}
