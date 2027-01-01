#!/usr/bin/env node
// Compares a draft and its edit for dropped casual register or added officialese in English and Indonesian.
//   node register.mjs before.md after.md [--json] [--fail]
// Exit code: 0 printed the report, 2 with --fail when there is at least one finding, 1 wrong usage.
// The written guidance is in references/language/register.md.
import { existsSync, readFileSync } from "node:fs";
import { isMain } from "./cli.mjs";
import { assertFlags } from "./config.mjs";
import { language, prose } from "./voice.mjs";

const ID_CASUAL = /(?<!\p{L})(nggak|enggak|gak|ga|banget|sih|dong|deh|kok|nih|tuh|kayak|gimana|udah|aja|cuma|bikin|emang|kalo|biar|ngerti|pake|gpp|gapapa|gabut|mager|bgt|yg|gmn|gitu|gini|kek|hehe|wkwk|ngopi|nginep|td|skrg|blm|udh|dgn|krn|jg|tp|knp)(?!\p{L})/giu;
const ID_FORMAL = /(?<!\p{L})(merupakan|tersebut|terhadap|sehingga|adapun|yakni|dapat|telah|melalui|sebagaimana|demikian|sehubungan|dilaksanakan|diharapkan|upaya|mewujudkan|diperlukan)(?!\p{L})/giu;
const ID_FORMAL_PHRASES = /(?<!\p{L})(?:oleh karena itu|bersama ini|kami sampaikan|mohon perhatian|kerja samanya)(?!\p{L})/giu;
const ID_INFORMAL_PRONOUN = /(?<!\p{L})(gue|gua|gw|lo|lu|aku|kamu)(?!\p{L})/giu;
const ID_FORMAL_PRONOUN = /(?<!\p{L})(saya|anda)(?!\p{L})/giu;
const EN_CONTRACTION = /\b(?:\w+n['’]t|(?:i|you|we|they|he|she|it|that|there|what|who|let)['’](?:m|re|ve|ll|d|s))\b/giu;
const EN_SLANG = /(?<!\p{L})(gonna|wanna|gotta|kinda|sorta|ngl|tbh|idk|imo|omg|lol|yeah|yep|nope|dude|guys|ok|okay)(?!\p{L})/giu;
const EN_FORMAL = /(?<!\p{L})(?:furthermore|moreover|therefore|thus|hence|consequently|nevertheless|regarding|utilize|utilise|commence|subsequently|kindly|hereby|aforementioned|facilitate|endeavor|endeavour|with regard to|in addition|prior to|pursuant to|at your earliest convenience|please be advised|we are pleased to inform|do not hesitate to|it is important to note|please note that)(?!\p{L})/giu;
const RULES = {
  "register-casual-dropped": { why: "Dropping the writer's casual terms raises the register to a voice the draft did not have.", fix: "Put the original casual terms back; if one is unclear, ask instead of flattening it." },
  "register-formal-added": { why: "Officialese and formal connectors turn a relaxed draft into a notice.", fix: "Use the draft's own words and sentence shape; say the fact plainly." },
  "register-pronoun-shift": { why: "The edit moved from the writer's own pronouns to formal ones the draft did not use.", fix: "Keep the draft's pronoun set; ask before changing who is speaking to whom." },
  "register-linebreaks-collapsed": { why: "Merging short lines or paragraphs removes the shape the writer gave the text.", fix: "Keep the draft's paragraph and line breaks; cut words instead of collapsing the layout." },
};

function collect(text, regexes) {
  const counts = new Map();
  for (const re of regexes) {
    re.lastIndex = 0;
    for (const m of text.matchAll(re)) {
      const term = m[0].toLowerCase().replace(/’/g, "'");
      counts.set(term, (counts.get(term) ?? 0) + 1);
    }
  }
  return counts;
}
function summarise(text, lang) {
  const p = prose(text);
  const lines = p.split(/\n/).filter((line) => line.trim()).length;
  const paragraphs = p.split(/\n\s*\n/).filter((part) => part.trim()).length;
  const casual = lang === "id" ? collect(p, [ID_CASUAL]) : collect(p, [EN_SLANG, EN_CONTRACTION]);
  const formal = lang === "id" ? collect(p, [ID_FORMAL, ID_FORMAL_PHRASES]) : collect(p, [EN_FORMAL]);
  const informalPronouns = lang === "id" ? collect(p, [ID_INFORMAL_PRONOUN]) : new Map();
  const formalPronouns = lang === "id" ? collect(p, [ID_FORMAL_PRONOUN]) : new Map();
  const hasCasual = casual.size > 0 || informalPronouns.size > 0;
  const hasFormal = formal.size > 0;
  const register = hasCasual && hasFormal ? "mixed" : hasFormal ? "formal" : hasCasual ? "casual" : "neutral";
  return {
    p, casual, formal, informalPronouns, formalPronouns,
    summary: {
      register,
      casual: [...casual.keys()].sort(),
      formal: [...formal.keys()].sort(),
      pronouns: [...new Set([...informalPronouns.keys(), ...formalPronouns.keys()])].sort(),
      lines, paragraphs,
    },
  };
}
const dropped = (before, after) => [...before].filter(([term, n]) => (after.get(term) ?? 0) < n).map(([term]) => term).sort();
const added = (before, after) => [...after].filter(([term, n]) => (before.get(term) ?? 0) < n).map(([term]) => term).sort();

