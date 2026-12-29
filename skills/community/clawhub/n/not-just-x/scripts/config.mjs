// Loads the nearest .notjustx.json from the working directory upwards.
// Allowed keys: mode (a slop mode), lang (en, id or zh) and failOn (0 to 100).
import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";

export const LANGUAGES = ["en", "id", "zh"];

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
  for (const key of Object.keys(raw)) if (!["mode", "lang", "failOn"].includes(key)) throw new Error(`Unknown key "${key}" in ${file}`);
  const out = { file };
  if (raw.mode !== undefined) {
    if (typeof raw.mode !== "string" || (modes.length && !modes.includes(raw.mode))) throw new Error(`Invalid mode in ${file}: ${String(raw.mode)}`);
    out.mode = raw.mode;
  }
  if (raw.lang !== undefined) {
    if (typeof raw.lang !== "string" || !LANGUAGES.includes(raw.lang)) throw new Error(`Invalid lang in ${file}: ${String(raw.lang)}`);
    out.lang = raw.lang;
  }
  if (raw.failOn !== undefined) {
    if (typeof raw.failOn !== "number" || !Number.isFinite(raw.failOn) || raw.failOn < 0 || raw.failOn > 100) throw new Error(`Invalid failOn in ${file}: ${String(raw.failOn)}`);
    out.failOn = raw.failOn;
  }
  return out;
}
