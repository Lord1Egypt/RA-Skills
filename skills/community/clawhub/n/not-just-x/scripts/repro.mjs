#!/usr/bin/env node
// One command to reproduce a check on your own text: score, rule frequencies, facts and timing as JSON.
//   node repro.mjs draft.md                              score one text
//   node repro.mjs before.md after.md                    score an edit and compare facts
//   cat draft.md | node repro.mjs --stdin                read standard input
//   node repro.mjs before.md after.md --json --out case.json
//   flags: --mode, --preset, --lang, --only ids, --rules ids, --skip ids
// It reads the same .notjustx.json as slop.mjs and check.mjs. It never changes the input files and never calls the network.
import { readFileSync, realpathSync, statSync, writeFileSync } from "node:fs";
import { extname, join, resolve } from "node:path";
import { performance } from "node:perf_hooks";
import { isMain } from "./cli.mjs";
import { LANGUAGES, PRESETS, assertFlags, flagValue, loadConfig, positionals } from "./config.mjs";
import { compare } from "./facts.mjs";
import { CODE_FILES, MODES, inspect, resolveSelection, verdict } from "./slop.mjs";
import { redactText, redactValue } from "./redact.mjs";

const VERSION = (() => { try { return readFileSync(join(import.meta.dirname, "../VERSION"), "utf8").trim(); } catch { return "unknown"; } })();
const round = (ms) => Math.round(ms * 10) / 10;
const brief = (r) => ({ language: r.language, mode: r.mode, ...(r.selection ? { selection: r.selection } : {}), words: r.words, score: r.score, findings: r.findings, features: r.features, ruleHits: r.ruleHits });
const ruleIds = (r) => new Set(Object.keys(r.features));
const unchanged = (before, after) => {
  const split = (text) => text.split(/(?<=[.!?])\s+|\n+/).map((s) => s.replace(/[^\p{L}\p{N}]+/gu, " ").trim().toLowerCase()).filter((s) => s.split(" ").length >= 4);
  const old = split(before), now = new Set(split(after));
  return { same: old.filter((s) => now.has(s)).length, of: old.length };
};

/**
 * Run one reproducible report: score a text, or score and compare two versions, with fact changes and timings.
 * @param {{ before: string, after?: string, beforeName?: string, afterName?: string, mode?: string, preset?: string | null, lang?: string, only?: string | string[], skip?: string | string[], now?: Date }} input
 * @returns {Record<string, any>}
 */
/**
 * True when two paths point to the same file, including relative aliases, symlinks and hard links.
 * @param {string} a
 * @param {string} b
 * @returns {boolean}
 */
export function sameFile(a, b) {
  const normal = (p) => (process.platform === "win32" ? p.toLowerCase() : p);
  const real = (p) => { try { return realpathSync.native(p); } catch { return resolve(p); } };
  if (normal(resolve(a)) === normal(resolve(b)) || normal(real(a)) === normal(real(b))) return true;
  try {
    const sa = statSync(a), sb = statSync(b);
    return sa.dev === sb.dev && sa.ino === sb.ino && sa.ino !== 0;
  } catch { return false; }
}

export function repro({ before, after, beforeName = "before", afterName = "after", mode, preset = null, lang, only, skip, now = new Date() }) {
  const started = performance.now(), fixedMode = mode ?? (preset ? PRESETS[preset]?.mode : undefined);
  const fileMode = (name) => fixedMode ?? (CODE_FILES.has(extname(name).toLowerCase()) ? "code" : "general");
  const t0 = performance.now();
  const a = inspect(before, { file: beforeName, mode: fileMode(beforeName), lang, only, skip });
  const t1 = performance.now();
  const config = { mode: a.mode, preset, language: a.language, only: a.selection?.only ?? [], skip: a.selection?.skip ?? [] };
  const base = { schemaVersion: 1, tool: "not-just-x", version: VERSION, node: process.version, generatedAt: now.toISOString() };
  if (after === undefined) return { ...base, input: { file: beforeName }, config, ...brief(a), timingMs: { inspect: round(t1 - t0), total: round(performance.now() - started) } };
  const b = inspect(after, { file: afterName, mode: fileMode(afterName), lang, only, skip });
  const t2 = performance.now(), facts = compare(before, after), t3 = performance.now();
  const idsA = ruleIds(a), idsB = ruleIds(b), shared = [...idsA].filter((id) => idsB.has(id));
  const delta = {
    score: a.score == null || b.score == null ? null : b.score - a.score,
    words: b.words - a.words,
    rulesRemoved: [...idsA].filter((id) => !idsB.has(id)).sort(),
    rulesAdded: [...idsB].filter((id) => !idsA.has(id)).sort(),
    rulesChanged: shared.filter((id) => a.features[id] !== b.features[id]).sort().map((id) => ({ id, before: a.features[id], after: b.features[id] })),
  };
  return { ...base, inputs: { before: beforeName, after: afterName }, config, before: brief(a), after: brief(b), delta, unchangedSentences: unchanged(before, after), facts, timingMs: { before: round(t1 - t0), after: round(t2 - t1), facts: round(t3 - t2), total: round(performance.now() - started) } };
}

