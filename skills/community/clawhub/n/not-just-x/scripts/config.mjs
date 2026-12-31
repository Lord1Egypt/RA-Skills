// Loads the nearest .notjustx.json from the working directory upwards.
// Allowed keys: mode, preset, lang, failOn, failOnFacts, allowFacts, only and skip. Use either mode or preset, not both.
import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";

export const LANGUAGES = ["en", "id", "zh"];

// Friendly names for common jobs. A preset picks a mode; the mode controls which rules apply.
export const PRESETS = {
  caption: { mode: "content", label: "social captions, threads and short posts" },
  email: { mode: "content", label: "emails, updates and replies" },
  listing: { mode: "product", label: "marketplace and shop listings" },
  landing: { mode: "product", label: "landing pages and sales copy" },
  cv: { mode: "career", label: "CVs, profiles and cover letters" },
  paper: { mode: "academic", label: "papers, theses and abstracts" },
  "code-comment": { mode: "code", label: "code comments, commits and READMEs" },
  ux: { mode: "ux", label: "UI microcopy and error messages" },
  docs: { mode: "docs", label: "technical docs, guides and changelogs" },
  prompt: { mode: "prompt", label: "prompts, tool descriptions and RAG answers" },
  data: { mode: "data", label: "dashboards, charts and metrics" },
  education: { mode: "education", label: "feedback, rubrics and lessons" },
  formal: { mode: "formal", label: "notices, SOPs and speeches" },
};

// Flags that take a value, so the shared argument reader can tell them from file paths.
export const VALUE_FLAGS = ["--mode", "--preset", "--lang", "--fail-on", "--only", "--rules", "--skip", "--allow-facts", "--out"];

export function flagValue(args, ...names) {
  for (const name of names) {
    const i = args.indexOf(name);
    if (i >= 0) return args[i + 1] ?? null;
  }
  return undefined;
}

export function positionals(args, valueFlags = VALUE_FLAGS) {
  const out = [];
  for (let i = 0; i < args.length; i++) {
    if (valueFlags.includes(args[i])) { i++; continue; }
    if (args[i].startsWith("--")) continue;
    out.push(args[i]);
  }
  return out;
}

export function parseSelectors(value) {
  if (value === undefined || value === null) return [];
  const list = Array.isArray(value) ? value : typeof value === "string" ? [value] : null;
  if (!list) throw new Error("Rule selectors must be a string or an array of strings");
  return list.flatMap((item) => {
    if (typeof item !== "string") throw new Error("Rule selectors must be strings");
    return item.split(",");
  }).map((item) => item.trim()).filter(Boolean);
}

export function findConfig(start = process.cwd()) {
  let dir = resolve(start);
  for (;;) {
    const file = join(dir, ".notjustx.json");
    if (existsSync(file)) return file;
    const parent = dirname(dir);
    if (parent === dir) return null;
    dir = parent;
  }
}

export function loadConfig(start = process.cwd(), { modes = [] } = {}) {
  const file = findConfig(start);
  if (!file) return { file: null };
  let raw;
  try { raw = JSON.parse(readFileSync(file, "utf8")); }
  catch (e) { throw new Error(`Invalid JSON in ${file}: ${e.message}`); }
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw new Error(`${file} must contain a JSON object`);
  for (const key of Object.keys(raw)) if (!["mode", "preset", "lang", "failOn", "failOnFacts", "allowFacts", "only", "skip"].includes(key)) throw new Error(`Unknown key "${key}" in ${file}`);
  const out = { file };
  if (raw.mode !== undefined && raw.preset !== undefined) throw new Error(`Use either mode or preset in ${file}, not both`);
  if (raw.mode !== undefined) {
    if (typeof raw.mode !== "string" || (modes.length && !modes.includes(raw.mode))) throw new Error(`Invalid mode in ${file}: ${String(raw.mode)}`);
    out.mode = raw.mode;
  }
  if (raw.preset !== undefined) {
    if (typeof raw.preset !== "string" || !(raw.preset in PRESETS)) throw new Error(`Invalid preset in ${file}: ${String(raw.preset)}`);
    out.preset = raw.preset;
  }
  if (raw.lang !== undefined) {
    if (typeof raw.lang !== "string" || !LANGUAGES.includes(raw.lang)) throw new Error(`Invalid lang in ${file}: ${String(raw.lang)}`);
    out.lang = raw.lang;
  }
  if (raw.failOn !== undefined) {
    if (typeof raw.failOn !== "number" || !Number.isFinite(raw.failOn) || raw.failOn < 0 || raw.failOn > 100) throw new Error(`Invalid failOn in ${file}: ${String(raw.failOn)}`);
    out.failOn = raw.failOn;
  }
  if (raw.failOnFacts !== undefined) {
    if (typeof raw.failOnFacts !== "boolean") throw new Error(`Invalid failOnFacts in ${file}: ${String(raw.failOnFacts)}`);
    out.failOnFacts = raw.failOnFacts;
  }
  if (raw.allowFacts !== undefined) {
    try { out.allowFacts = parseSelectors(raw.allowFacts); }
    catch (e) { throw new Error(`Invalid allowFacts in ${file}: ${e.message}`); }
  }
  for (const key of ["only", "skip"]) {
    if (raw[key] === undefined) continue;
    try { out[key] = parseSelectors(raw[key]); }
    catch (e) { throw new Error(`Invalid ${key} in ${file}: ${e.message}`); }
  }
  return out;
}
