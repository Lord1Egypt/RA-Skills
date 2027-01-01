#!/usr/bin/env node
// Measures sentence rhythm, punctuation, script ratios and formatting habits. These are descriptive numbers, not an authorship test.
//   node rhythm.mjs draft.md [--lang en|id|zh|ja|ko|fr] [--json]
//   cat draft.md | node rhythm.mjs - --lang ja
import { readFileSync } from "node:fs";
import { isMain } from "./cli.mjs";
import { LANGUAGES, assertFlags, flagValue, positionals } from "./config.mjs";
import { languages, prose, sentences } from "./voice.mjs";

const CJK_UNIT = new Set(["zh", "ja", "ko"]);
const wordCount = (s) => (s.match(/[\p{L}\p{N}]+(?:['’.-][\p{L}\p{N}]+)*/gu) ?? []).length;
const charCount = (s) => [...s.replace(/\s+/gu, "")].length;
const round = (n, places = 2) => Number.isFinite(n) ? Number(n.toFixed(places)) : null;

function stats(values) {
  const count = values.length;
  if (!count) return { count, mean: 0, sd: 0, cv: null, min: 0, max: 0 };
  const mean = values.reduce((a, b) => a + b, 0) / count;
  const sd = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / count);
  return { count, mean: round(mean), sd: round(sd), cv: mean ? round(sd / mean, 3) : null, min: Math.min(...values), max: Math.max(...values) };
}
const ratio = (part, whole) => whole ? round(part / whole, 3) : 0;

/**
 * Measure rhythm, punctuation, script and formatting for one text.
 * @param {string} source
 * @param {{ lang?: string }} [options]
 * @returns {Record<string, any>}
 */
export function measureRhythm(source, { lang } = {}) {
  const detected = lang ?? languages(source)[0] ?? "en";
  if (!LANGUAGES.includes(detected)) throw new Error(`Unknown language: ${detected}`);
  const bodyText = prose(source).split(/\r?\n/).filter((line) => !/^\s*(?:[-*•]|\d+[.)])\s+/.test(line)).join("\n");
  const list = sentences(bodyText);
  const unit = CJK_UNIT.has(detected) ? "characters" : "words";
  const lengths = list.map((s) => unit === "characters" ? charCount(s) : wordCount(s));
  const sentenceStats = stats(lengths);
  const paragraphs = bodyText.split(/\n\s*\n/).map((p) => sentences(p).length).filter((n) => n > 0);
  const paragraphStats = stats(paragraphs);
  const chars = charCount(bodyText) || 1;
  const count = (re, text = bodyText) => (text.match(re) ?? []).length;
  const punctuation = {
    sentenceMarksPer1000: round(1000 * count(/[.!?。！？]/gu) / chars, 1),
    commasPer1000: round(1000 * count(/[,，、]/gu) / chars, 1),
    colonsPer1000: round(1000 * count(/[:：]/gu) / chars, 1),
    semicolonsPer1000: round(1000 * count(/[;；]/gu) / chars, 1),
    ellipsis: count(/…|\.{3}/gu),
    emDashes: count(/[—–]/gu, source),
  };
  const letters = [...source].filter((c) => /\p{L}/u.test(c)).length || 1;
  const script = {
    han: ratio((source.match(/\p{Script=Han}/gu) ?? []).length, letters),
    hiragana: ratio((source.match(/\p{Script=Hiragana}/gu) ?? []).length, letters),
    katakana: ratio((source.match(/\p{Script=Katakana}/gu) ?? []).length, letters),
    hangul: ratio((source.match(/\p{Script=Hangul}/gu) ?? []).length, letters),
    latin: ratio((source.match(/\p{Script=Latin}/gu) ?? []).length, letters),
  };
  const formatting = {
    headings: count(/^\s*#{1,6}\s+\S/gm, source),
    boldSpans: count(/\*\*[^*\n]+\*\*/gu, source),
    bulletLines: count(/^\s*(?:[-*•]|\d+[.)])\s+\S/gm, source),
  };
  const signals = [];
  if (sentenceStats.count < 3) signals.push("Fewer than three sentences: rhythm numbers are descriptive only, read the text instead.");
  else if (sentenceStats.cv !== null && sentenceStats.cv < 0.25) signals.push("Sentence lengths are uniform across the text; this is descriptive, not an authorship test.");
  if (formatting.boldSpans >= 6) signals.push("Bold formatting is frequent; check whether every bold span helps navigation.");
  return {
    language: detected,
    unit,
    characters: chars,
    words: wordCount(source),
    sentences: sentenceStats,
    paragraphs: { count: paragraphs.length, sentenceCv: paragraphStats.cv },
    punctuation,
    formatting,
    script,
    signals,
  };
}

if (isMain(import.meta.url)) {
  const usage = `Usage: node rhythm.mjs <file|-> [second file] [--lang ${LANGUAGES.join("|")}] [--json]`;
  const fail = (message) => { if (message) console.error(`not-just-x: ${message}`); console.error(usage); process.exit(1); };
  const args = process.argv.slice(2), json = args.includes("--json");
  try { assertFlags(args, { value: ["--lang"], flags: ["--json"] }); } catch (e) { fail(e.message); }
  const langFlag = flagValue(args, "--lang");
  if (langFlag === null) fail("Missing value for --lang");
  if (langFlag !== undefined && !LANGUAGES.includes(langFlag)) fail(`Unknown language: ${langFlag}`);
  const files = positionals(args);
  if (!files.length) fail("No input file. Pass a file or - for stdin.");
  const rows = files.map((f) => {
    let text;
    try { text = readFileSync(f === "-" ? 0 : f, "utf8"); }
    catch (e) { console.error(`not-just-x: cannot read ${f === "-" ? "stdin" : f}: ${e.code ?? e.message}`); process.exit(1); }
    return { file: f, ...measureRhythm(text, langFlag ? { lang: langFlag } : {}) };
  });
  if (json) console.log(JSON.stringify(rows.length === 1 ? rows[0] : rows, null, 2));
  else for (const r of rows) {
    console.log(`${rows.length > 1 ? `${r.file}: ` : ""}${r.language} (${r.unit}): ${r.sentences.count} sentences, mean ${r.sentences.mean}, CV ${r.sentences.cv ?? "n/a"} (min ${r.sentences.min}, max ${r.sentences.max}); punctuation ${r.punctuation.sentenceMarksPer1000} sentence marks and ${r.punctuation.commasPer1000} commas per 1000 chars; bold ${r.formatting.boldSpans}, bullets ${r.formatting.bulletLines}, em dashes ${r.punctuation.emDashes}`);
    for (const s of r.signals) console.log(`  ${s}`);
  }
}