/**
 * Compare a draft and its edit for lost casual register or added officialese in English and Indonesian.
 * @param {string} before
 * @param {string} after
 * @returns {{ language: string, supported: boolean, before: Record<string, any> | null, after: Record<string, any> | null, note?: string, findings: Array<Record<string, any>> }}
 */
export function inspectRegister(before, after) {
  const lang = language(prose(before));
  if (lang !== "en" && lang !== "id") return { language: lang, supported: false, before: null, after: null, note: "register.mjs checks English and Indonesian; read other languages by eye with references/language/register.md.", findings: [] };
  const langAfter = language(prose(after));
  if (langAfter !== lang) return { language: lang, supported: false, before: null, after: null, note: `The draft looks ${lang} and the edit looks ${langAfter}; compare register by eye.`, findings: [] };
  const a = summarise(before, lang), b = summarise(after, lang), findings = [];
  const lostCasual = dropped(a.casual, b.casual);
  if (lostCasual.length) findings.push({ rule: "register-casual-dropped", message: "Casual words, particles or chat spellings from the draft are gone", terms: lostCasual, ...RULES["register-casual-dropped"] });
  const gainedFormal = added(a.formal, b.formal);
  if (gainedFormal.length) findings.push({ rule: "register-formal-added", message: "Formal or officialese terms were added", terms: gainedFormal, ...RULES["register-formal-added"] });
  const lostPronouns = dropped(a.informalPronouns, b.informalPronouns), gainedPronouns = added(a.formalPronouns, b.formalPronouns);
  if (lostPronouns.length && gainedPronouns.length) findings.push({ rule: "register-pronoun-shift", message: "Pronouns moved toward a more formal voice", from: lostPronouns, to: gainedPronouns, ...RULES["register-pronoun-shift"] });
  const aLines = a.summary.lines, bLines = b.summary.lines, aParas = a.summary.paragraphs, bParas = b.summary.paragraphs;
  if ((aParas >= 2 && bParas < aParas) || (aLines >= 3 && bLines < aLines - 1)) findings.push({ rule: "register-linebreaks-collapsed", message: "Line or paragraph breaks were collapsed", from: `${aLines} lines, ${aParas} paragraphs`, to: `${bLines} lines, ${bParas} paragraphs`, ...RULES["register-linebreaks-collapsed"] });
  return { language: lang, supported: true, before: a.summary, after: b.summary, findings };
}

const detail = (f) => (Array.isArray(f.terms) ? f.terms.join(", ") : f.from && f.to ? `${[].concat(f.from).join(", ")} -> ${[].concat(f.to).join(", ")}` : `${f.from ?? ""} -> ${f.to ?? ""}`);

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2), json = args.includes("--json"), fail = args.includes("--fail");
  try { assertFlags(args, { flags: ["--json", "--fail"] }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  const files = args.filter((x) => !x.startsWith("--"));
  if (files.length !== 2) {
    console.error("Usage: node register.mjs before.md after.md [--json] [--fail]");
    console.error("For a voice profile against samples, use voice.mjs. The register guidance is in references/language/register.md.");
    process.exit(1);
  }
  for (const file of files) if (!existsSync(file)) { console.error(`not-just-x: file not found: ${file}`); process.exit(1); }
  const result = inspectRegister(readFileSync(files[0], "utf8"), readFileSync(files[1], "utf8"));
  if (json) console.log(JSON.stringify(result, null, 2));
  else if (!result.supported) console.log(`${files[0]} -> ${files[1]}: ${result.note}`);
  else if (!result.findings.length) console.log(`${files[0]} -> ${files[1]}: register kept (${result.before.register} -> ${result.after.register}).`);
  else {
    console.log(`${files[0]} -> ${files[1]}: ${result.findings.length} register finding${result.findings.length === 1 ? "" : "s"}`);
    for (const f of result.findings) console.log(`  [${f.rule}] ${f.message}: ${detail(f)}\n    ${f.why} Fix: ${f.fix}`);
  }
  if (fail && result.findings.length) process.exitCode = 2;
}
