// Provenance — where an installed skill came from, read from the records that
// real installers actually leave behind.
//
// v0.18 knew one record: a `.source.json` beside SKILL.md, which turned out to
// be this project's own convention and nobody else's. On a machine that
// installs skills with `npx skills add`, or gets them inside Claude Code / ZCode
// / Codex plugins, every skill came back `unmanaged` — true, and useless. So
// "can this skill be compared with its upstream?" is now answered from four
// kinds of record, most specific first:
//
//   .source.json        beside SKILL.md — skills-watch's own convention
//   .skill-lock.json    written by the `skills` CLI (npx skills add)
//   a git work tree     the skill lives inside a repository that has a remote;
//                       found by looking, and read by git through a view of it
//                       that carries none of its configuration
//   a plugin registry   the harness's own record of an installed plugin
//
// Pure like scan.js: `fs` and `shell` are injected, and the shell takes an argv,
// never a string — nothing in here builds a command line.

import { join, dirname, basename, isAbsolute, resolve } from 'node:path';
import { normalizeRepo, isSha, str } from './validate.js';
import { remoteUrl } from './gitconfig.js';

/**
 * Environment for every git call. `GIT_TERMINAL_PROMPT=0`: a missing or private
 * repository would otherwise make git ask for credentials and block until the
 * timeout. `GIT_OPTIONAL_LOCKS=0`: `git status` refreshes the index as a side
 * effect unless told not to, and this tool only reads.
 */
export const GIT_ENV = Object.freeze({ GIT_TERMINAL_PROMPT: '0', GIT_OPTIONAL_LOCKS: '0' });

const GIT_TIMEOUT_MS = 8000;
const SKILL_LOCK = '.skill-lock.json';
/** A version-shaped directory name: `1.2.3`, `1.2.3-beta.1`, `1.2.3+build`. */
const VERSION_DIR = /^\d+(?:\.\d+)*(?:[-+][0-9A-Za-z.-]+)?$/;

