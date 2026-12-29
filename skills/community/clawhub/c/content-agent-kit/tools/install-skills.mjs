#!/usr/bin/env node
// Install or update the two kit skills in an agent skills directory, with a managed manifest.
// From a clone:
//   node tools/install-skills.mjs install --target .opencode/skills
//   node tools/install-skills.mjs update --target .opencode/skills [--check] [--force]
// From an installed copy (the updater is copied next to the skills):
//   node .opencode/skills/.content-agent-kit-update.mjs [--check] [--force]
// Options: --from <local-repo-or-url> uses a local checkout or a custom Git URL instead of GitHub main.
// Managed copies are replaced on update. Local edits inside managed folders need --force and will be overwritten.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, relative, resolve } from "node:path";
import { pathToFileURL } from "node:url";

export const DEFAULT_REPO_URL = "https://github.com/farrashaykar/content-agent-kit.git";
export const DEFAULT_BRANCH = "main";
export const MANIFEST_NAME = ".content-agent-kit-manifest.json";
export const UPDATER_NAME = ".content-agent-kit-update.mjs";
export const SKILLS = [
  { name: "content-agent-kit", source: "skills/content-agent-kit" },
  { name: "not-just-x", source: "skills/not-just-x" },
];
const sha256 = (value) => createHash("sha256").update(value).digest("hex");
const toPosix = (value) => value.split("\\").join("/");

function listFiles(dir) {
  if (!existsSync(dir)) return [];
  return readdirSync(dir, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => toPosix(relative(dir, join(entry.parentPath, entry.name))))
    .sort();
}

export function hashTree(dir) {
  return Object.fromEntries(listFiles(dir).map((file) => [file, sha256(readFileSync(join(dir, file)))]));
}

function git(repo, args) {
  const result = spawnSync("git", ["-C", repo, ...args], { encoding: "utf8" });
  return result.status === 0 ? result.stdout.trim() : null;
}

export function sourceSnapshot(repo) {
  const root = resolve(repo);
  for (const skill of SKILLS) {
    if (!existsSync(join(root, skill.source, "SKILL.md"))) throw new Error(`Source is not a content-agent-kit checkout: missing ${skill.source}/SKILL.md`);
  }
  const updaterPath = join(root, "tools", "install-skills.mjs");
  if (!existsSync(updaterPath)) throw new Error("Source is missing tools/install-skills.mjs");
  const files = {};
  for (const skill of SKILLS) {
    for (const [file, digest] of Object.entries(hashTree(join(root, skill.source)))) files[`${skill.name}/${file}`] = digest;
  }
  files[UPDATER_NAME] = sha256(readFileSync(updaterPath));
  const commit = git(root, ["rev-parse", "HEAD"]);
  const status = git(root, ["status", "--porcelain", "--", ...SKILLS.map((skill) => skill.source), "tools/install-skills.mjs"]);
  return { root, files, commit, dirty: status === null ? null : Boolean(status), updaterPath };
}

function readManifest(target) {
  const file = join(target, MANIFEST_NAME);
  if (!existsSync(file)) return null;
  try { return JSON.parse(readFileSync(file, "utf8")); } catch { throw new Error(`Installed manifest is not valid JSON: ${file}`); }
}

function installedHashes(target, keys) {
  const out = {};
  for (const key of keys) {
    const file = join(target, key);
    if (existsSync(file) && statSync(file).isFile()) out[key] = sha256(readFileSync(file));
  }
  return out;
}

function managedKeysIn(dir) {
  // Keys relative to target for files currently inside the managed folders.
  const files = [];
  for (const skill of SKILLS) {
    for (const file of listFiles(join(dir, skill.name))) files.push(`${skill.name}/${file}`);
  }
  if (existsSync(join(dir, UPDATER_NAME))) files.push(UPDATER_NAME);
  return files.sort();
}

