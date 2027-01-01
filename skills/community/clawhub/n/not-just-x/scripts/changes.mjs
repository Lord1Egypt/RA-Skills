#!/usr/bin/env node
// Lists sentence-level edits between a draft and its revision, separates safe edits from guesses, and rolls back by change id.
//   node changes.mjs before.md after.md [--safe-only] [--json]
//   node changes.mjs before.md after.md --revert 2
// Safe means no detected number, date, name, quote, link, citation or qualifier changed; guesses change one of those or add a new sentence.
// The list compares sentences and facts only. Read the changed sentences before trusting a safe label.
import { readFileSync } from "node:fs";
import { isMain } from "./cli.mjs";
import { assertFlags, flagValue, loadConfig, parseGlossary, positionals } from "./config.mjs";
import { compare } from "./facts.mjs";
import { language, sentences } from "./voice.mjs";

const CJK = new Set(["zh", "ja", "ko"]);
const REPLACE_THRESHOLD = 0.45;
const countTerm = (text, term) => { let count = 0, at = 0; for (;;) { const found = text.indexOf(term, at); if (found < 0) return count; count++; at = found + Math.max(1, term.length); } };

const normalize = (text) => text.normalize("NFC").replace(/[’‘]/g, "'").replace(/\s+/g, " ").trim().toLowerCase();
const compact = (text) => normalize(text).replace(/[^\p{L}\p{N}]+/gu, "");
const bigrams = (text) => {
  const chars = [...text], out = new Map();
  if (chars.length === 1) { out.set(chars[0], 1); return out; }
  for (let i = 0; i < chars.length - 1; i++) {
    const key = chars[i] + chars[i + 1];
    out.set(key, (out.get(key) ?? 0) + 1);
  }
  return out;
};
function dice(a, b) {
  const x = bigrams(a), y = bigrams(b);
  let total = 0, overlap = 0;
  for (const n of x.values()) total += n;
  for (const n of y.values()) total += n;
  for (const [key, n] of x) overlap += Math.min(n, y.get(key) ?? 0);
  return total ? (2 * overlap) / total : 0;
}
const similarity = (a, b) => {
  const na = normalize(a), nb = normalize(b);
  if (na === nb) return 1;
  const ca = compact(a), cb = compact(b);
  if (!ca || !cb) return 0;
  return dice(ca, cb);
};

// Keep the whitespace a writer used around each sentence so rollback does not flatten paragraphs.
function unitsOf(text) {
  const list = sentences(text);
  const units = [];
  let cursor = 0;
  for (const sentence of list) {
    const start = text.indexOf(sentence, cursor);
    if (start < 0) {
      units.push({ text: sentence, sep: units.length ? " " : "", start: cursor, end: cursor });
      continue;
    }
    units.push({ text: sentence, sep: units.length ? text.slice(cursor, start) : text.slice(0, start), start, end: start + sentence.length });
    cursor = start + sentence.length;
  }
  return { units, trailing: cursor <= text.length ? text.slice(cursor) : "", source: text };
}

function align(beforeUnits, afterUnits) {
  const n = beforeUnits.length, m = afterUnits.length;
  // Very long texts avoid a quadratic table; pair by position when sentences are reasonably similar.
  if (n * m > 4_000_000) {
    const ops = [];
    let i = 0, j = 0;
    while (i < n || j < m) {
      if (i < n && j < m) {
        const a = beforeUnits[i], b = afterUnits[j];
        if (normalize(a.text) === normalize(b.text)) ops.push({ kind: "match", before: i, after: j });
        else if (similarity(a.text, b.text) >= REPLACE_THRESHOLD) ops.push({ kind: "replace", before: i, after: j });
        else { ops.push({ kind: "remove", before: i }); ops.push({ kind: "add", after: j }); }
        i++; j++;
      } else if (i < n) { ops.push({ kind: "remove", before: i }); i++; }
      else { ops.push({ kind: "add", after: j }); j++; }
    }
    return ops;
  }
  const rows = Array.from({ length: n + 1 }, () => new Float64Array(m + 1));
  const choice = Array.from({ length: n + 1 }, () => new Uint8Array(m + 1));
  for (let i = 1; i <= n; i++) {
    rows[i][0] = i;
    choice[i][0] = 1; // remove
  }
  for (let j = 1; j <= m; j++) {
    rows[0][j] = j;
    choice[0][j] = 2; // add
  }
  for (let i = 1; i <= n; i++) for (let j = 1; j <= m; j++) {
    const a = beforeUnits[i - 1].text, b = afterUnits[j - 1].text;
    const same = normalize(a) === normalize(b);
    const sim = same ? 1 : similarity(a, b);
    let best = Infinity, how = 0;
    if (same) { best = rows[i - 1][j - 1]; how = 3; }
    else if (sim >= REPLACE_THRESHOLD) {
      best = rows[i - 1][j - 1] + 0.4 + 0.8 * (1 - sim);
      how = 4;
    }
    const removeCost = rows[i - 1][j] + 1;
    if (removeCost < best - 1e-9) { best = removeCost; how = 1; }
    const addCost = rows[i][j - 1] + 1;
    if (addCost < best - 1e-9) { best = addCost; how = 2; }
    rows[i][j] = best;
    choice[i][j] = how;
  }
  const ops = [];
  let i = n, j = m;
  while (i > 0 || j > 0) {
    const how = i === 0 ? 2 : j === 0 ? 1 : choice[i][j];
    if (how === 3) { ops.push({ kind: "match", before: i - 1, after: j - 1 }); i--; j--; }
    else if (how === 4) { ops.push({ kind: "replace", before: i - 1, after: j - 1 }); i--; j--; }
    else if (how === 1) { ops.push({ kind: "remove", before: i - 1 }); i--; }
    else { ops.push({ kind: "add", after: j - 1 }); j--; }
  }
  return ops.reverse();
}

