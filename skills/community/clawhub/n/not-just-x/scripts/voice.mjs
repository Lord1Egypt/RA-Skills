#!/usr/bin/env node
// Measures how a person writes, from their own samples, and compares a draft with it.
//   node voice.mjs sample1.md sample2.md ...                 prints the profile
//   node voice.mjs sample1.md sample2.md --draft draft.md    prints what the draft does differently
//   add --json for machine-readable output
// The numbers only describe habits. What the person cares about and how they argue has to be read, not counted.
import { readFileSync } from "node:fs";
import { isMain } from "./cli.mjs";
import { assertFlags } from "./config.mjs";

const PRONOUNS = {
  id: ["gue", "gua", "gw", "lo", "lu", "aku", "kamu", "saya", "anda", "kami", "kita"],
  en: ["i", "we", "you", "one"],
  zh: ["我", "你", "您", "我们", "大家"],
  ja: ["私", "僕", "俺", "あなた", "君", "私たち", "皆さん"],
  ko: ["나", "저", "너", "우리", "당신", "여러분"],
  fr: ["je", "tu", "vous", "nous", "on", "il", "elle", "ils", "elles"],
};
const CASUAL_ID = /(?<!\p{L})(nggak|enggak|gak|ga|banget|sih|dong|deh|kok|nih|tuh|kayak|gimana|udah|aja|cuma|bikin|emang|kalo|biar|ngerti)(?!\p{L})/giu;
const FORMAL_ID = /(?<!\p{L})(merupakan|tersebut|terhadap|sehingga|adapun|yakni|dapat|telah|guna|melalui|sebagaimana|demikian|oleh karena itu)(?!\p{L})/giu;
const CONTRACTION = /\b(?:\w+n['’]t|(?:i|you|we|they|he|she|it|that|there|what|who|let)['’](?:m|re|ve|ll|d|s))\b/gi;
const FULL_FORM = /\b(?:do not|does not|did not|is not|are not|was not|cannot|can not|will not|would not|should not|i am|you are|we are|they are|it is|that is|i have|we have|i will|we will)\b/gi;
const COMMON_ID = /(?<!\p{L})(yang|dan|di|ini|itu|dengan|untuk|dari|ada|tidak|nggak|bisa|juga|karena|kalau|sudah|akan|pada|ke|saya|gue|aku)(?!\p{L})/giu;
const COMMON_EN = /\b(the|and|of|to|is|in|that|it|for|was|with|as|on|are|this|have|be|not|but|from|they|we|you|i)\b/gi;
const COMMON_FR = /(?<!\p{L})(le|la|les|des|une|est|pour|dans|que|qui|avec|pas|sur|aux|ce|cette|il|elle|nous|vous|ils|elles|du|de|et|mais|ou|donc|très|être|avoir|faire|plus|au|se|ne|sont|leur|leurs|comme|tout|aussi|sans|même|entre|depuis|on)(?!\p{L})/giu;

/**
 * Strip front matter, code fences, headings, link targets and bare URLs, leaving running prose.
 * @param {string} t
 * @returns {string}
 */
