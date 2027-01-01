#!/usr/bin/env node
// Checks GitHub for a newer not-just-x and optionally updates only this skill folder in place.
//   node scripts/update.mjs            show installed and latest version
//   node scripts/update.mjs --apply    download the exact checked release and sync only this skill folder
//   node scripts/update.mjs --json     print the check as JSON
//   node scripts/update.mjs --version  print the installed version
// Only this script uses the network. It never sends your texts or any other local data. The update CLI never runs git; the exported
// read-only gitRoot() diagnostic helper calls git rev-parse only when a caller imports it, and the CLI never calls it. It writes a
// temporary download/extract folder under the OS temp directory, removes it in a finally block, and syncs files only inside the skill folder.
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { isMain } from "./cli.mjs";

export const REPO = "farrashaykar/not-just-x";
export const SKILL_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");

/**
 * Parse a leading semver from a tag or version string.
 * @param {unknown} value
 * @returns {number[] | null}
 */
export function parseVersion(value) {
  const m = String(value ?? "").trim().match(/^v?(\d+)\.(\d+)\.(\d+)/);
  return m ? m.slice(1).map(Number) : null;
}
/**
 * True when semantic version a is newer than b.
 * @param {unknown} a
 * @param {unknown} b
 * @returns {boolean}
 */
export function newer(a, b) {
  const [x, y] = [parseVersion(a), parseVersion(b)];
  if (!x || !y) return false;
  for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] > y[i];
  return false;
}
/**
 * Read the installed VERSION file for a skill folder.
 * @param {string} [root]
 * @returns {string}
 */
export function localVersion(root = SKILL_ROOT) {
  return readFileSync(join(root, "VERSION"), "utf8").trim();
}

async function get(url, timeoutMs = 10000) {
  const res = await fetch(url, { headers: { "User-Agent": "not-just-x-update" }, signal: AbortSignal.timeout(timeoutMs) });
  if (!res.ok) throw new Error(`GitHub returned ${res.status} for ${url}`);
  return res;
}
/**
 * Read the latest release tag from GitHub, falling back to the VERSION file on main.
 * @returns {Promise<{ version: string, tag: string }>}
 */
export async function latestVersion() {
  try {
    const j = JSON.parse(await (await get(`https://api.github.com/repos/${REPO}/releases/latest`)).text());
    const v = parseVersion(j.tag_name ?? j.name);
    if (v) return { version: v.join("."), tag: j.tag_name };
  } catch {}
  const v = parseVersion(await (await get(`https://raw.githubusercontent.com/${REPO}/main/skills/not-just-x/VERSION`)).text());
  if (!v) throw new Error("GitHub did not return a readable version");
  return { version: v.join("."), tag: `v${v.join(".")}` };
}

function git(cwd, args) {
  return spawnSync("git", args, { cwd, encoding: "utf8" });
}
/**
 * Diagnostic helper: return the git top-level folder when it is a clone of this repository, otherwise null.
 * The update CLI never runs git or changes a parent repository; only this exported read-only diagnostic helper calls git rev-parse.
 * @param {string} [root]
 * @returns {string | null}
 */
export function gitRoot(root = SKILL_ROOT) {
  const top = git(root, ["rev-parse", "--show-toplevel"]);
  if (top.status !== 0) return null;
  const dir = top.stdout.trim(), remote = git(dir, ["remote", "get-url", "origin"]);
  if (remote.status !== 0) return null;
  const url = remote.stdout.trim().replace(/\/$/, "");
  const repo = REPO.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const github = new RegExp(`^(?:https://github\\.com/|git@github\\.com:|ssh://git@github\\.com/)${repo}(?:\\.git)?$`, "i");
  return github.test(url) ? dir : null;
}

/**
 * Copy every file from `from` into `to` and remove files and empty folders in `to` that are no longer in `from`.
 * Refuses symlinks and paths outside the target so an update stays folder-local.
 * @param {string} from
 * @param {string} to
 * @returns {void}
 */