function factReasons(from, to) {
  return compare(from, to).items.map((item) => {
    const values = item.from !== undefined && item.to !== undefined ? ` (${item.from} -> ${item.to})` : item.from !== undefined ? ` (${item.from})` : item.to !== undefined ? ` (new: ${item.to})` : "";
    return `${item.kind}: ${item.message}${values}`;
  });
}

function buildChanges(before, after, { glossary = [] } = {}) {
  const a = unitsOf(before), b = unitsOf(after), ops = align(a.units, b.units);
  const terms = parseGlossary(glossary);
  const lostTerms = (from, to) => terms.filter((term) => countTerm(to, term) < countTerm(from, term));
  const glossaryReasons = (from, to) => lostTerms(from, to).map((term) => `protected term lost: ${term}`);
  const changes = [];
  for (const op of ops) {
    if (op.kind === "match") continue;
    const id = changes.length + 1;
    op.id = id;
    let change;
    if (op.kind === "remove") {
      const text = a.units[op.before].text;
      const reasons = [...factReasons(text, ""), ...glossaryReasons(text, "")];
      change = { id, kind: "remove", before: text, safety: reasons.length ? "guessed" : "safe", reasons: reasons.length ? reasons : ["no detected number, date, name, quote, link, citation or qualifier in the removed sentence"] };
    } else if (op.kind === "add") {
      const text = b.units[op.after].text;
      const facts = factReasons("", text);
      change = { id, kind: "add", after: text, safety: "guessed", reasons: [...facts, "new sentence adds content that cannot be checked against the original"] };
    } else {
      const from = a.units[op.before].text, to = b.units[op.after].text;
      const reasons = [...factReasons(from, to), ...glossaryReasons(from, to)];
      change = { id, kind: "replace", before: from, after: to, safety: reasons.length ? "guessed" : "safe", reasons: reasons.length ? reasons : ["no detected number, date, name, quote, link, citation or qualifier changed"] };
    }
    changes.push(change);
  }
  return { changes, ops, a, b };
}

/**
 * List sentence-level edits between two versions, each with an id, a safe/guessed label and reasons.
 * @param {string} before
 * @param {string} after
 * @param {{ glossary?: string | string[] }} [options]
 * @returns {Array<Record<string, any>>}
 */
export function listChanges(before, after, options = {}) {
  return buildChanges(before, after, options).changes;
}

function parseIds(ids, known) {
  if (ids === "all") return new Set(known);
  const raw = Array.isArray(ids) ? ids : [ids];
  const out = new Set();
  for (const item of raw) for (const part of String(item).split(",")) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const id = Number(trimmed);
    if (!Number.isInteger(id) || id < 1) throw new Error(`Invalid change id: ${trimmed}`);
    if (!known.has(id)) throw new Error(`Unknown change id: ${id}`);
    out.add(id);
  }
  return out;
}

/**
 * Roll back selected change ids in an edited text. Ids not listed stay applied.
 * @param {string} before
 * @param {string} after
 * @param {number[] | string[] | string} ids
 * @returns {string}
 */