function skillFiles(snapshot) {
  return Object.keys(snapshot.files).filter((key) => key !== UPDATER_NAME).sort();
}

function compareSnapshot(snapshot, installed, current) {
  const expected = snapshot.files;
  const differences = [];
  for (const [key, digest] of Object.entries(expected)) {
    if (!(key in installed)) differences.push(`installed manifest is missing ${key}`);
    else if (installed[key] !== digest) differences.push(`${key} differs from upstream`);
    if (current && current[key] !== undefined && current[key] !== digest) differences.push(`${key} was modified locally`);
  }
  for (const key of Object.keys(installed)) if (!(key in expected)) differences.push(`${key} is no longer in upstream`);
  return differences;
}

export function applySnapshot(target, snapshot, { force = false, keepManifest = false } = {}) {
  const dir = resolve(target);
  const previous = readManifest(dir);
  if (previous) {
    const current = installedHashes(dir, Object.keys(previous.files ?? {}));
    const changed = Object.entries(previous.files ?? {}).filter(([key, digest]) => current[key] !== digest).map(([key]) => key);
    const extras = managedKeysIn(dir).filter((key) => !(key in (previous.files ?? {})));
    if ((changed.length || extras.length) && !force) {
      throw new Error(`Installed files were modified locally (${[...changed, ...extras].slice(0, 4).join(", ")}${changed.length + extras.length > 4 ? ", ..." : ""}). Pass --force to overwrite managed files.`);
    }
  }
  for (const skill of SKILLS) {
    const destination = join(dir, skill.name);
    rmSync(destination, { recursive: true, force: true });
    cpSync(join(snapshot.root, skill.source), destination, { recursive: true });
  }
  cpSync(snapshot.updaterPath, join(dir, UPDATER_NAME));
  if (!keepManifest) {
    mkdirSync(dir, { recursive: true });
    writeFileSync(join(dir, MANIFEST_NAME), `${JSON.stringify({
      schema: 1,
      repo: DEFAULT_REPO_URL,
      branch: DEFAULT_BRANCH,
      sourceCommit: snapshot.commit,
      sourceDirty: snapshot.dirty,
      updatedAt: new Date().toISOString(),
      files: snapshot.files,
    }, null, 2)}\n`);
  }
}

export function installManagedSkills({ target, source, mode = "install", check = false, force = false } = {}) {
  if (!target) throw new Error("--target <skills-dir> is required");
  const dir = resolve(target);
  const snapshot = sourceSnapshot(source);
  const manifest = readManifest(dir);
  if (mode === "update" && !manifest) throw new Error(`No managed install found in ${dir}. Run install first.`);
  if (mode === "install" && !manifest && existsSync(dir) && readdirSync(dir).length && !force) {
    const conflicts = SKILLS.filter((skill) => existsSync(join(dir, skill.name))).map((skill) => skill.name);
    if (conflicts.length) throw new Error(`Target already contains ${conflicts.join(", ")} and has no manifest. Pass --force to overwrite them.`);
  }
  const installed = manifest?.files ?? {};
  const current = manifest ? installedHashes(dir, Object.keys(installed)) : installedHashes(dir, Object.keys(snapshot.files));
  const differences = manifest ? compareSnapshot(snapshot, installed, current) : Object.keys(snapshot.files).map((key) => `${key} is not installed`);
  const upToDate = Boolean(manifest) && Object.entries(snapshot.files).every(([key, digest]) => installed[key] === digest) && Object.keys(installed).length === Object.keys(snapshot.files).length;
  const result = {
    ok: true,
    mode: check ? "check" : mode,
    target: dir,
    upToDate,
    sourceCommit: snapshot.commit,
    sourceDirty: snapshot.dirty,
    installedCommit: manifest?.sourceCommit ?? null,
    differences: check ? differences : [],
    changed: false,
  };
  if (check) { result.ok = upToDate && differences.length === 0; return result; }
  applySnapshot(dir, snapshot, { force });
  result.changed = !upToDate || differences.some((entry) => entry.includes("modified locally"));
  result.upToDate = true;
  result.differences = [];
  return result;
}

