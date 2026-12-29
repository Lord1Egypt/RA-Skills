#!/usr/bin/env node
// Slop score, remaining patterns and changed facts, before and after an edit.
//   node check.mjs --start draft.md --mode content         before you edit: findings, and a copy of the original is kept
//   node check.mjs draft.md --mode content                 after you edit: compares the file with that copy
//   node check.mjs original.md edited.md --mode content    the same for two files
//   node check.mjs docs/a.md docs/b.md docs/c.md           three or more files: one report per file, code files get code mode
//   cat draft.md | node check.mjs --stdin --lang id         force en, id or zh and read standard input
// A .notjustx.json in the working directory or a parent can set mode, lang and failOn.
// Without a kept copy, one file gives its score and findings. Copies are in the system's temporary folder and go after a day.
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { extname, join, resolve } from "node:path";
import { compare } from "./facts.mjs";
import { LANGUAGES, loadConfig } from "./config.mjs";
import { CODE_FILES, MODES, inspect, report } from "./slop.mjs";

let config = { file: null };
try { config = loadConfig(process.cwd(), { modes: MODES }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
const args = process.argv.slice(2), json = args.includes("--json"), stdin = args.includes("--stdin"), start = args.includes("--start");
const at = args.indexOf("--mode"), langAt = args.indexOf("--lang"), failAt = args.indexOf("--fail-on");
const cliMode = at >= 0 ? args[at + 1] : undefined, cliLang = langAt >= 0 ? args[langAt + 1] : undefined;
const failRaw = failAt >= 0 ? args[failAt + 1] : config.failOn;
const failOn = failRaw === undefined || failRaw === null || failRaw === "" ? null : Number(failRaw);
const files = args.filter((x, i) => !x.startsWith("--") && (at < 0 || i !== at + 1) && (langAt < 0 || i !== langAt + 1) && (failAt < 0 || i !== failAt + 1));
const modeFor = (f) => cliMode ?? config.mode ?? (CODE_FILES.has(extname(f).toLowerCase()) ? "code" : "general");
const lang = cliLang ?? config.lang, mode = modeFor(stdin ? "" : files[0] ?? ""), batch = !stdin && !start && files.length > 2;
if ((stdin && (files.length || start)) || (!stdin && !files.length) || (start && files.length !== 1) || (cliMode && !MODES.includes(cliMode)) || (config.mode && !MODES.includes(config.mode)) || (lang && !LANGUAGES.includes(lang)) || (failOn !== null && (!Number.isFinite(failOn) || failOn < 0 || failOn > 100))) { console.error(`Usage: node check.mjs [--start] draft.md | original.md edited.md | file.md [more.md ...] | --stdin [--mode ${MODES.join("|")}] [--lang ${LANGUAGES.join("|")}] [--json] [--fail-on 0..100]`); process.exit(1); }

const store = join(tmpdir(), "not-just-x"), kept = stdin || batch ? null : join(store, `${createHash("sha256").update(resolve(files[0])).digest("hex").slice(0, 24)}.txt`), read = (f) => { try { return readFileSync(f, "utf8"); } catch (e) { console.error(`not-just-x: cannot read ${f}: ${e.code ?? e.message}`); process.exit(1); } };
if (existsSync(store)) for (const f of readdirSync(store)) if (Date.now() - statSync(join(store, f)).mtimeMs > 864e5) rmSync(join(store, f), { force: true });
if (start) { mkdirSync(store, { recursive: true, mode: 0o700 }); writeFileSync(kept, read(files[0]), { mode: 0o600 }); }

if (batch) {
  const rows = files.map((file) => {
    const text = read(file), r = inspect(text, { file, mode: modeFor(file), lang }), gaps = [...text.matchAll(/\[(?:fill in|isi):[^\]\n]+\]/gi)].map((m) => m[0]);
    return { file, r, gaps };
  });
  if (json) console.log(JSON.stringify(rows.map(({ file, r, gaps }) => ({ file, language: r.language, mode: r.mode, words: r.words, score: r.score, findings: r.findings, features: r.features, gaps })), null, 2));
  else for (const [i, { file, r, gaps }] of rows.entries()) {
    const lines = report(r).split("\n"); lines[0] = `${file}: ${lines[0]}`;
    if (gaps.length) lines.push(`Gaps the user has to fill: ${gaps.join(", ")}`);
    console.log((i ? "\n" : "") + lines.join("\n"));
  }
  if (failOn !== null && rows.some(({ r }) => r.score != null && r.score >= failOn)) process.exitCode = 2;
} else {
const texts = stdin ? [readFileSync(0, "utf8")] : files.length === 2 ? files.map(read) : !start && existsSync(kept) && read(kept) !== read(files[0]) ? [read(kept), read(files[0])] : [read(files[0])];
const inputFile = stdin ? "stdin" : files.at(-1);
const results = texts.map((t) => inspect(t, { file: inputFile, mode, lang })), last = results.at(-1), gaps = [...texts.at(-1).matchAll(/\[(?:fill in|isi):[^\]\n]+\]/gi)].map((m) => m[0]);
const brief = (r) => ({ language: r.language, mode: r.mode, words: r.words, score: r.score, findings: r.findings, features: r.features });
if (texts.length === 1) {
  if (json) console.log(JSON.stringify({ file: stdin ? "stdin" : files[0], ...brief(last), gaps }, null, 2));
  else console.log(report(last));
} else {
  const had = results[0].features, fresh = [...new Set(last.findings.map((f) => f.rule))].filter((r) => (last.features[r] ?? 0) > (had[r] ?? 0));
  const sentences = (t) => t.split(/(?<=[.!?…]["”')*]*)\s+|\n+/).map((s) => s.replace(/[^\p{L}\p{N}]+/gu, " ").trim().toLowerCase()).filter((s) => s.split(" ").length >= 4);
  const old = sentences(texts[0]), now = new Set(sentences(texts[1])), same = old.filter((s) => now.has(s)).length;
  const facts = compare(texts[0], texts[1]);
  if (json) console.log(JSON.stringify({ files, mode, before: brief(results[0]), after: brief(last), unchangedSentences: { same, of: old.length }, newPatterns: fresh, facts, gaps }, null, 2));
  else {
    console.log(`${last.score == null ? `findings ${results[0].findings.length} -> ${last.findings.length}` : `slop score ${results[0].score} -> ${last.score}`}, words ${results[0].words} -> ${last.words}`);
    if (old.length >= 4 && mode !== "code") console.log(`${same} of ${old.length} sentences are unchanged. A repair leaves most of them alone, a retelling leaves few`);
    if (fresh.length) console.log(`New in your version, or more often than before: ${fresh.join(", ")}`);
    console.log(last.findings.length ? `\nStill there:\n${report(last, false)}` : "\nNo known pattern left.");
    console.log(facts.items.length ? "\nFacts, each one needs a reason:" : "\nFacts: nothing changed.");
    for (const x of facts.items) console.log(`  [${x.level}] ${x.message}: ${[x.from, x.to].filter((v) => v !== undefined).map((v) => JSON.stringify(v.length > 90 ? `${v.slice(0, 87)}...` : v)).join(" -> ")}`);
  }
}
if (!json && gaps.length) console.log(`\nGaps the user has to fill: ${gaps.join(", ")}`);
if (!json && args.includes("--start")) console.log("\nThe original is kept. After your edit, run the same command without --start.");
if (failOn !== null && last.score != null && last.score >= failOn) process.exitCode = 2;
}
