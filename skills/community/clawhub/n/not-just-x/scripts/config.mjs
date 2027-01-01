// Loads the nearest .notjustx.json from the working directory upwards.
// Allowed keys: mode, preset, lang, failOn, failOnFacts, allowFacts, strictFacts, only, skip and glossary. Use either mode or preset, not both.
import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";

export const LANGUAGES = ["en", "id", "zh", "ja", "ko", "fr"];
export const CONFIG_KEYS = ["mode", "preset", "lang", "failOn", "failOnFacts", "allowFacts", "strictFacts", "only", "skip", "glossary"];

// Friendly names for common jobs. A preset picks a mode; the mode controls which rules apply.
export const PRESETS = {
  caption: { mode: "content", label: "social captions, threads and short posts" },
  email: { mode: "content", label: "emails, updates and replies" },
  listing: { mode: "product", label: "marketplace and shop listings" },
  landing: { mode: "product", label: "landing pages and sales copy" },
  cv: { mode: "career", label: "CVs, profiles and cover letters" },
  paper: { mode: "academic", label: "papers, theses and abstracts" },
  "code-comment": { mode: "code", label: "code comments, commits and READMEs" },
  ux: { mode: "ux", label: "UI microcopy, errors and alt text" },
  docs: { mode: "docs", label: "technical docs, guides and changelogs" },
  prompt: { mode: "prompt", label: "prompts, tool descriptions and RAG answers" },
  data: { mode: "data", label: "dashboards, charts and metrics" },
  education: { mode: "education", label: "feedback, rubrics and lessons" },
  formal: { mode: "formal", label: "notices, SOPs and speeches" },
};

// Flags that take a value, so the shared argument reader can tell them from file paths.
export const VALUE_FLAGS = ["--mode", "--preset", "--lang", "--fail-on", "--only", "--rules", "--skip", "--allow-facts", "--glossary", "--out"];

/**
 * Read the value after the first matching flag. Returns undefined when absent and null when the value is missing.
 * @param {string[]} args
 * @param {...string} names
 * @returns {string | null | undefined}
 */
export function flagValue(args, ...names) {
  for (const name of names) {
    const i = args.indexOf(name);
    if (i >= 0) return args[i + 1] ?? null;
  }
  return undefined;
}

/**
 * Return non-flag arguments, skipping the values consumed by known value flags.
 * @param {string[]} args
 * @param {string[]} [valueFlags]
 * @returns {string[]}
 */
export function positionals(args, valueFlags = VALUE_FLAGS) {
  const out = [];
  for (let i = 0; i < args.length; i++) {
    if (valueFlags.includes(args[i])) { i++; continue; }
    if (args[i].startsWith("--")) continue;
    out.push(args[i]);
  }
  return out;
}

/**
 * Throw on unknown --flags and on value flags that have no value after them.
 * @param {string[]} args
 * @param {{ value?: string[], flags?: string[] }} [spec]
 * @returns {void}
 */
export function assertFlags(args, { value = [], flags = [] } = {}) {
  const values = new Set(value), known = new Set([...value, ...flags]);
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (!arg.startsWith("--")) continue;
    if (!known.has(arg)) throw new Error(arg.includes("=") ? `Unknown flag ${arg}; pass the value as a separate argument` : `Unknown flag: ${arg}`);
    if (values.has(arg)) {
      if (i + 1 >= args.length) throw new Error(`Missing value for ${arg}`);
      i++;
    }
  }
}

/**
 * Turn a comma-separated string or an array of strings into a clean selector list.
 * @param {string | string[] | undefined | null} value
 * @returns {string[]}
 */
export function parseSelectors(value) {
  if (value === undefined || value === null) return [];
  const list = Array.isArray(value) ? value : typeof value === "string" ? [value] : null;
  if (!list) throw new Error("Rule selectors must be a string or an array of strings");
  return list.flatMap((item) => {
    if (typeof item !== "string") throw new Error("Rule selectors must be strings");
    return item.split(",");
  }).map((item) => item.trim()).filter(Boolean);
}

/**
 * Turn a comma-separated string or an array of strings into clean glossary terms.
 * Array items stay whole so a protected term can contain a comma; a CLI string is split on commas.
 * @param {string | string[] | undefined | null} value
 * @returns {string[]}
 */
export function parseGlossary(value) {
  if (value === undefined || value === null) return [];
  const list = Array.isArray(value) ? value : typeof value === "string" ? [value] : null;
  if (!list) throw new Error("Glossary terms must be a string or an array of strings");
  const out = [];
  for (const item of list) {
    if (typeof item !== "string") throw new Error("Glossary terms must be strings");
    const parts = Array.isArray(value) ? [item] : item.split(",");
    for (const part of parts) {
      const term = part.trim();
      if (term && !out.includes(term)) out.push(term);
    }
  }
  return out;
}

/**
 * Find the nearest .notjustx.json at or above start, or null.
 * @param {string} [start]
 * @returns {string | null}
 */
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

/**
 * Load and validate the nearest .notjustx.json upward from start.
 * @param {string} [start]
 * @param {{ modes?: string[] }} [options]
 * @returns {{ file: string | null, mode?: string, preset?: string, lang?: string, failOn?: number, failOnFacts?: boolean, allowFacts?: string[], strictFacts?: boolean, only?: string[], skip?: string[], glossary?: string[] }}
 */
export function loadConfig(start = process.cwd(), { modes = [] } = {}) {
  const file = findConfig(start);
  if (!file) return { file: null };
  let raw;
  try { raw = JSON.parse(readFileSync(file, "utf8")); }
  catch (e) { throw new Error(`Invalid JSON in ${file}: ${e.message}`); }
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw new Error(`${file} must contain a JSON object`);
  for (const key of Object.keys(raw)) if (!CONFIG_KEYS.includes(key)) throw new Error(`Unknown key "${key}" in ${file}`);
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
  if (raw.strictFacts !== undefined) {
    if (typeof raw.strictFacts !== "boolean") throw new Error(`Invalid strictFacts in ${file}: ${String(raw.strictFacts)}`);
    out.strictFacts = raw.strictFacts;
  }
  for (const key of ["only", "skip"]) {
    if (raw[key] === undefined) continue;
    try { out[key] = parseSelectors(raw[key]); }
    catch (e) { throw new Error(`Invalid ${key} in ${file}: ${e.message}`); }
  }
  if (raw.glossary !== undefined) {
    try { out.glossary = parseGlossary(raw.glossary); }
    catch (e) { throw new Error(`Invalid glossary in ${file}: ${e.message}`); }
  }
  return out;
}