export function obtainSource(from) {
  if (from) {
    const candidate = resolve(from);
    if (existsSync(candidate)) return { repo: candidate, cleanup: () => {} };
  }
  const url = from || DEFAULT_REPO_URL;
  const temp = mkdtempSync(join(tmpdir(), "content-agent-kit-source-"));
  const clone = spawnSync("git", ["clone", "--depth", "1", "--branch", DEFAULT_BRANCH, "--single-branch", url, temp], { encoding: "utf8" });
  if (clone.status !== 0) {
    rmSync(temp, { recursive: true, force: true });
    throw new Error(`Could not clone ${url}: ${(clone.stderr || clone.stdout || "git clone failed").trim().split(/\r?\n/).slice(-1)[0]}`);
  }
  return { repo: temp, cleanup: () => rmSync(temp, { recursive: true, force: true }) };
}

function parse(argv) {
  const flags = { json: false, check: false, force: false, quiet: false };
  const positional = [];
  for (let index = 0; index < argv.length; index++) {
    const arg = argv[index];
    if (!arg.startsWith("--")) { positional.push(arg); continue; }
    const name = arg.slice(2);
    if (["json", "check", "force", "quiet"].includes(name)) { flags[name] = true; continue; }
    if (["target", "from"].includes(name)) {
      const value = argv[++index];
      if (!value || value.startsWith("--")) throw new Error(`Missing value for --${name}`);
      flags[name] = value;
      continue;
    }
    throw new Error(`Unknown option: --${name}`);
  }
  return { positional, flags };
}

export function runCli(argv = process.argv.slice(2), { invokedAs } = {}) {
  const scriptName = invokedAs ?? (process.argv[1] ? basename(process.argv[1]) : "");
  const installedUpdater = scriptName === UPDATER_NAME;
  const { positional, flags } = parse(argv);
  let mode = positional[0] ?? (installedUpdater ? "update" : "install");
  if (flags.check) mode = "update";
  if (!["install", "update"].includes(mode)) throw new Error("Usage: node tools/install-skills.mjs <install|update> --target <skills-dir> [--from <repo-or-url>] [--check] [--force] [--json]");
  const target = flags.target ?? (installedUpdater ? dirname(resolve(process.argv[1])) : undefined);
  if (!target) throw new Error("--target <skills-dir> is required");
  const obtained = obtainSource(flags.from);
  try {
    const result = installManagedSkills({ target, source: obtained.repo, mode, check: Boolean(flags.check), force: flags.force });
    if (flags.json) console.log(JSON.stringify(result, null, 2));
    else if (flags.quiet) {
      if (flags.check && !result.ok) {
        console.log(`update needed for ${result.target}`);
        for (const difference of result.differences) console.log(`  ${difference}`);
      } else if (!flags.check) console.log(`skills: ${result.changed ? "updated" : "already current"}${result.sourceCommit ? ` (${result.sourceCommit.slice(0, 7)})` : ""}`);
    } else if (flags.check) {
      if (result.ok) console.log(`up to date: ${result.target} (source ${result.sourceCommit?.slice(0, 7) ?? "unknown"})`);
      else { console.log(`update needed for ${result.target}:`); for (const difference of result.differences) console.log(`  ${difference}`); }
    } else console.log(`${mode === "install" ? "installed" : "updated"} ${result.target}: content-agent-kit and not-just-x${result.sourceCommit ? ` at ${result.sourceCommit.slice(0, 7)}` : ""}`);
    if (flags.check && !result.ok) process.exitCode = 1;
  } finally {
    obtained.cleanup();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try { runCli(); }
  catch (error) { console.error(`install-skills: ${error.message}`); process.exitCode = 1; }
}