export function syncDir(from, to) {
  const walk = (dir, base) => readdirSync(dir).flatMap((name) => {
    const p = join(dir, name), st = lstatSync(p);
    if (st.isSymbolicLink()) throw new Error(`refusing symlink in update: ${relative(base, p)}`);
    return st.isDirectory() ? walk(p, base) : [relative(base, p).split("\\").join("/")];
  });
  if (existsSync(to)) {
    const st = lstatSync(to);
    if (st.isSymbolicLink() || !st.isDirectory()) throw new Error(`refusing unsafe skill folder: ${to}`);
  }
  const files = walk(from, from), keep = new Set(files);
  for (const f of files) {
    if (!f || f.startsWith("../") || f.startsWith("/") || /^[a-zA-Z]:/.test(f)) throw new Error(`refusing unsafe path in update: ${f}`);
    let parent = to;
    for (const part of f.split("/").slice(0, -1)) {
      parent = join(parent, part);
      if (!existsSync(parent)) continue;
      const st = lstatSync(parent);
      if (st.isSymbolicLink() || !st.isDirectory()) throw new Error(`refusing unsafe target path in update: ${relative(to, parent)}`);
    }
    const dest = join(to, f);
    if (existsSync(dest) && lstatSync(dest).isSymbolicLink()) throw new Error(`refusing unsafe target file in update: ${f}`);
    mkdirSync(dirname(dest), { recursive: true });
    cpSync(join(from, f), dest);
  }
  if (existsSync(to)) {
    for (const f of walk(to, to)) if (!keep.has(f)) rmSync(join(to, f), { force: true });
    const prune = (dir) => {
      for (const name of readdirSync(dir)) {
        const p = join(dir, name);
        if (lstatSync(p).isDirectory()) { prune(p); if (readdirSync(p).length === 0) rmSync(p, { recursive: true, force: true }); }
      }
    };
    prune(to);
  }
}

/**
 * Download a release tarball from GitHub, extract it, and return the temp folder and the skill folder inside it.
 * The caller removes the temp folder after syncing.
 * @param {string} tag
 * @returns {Promise<{ tmp: string, skill: string }>}
 */
export async function download(tag) {
  const tmp = mkdtempSync(join(tmpdir(), "not-just-x-update-"));
  try {
    const res = await get(`https://codeload.github.com/${REPO}/tar.gz/refs/tags/${encodeURIComponent(tag)}`, 30000);
    const archive = join(tmp, "release.tar.gz");
    writeFileSync(archive, Buffer.from(await res.arrayBuffer()));
    const extract = spawnSync("tar", ["-xzf", archive, "-C", tmp], { encoding: "utf8" });
    if (extract.status !== 0) throw new Error(`tar failed: ${(extract.stderr || extract.error?.message || "").trim()}`);
    const top = readdirSync(tmp).find((name) => statSync(join(tmp, name)).isDirectory());
    const skill = top && join(tmp, top, "skills/not-just-x");
    if (!skill || !existsSync(skill)) throw new Error(`release ${tag} has no skills/not-just-x folder`);
    return { tmp, skill };
  } catch (e) { rmSync(tmp, { recursive: true, force: true }); throw e; }
}

/**
 * Run the update CLI or one of its modes.
 * @param {string[]} [argv]
 * @param {{ root?: string, log?: (line: string) => void, error?: (line: string) => void, check?: () => Promise<{ version: string, tag: string }>, fetchRelease?: (tag: string) => Promise<{ tmp: string, skill: string }>, version?: (root: string) => string }} [deps]
 * @returns {Promise<number>}
 */
export async function main(argv = process.argv.slice(2), deps = {}) {
  for (const a of argv) if (!["--apply", "--json", "--version"].includes(a)) throw new Error(`Unknown flag: ${a}`);
  const root = deps.root ?? SKILL_ROOT, log = deps.log ?? console.log, error = deps.error ?? console.error;
  const check = deps.check ?? latestVersion, fetchRelease = deps.fetchRelease ?? download, version = deps.version ?? localVersion;
  const installed = version(root);
  if (argv.includes("--version")) { log(installed); return 0; }
  let latest;
  try { latest = await check(); } catch (e) { error(`Could not check GitHub: ${e.message}`); return 1; }
  const available = newer(latest.version, installed), ahead = newer(installed, latest.version);
  if (argv.includes("--json")) { log(JSON.stringify({ installed, latest: latest.version, updateAvailable: available, localAhead: ahead, repo: REPO })); return 0; }
  if (!available) {
    log(ahead ? `not-just-x ${installed} is ahead of the latest release ${latest.version}.` : `not-just-x ${installed} is up to date.`);
    return 0;
  }
  if (!argv.includes("--apply")) {
    log(`not-just-x ${latest.version} is available (installed ${installed}). Update with: node "${join(root, "scripts", "update.mjs")}" --apply`);
    return 0;
  }
  const { tmp, skill } = await fetchRelease(latest.tag);
  try {
    if (!existsSync(join(skill, "VERSION")) || parseVersion(readFileSync(join(skill, "VERSION"), "utf8"))?.join(".") !== latest.version) throw new Error(`release ${latest.tag} does not contain version ${latest.version}`);
    syncDir(skill, root);
    log(`Updated not-just-x ${installed} -> ${latest.version} in ${root}.`);
  } finally { rmSync(tmp, { recursive: true, force: true }); }
  return 0;
}

if (isMain(import.meta.url)) {
  try { const code = await main(); if (code) process.exitCode = code; } catch (e) { console.error(e.message); process.exitCode = 1; }
}