function isRecord(v) {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function under(p, root) {
  if (typeof p !== 'string' || typeof root !== 'string') return false;
  return p === root || p.startsWith(root.replace(/\/+$/, '') + '/');
}

/** Newest-last ordering for the version-shaped directory names plugin caches use. */
function compareVersions(a, b) {
  const pa = a.split(/[.-]/), pb = b.split(/[.-]/);
  for (let i = 0; i < Math.max(pa.length, pb.length); i += 1) {
    const x = pa[i] ?? '', y = pb[i] ?? '';
    const nx = /^\d+$/.test(x) ? Number(x) : NaN, ny = /^\d+$/.test(y) ? Number(y) : NaN;
    if (Number.isNaN(nx) || Number.isNaN(ny)) {
      if (x !== y) return x < y ? -1 : 1;
    } else if (nx !== ny) return nx - ny;
  }
  return 0;
}

// ── fs helpers ────────────────────────────────────────────────────────────
// The same contract scan.js relies on: resolve() only resolves (it succeeds for
// a path that does not exist), so absence is never an exception shape.

/** A file's text, or null when it is absent or cannot be read. */
export async function readText(fs, p) {
  try {
    const target = await fs.resolve(p);
    const text = await fs.readText(target);
    return typeof text === 'string' ? text : null;
  } catch {
    return null;
  }
}

async function readJson(fs, p) {
  const text = await readText(fs, p);
  if (text === null) return null;
  try {
    const parsed = JSON.parse(text);
    return isRecord(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

async function listDir(fs, p) {
  try {
    const target = await fs.resolve(p);
    const entries = await fs.listDir(target);
    return Array.isArray(entries) ? entries : null;
  } catch {
    return null;
  }
}

/** The physical path behind `p`, or null when the platform cannot say (or the path is dangling). */
async function realpathOf(fs, p) {
  if (typeof fs.realpath !== 'function') return null;
  try {
    const real = await fs.realpath(await fs.resolve(p));
    return typeof real === 'string' ? real : null;
  } catch {
    return null;
  }
}
export { realpathOf };

// ── shell helper ──────────────────────────────────────────────────────────

/**
 * Ask git about a repository the scan is inspecting.
 *
 * The repository travels as `repo`, never as a working directory: the shell
 * adapters answer from a view of it that carries none of its configuration, and
 * git is not run inside it (see `findRepository` for why).
 *
 * @param {object} shell - `{ run(argv, options) }`.
 * @param {string[]} args - git arguments, without the `git` word.
 * @param {{gitDir: string, commonDir: string, workTree: string}} repo
 * @returns {Promise<{stdout: string|null, refused: boolean}>} trimmed stdout, or
 *   null for any failure — a timeout, a non-zero exit, a platform that refused
 *   the arguments. Probing is a question, so "no" is a normal answer;
 *   `refused` says that the failure was the adapter's, not the repository's.
 */
export async function askGit(shell, args, repo) {
  let res;
  try {
    res = await shell.run(['git', ...args], { repo, timeoutMs: GIT_TIMEOUT_MS, env: GIT_ENV });
  } catch {
    return { stdout: null, refused: false };
  }
  if (!res || res.timedOut || res.exitCode !== 0) return { stdout: null, refused: Boolean(res && res.refused === true) };
  return { stdout: typeof res.stdout === 'string' ? res.stdout.trim() : null, refused: false };
}

// ── 1. .source.json ───────────────────────────────────────────────────────

/**
 * Read the provenance file skills-watch itself understands.
 * @returns {Promise<{state: 'absent'|'malformed'|'ok', record: object|null}>}
 */
export async function readSourceJson(fs, dir) {
  const text = await readText(fs, join(dir, '.source.json'));
  if (text === null) return { state: 'absent', record: null };
  try {
    const parsed = JSON.parse(text);
    return isRecord(parsed) ? { state: 'ok', record: parsed } : { state: 'malformed', record: null };
  } catch {
    return { state: 'malformed', record: null };
  }
}

// ── 2. the `skills` CLI lock file ─────────────────────────────────────────

/**
 * Load both lock files the `skills` CLI writes: the global one beside
 * `~/.agents/skills`, and the one at the project root for repo-scoped installs.
 * A file that is absent or unreadable is an empty lock, not an error.
 */
export async function loadLocks(fs, { agentsHome, projectRoot }) {
  const global = await readJson(fs, join(agentsHome, SKILL_LOCK));
  const project = projectRoot ? await readJson(fs, join(projectRoot, SKILL_LOCK)) : null;
  return {
    projectRoot: projectRoot ?? null,
    global: isRecord(global?.skills) ? global.skills : {},
    project: isRecord(project?.skills) ? project.skills : {},
  };
}

/**
 * The lock entry for one skill, or null. Entries are keyed by skill name and
 * describe a folder named `<key>` directly inside a `skills/` directory, which
 * is the only layout the CLI installs. A skill under the project root is looked
 * up in the project lock and nowhere else, so two unrelated skills that share a
 * name cannot borrow each other's source.
 */
export function lockEntryFor(row, locks) {
  const dir = row.realDir || row.dir;
  const key = basename(dir);
  const inProject = under(dir, locks.projectRoot);
  const table = inProject ? locks.project : locks.global;
  const entry = isRecord(table) && isRecord(table[key]) ? table[key] : null;
  if (!entry) return null;
  // The name alone is not enough: the folder must be where the CLI puts skills.
  return basename(dirname(dir)) === 'skills' ? entry : null;
}

/**
 * Whether a skill folder's lock entry comes from the project's own lock file
 * rather than the global one. A project lock can arrive with the project — it
 * is the project author's record, not the user's — and the core treats the
 * repository it names accordingly.
 * @param {object} row
 * @param {{projectRoot: string|null}} locks
 * @returns {boolean}
 */
export function lockFromProject(row, locks) {
  return under(row.realDir || row.dir, locks.projectRoot);
}

// ── 3. a git work tree ────────────────────────────────────────────────────

/** What is at a path: `file`, `directory`, `other` — or undefined when there is nothing. */
async function typeOf(fs, p) {
  if (typeof fs.stat !== 'function') return undefined;
  return (await fs.stat(await fs.resolve(p)))?.type;
}

/** The git directory a `.git` file or a `commondir` file names, relative to the folder that holds the file. */
async function namedDirectory(fs, file, relativeTo) {
  const text = await readText(fs, file);
  const named = typeof text === 'string' ? text.trim() : '';
  if (!named) return null;
  return isAbsolute(named) ? resolve(named) : resolve(relativeTo, named);
}

/**
 * Whether a folder is a git directory, by what git requires of one before it
 * will call a folder a repository: a head, an object store, and references. A
 * folder that is merely called `.git` — one a skill happens to live under — is
 * not one.
 */
async function isGitDirectory(fs, gitDir, commonDir) {
  const head = await readText(fs, join(gitDir, 'HEAD'));
  if (typeof head !== 'string' || !/^(?:ref:[ \t]*refs\/|[0-9a-f]{40}(?:[0-9a-f]{24})?$)/i.test(head.trim())) return false;
  if ((await typeOf(fs, join(commonDir, 'objects'))) !== 'directory') return false;
  return (await typeOf(fs, join(commonDir, 'refs'))) === 'directory' || (await typeOf(fs, join(commonDir, 'reftable'))) === 'directory';
}

/**
 * The repository that contains `dir`: the nearest `.git` above it, the way git
 * finds one — but by looking, not by asking.
 *
 * Asking means running git with that repository's own configuration in effect,
 * and a skill folder can arrive with a repository in it whose configuration
 * makes git run a program (`core.fsmonitor`, `filter.<name>.clean`). So the
 * repository is found from directory entries alone, and the first git command
 * that touches it already sees a view of it without that configuration.
 *
 * What git does when it is merely asked to read — honour `GIT_DIR`, stop at a
 * filesystem boundary — is not imitated: none of it can matter to a folder
 * that is only being looked at.
 *
 * @param {object} fs
 * @param {string} dir - a folder, as a physical path.
 * @returns {Promise<{gitDir: string, commonDir: string, workTree: string}|null>}
 */
export async function findRepository(fs, dir) {
  let workTree = dir;
  for (;;) {
    const dotGit = join(workTree, '.git');
    const type = await typeOf(fs, dotGit);
    // The usual shape: the repository is the folder that holds `.git`.
    if (type === 'directory') {
      return (await isGitDirectory(fs, dotGit, dotGit)) ? { gitDir: dotGit, commonDir: dotGit, workTree } : null;
    }
    // A `.git` file names the git directory of a linked work tree or a
    // submodule, which shares the rest with the repository it belongs to.
    if (type === 'file') {
      const text = await readText(fs, dotGit);
      const named = typeof text === 'string' ? text.match(/^\s*gitdir:[ \t]*(\S.*?)[ \t]*$/m) : null;
      if (!named) return null;
      const gitDir = isAbsolute(named[1]) ? resolve(named[1]) : resolve(workTree, named[1]);
      if ((await typeOf(fs, gitDir)) !== 'directory') return null;
      const commonDir = (await namedDirectory(fs, join(gitDir, 'commondir'), gitDir)) ?? gitDir;
      return (await isGitDirectory(fs, gitDir, commonDir)) ? { gitDir, commonDir, workTree } : null;
    }
    // Something else called `.git` is not a repository, and neither is anything above it.
    if (type === 'other') return null;
    const parent = dirname(workTree);
    if (parent === workTree) return null;
    workTree = parent;
  }
}

/** The URL of the repository's `origin`, read from the configuration files as text: a repository's configuration is not run to be read. */
async function originOf(fs, repo) {
  // Only a repository that splits its configuration keeps a part of it in the work tree's own git directory.
  const own = repo.gitDir === repo.commonDir ? null : await readText(fs, join(repo.gitDir, 'config.worktree'));
  return remoteUrl([await readText(fs, join(repo.commonDir, 'config')), own]);
}

/**
 * Describe the git repository that contains `dir`, or return null when there is
 * none worth comparing with.
 *
 * The boundary matters. A repository sitting at or above the home directory is
 * someone's dotfiles setup, not a skills checkout: every skill would suddenly
 * be "managed" by it and all go stale together. And a skill checked into the
 * project the user is working on is versioned with that project — reporting it
 * as "behind upstream" every time the project has unpushed work would be noise,
 * so it is reported as unmanaged, with the one fact that is useful: whether the
 * skill folder has local modifications.
 *
 * @param {object} shell - `{ run(argv, options) }`.
 * @param {object} fs
 * @param {string} dir - the skill folder.
 * @param {{home: string, projectRoot: string|null, memo: Map}} ctx
 * @returns {Promise<{top: string, remote: string|null, head: string|null, dirty: boolean, inProject: boolean, reason?: string}|null>}
 */
export async function gitWorkTree(shell, fs, dir, ctx) {
  // git starts from where the folder physically is; so does this.
  const physical = (await realpathOf(fs, dir)) ?? dir;
  // Every folder is asked for itself: skills are often one clone each, sitting
  // inside a folder that is itself a repository, and the innermost one wins.
  const repo = await findRepository(fs, physical);
  if (!repo) return null;
  const top = repo.workTree;
  // git prints physical paths; compare against the home directory's physical path.
  if (under(ctx.realHome ?? ctx.home, top)) return null;
  // The remote and the commit are facts about the repository, so they are asked
  // once per repository and shared by every skill it holds. Whether THIS skill's
  // folder has local modifications is a fact about the folder, so it is not.
  let base = ctx.memo.get(repo.commonDir);
  if (base === undefined) {
    const origin = await originOf(fs, repo);
    const head = await askGit(shell, ['rev-parse', 'HEAD'], repo);
    base = {
      remote: origin ? normalizeRepo(origin) : null,
      head: isSha(head.stdout) ? head.stdout.toLowerCase() : null,
      // Not a repository git could not read: one the platform would not let it read as it is.
      reason: head.refused ? 'the repository could not be read without its own configuration' : null,
    };
    ctx.memo.set(repo.commonDir, base);
  }
  let dirty = false;
  if (!base.reason) {
    try {
      const status = await shell.run(['git', 'status', '--porcelain', '--ignore-submodules=all', '--', physical], { repo, timeoutMs: GIT_TIMEOUT_MS, env: GIT_ENV });
      dirty = Boolean(status && status.exitCode === 0 && typeof status.stdout === 'string' && status.stdout.trim().length > 0);
    } catch {
      dirty = false;
    }
  }
  return {
    top,
    remote: base.remote,
    head: base.head,
    dirty,
    inProject: Boolean(ctx.projectRoot) && under(dir, ctx.projectRoot) && under(ctx.projectRoot, top),
    ...(base.reason ? { reason: base.reason } : {}),
  };
}

// ── 4. plugin registries ──────────────────────────────────────────────────
// Claude Code, ZCode and Codex each keep their own record of installed plugins,
// and none of them documents it. Every reader below treats those files as
// private state it is lucky to read: a changed shape, a missing field, an
// unknown version skips that one plugin — it never fails the scan.

/** The `@` that separates a plugin name from its marketplace is the LAST one: a scoped name brings its own. */
function splitPluginId(id) {
  const at = id.lastIndexOf('@');
  return at > 0 ? { name: id.slice(0, at), marketplace: id.slice(at + 1) } : null;
}

/** The manager that answers "how is this updated?" for each harness's plugins. */
const MANAGER_OF = { claude: 'claude-code', zcode: 'zcode', codex: 'codex' };

function spec(harness, path, plugin) {
  return { path, harness: [harness], scope: 'plugin', nested: true, allowHidden: false, plugin: { ...plugin, manager: MANAGER_OF[harness] ?? harness } };
}

/**
 * Every installed plugin that can carry skills, as root specs.
 * @param {object} fs
 * @param {{harness: string, claudeHome: string, codexHome: string, zcodeHome: string}} ctx
 * @returns {Promise<object[]>}
 */
export async function pluginRoots(fs, ctx) {
  if (ctx.harness === 'claude') return claudePlugins(fs, ctx);
  if (ctx.harness === 'zcode') return zcodePlugins(fs, ctx);
  if (ctx.harness === 'codex') return codexPlugins(fs, ctx);
  return [];
}

async function claudePlugins(fs, ctx) {
  const dir = join(ctx.claudeHome, 'plugins');
  const installed = await readJson(fs, join(dir, 'installed_plugins.json'));
  const knownRaw = await readJson(fs, join(dir, 'known_marketplaces.json'));
  // Observed as a map keyed by marketplace name; an array of records is accepted too.
  const known = {};
  if (isRecord(knownRaw)) {
    for (const [key, value] of Object.entries(knownRaw)) if (isRecord(value)) known[key] = value;
  } else if (Array.isArray(knownRaw)) {
    for (const value of knownRaw) if (isRecord(value)) known[str(value.name) ?? str(value.id) ?? ''] = value;
  }
  const plugins = isRecord(installed?.plugins) ? installed.plugins : {};
  const out = [];
  for (const [id, installs] of Object.entries(plugins)) {
    const parts = splitPluginId(id);
    if (!parts) continue;
    const market = isRecord(known[parts.marketplace]) ? known[parts.marketplace] : null;
    const marketDir = market ? str(market.installLocation) : null;
    // Which repository a plugin is installed from is only in the marketplace's
    // own catalog: a plugin may be the whole marketplace repository, or one
    // folder inside it, or a third repository altogether.
    const catalog = marketDir ? await readJson(fs, join(marketDir, '.claude-plugin', 'marketplace.json')) : null;
    const entry = Array.isArray(catalog?.plugins)
      ? catalog.plugins.find((p) => isRecord(p) && p.name === parts.name) : null;
    for (const inst of (Array.isArray(installs) ? installs : [installs])) {
      const installPath = str(inst?.installPath);
      if (!installPath) continue;
      const commit = str(inst.gitCommitSha);
      out.push(spec(ctx.harness, join(installPath, 'skills'), {
        harness: ctx.harness, id, name: parts.name, marketplace: parts.marketplace,
        version: str(inst.version), commit: isSha(commit) ? commit.toLowerCase() : null,
        installPath,
        marketplaceSource: market ? market.source : null,
        marketplaceDir: marketDir,
        source: isRecord(entry) ? entry.source : undefined,
      }));
    }
  }
  return out;
}

async function zcodePlugins(fs, ctx) {
  const dir = join(ctx.zcodeHome, 'cli', 'plugins');
  const installed = await readJson(fs, join(dir, 'installed_plugins.json'));
  if (!Array.isArray(installed?.plugins)) return [];
  const out = [];
  for (const inst of installed.plugins) {
    if (!isRecord(inst)) continue;
    const installPath = str(inst.installPath);
    const id = str(inst.id) ?? (str(inst.name) && str(inst.marketplace) ? str(inst.name) + '@' + str(inst.marketplace) : null);
    if (!installPath || !id) continue;
    const parts = splitPluginId(id);
    if (!parts) continue;
    // The local copy of the marketplace catalog is what ZCode itself updates
    // against, so its version is the honest "what is available right now".
    const catalog = await readJson(fs, join(dir, 'marketplaces', parts.marketplace, 'marketplace.json'));
    const entry = Array.isArray(catalog?.plugins)
      ? catalog.plugins.find((p) => isRecord(p) && p.name === parts.name) : null;
    const source = isRecord(inst.source) ? inst.source : null;
    const version = str(inst.version);
    out.push(spec(ctx.harness, join(installPath, 'skills'), {
      harness: ctx.harness, id, name: parts.name, marketplace: parts.marketplace,
      version, commit: null, installPath,
      sourceUrl: source ? str(source.url) : null,
      catalogEntry: entry ?? null,
    }));
  }
  return out;
}

async function codexPlugins(fs, ctx) {
  // Codex keeps one directory per installed version; the newest is the live one.
  const cache = join(ctx.codexHome, 'plugins', 'cache');
  const markets = await listDir(fs, cache);
  if (!markets) return [];
  const out = [];
  for (const market of markets) {
    if (typeof market.name !== 'string' || market.name.startsWith('.')) continue;
    const plugins = await listDir(fs, join(cache, market.name));
    if (!plugins) continue;
    for (const plugin of plugins) {
      if (typeof plugin.name !== 'string' || plugin.name.startsWith('.')) continue;
      const base = join(cache, market.name, plugin.name);
      const versions = await listDir(fs, base);
      // Only version-shaped names take part: whatever else sits there is not a
      // version, and must not be picked as the newest one.
      const names = (versions ?? []).map((v) => v.name).filter((n) => typeof n === 'string' && VERSION_DIR.test(n));
      names.sort(compareVersions);
      const version = names[names.length - 1];
      if (!version) continue;
      const installPath = join(base, version);
      out.push(spec(ctx.harness, join(installPath, 'skills'), {
        harness: ctx.harness, id: plugin.name + '@' + market.name, name: plugin.name, marketplace: market.name,
        version, commit: null, installPath,
      }));
    }
  }
  return out;
}

/** `owner/name` shorthand or a git URL, or null for a marketplace with no repository. */
function marketplaceRepo(source) {
  if (!isRecord(source)) return null;
  if (source.source === 'github' && typeof source.repo === 'string') return normalizeRepo(source.repo);
  if ((source.source === 'git' || source.source === 'url') && typeof source.url === 'string') return normalizeRepo(source.url);
  return null;
}

function subPath(p) {
  if (typeof p !== 'string') return null;
  const s = p.replace(/\/+$/, '');
  return s.length > 0 ? s : null;
}

/**
 * The commit the harness's own clone of a marketplace is at.
 *
 * That clone is the user's — the harness made it, from a marketplace the user
 * added — so git is run in it, which is not done for a repository a skill
 * folder arrived with (`gitWorkTree`).
 *
 * @returns {Promise<string|null>}
 */
async function cloneHead(shell, dir) {
  let res;
  try {
    res = await shell.run(['git', '-C', dir, 'rev-parse', 'HEAD'], { workdir: dir, timeoutMs: GIT_TIMEOUT_MS, env: GIT_ENV });
  } catch {
    return null;
  }
  if (!res || res.timedOut || res.exitCode !== 0) return null;
  return typeof res.stdout === 'string' ? res.stdout.trim() : null;
}

/**
 * `git diff --quiet A B -- path`: true when the path changed, false when it did
 * not, null when git could not tell.
 *
 * The repository here is the harness's own clone of a marketplace — the user's,
 * not a skill folder's — so git is run in it. The two commits compared are
 * still someone else's: no diff driver or textconv filter of theirs is given
 * the chance to run.
 */
async function pathChanged(shell, repo, from, to, path) {
  if (!isSha(from) || !isSha(to)) return null;
  let res;
  try {
    res = await shell.run(['git', '-C', repo, 'diff', '--quiet', '--no-ext-diff', '--no-textconv', from, to, '--', path], { workdir: repo, timeoutMs: GIT_TIMEOUT_MS, env: GIT_ENV });
  } catch {
    return null;
  }
  if (!res || res.timedOut || res.exitCode === null) return null;
  return res.exitCode === 0 ? false : (res.exitCode === 1 ? true : null);
}

/**
 * Is this plugin behind, and by what measure. Returns `status: null` when the
 * harness gives nothing to compare — the skill then stays `unmanaged`, with the
 * reason in `detail`.
 *
 * Claude Code records the commit a plugin was installed from, so the comparison
 * is by commit — with one refinement. For a plugin that is one folder of a
 * larger marketplace repository, "the repository moved" is not "this plugin
 * changed": that would flag every plugin of a busy marketplace on every commit.
 * The marketplace's local clone is a git repository too, so the installed
 * commit and the clone's HEAD are diffed for the plugin's folder alone. When
 * the clone is already at the remote head that answer is exact; when the remote
 * has moved past the clone, a change seen locally is still certain, and no
 * change is reported as `unknown` rather than guessed.
 *
 * ZCode publishes versioned archives and keeps a local marketplace catalog, so
 * the comparison is by version.
 *
 * @param {object} p - the plugin record attached to a root spec.
 * @param {{shell: object, remoteSha: Function}} tools
 * @returns {Promise<{status: string|null, detail: string|null, repo?: string|null, localSha?: string|null, remoteSha?: string|null}>}
 */
export async function pluginStaleness(p, tools) {
  if (p.harness === 'zcode') {
    if (!p.version) return { status: null, detail: 'installed without a version — check for updates in ZCode' };
    const latest = str(p.catalogEntry?.version);
    if (!latest) return { status: 'unknown', detail: 'not listed in the local marketplace catalog', repo: p.sourceUrl ?? null, localSha: null };
    const base = { repo: p.sourceUrl ?? null, localSha: null };
    if (latest === p.version) return { ...base, status: 'up_to_date', detail: 'matches the local marketplace catalog' };
    return { ...base, status: 'behind', detail: 'installed ' + p.version + ', marketplace has ' + latest };
  }

  if (p.harness === 'codex') {
    return { status: null, detail: 'ships with Codex and is updated together with it' };
  }

  // Claude Code.
  if (!p.commit) return { status: null, detail: 'installed without a recorded commit — check for updates with /plugin' };
  const source = p.source;
  let repo = marketplaceRepo(p.marketplaceSource);
  let sub = null;
  if (typeof source === 'string') {
    sub = subPath(source.replace(/^\.\//, ''));
  } else if (isRecord(source)) {
    if (source.source === 'git-subdir') {
      repo = normalizeRepo(source.url);
      sub = subPath(typeof source.path === 'string' ? source.path.replace(/^\.\//, '') : null);
    } else {
      repo = marketplaceRepo(source);
    }
  }
  const base = { repo, localSha: p.commit, remoteSha: null };
  if (!repo) return { ...base, status: 'unknown', detail: 'installed from a local marketplace — there is no upstream repository to compare with' };
  if (isRecord(source) && isSha(str(source.sha))) {
    return { ...base, status: 'up_to_date', detail: 'pinned to one commit by the marketplace' };
  }
  const remote = await tools.remoteSha(repo, 'HEAD');
  if (remote.error) return { ...base, status: 'unknown', detail: remote.error };
  base.remoteSha = remote.sha;
  if (!sub) {
    // The plugin is the whole repository: one commit comparison says everything.
    return remote.sha === p.commit
      ? { ...base, status: 'up_to_date', detail: null }
      : { ...base, status: 'behind', detail: null };
  }
  const local = p.marketplaceDir ? await cloneHead(tools.shell, p.marketplaceDir) : null;
  if (!local) {
    return { ...base, status: 'unknown', detail: 'cannot tell whether this plugin changed — the marketplace clone is not available' };
  }
  const changed = await pathChanged(tools.shell, p.marketplaceDir, p.commit, local, sub);
  if (changed === true) return { ...base, status: 'behind', detail: 'newer commits touch ' + sub };
  if (local.toLowerCase() === remote.sha) {
    return changed === false
      ? { ...base, status: 'up_to_date', detail: 'no change under ' + sub + ' since it was installed' }
      : { ...base, status: 'unknown', detail: 'cannot compare the installed commit with the marketplace clone' };
  }
  return { ...base, status: 'unknown', detail: 'the marketplace has commits that are not fetched locally yet — run /plugin update' };
}
