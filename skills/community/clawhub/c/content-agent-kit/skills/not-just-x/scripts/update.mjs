#!/usr/bin/env node
// Checks GitHub for a newer not-just-x and optionally updates this skill folder in place.
//   node scripts/update.mjs            show installed and latest version
//   node scripts/update.mjs --apply    update this folder (git pull in a clone, or download the release)
//   node scripts/update.mjs --json     print the check as JSON
//   node scripts/update.mjs --version  print the installed version
// Only this script uses the network. It never sends your texts or any other local data.
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { isMain } from "./cli.mjs";

export const REPO = "farrashaykar/not-just-x";
export const SKILL_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");

export function parseVersion(value) {
  const m = String(value ?? "").trim().match(/^v?(\d+)\.(\d+)\.(\d+)/);
  return m ? m.slice(1).map(Number) : null;
}
export function newer(a, b) {
  const [x, y] = [parseVersion(a), parseVersion(b)];
  if (!x || !y) return false;
  for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] > y[i];
  return false;
}
export function localVersion(root = SKILL_ROOT) {
  return readFileSync(join(root, "VERSION"), "utf8").trim();
}

async function get(url, timeoutMs = 10000) {
  const res = await fetch(url, { headers: { "User-Agent": "not-just-x-update" }, signal: AbortSignal.timeout(timeoutMs) });
  if (!res.ok) throw new Error(`GitHub returned ${res.status} for ${url}`);
  return res;
}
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
export function gitRoot(root = SKILL_ROOT) {
  const top = git(root, ["rev-parse", "--show-toplevel"]);
  if (top.status !== 0) return null;
  const dir = top.stdout.trim(), remote = git(dir, ["remote", "get-url", "origin"]);
  if (remote.status !== 0) return null;
  return new RegExp(`${REPO.replace("/", "\\/")}(?:\\.git)?$`, "i").test(remote.stdout.trim()) ? dir : null;
}

// Copies every file from `from` into `to` and removes files in `to` that are no longer in `from`.
export function syncDir(from, to) {
  const walk = (dir, base) => readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    return statSync(p).isDirectory() ? walk(p, base) : [relative(base, p).split("\\").join("/")];
  });
  const files = walk(from, from), keep = new Set(files);
  for (const f of files) {
    const dest = join(to, f);
    mkdirSync(dirname(dest), { recursive: true });
    cpSync(join(from, f), dest);
  }
  if (existsSync(to)) {
    for (const f of walk(to, to)) if (!keep.has(f)) rmSync(join(to, f), { force: true });
    const prune = (dir) => {
      for (const name of readdirSync(dir)) {
        const p = join(dir, name);
        if (statSync(p).isDirectory()) { prune(p); if (readdirSync(p).length === 0) rmSync(p, { recursive: true, force: true }); }
      }
    };
    prune(to);
  }
}

async function download(tag) {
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

async function main() {
  const argv = process.argv.slice(2);
  const installed = localVersion();
  if (argv.includes("--version")) { console.log(installed); return; }
  let latest;
  try { latest = await latestVersion(); } catch (e) { console.error(`Could not check GitHub: ${e.message}`); process.exitCode = 1; return; }
  const available = newer(latest.version, installed), ahead = newer(installed, latest.version);
  if (argv.includes("--json")) { console.log(JSON.stringify({ installed, latest: latest.version, updateAvailable: available, localAhead: ahead, repo: REPO })); return; }
  if (!available) {
    console.log(ahead ? `not-just-x ${installed} is ahead of the latest release ${latest.version}.` : `not-just-x ${installed} is up to date.`);
    return;
  }
  if (!argv.includes("--apply")) {
    console.log(`not-just-x ${latest.version} is available (installed ${installed}). Update with: node "${join(SKILL_ROOT, "scripts", "update.mjs")}" --apply`);
    return;
  }
  const repo = gitRoot();
  if (repo) {
    const r = git(repo, ["pull", "--ff-only"]);
    if (r.status !== 0) throw new Error(`git pull failed: ${(r.stderr || r.stdout || "").trim()}`);
    console.log(`Updated not-just-x ${installed} -> ${localVersion()} in ${repo}.`);
    return;
  }
  const { tmp, skill } = await download(latest.tag);
  try {
    if (!existsSync(join(skill, "VERSION")) || parseVersion(readFileSync(join(skill, "VERSION"), "utf8"))?.join(".") !== latest.version) throw new Error(`release ${latest.tag} does not contain version ${latest.version}`);
    syncDir(skill, SKILL_ROOT);
    console.log(`Updated not-just-x ${installed} -> ${latest.version} in ${SKILL_ROOT}.`);
  } finally { rmSync(tmp, { recursive: true, force: true }); }
}

if (isMain(import.meta.url)) {
  try { await main(); } catch (e) { console.error(e.message); process.exitCode = 1; }
}