export const prose = (t) => t.replace(/^\uFEFF/, "").replace(/\r/g, "").replace(/^---\n[\s\S]*?\n---\n/, "").replace(/```[\s\S]*?```/g, "").replace(/^#+ .*$/gm, "").replace(/!?\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/https?:\/\/\S+/g, "").trim();
/**
 * Split prose into sentences across Latin, Indonesian, Chinese, Japanese and Korean punctuation.
 * @param {string} t
 * @returns {string[]}
 */
export const sentences = (t) => t.split(/(?<=[.!?…]["”')]?)\s+(?=["“'(]?[\p{Lu}\p{N}\p{Extended_Pictographic}\p{Script=Hangul}])|(?<=[。！？])|\n+/u).map((s) => s.trim()).filter((s) => /\p{L}/u.test(s));
const HAN = /\p{Script=Han}/gu, KANA = /[\p{Script=Hiragana}\p{Script=Katakana}]/gu, HANGUL = /\p{Script=Hangul}/gu;
/**
 * The languages a text is written in, main one first. Very short texts give no clue, so both Latin languages are returned.
 * @param {string} t
 * @returns {string[]}
 */
export function languages(t) {
  const zh = t.match(HAN)?.length ?? 0, ja = t.match(KANA)?.length ?? 0, ko = t.match(HANGUL)?.length ?? 0;
  const id = t.match(COMMON_ID)?.length ?? 0, en = t.match(COMMON_EN)?.length ?? 0, fr = t.match(COMMON_FR)?.length ?? 0;
  if (ko >= 4 && ko >= ja && ko >= zh) return ["ko"];
  if (ja >= 4 && ja + zh >= 4) return ["ja"];
  if (zh >= 4 && zh >= Math.max(id, en, fr, ja, ko)) {
    const rest = [];
    if (en >= 4) rest.push("en");
    if (id >= 4) rest.push("id");
    return ["zh", ...rest];
  }
  if (fr >= 4 && fr > Math.max(id, en)) {
    const rest = [];
    if (en >= 4) rest.push("en");
    if (id >= 4) rest.push("id");
    return ["fr", ...rest];
  }
  const order = id > en ? ["id", "en"] : ["en", "id"];
  return id + en < 4 || Math.min(id, en) / (id + en) >= 0.2 ? order : [order[0]];
}
/**
 * The main language code (en, id, zh, ja, ko or fr) of a text.
 * @param {string} t
 * @returns {string}
 */
export const language = (t) => languages(t)[0];
const count = (t, r) => (t.match(r) ?? []).length;
const mean = (a) => a.reduce((x, y) => x + y, 0) / (a.length || 1);
const quantile = (a, q) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(q * a.length))] ?? 0;

/**
 * Measure the writing habits of a set of sample texts.
 * @param {string[]} texts
 * @returns {Record<string, any>}
 */
export function profile(texts) {
  const t = texts.map(prose).join("\n\n"), all = sentences(t), lang = language(t), cjk = lang === "zh" || lang === "ja";
  const cjkWords = (s) => (s.match(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/gu)?.length ?? 0) + (s.replace(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/gu, " ").match(/[\p{L}\p{N}'’]+/gu) ?? []).length;
  const lengths = all.map((s) => (cjk ? cjkWords(s) : s.split(/\s+/).length));
  const tokens = t.toLowerCase().match(/[\p{L}\p{N}'’]+/gu) ?? [], wordTotal = cjk ? cjkWords(t) : tokens.length;
  const per = (n, unit = 100) => Number(((n / (wordTotal || 1)) * unit).toFixed(2));
  const paragraphs = t.split(/\n\s*\n/).filter((p) => /\p{L}/u.test(p)), m = mean(lengths);
  const pronounCounts = new Map();
  if (cjk) {
    let rest = t;
    for (const p of [...PRONOUNS[lang]].sort((a, b) => b.length - a.length)) {
      const re = new RegExp(p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gu"), hits = rest.match(re)?.length ?? 0;
      if (hits) pronounCounts.set(p, hits);
      rest = rest.replace(re, " ");
    }
  } else for (const w of tokens) pronounCounts.set(w, (pronounCounts.get(w) ?? 0) + 1);
  const pronouns = PRONOUNS[lang].map((p) => [p, pronounCounts.get(p) ?? 0]).filter(([, n]) => n).sort((a, b) => b[1] - a[1]);
  const contractions = count(t, CONTRACTION), full = count(t, FULL_FORM);
  return {
    language: lang, words: wordTotal, sentences: all.length,
    sentenceLength: Number(m.toFixed(1)), shortest: quantile(lengths, 0.1), longest: quantile(lengths, 0.9),
    variation: Number((Math.sqrt(mean(lengths.map((x) => (x - m) ** 2))) / (m || 1)).toFixed(2)),
    sentencesPerParagraph: Number((all.length / (paragraphs.length || 1)).toFixed(1)),
    pronouns: pronouns.map(([p]) => p), pronounRate: per(pronouns.reduce((a, [, n]) => a + n, 0)),
    questions: Number((all.filter((s) => /\?/.test(s)).length / (all.length || 1)).toFixed(2)),
    exclamations: Number((all.filter((s) => /!/.test(s)).length / (all.length || 1)).toFixed(2)),
    emoji: per(count(t, /(?![\u00a9\u00ae\u2122])\p{Extended_Pictographic}/gu)), dashes: per(count(t, /—|\s–\s|\s--\s/g)), parentheses: per(count(t, /\(/g)), semicolons: per(count(t, /;/g)), hashtags: count(t, /(^|\s)#[\p{L}\d_]+/gu),
    lists: count(t, /^\s*(?:[-*•]|\d+[.)])\s/gm), lowercaseStarts: Number((all.filter((s) => /^\p{Ll}/u.test(s)).length / (all.length || 1)).toFixed(2)),
    ...(lang === "id"
      ? { casualWords: per(count(t, CASUAL_ID)), formalWords: per(count(t, FORMAL_ID)), englishWords: per(count(t, COMMON_EN)) }
      : { contractions: contractions + full ? Number((contractions / (contractions + full)).toFixed(2)) : null }),
  };
}

// [key, what it is, smallest gap worth mentioning (absolute), and as a share of the sample's value]
const HABITS = [
  ["sentenceLength", "words per sentence", 4, 0.3], ["variation", "variation in sentence length", 0.15, 0.3], ["sentencesPerParagraph", "sentences per paragraph", 1.2, 0.5],
  ["pronounRate", "personal pronouns per 100 words", 1.5, 0.5], ["questions", "share of sentences that ask something", 0.1, 0.5], ["exclamations", "share of sentences with an exclamation mark", 0.08, 0.5],
  ["emoji", "emoji per 100 words", 0.4, 0.5], ["dashes", "dashes per 100 words", 0.4, 0.5], ["parentheses", "parentheses per 100 words", 0.6, 0.6], ["semicolons", "semicolons per 100 words", 0.4, 0.6],
  ["casualWords", "casual words per 100 words", 1, 0.5], ["formalWords", "formal words per 100 words", 1, 0.5], ["contractions", "share of contractions", 0.25, 0.3], ["lowercaseStarts", "sentences starting in lower case", 0.15, 0.5],
];

/**
 * List the habits where a draft differs from a person's sample profile by more than the useful gap.
 * @param {Record<string, any>} sample
 * @param {Record<string, any>} draft
 * @returns {Array<Record<string, any>>}
 */
export function differences(sample, draft) {
  const out = [];
  if (sample.language !== draft.language) return [{ habit: "language", sample: sample.language, draft: draft.language, note: "Samples and draft are in different languages, so only compare tone and structure by reading." }];
  for (const [key, habit, gap, share] of HABITS) {
    const a = sample[key], b = draft[key];
    if (a == null || b == null || Math.abs(a - b) < gap || Math.abs(a - b) < share * Math.max(a, b)) continue;
    out.push({ habit, sample: a, draft: b });
  }
  const other = draft.pronouns.filter((p) => !sample.pronouns.includes(p));
  if (sample.pronouns.length && other.length) out.push({ habit: "pronouns the person does not use", sample: sample.pronouns.join(", "), draft: other.join(", ") });
  return out;
}

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2), json = args.includes("--json"), at = args.indexOf("--draft"), draftFile = at < 0 ? null : args[at + 1];
  try { assertFlags(args, { value: ["--draft"], flags: ["--json"] }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  const files = args.filter((x, i) => !x.startsWith("--") && (at < 0 || i !== at + 1));
  if (!files.length || (at >= 0 && !draftFile)) { console.error("Usage: node voice.mjs sample.md [more samples] [--draft draft.md] [--json]"); process.exit(1); }
  const read = (f) => { try { return readFileSync(f, "utf8"); } catch (e) { console.error(`not-just-x: cannot read ${f}: ${e.code ?? e.message}`); process.exit(1); } };
  const sample = profile(files.map(read)), result = { sample };
  if (draftFile) { result.draft = profile([read(draftFile)]); result.differences = differences(sample, result.draft); }
  if (sample.words < 300) result.warning = `Only ${sample.words} ${["zh", "ja"].includes(sample.language) ? "characters" : "words"} of samples. Below about 300 the numbers are unreliable, so trust your reading more.`;
  if (json) console.log(JSON.stringify(result, null, 2));
  else {
    if (result.warning) console.log(result.warning);
    if (!draftFile) for (const [k, v] of Object.entries(sample)) console.log(`${k}: ${Array.isArray(v) ? v.join(", ") || "none" : v}`);
    else if (!result.differences.length) console.log("The draft keeps the person's measurable habits.");
    else for (const d of result.differences) console.log(`${d.habit}: samples ${d.sample}, draft ${d.draft}${d.note ? `. ${d.note}` : ""}`);
  }
}