function human(result, preset) {
  const label = preset ? `, ${preset} preset` : "";
  if (!result.inputs) {
    const lines = [
      `not-just-x ${result.version} repro: ${result.input.file} (${result.language}, ${result.mode} mode${label}, ${result.words} words)`,
      result.score == null ? `${result.findings.length} finding${result.findings.length === 1 ? "" : "s"}` : `slop score ${result.score} of 100, ${verdict(result)} signs`,
      result.ruleHits.length ? `rule hits: ${result.ruleHits.map((h) => `${h.id} ${h.count}x`).join(", ")}` : "rule hits: none",
      `timing: inspect ${result.timingMs.inspect} ms, total ${result.timingMs.total} ms`,
    ];
    return lines.join("\n");
  }
  const { before: a, after: b, delta, facts } = result;
  const change = delta.score == null ? "no score for code" : `${delta.score > 0 ? "+" : ""}${delta.score}`;
  const lines = [
    `not-just-x ${result.version} repro: ${result.inputs.before} -> ${result.inputs.after} (${a.language}, ${b.mode} mode${label}, ${a.words} -> ${b.words} words)`,
    a.score == null ? `findings ${a.findings.length} -> ${b.findings.length}, words ${a.words} -> ${b.words}` : `slop score ${a.score} -> ${b.score} (${change}), words ${a.words} -> ${b.words}`,
    `rules removed: ${delta.rulesRemoved.length ? delta.rulesRemoved.join(", ") : "none"}; added: ${delta.rulesAdded.length ? delta.rulesAdded.join(", ") : "none"}; changed: ${delta.rulesChanged.length ? delta.rulesChanged.map((x) => `${x.id} ${x.before}x -> ${x.after}x`).join(", ") : "none"}`,
    `facts: ${facts.items.length ? `${facts.changed} changed, ${facts.check} to check` : "no fact changed"}`,
    `timing: before ${result.timingMs.before} ms, after ${result.timingMs.after} ms, facts ${result.timingMs.facts} ms, total ${result.timingMs.total} ms`,
  ];
  for (const x of facts.items) lines.push(`  [${x.level}] ${x.message}: ${[x.from, x.to].filter((v) => v !== undefined).map((v) => JSON.stringify(String(v).length > 90 ? `${String(v).slice(0, 87)}...` : v)).join(" -> ")}`);
  return lines.join("\n");
}

if (isMain(import.meta.url)) {
  const usage = `Usage: node repro.mjs <file|-> | <before> <after> [--mode ${MODES.join("|")}] [--preset ${Object.keys(PRESETS).join("|")}] [--lang ${LANGUAGES.join("|")}] [--only ids] [--skip ids] [--json] [--redact] [--out file]`;
  const fail = (message) => { if (message) console.error(`not-just-x: ${message}`); console.error(usage); process.exit(1); };
  let config = { file: null };
  try { config = loadConfig(process.cwd(), { modes: MODES }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  const args = process.argv.slice(2), json = args.includes("--json"), stdin = args.includes("--stdin"), redactOn = args.includes("--redact");
  try { assertFlags(args, { value: ["--mode", "--preset", "--lang", "--only", "--rules", "--skip", "--out"], flags: ["--stdin", "--json", "--redact"] }); } catch (e) { fail(e.message); }
  const cliMode = flagValue(args, "--mode"), cliPreset = flagValue(args, "--preset"), cliLang = flagValue(args, "--lang");
  const onlyFlag = flagValue(args, "--only", "--rules"), skipFlag = flagValue(args, "--skip"), outFlag = flagValue(args, "--out");
  if (cliMode === null) fail("Missing value for --mode");
  if (cliPreset === null) fail("Missing value for --preset");
  if (cliLang === null) fail("Missing value for --lang");
  if (onlyFlag === null) fail("Missing value for --only");
  if (skipFlag === null) fail("Missing value for --skip");
  if (outFlag === null) fail("Missing value for --out");
  if (cliMode !== undefined && cliPreset !== undefined) fail("Use either --mode or --preset, not both");
  if (cliMode !== undefined && !MODES.includes(cliMode)) fail(`Unknown mode: ${cliMode}`);
  if (cliPreset !== undefined && !(cliPreset in PRESETS)) fail(`Unknown preset: ${cliPreset}`);
  if (cliLang !== undefined && !LANGUAGES.includes(cliLang)) fail(`Unknown language: ${cliLang}`);
  const preset = cliPreset ?? (cliMode === undefined ? config.preset : undefined) ?? null;
  const mode = cliMode ?? config.mode ?? (preset ? PRESETS[preset].mode : undefined), lang = cliLang ?? config.lang;
  const onlyRaw = onlyFlag !== undefined ? onlyFlag : config.only, skipRaw = skipFlag !== undefined ? skipFlag : config.skip;
  let only, skip;
  try { ({ only, skip } = resolveSelection({ only: onlyRaw, skip: skipRaw })); } catch (e) { fail(e.message); }
  const files = positionals(args);
  if (stdin) { if (files.length) fail("--stdin cannot be combined with file paths"); files.push("-"); }
  if (!files.length || files.length > 2) fail("Pass one text to score, or a before and an after text to compare.");
  if (files.length === 2 && files.includes("-")) fail("Read one text from stdin, or pass two file paths.");
  const read = (name) => { try { return name === "-" ? readFileSync(0, "utf8") : readFileSync(name, "utf8"); } catch (e) { console.error(`not-just-x: cannot read ${name}: ${e.code ?? e.message}`); process.exit(1); } };
  const texts = files.map(read), result = repro({ before: texts[0], after: texts[1], beforeName: files[0], afterName: files[1] ?? "after", mode, preset, lang, only, skip });
  const shown = redactOn ? redactValue(result) : result;
  if (outFlag !== undefined) {
    if (files.some((f) => f !== "-" && sameFile(f, outFlag))) { console.error(`not-just-x: --out cannot overwrite an input file: ${outFlag}`); process.exit(1); }
    try { writeFileSync(outFlag, JSON.stringify(shown, null, 2) + "\n"); } catch (e) { console.error(`not-just-x: cannot write ${outFlag}: ${e.code ?? e.message}`); process.exit(1); }
  }
  if (json) console.log(JSON.stringify(shown, null, 2));
  else { const text = human(result, preset); console.log(redactOn ? redactText(text) : text); }
}
