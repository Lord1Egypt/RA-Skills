#!/usr/bin/env node
// Slop score, remaining patterns and changed facts, before and after an edit.
//   node check.mjs --start draft.md --mode content         before you edit: findings, and a copy of the original is kept
//   node check.mjs draft.md --mode content                 after you edit: compares the file with that copy
//   node check.mjs original.md edited.md --mode content    the same for two files
//   node check.mjs docs/a.md docs/b.md docs/c.md           three or more files: one report per file, code files get code mode
//   cat draft.md | node check.mjs --stdin --lang id         force en, id, zh, ja, ko or fr and read standard input
//   node check.mjs draft.md --preset caption                pick a mode by job name
//   node check.mjs original.md edited.md --fail-on-facts --allow-facts "40 loaves,18 April"   hard gate: exit 3 on a fact change outside the whitelist; add --strict-facts to block check-level items too
//   node check.mjs draft.md --only en-* --skip en-triads    run only a subset of rules (--rules is an alias for --only)
// A .notjustx.json in the working directory or a parent can set mode, preset, lang, failOn, failOnFacts, allowFacts, strictFacts, only and skip.
// Exit codes: 0 clean, 1 usage or file error, 2 score threshold reached, 3 fact change outside the allow-facts whitelist.
// Without a kept copy, one file gives its score and findings. Copies live in a private per-user folder (POSIX temp or Windows LOCALAPPDATA) and are removed when check.mjs runs again after they are older than a day; delete them earlier for confidential drafts.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir, userInfo } from "node:os";
import { extname, join, resolve } from "node:path";
import { compare, allowFact } from "./facts.mjs";
import { LANGUAGES, PRESETS, assertFlags, flagValue, loadConfig, parseGlossary, parseSelectors, positionals } from "./config.mjs";
import { CODE_FILES, MODES, inspect, report, resolveSelection, selectionNote } from "./slop.mjs";
import { inspectRegister } from "./register.mjs";
import { redactText } from "./redact.mjs";

