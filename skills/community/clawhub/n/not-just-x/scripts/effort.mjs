#!/usr/bin/env node
// Suggests a light, standard or heavy editing path from a deterministic pre-score. A budget hint, not an authorship test or gate.
//   node effort.mjs draft.md [--lang en|id|zh|ja|ko|fr] [--mode general] [--force light|standard|heavy] [--json]
//   cat draft.md | node effort.mjs - --lang id
import { readFileSync } from "node:fs";
import { isMain } from "./cli.mjs";
import { LANGUAGES, assertFlags, flagValue, positionals } from "./config.mjs";
import { MODES, inspect } from "./slop.mjs";

const LANGUAGE_FILES = { en: "english.md", id: "indonesian.md", zh: "chinese.md", ja: "japanese.md", ko: "korean.md", fr: "french.md" };
const STEPS = {
  light: [
    "Read SKILL.md, references/core.md and references/language/<language>.md only.",
    "Make one conservative repair pass; keep the writer's lines and change nothing that is already fine.",
    "Run check.mjs and stop when the facts and the remaining findings are clear.",
  ],
  standard: [
    "Read SKILL.md, references/core.md, references/hardening.md, references/language/<language>.md and only the selected medium core/sub.",
    "Edit in one pass using references/revision.md as a checklist; save a saved reread for long or high-risk text.",
    "Compare facts with check.mjs and report only material changes.",
  ],
  heavy: [
    "Read the standard set plus references/revision.md; diagnose the dominant patterns before editing.",
    "Edit in one targeted pass; split chunks only for very long text and never reload every reference per chunk.",
    "Run check.mjs for facts, register and changed-sentence counts; use changes.mjs for a safe/guessed list and rollback ids when the user wants to review edits.",
  ],
};

/**
 * Suggest an editing route from the local rule pre-score.
 * @param {string} source
 * @param {{ lang?: string, mode?: string, file?: string, force?: string }} [options]
 * @returns {Record<string, any>}
 */
export function routeEffort(source, { lang, mode = "general", file = "", force } = {}) {
  if (force && !["light", "standard", "heavy"].includes(force)) throw new Error(`Unknown route: ${force}`);
  if (!MODES.includes(mode)) throw new Error(`Unknown mode: ${mode}`);
  const r = inspect(source, { file, mode, lang });
  const language = r.language;
  const chars = [...source.replace(/\s+/gu, "")].length;
  const longText = ["zh", "ja", "ko"].includes(language) ? chars > 1200 : r.words > 1500;
  const shortText = ["zh", "ja", "ko"].includes(language) ? chars <= 500 : r.words <= 300;
  const reasons = [];
  let route;
  if (force) { route = force; reasons.push(`forced to ${force}`); }
  else if (r.score == null) { route = "standard"; reasons.push("code file has no score; standard path"); }
  else if (r.score >= 60 || longText) {
    route = "heavy";
    if (r.score >= 60) reasons.push(`slop score ${r.score} >= 60`);
    if (longText) reasons.push(`long text (${["zh", "ja", "ko"].includes(language) ? `${chars} characters` : `${r.words} words`})`);
  } else if (r.score <= 15 && shortText) {
    route = "light";
    reasons.push(`slop score ${r.score} <= 15`);
    reasons.push(shortText ? "short text" : "no heavy patterns found");
  } else {
    route = "standard";
    reasons.push(`slop score ${r.score}; ${["zh", "ja", "ko"].includes(language) ? `${chars} characters` : `${r.words} words`}`);
  }
  const base = ["SKILL.md", "references/core.md", `references/language/${LANGUAGE_FILES[language]}`];
  const references = route === "light" ? base : route === "standard" ? [...base, "references/hardening.md"] : [...base, "references/hardening.md", "references/revision.md"];
  return {
    language, mode, route, score: r.score, words: r.words, characters: chars,
    findings: r.findings.length, strongFindings: r.findings.filter((f) => f.strength === 3).length,
    reasons, references, steps: [...STEPS[route]],
    note: "A descriptive budget hint from the deterministic pre-score; it is not an authorship test and never replaces the fact guard.",
  };
}

if (isMain(import.meta.url)) {
  const usage = `Usage: node effort.mjs <file|-> [--lang ${LANGUAGES.join("|")}] [--mode ${MODES.join("|")}] [--force light|standard|heavy] [--json]`;
  const fail = (message) => { if (message) console.error(`not-just-x: ${message}`); console.error(usage); process.exit(1); };
  const args = process.argv.slice(2), json = args.includes("--json");
  try { assertFlags(args, { value: ["--lang", "--mode", "--force"], flags: ["--json"] }); } catch (e) { fail(e.message); }
  const langFlag = flagValue(args, "--lang"), modeFlag = flagValue(args, "--mode"), forceFlag = flagValue(args, "--force");
  if (langFlag === null) fail("Missing value for --lang");
  if (modeFlag === null) fail("Missing value for --mode");
  if (forceFlag === null) fail("Missing value for --force");
  if (langFlag !== undefined && !LANGUAGES.includes(langFlag)) fail(`Unknown language: ${langFlag}`);
  if (modeFlag !== undefined && !MODES.includes(modeFlag)) fail(`Unknown mode: ${modeFlag}`);
  if (forceFlag !== undefined && !["light", "standard", "heavy"].includes(forceFlag)) fail(`Unknown route: ${forceFlag}`);
  const files = positionals(args);
  if (!files.length) fail("No input file. Pass a file or - for stdin.");
  const rows = files.map((f) => {
    let text;
    try { text = readFileSync(f === "-" ? 0 : f, "utf8"); }
    catch (e) { console.error(`not-just-x: cannot read ${f === "-" ? "stdin" : f}: ${e.code ?? e.message}`); process.exit(1); }
    return { file: f, ...routeEffort(text, { lang: langFlag, mode: modeFlag ?? "general", file: f === "-" ? "" : f, force: forceFlag }) };
  });
  if (json) console.log(JSON.stringify(rows.length === 1 ? rows[0] : rows, null, 2));
  else for (const r of rows) {
    console.log(`${rows.length > 1 ? `${r.file}: ` : ""}${r.route} (${r.language}, score ${r.score ?? "n/a"}, ${r.strongFindings} strong findings)`);
    console.log(`  why: ${r.reasons.join("; ")}`);
    console.log(`  read: ${r.references.join(", ")}`);
    for (const s of r.steps) console.log(`  - ${s}`);
  }
}