export function revertChanges(before, after, ids, options = {}) {
  const built = buildChanges(before, after, options);
  const selected = parseIds(ids, new Set(built.changes.map((c) => c.id)));
  if (!selected.size) return after;
  const lang = language(`${before}\n${after}`), joiner = CJK.has(lang) ? "" : " ";
  const items = [];
  for (const op of built.ops) {
    if (op.kind === "match") items.push({ text: built.b.units[op.after].text, sep: built.b.units[op.after].sep });
    else if (op.kind === "remove") {
      if (selected.has(op.id)) items.push({ text: built.a.units[op.before].text, sep: built.a.units[op.before].sep, restored: true });
    } else if (op.kind === "replace") {
      const unit = selected.has(op.id) ? built.a.units[op.before] : built.b.units[op.after];
      items.push({ text: unit.text, sep: selected.has(op.id) ? unit.sep : built.b.units[op.after].sep, restored: selected.has(op.id) });
    } else if (op.kind === "add") {
      if (!selected.has(op.id)) items.push({ text: built.b.units[op.after].text, sep: built.b.units[op.after].sep });
    }
  }
  if (!items.length) return "";
  let out = "";
  for (let i = 0; i < items.length; i++) {
    const item = items[i];
    let sep = item.sep;
    if (i > 0 && !sep) sep = joiner;
    out += sep + item.text;
  }
  const last = items.at(-1);
  out += last.restored ? built.a.trailing : built.b.trailing;
  return out;
}

if (isMain(import.meta.url)) {
  const usage = "Usage: node changes.mjs before.md after.md [--safe-only] [--json] [--revert ids|all] [--glossary terms]";
  const fail = (message) => { if (message) console.error(`not-just-x: ${message}`); console.error(usage); process.exit(1); };
  const args = process.argv.slice(2), json = args.includes("--json"), safeOnly = args.includes("--safe-only");
  try { assertFlags(args, { value: ["--revert", "--glossary"], flags: ["--json", "--safe-only"] }); } catch (e) { fail(e.message); }
  const revertFlag = flagValue(args, "--revert"), glossaryFlag = flagValue(args, "--glossary");
  if (revertFlag === null) fail("Missing value for --revert");
  if (glossaryFlag === null) fail("Missing value for --glossary");
  let config = { file: null };
  try { config = loadConfig(process.cwd()); } catch (e) { fail(e.message); }
  let glossary;
  try { glossary = parseGlossary(glossaryFlag !== undefined ? glossaryFlag : config.glossary); } catch (e) { fail(e.message); }
  const files = positionals(args, ["--revert", "--glossary"]);
  if (files.length !== 2) fail("Pass exactly two files: the draft and its revision.");
  const read = (file) => {
    try { return readFileSync(file, "utf8"); }
    catch (e) { console.error(`not-just-x: cannot read ${file}: ${e.code ?? e.message}`); process.exit(1); }
  };
  const before = read(files[0]), after = read(files[1]);
  if (revertFlag !== undefined) {
    let reverted;
    try { reverted = revertChanges(before, after, revertFlag, { glossary }); } catch (e) { fail(e.message); }
    if (json) console.log(JSON.stringify({ files, revertedIds: revertFlag === "all" ? "all" : revertFlag.split(",").map((x) => Number(x.trim())).filter(Number.isInteger), reverted }, null, 2));
    else console.log(reverted);
  } else {
    const all = listChanges(before, after, { glossary }), changes = safeOnly ? all.filter((c) => c.safety === "safe") : all;
    const safe = changes.filter((c) => c.safety === "safe").length;
    const summary = { total: changes.length, safe, guessed: changes.length - safe, safeIds: changes.filter((c) => c.safety === "safe").map((c) => c.id), guessedIds: changes.filter((c) => c.safety === "guessed").map((c) => c.id) };
    if (json) console.log(JSON.stringify({ files, changes, summary }, null, 2));
    else if (!changes.length) console.log(safeOnly ? "No safe sentence-level changes." : "No sentence-level changes.");
    else {
      console.log(`${changes.length} change${changes.length === 1 ? "" : "s"}: ${safe} safe, ${changes.length - safe} guessed${safeOnly ? " (safe-only view)" : ""}`);
      for (const group of [["Safe", "safe"], ["Guessed", "guessed"]]) {
        const rows = changes.filter((c) => c.safety === group[1]);
        if (!rows.length) continue;
        console.log(`${group[0]}:`);
        for (const c of rows) {
          const line = c.kind === "replace" ? `${JSON.stringify(c.before)} -> ${JSON.stringify(c.after)}` : c.kind === "remove" ? JSON.stringify(c.before) : JSON.stringify(c.after);
          console.log(`  #${c.id} ${c.kind}: ${line}`);
          for (const reason of c.reasons) console.log(`    why: ${reason}`);
        }
      }
      console.log(`Rollback one change by id: --revert <id>; several: --revert 1,3; all: --revert all.`);
    }
  }
}