const usage = `Usage: node check.mjs [--start] draft.md | original.md edited.md | file.md [more.md ...] | --stdin [--mode ${MODES.join("|")}] [--preset ${Object.keys(PRESETS).join("|")}] [--lang ${LANGUAGES.join("|")}] [--json] [--redact] [--fail-on 0..100] [--fail-on-facts] [--strict-facts] [--allow-facts list] [--glossary terms] [--only ids] [--skip ids]`;
const fail = (message) => { if (message) console.error(`not-just-x: ${message}`); console.error(usage); process.exit(1); };
const countTerm = (text, term) => { let count = 0, at = 0; for (;;) { const found = text.indexOf(term, at); if (found < 0) return count; count++; at = found + Math.max(1, term.length); } };
const glossaryReport = (terms, before, after) => {
  const rows = terms.map((term) => ({ term, before: countTerm(before, term), after: countTerm(after, term) }));
  const missing = rows.filter((row) => row.after < row.before);
  return { terms: rows, missing: missing.map((row) => row.term), warning: missing.length ? `protected term${missing.length === 1 ? "" : "s"} missing or reduced: ${missing.map((row) => `${row.term} (${row.before} -> ${row.after})`).join(", ")}` : null };
};
let config = { file: null };
try { config = loadConfig(process.cwd(), { modes: MODES }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
const args = process.argv.slice(2), json = args.includes("--json"), stdin = args.includes("--stdin"), start = args.includes("--start"), redactOn = args.includes("--redact");
try { assertFlags(args, { value: ["--mode", "--preset", "--lang", "--fail-on", "--only", "--rules", "--skip", "--allow-facts", "--glossary"], flags: ["--start", "--stdin", "--json", "--redact", "--fail-on-facts", "--strict-facts"] }); } catch (e) { fail(e.message); }
const say = (...parts) => console.log(...parts.map((part) => (redactOn && typeof part === "string" ? redactText(part) : part)));
const cliMode = flagValue(args, "--mode"), cliPreset = flagValue(args, "--preset"), cliLang = flagValue(args, "--lang");
const onlyFlag = flagValue(args, "--only", "--rules"), skipFlag = flagValue(args, "--skip"), failFlag = flagValue(args, "--fail-on"), allowFlag = flagValue(args, "--allow-facts"), glossaryFlag = flagValue(args, "--glossary");
const factsGateFlag = args.includes("--fail-on-facts");
if (cliMode === null) fail("Missing value for --mode");
if (cliPreset === null) fail("Missing value for --preset");
if (cliLang === null) fail("Missing value for --lang");
if (onlyFlag === null) fail("Missing value for --only");
if (skipFlag === null) fail("Missing value for --skip");
if (failFlag === null) fail("Missing value for --fail-on");
if (allowFlag === null) fail("Missing value for --allow-facts");
if (glossaryFlag === null) fail("Missing value for --glossary");
let glossary;
try { glossary = parseGlossary(glossaryFlag !== undefined ? glossaryFlag : config.glossary); } catch (e) { fail(e.message); }
if (cliMode !== undefined && cliPreset !== undefined) fail("Use either --mode or --preset, not both");
if (cliMode !== undefined && !MODES.includes(cliMode)) fail(`Unknown mode: ${cliMode}`);
if (cliPreset !== undefined && !(cliPreset in PRESETS)) fail(`Unknown preset: ${cliPreset}`);
const presetName = cliPreset ?? (cliMode === undefined ? config.preset : undefined);
const fixedMode = cliMode ?? config.mode ?? (presetName ? PRESETS[presetName].mode : undefined);
const lang = cliLang ?? config.lang;
if (lang && !LANGUAGES.includes(lang)) fail(`Unknown language: ${lang}`);
const onlyRaw = onlyFlag !== undefined ? onlyFlag : config.only, skipRaw = skipFlag !== undefined ? skipFlag : config.skip;
let only, skip;
try { ({ only, skip } = resolveSelection({ only: onlyRaw, skip: skipRaw })); } catch (e) { fail(e.message); }
const failRaw = failFlag !== undefined ? failFlag : config.failOn;
const failOn = failRaw === undefined || failRaw === null || failRaw === "" ? null : Number(failRaw);
if (failOn !== null && (!Number.isFinite(failOn) || failOn < 0 || failOn > 100)) fail(`--fail-on must be 0..100, got: ${failRaw}`);
const gateOn = factsGateFlag || config.failOnFacts === true;
const strictFacts = args.includes("--strict-facts") || config.strictFacts === true;
let allowFacts;
try { allowFacts = parseSelectors(allowFlag !== undefined ? allowFlag : config.allowFacts).map((x) => x.toLowerCase()); } catch (e) { fail(e.message); }
const files = positionals(args);
const modeFor = (f) => fixedMode ?? (CODE_FILES.has(extname(f).toLowerCase()) ? "code" : "general");
const mode = modeFor(stdin ? "" : files[0] ?? ""), batch = !stdin && !start && files.length > 2;
if ((stdin && (files.length || start)) || (!stdin && !files.length) || (start && files.length !== 1)) fail();

const osUser = (() => { try { return userInfo().username; } catch { return ""; } })();
const home = (() => { try { return homedir(); } catch { return ""; } })();
const userKey = osUser || process.env.USER || process.env.USERNAME || (typeof process.getuid === "function" ? `uid-${process.getuid()}` : "");
const winRoot = process.platform === "win32" ? (process.env.LOCALAPPDATA || (process.env.USERPROFILE || home ? join(process.env.USERPROFILE || home, "AppData", "Local") : "")) : null;
const storeRoot = process.platform === "win32" ? winRoot : tmpdir();
const store = userKey && storeRoot ? join(storeRoot, `not-just-x-${createHash("sha256").update(userKey).digest("hex").slice(0, 12)}`) : null;
if (start && !store) fail("cannot identify a private per-user temporary store for --start");
const kept = stdin || batch || files.length > 1 || !store ? null : join(store, `${createHash("sha256").update(resolve(files[0])).digest("hex").slice(0, 24)}.txt`);
const read = (f) => { try { return readFileSync(f, "utf8"); } catch (e) { console.error(`not-just-x: cannot read ${f}: ${e.code ?? e.message}`); process.exit(1); } };
const winOwnerPrivate = (p) => {
  try {
    const out = execFileSync("icacls", [p], { encoding: "utf8", timeout: 5000, windowsHide: true });
    const me = (osUser || process.env.USERNAME || "").toLowerCase();
    const allowed = new Set(["nt authority\\system", "system", "builtin\\administrators", "administrators", "creator owner", "nt authority\\creator owner", "s-1-5-18", "s-1-5-32-544", "s-1-3-0"]);
    const prefix = p.toLowerCase();
    const aces = [];
    for (const raw of out.split(/\r?\n/)) {
      let line = raw.trim();
      if (line.toLowerCase().startsWith(prefix)) line = line.slice(p.length).trim();
      if (line.includes(":(")) aces.push(line);
    }
    if (!aces.length) return false;
    return aces.every((ace) => {
      const principal = ace.slice(0, ace.indexOf(":(")).trim().toLowerCase();
      return (me && (principal === me || principal.endsWith(`\\${me}`))) || allowed.has(principal);
    });
  } catch { return false; }
};
const privateStore = (p) => {
  try {
    const st = lstatSync(p);
    if (!st.isDirectory() || st.isSymbolicLink()) return false;
    if (process.platform === "win32") return winOwnerPrivate(p);
    if (typeof process.getuid === "function" && st.uid !== process.getuid()) return false;
    if ((st.mode & 0o077) !== 0) return false;
    return true;
  } catch (e) { return e.code === "ENOENT" ? null : false; }
};
if (kept) {
  const state = privateStore(store);
  if (state === false) { console.error(`not-just-x: refusing unsafe temporary store ${store}`); process.exit(1); }
  if (state === true) for (const f of readdirSync(store)) {
    const p = join(store, f);
    let st; try { st = lstatSync(p); } catch { continue; }
    if (st.isFile() && !st.isSymbolicLink() && Date.now() - st.mtimeMs > 864e5) rmSync(p, { force: true });
  }
  if (start) {
    if (state === null) {
      try { mkdirSync(store, { mode: 0o700 }); } catch (e) {
        if (e.code !== "EEXIST" || privateStore(store) !== true) { console.error(`not-just-x: cannot create safe temporary store ${store}`); process.exit(1); }
      }
      if (privateStore(store) !== true) { console.error(`not-just-x: refusing unsafe temporary store ${store}`); process.exit(1); }
    }
    if (existsSync(kept)) {
      const st = lstatSync(kept);
      if (!st.isFile() || st.isSymbolicLink()) { console.error(`not-just-x: refusing unsafe temporary file ${kept}`); process.exit(1); }
    }
    writeFileSync(kept, read(files[0]), { mode: 0o600 });
  }
}

if (batch) {
  if (gateOn) fail("--fail-on-facts needs a before and after text, not batch mode");
  const rows = files.map((file) => {
    const text = read(file), r = inspect(text, { file, mode: modeFor(file), lang, only, skip }), gaps = [...text.matchAll(/\[(?:fill in|isi):[^\]\n]+\]/gi)].map((m) => m[0]);
    return { file, r, gaps };
  });
  if (json) say(JSON.stringify(rows.map(({ file, r, gaps }) => ({ file, language: r.language, mode: r.mode, ...(r.selection ? { selection: r.selection } : {}), words: r.words, score: r.score, findings: r.findings, features: r.features, ruleHits: r.ruleHits, gaps })), null, 2));
  else for (const [i, { file, r, gaps }] of rows.entries()) {
    const lines = report(r).split("\n"); lines[0] = `${file}: ${lines[0]}`;
    if (gaps.length) lines.push(`Gaps the user has to fill: ${gaps.join(", ")}`);
    say((i ? "\n" : "") + lines.join("\n"));
  }
  if (failOn !== null && rows.some(({ r }) => r.score != null && r.score >= failOn)) process.exitCode = 2;
} else {
const keptText = !stdin && !start && files.length === 1 && existsSync(kept) ? (() => {
  const st = lstatSync(kept);
  if (!st.isFile() || st.isSymbolicLink()) { console.error(`not-just-x: refusing unsafe temporary file ${kept}`); process.exit(1); }
  return read(kept);
})() : null;
const texts = stdin ? [readFileSync(0, "utf8")] : files.length === 2 ? files.map(read) : keptText !== null && keptText !== read(files[0]) ? [keptText, read(files[0])] : [read(files[0])];
const inputFile = stdin ? "stdin" : files.at(-1);
const results = texts.map((t) => inspect(t, { file: inputFile, mode, lang, only, skip })), last = results.at(-1), gaps = [...texts.at(-1).matchAll(/\[(?:fill in|isi):[^\]\n]+\]/gi)].map((m) => m[0]);
const brief = (r) => ({ language: r.language, mode: r.mode, ...(r.selection ? { selection: r.selection } : {}), words: r.words, score: r.score, findings: r.findings, features: r.features, ruleHits: r.ruleHits });
if (texts.length === 1) {
  if (gateOn && !(keptText !== null && keptText === texts[0])) fail("--fail-on-facts needs two versions to compare: two files, or a kept original from --start");
  if (json) say(JSON.stringify({ file: stdin ? "stdin" : files[0], ...brief(last), gaps }, null, 2));
  else say(report(last));
} else {
  const had = results[0].features, fresh = [...new Set(last.findings.map((f) => f.rule))].filter((r) => (last.features[r] ?? 0) > (had[r] ?? 0));
  const sentences = (t) => t.split(/(?<=[.!?…]["”')*]*)\s+|\n+/).map((s) => s.replace(/[^\p{L}\p{N}]+/gu, " ").trim().toLowerCase()).filter((s) => s.split(" ").length >= 4);
  const old = sentences(texts[0]), now = new Set(sentences(texts[1])), same = old.filter((s) => now.has(s)).length;
  const facts = compare(texts[0], texts[1]);
  const sentenceChangeShare = old.length ? Number(((old.length - same) / old.length).toFixed(3)) : 0;
  const wordChangeShare = results[0].words ? Number((Math.abs(last.words - results[0].words) / Math.max(1, results[0].words)).toFixed(3)) : 0;
  const editGuard = {
    sentencesBefore: old.length, sentencesChanged: old.length - same, sentenceChangeShare,
    wordsBefore: results[0].words, wordsAfter: last.words, wordChangeShare,
    warning: old.length >= 4 && sentenceChangeShare > 0.6 ? "More than 60% of sentences changed; check that this is a requested retell and not over-editing." : wordChangeShare > 0.5 ? "Word count changed by more than 50%; check that no fact or request was cut or padded." : null,
  };
  const gateBlocked = gateOn ? facts.items.filter((x) => (x.level === "changed" || strictFacts) && !allowFact(x, allowFacts, texts[0], texts[1])) : [];
  const factsGate = { enabled: gateOn, allow: allowFacts, blocked: gateBlocked.length, strict: strictFacts };
  const reg = inspectRegister(texts[0], texts[1]);
  const register = reg.supported
    ? { language: reg.language, supported: true, before: reg.before.register, after: reg.after.register, findings: reg.findings }
    : { language: reg.language, supported: false, findings: [], note: reg.note };
  const glossaryState = glossary.length ? glossaryReport(glossary, texts[0], texts[1]) : null;
  if (json) say(JSON.stringify({ files, mode, before: brief(results[0]), after: brief(last), unchangedSentences: { same, of: old.length }, editGuard, register, newPatterns: fresh, facts, ...(glossaryState ? { glossary: glossaryState } : {}), ...(gateOn ? { factsGate } : {}), gaps }, null, 2));
  else {
    say(`${last.score == null ? `findings ${results[0].findings.length} -> ${last.findings.length}` : `slop score ${results[0].score} -> ${last.score}`}, words ${results[0].words} -> ${last.words}`);
    if (last.selection) say(selectionNote(last.selection));
    if (old.length >= 4 && mode !== "code") say(`${same} of ${old.length} sentences are unchanged. A repair leaves most of them alone, a retelling leaves few`);
    if (editGuard.warning) say(`Edit check: ${editGuard.warning}`);
    if (register.findings.length) say(`Register check: ${register.findings.map((f) => f.rule).join(", ")}. ${register.findings[0].why} Fix: ${register.findings[0].fix}`);
    if (glossaryState) say(glossaryState.warning ? `Glossary check: ${glossaryState.warning}.` : `Glossary check: all ${glossaryState.terms.length} protected term${glossaryState.terms.length === 1 ? "" : "s"} kept.`);
    if (fresh.length) say(`New in your version, or more often than before: ${fresh.join(", ")}`);
    say(last.findings.length ? `\nStill there:\n${report(last, false)}` : "\nNo known pattern left.");
    say(facts.items.length ? "\nFacts, each one needs a reason:" : "\nFacts: nothing changed.");
    for (const x of facts.items) say(`  [${x.level}] ${x.message}: ${[x.from, x.to].filter((v) => v !== undefined).map((v) => JSON.stringify(v.length > 90 ? `${v.slice(0, 87)}...` : v)).join(" -> ")}`);
    if (gateOn) say(gateBlocked.length ? `\nFact gate: blocked ${gateBlocked.length} fact change${gateBlocked.length === 1 ? "" : "s"} outside the allow-facts list.` : "\nFact gate: passed (no fact change outside the allow-facts list).");
  }
  if (gateOn && gateBlocked.length) process.exitCode = 3;
}
if (!json && gaps.length) say(`\nGaps the user has to fill: ${gaps.join(", ")}`);
if (!json && args.includes("--start")) say("\nThe original is kept. After your edit, run the same command without --start.");
if (process.exitCode !== 3 && failOn !== null && last.score != null && last.score >= failOn) process.exitCode = 2;
}
