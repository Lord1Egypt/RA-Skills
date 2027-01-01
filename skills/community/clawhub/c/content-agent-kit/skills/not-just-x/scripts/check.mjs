#!/usr/bin/env node
// Slop score, remaining patterns and changed facts, before and after an edit.
//   node check.mjs --start draft.md --mode content         before you edit: findings, and a copy of the original is kept
//   node check.mjs draft.md --mode content                 after you edit: compares the file with that copy
//   node check.mjs original.md edited.md --mode content    the same for two files
//   node check.mjs docs/a.md docs/b.md docs/c.md           three or more files: one report per file, code files get code mode
//   cat draft.md | node check.mjs --stdin --lang id         force en, id or zh and read standard input
//   node check.mjs draft.md --preset caption                pick a mode by job name
//   node check.mjs original.md edited.md --fail-on-facts --allow-facts "approved text"   hard gate: exit 3 on a changed fact outside the whitelist
//   node check.mjs draft.md --only en-* --skip en-triads    run only a subset of rules (--rules is an alias for --only)
// A .notjustx.json in the working directory or a parent can set mode, preset, lang, failOn, failOnFacts, allowFacts, only and skip.
// Exit codes: 0 clean, 1 usage or file error, 2 score threshold reached, 3 changed fact outside the allow-facts whitelist.
// Without a kept copy, one file gives its score and findings. Copies are in the system's temporary folder and go after a day.
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { extname, join, resolve } from "node:path";
import { compare } from "./facts.mjs";
import { LANGUAGES, PRESETS, flagValue, loadConfig, parseSelectors, positionals } from "./config.mjs";
import { CODE_FILES, MODES, inspect, report, resolveSelection, selectionNote } from "./slop.mjs";
import { redactText } from "./redact.mjs";

const usage = `Usage: node check.mjs [--start] draft.md | original.md edited.md | file.md [more.md ...] | --stdin [--mode ${MODES.join("|")}] [--preset ${Object.keys(PRESETS).join("|")}] [--lang ${LANGUAGES.join("|")}] [--json] [--redact] [--fail-on 0..100] [--fail-on-facts] [--allow-facts list] [--only ids] [--skip ids]`;
const fail = (message) => { if (message) console.error(`not-just-x: ${message}`); console.error(usage); process.exit(1); };
let config = { file: null };
try { config = loadConfig(process.cwd(), { modes: MODES }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
const args = process.argv.slice(2), json = args.includes("--json"), stdin = args.includes("--stdin"), start = args.includes("--start"), redactOn = args.includes("--redact");
const say = (...parts) => console.log(...parts.map((part) => (redactOn && typeof part === "string" ? redactText(part) : part)));
const cliMode = flagValue(args, "--mode"), cliPreset = flagValue(args, "--preset"), cliLang = flagValue(args, "--lang");
const onlyFlag = flagValue(args, "--only", "--rules"), skipFlag = flagValue(args, "--skip"), failFlag = flagValue(args, "--fail-on"), allowFlag = flagValue(args, "--allow-facts");
const factsGateFlag = args.includes("--fail-on-facts");
if (cliMode === null) fail("Missing value for --mode");
if (cliPreset === null) fail("Missing value for --preset");
if (cliLang === null) fail("Missing value for --lang");
if (onlyFlag === null) fail("Missing value for --only");
if (skipFlag === null) fail("Missing value for --skip");
if (failFlag === null) fail("Missing value for --fail-on");
if (allowFlag === null) fail("Missing value for --allow-facts");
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
let allowFacts;
try { allowFacts = parseSelectors(allowFlag !== undefined ? allowFlag : config.allowFacts).map((x) => x.toLowerCase()); } catch (e) { fail(e.message); }
const files = positionals(args);
const modeFor = (f) => fixedMode ?? (CODE_FILES.has(extname(f).toLowerCase()) ? "code" : "general");
const mode = modeFor(stdin ? "" : files[0] ?? ""), batch = !stdin && !start && files.length > 2;
if ((stdin && (files.length || start)) || (!stdin && !files.length) || (start && files.length !== 1)) fail();

const store = join(tmpdir(), "not-just-x"), kept = stdin || batch ? null : join(store, `${createHash("sha256").update(resolve(files[0])).digest("hex").slice(0, 24)}.txt`), read = (f) => { try { return readFileSync(f, "utf8"); } catch (e) { console.error(`not-just-x: cannot read ${f}: ${e.code ?? e.message}`); process.exit(1); } };
if (existsSync(store)) for (const f of readdirSync(store)) if (Date.now() - statSync(join(store, f)).mtimeMs > 864e5) rmSync(join(store, f), { force: true });
if (start) { mkdirSync(store, { recursive: true, mode: 0o700 }); writeFileSync(kept, read(files[0]), { mode: 0o600 }); }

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
const keptText = !stdin && !start && files.length === 1 && existsSync(kept) ? read(kept) : null;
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
  const gateBlocked = gateOn ? facts.items.filter((x) => x.level === "changed" && !allowFacts.some((needle) => `${x.kind} ${x.message} ${x.from ?? ""} ${x.to ?? ""}`.toLowerCase().includes(needle))) : [];
  const factsGate = { enabled: gateOn, allow: allowFacts, blocked: gateBlocked.length };
  if (json) say(JSON.stringify({ files, mode, before: brief(results[0]), after: brief(last), unchangedSentences: { same, of: old.length }, newPatterns: fresh, facts, ...(gateOn ? { factsGate } : {}), gaps }, null, 2));
  else {
    say(`${last.score == null ? `findings ${results[0].findings.length} -> ${last.findings.length}` : `slop score ${results[0].score} -> ${last.score}`}, words ${results[0].words} -> ${last.words}`);
    if (last.selection) say(selectionNote(last.selection));
    if (old.length >= 4 && mode !== "code") say(`${same} of ${old.length} sentences are unchanged. A repair leaves most of them alone, a retelling leaves few`);
    if (fresh.length) say(`New in your version, or more often than before: ${fresh.join(", ")}`);
    say(last.findings.length ? `\nStill there:\n${report(last, false)}` : "\nNo known pattern left.");
    say(facts.items.length ? "\nFacts, each one needs a reason:" : "\nFacts: nothing changed.");
    for (const x of facts.items) say(`  [${x.level}] ${x.message}: ${[x.from, x.to].filter((v) => v !== undefined).map((v) => JSON.stringify(v.length > 90 ? `${v.slice(0, 87)}...` : v)).join(" -> ")}`);
    if (gateOn) say(gateBlocked.length ? `\nFact gate: blocked ${gateBlocked.length} changed fact${gateBlocked.length === 1 ? "" : "s"} outside the allow-facts list.` : "\nFact gate: passed (no changed fact outside the allow-facts list).");
  }
  if (gateOn && gateBlocked.length) process.exitCode = 3;
}
if (!json && gaps.length) say(`\nGaps the user has to fill: ${gaps.join(", ")}`);
if (!json && args.includes("--start")) say("\nThe original is kept. After your edit, run the same command without --start.");
if (process.exitCode !== 3 && failOn !== null && last.score != null && last.score >= failOn) process.exitCode = 2;
}
