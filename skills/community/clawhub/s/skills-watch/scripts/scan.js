// Pure detection core — no Cordis context, no platform APIs.
//
// Everything skills-watch does is decided here: which folders to scan for each
// harness, how to read a SKILL.md, where a skill's provenance comes from, how a
// managed skill is compared with its upstream, and how a description is
// compressed. Callers inject `fs`, `shell` and `env`, which is what makes this
// testable without a runtime.
//
// This file lives inside the Agent Skill (skills/skills-watch/scripts) because
// that folder is the unit that gets copied around on its own — into
// ~/.agents/skills, a Claude Code plugin cache, ~/.codex/skills. The npm CLI,
// the DSH host and the tests all import it from here; nothing is duplicated.
//
// The shell takes an argv and never a string. Building a command line from a
// repository URL read out of a skill folder is how v0.18 let a crafted
// `.source.json` run `$(…)`; the core no longer knows what a command line is.

import { join, dirname } from 'node:path';
import { normalizeRepo, validRef, isSha, repoDisplay, str, hostRefusal } from './validate.js';
import {
  GIT_ENV, readText, realpathOf, readSourceJson, loadLocks, lockEntryFor, lockFromProject, gitWorkTree,
  pluginRoots, pluginStaleness,
} from './sources.js';

/** Environment key naming the Harness home, matching @deepseek-ai/dsh-home-paths. */
const DSH_HOME_ENV = 'DSH_HOME';
/** Environment key naming the agents home, matching @deepseek-ai/dsh-skill-filesystem. */
const DSH_AGENTS_HOME_ENV = 'DSH_AGENTS_HOME';
/** Environment key naming a bundled skill directory. */
const DSH_BUNDLED_SKILL_DIR_ENV = 'DSH_BUNDLED_SKILL_DIR';
/** Environment keys naming the per-harness home directories. */
const CLAUDE_CONFIG_DIR_ENV = 'CLAUDE_CONFIG_DIR';
const CODEX_HOME_ENV = 'CODEX_HOME';

/**
 * The harness presets, in the order `all` scans them.
 *
 * Each lists the folders that harness actually loads skills from — taken from
 * the harness's own documentation, or, for ZCode, from its loader — because a
 * preset that merely guesses a layout reports skills the harness never sees.
 * DSH comes first and is the default, so a DSH profile that sets nothing scans
 * exactly what it scanned before the other presets existed.
 */
export const TARGETS = ['dsh', 'claude', 'codex', 'zcode', 'agents'];

/** Expand a leading `~` against the given home directory. */
export function expandHome(p, home) {
  if (typeof p !== 'string' || p.length === 0) return p;
  if (p === '~') return home;
  if (p.startsWith('~/')) return join(home, p.slice(2));
  return p;
}

async function pathExists(fs, p) {
  try {
    const target = await fs.resolve(p);
    return (await fs.stat(target)) !== undefined;
  } catch {
    return false;
  }
}

/**
 * Walk up from `cwd` looking for a `.git` directory, the way the harnesses
 * delimit a project. Falling off the filesystem root returns the original `cwd`.
 *
 * @param {object} fs - the filesystem provider.
 * @param {string} cwd - starting directory.
 * @returns {Promise<string>} the project root.
 */
export async function findProjectRoot(fs, cwd) {
  let current = cwd;
  for (;;) {
    if (await pathExists(fs, join(current, '.git'))) return current;
    const parent = dirname(current);
    if (parent === current) return cwd;
    current = parent;
  }
}

function isSet(v) {
  return typeof v === 'string' && v.trim().length > 0;
}

/** Turn the `targets` config value into a list of known presets; unset means DSH only. */
export function resolveTargets(raw) {
  const asked = Array.isArray(raw) ? raw : (typeof raw === 'string' ? raw.split(',') : ['dsh']);
  const out = [];
  for (const item of asked) {
    const t = String(item).trim().toLowerCase();
    if (t === 'all') {
      for (const p of TARGETS) if (!out.includes(p)) out.push(p);
    } else if (TARGETS.includes(t) && !out.includes(t)) out.push(t);
    // An unknown preset has nothing to scan, so it is dropped rather than guessed at.
  }
  return out.length > 0 ? out : ['dsh'];
}

function dedupe(list) {
  const seen = new Set();
  const out = [];
  for (const p of list) {
    if (typeof p !== 'string' || p.length === 0) continue;
    if (seen.has(p)) continue;
    seen.add(p);
    out.push(p);
  }
  return out;
}

/** One folder can be read by several harnesses (`~/.agents/skills` is four presets' answer). Merge those into one root. */
function mergeSpecs(specs) {
  const byPath = new Map();
  for (const spec of specs) {
    if (typeof spec.path !== 'string' || spec.path.length === 0) continue;
    const hit = byPath.get(spec.path);
    if (hit === undefined) {
      byPath.set(spec.path, spec);
      continue;
    }
    for (const h of spec.harness) if (!hit.harness.includes(h)) hit.harness.push(h);
    // The richer description wins: a nested, plugin-backed root says more than a bare one.
    hit.nested = hit.nested || spec.nested;
    hit.allowHidden = hit.allowHidden || spec.allowHidden;
    if (!hit.plugin && spec.plugin) hit.plugin = spec.plugin;
    if (hit.scope === 'custom') hit.scope = spec.scope;
  }
  return Array.from(byPath.values());
}

/**
 * Resolve the skill roots to scan.
 *
 * Without `targets`, the defaults mirror @deepseek-ai/dsh-skill-filesystem's own
 * `roots()` so that this plugin looks where the Harness actually loads skills
 * from, instead of at a layout that only happens to exist on one machine:
 *
 *   <projectRoot>/.dsh/skills       project
 *   <projectRoot>/.agents/skills    project
 *   <DSH_HOME>/skills               user
 *   <DSH_AGENTS_HOME>/skills        user
 *   $DSH_BUNDLED_SKILL_DIR          bundled
 *
 * `<projectRoot>` is discovered from `cwd` the same way the provider does it.
 * Two things it deliberately does NOT include: `customSkillDirs` (declared per
 * agent preset, which a profile-level plugin cannot see) and `~/.claude/skills`
 * (Claude Code's folder — the Harness does not load from it). Both can be added
 * through `extraRoots`, or `~/.claude/skills` by naming the `claude` preset.
 *
 * With `targets`, each named preset contributes its own project, user and
 * plugin folders in turn; `all` names every preset. Project folders come before
 * user folders inside each preset, and a folder named by several presets is
 * scanned once and reported as read by all of them.
 *
 * @param {object} deps
 * @param {object} deps.fs - filesystem provider.
 * @param {Record<string, string|undefined>} [deps.env] - environment to read.
 * @param {string} [deps.cwd] - directory used for project-root discovery.
 * @param {object} [deps.config] - `targets` / `roots` / `extraRoots` / `home` / …
 * @returns {Promise<{roots: string[], specs: object[], source: string, home: string, projectRoot: string|null, agentsHome: string, targets: string[]}>}
 */
export async function resolveRoots(deps) {
  const fs = deps.fs;
  const env = deps.env ?? {};
  const config = deps.config ?? {};

  const home = config.home ?? env.HOME ?? '/';
  const expand = (p) => expandHome(p, home);
  const targets = resolveTargets(config.targets);
  const wantPlugins = config.plugins !== false;

  // An explicit list is taken verbatim; nothing is inferred.
  if (Array.isArray(config.roots) && config.roots.length > 0) {
    const extra = (config.extraRoots ?? []).map(expand);
    const roots = dedupe([...config.roots.map(expand), ...extra]);
    const custom = { harness: ['custom'], scope: 'custom', plugin: null, nested: Boolean(config.nested), allowHidden: false };
    return {
      roots,
      specs: roots.map((path) => ({ path, ...custom })),
      source: 'config',
      home,
      projectRoot: config.project ?? null,
      agentsHome: expand(config.agentsHome ?? env[DSH_AGENTS_HOME_ENV] ?? join(home, '.agents')),
      targets,
    };
  }

  const dshHome = expand(
    config.dshHome
    ?? (isSet(env[DSH_HOME_ENV]) ? env[DSH_HOME_ENV] : join(home, '.dsh')),
  );
  const agentsHome = expand(config.agentsHome ?? env[DSH_AGENTS_HOME_ENV] ?? join(home, '.agents'));
  const bundled = config.bundledSkillDir ?? env[DSH_BUNDLED_SKILL_DIR_ENV];
  const claudeHome = expand(config.claudeHome ?? (isSet(env[CLAUDE_CONFIG_DIR_ENV]) ? env[CLAUDE_CONFIG_DIR_ENV] : join(home, '.claude')));
  const codexHome = expand(config.codexHome ?? (isSet(env[CODEX_HOME_ENV]) ? env[CODEX_HOME_ENV] : join(home, '.codex')));
  const zcodeHome = expand(config.zcodeHome ?? join(home, '.zcode'));

  const specs = [];
  const add = (path, harness, scope, extra = {}) => {
    specs.push({ path, harness: [harness], scope, plugin: null, nested: false, allowHidden: false, ...extra });
  };
  const plugins = (harness) => (wantPlugins
    ? pluginRoots(fs, { harness, home, claudeHome, codexHome, zcodeHome })
    : []);

  const cwd = config.project ?? deps.cwd;
  let projectRoot = null;
  if (cwd) projectRoot = await findProjectRoot(fs, cwd);
  const project = projectRoot
    ? (harness, rel, extra) => {
      // Claude Code and Codex read a project folder from the working directory
      // all the way up to the repository root, so a sub-folder gets its own row.
      if (cwd && cwd !== projectRoot) add(join(cwd, rel), harness, 'project', extra);
      add(join(projectRoot, rel), harness, 'project', extra);
    }
    : () => {};

  for (const t of targets) {
    if (t === 'dsh') {
      project(t, '.dsh/skills');
      project(t, '.agents/skills');
      add(join(dshHome, 'skills'), t, 'user');
      add(join(agentsHome, 'skills'), t, 'user');
      if (isSet(bundled)) add(expand(bundled), t, 'bundled');
    } else if (t === 'claude') {
      // `~/.claude/skills/<name>/`, and `<namespace>/<name>/` for store-installed skills.
      project(t, '.claude/skills', { nested: true });
      add(join(claudeHome, 'skills'), t, 'user', { nested: true });
      specs.push(...await plugins(t));
    } else if (t === 'codex') {
      project(t, '.agents/skills');
      add(join(agentsHome, 'skills'), t, 'user');
      // `$CODEX_HOME/skills` is where skill-installer puts skills and where the
      // bundled ones live, in a hidden `.system` namespace.
      add(join(codexHome, 'skills'), t, 'user', { nested: true, allowHidden: true });
      add('/etc/codex/skills', t, 'system');
      specs.push(...await plugins(t));
    } else if (t === 'zcode') {
      add(join(zcodeHome, 'skills'), t, 'user');
      specs.push(...await plugins(t));
    } else if (t === 'agents') {
      project(t, '.agents/skills');
      add(join(agentsHome, 'skills'), t, 'user');
    }
  }

  for (const d of config.customSkillDirs ?? []) add(expand(d), 'custom', 'custom');
  for (const d of config.extraRoots ?? []) add(expand(d), 'custom', 'custom');

  const merged = mergeSpecs(specs);
  return { roots: merged.map((s) => s.path), specs: merged, source: 'default', home, projectRoot, agentsHome, targets };
}

/**
 * Trigger-phrase markers. A SKILL.md description is normally a purpose sentence
 * followed by a long list of phrases that should invoke the skill; the panel
 * shows only the purpose, so everything from the first marker onward is dropped.
 */
const CUT_MARKERS = [
  'Use this skill when', 'Use this skill for', 'Use when the user',
  'Use instead of', 'Also use when', 'Triggers on', 'Trigger on',
  'Use when', 'Use for', 'Use it when', 'Use if the user',
  '当用户说', '当用户提到', '当用户询问', '当用户要求', '当用户上传',
  '触发场景', '触发条件', '适用场景', '使用场景',
  '注意：', 'NOTE:',
];

/** YAML block-scalar indicators. */
const BLOCK_MARKERS = ['|', '>', '|-', '>-', '|+', '>+'];

const CACHE_TTL_MS = 24 * 60 * 60 * 1000;
/** A failure is usually the network, and the network comes back: do not sit on it for a day. */
const ERROR_TTL_MS = 5 * 60 * 1000;
const MAX_SUMMARY = 100;
const STALE_NEVER = null;
const CONCURRENCY = 6;

/** What answers "how do I update this?" for each kind of provenance. */
export const MANAGERS = Object.freeze({
  'skills-watch': { label: 'skills-watch', update: 're-sync the skill and rewrite the commit in its .source.json (local_sha)' },
  skills: { label: 'skills CLI', update: 'npx skills update' },
  git: { label: 'git', update: 'git pull in the repository that holds the skill' },
  'claude-code': { label: 'Claude Code plugin', update: '/plugin update' },
  zcode: { label: 'ZCode plugin', update: 'update the plugin in ZCode' },
  codex: { label: 'Codex plugin', update: 'Codex updates it' },
});

function collapse(s) {
  return String(s).replace(/\s+/g, ' ').trim();
}

function unquote(v) {
  if (v.length > 1 && v.startsWith('"') && v.endsWith('"')) return v.slice(1, -1);
  if (v.length > 1 && v.startsWith("'") && v.endsWith("'")) return v.slice(1, -1);
  return v;
}

function isCJK(ch) {
  const c = ch.codePointAt(0);
  return (c >= 0x3000 && c <= 0x9fff) || (c >= 0xf900 && c <= 0xfaff) || (c >= 0xff00 && c <= 0xffef);
}

/**
 * Reduce a description to its purpose sentence.
 * @param {string|null} desc - raw frontmatter description.
 * @param {number} max - character cap.
 * @returns {string|null} the compressed one-liner.
 */
export function summarize(desc, max = MAX_SUMMARY) {
  if (!desc) return null;
  let s = collapse(desc);
  if (s.length === 0) return null;

  let cut = s.length;
  for (const m of CUT_MARKERS) {
    const idx = s.indexOf(m);
    if (idx > 8 && idx < cut) cut = idx;
  }
  s = s.slice(0, cut).trim();
  if (s.length === 0) s = collapse(desc);

  const cjk = s.match(/^[\s\S]*?[。！？；]/);
  if (cjk && cjk[0].length >= 12) s = cjk[0];
  else {
    const latin = s.match(/^[\s\S]*?[.!?;](?=\s|$)/);
    if (latin && latin[0].length >= 12) s = latin[0];
  }
  s = s.trim();

  if (s.length > max) {
    let head = s.slice(0, max);
    const last = head.charAt(head.length - 1);
    if (!isCJK(last)) {
      const sp = head.lastIndexOf(' ');
      if (sp > max - 20) head = head.slice(0, sp);
    }
    s = head.replace(/[,;:\s]+$/, '') + '\u2026';
  }
  return s.replace(/[.。]\u2026$/, '\u2026');
}

/**
 * Parse the two frontmatter shapes that actually appear in SKILL.md files:
 * a block scalar (`description: |` plus indented body) and one level of nesting
 * (`metadata:` then indented keys). This is deliberately not a YAML parser.
 * @param {string} text - the SKILL.md contents.
 * @returns {Record<string, unknown>} parsed keys.
 */
export function parseFrontmatter(text) {
  const m = text.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!m) return {};
  const lines = m[1].split(/\r?\n/);
  const out = {};
  let i = 0;
  while (i < lines.length) {
    const kv = lines[i].match(/^([A-Za-z0-9_-]+):\s*(.*)$/);
    if (!kv) { i += 1; continue; }
    const key = kv[1];
    const val = kv[2].trim();

    if (BLOCK_MARKERS.includes(val)) {
      const buf = [];
      i += 1;
      while (i < lines.length) {
        const l = lines[i];
        if (l.trim() === '') { buf.push(''); i += 1; continue; }
        if (/^[ \t]/.test(l)) { buf.push(l.replace(/^[ \t]{2}/, '')); i += 1; continue; }
        break;
      }
      out[key] = collapse(buf.join(' '));
      continue;
    }

    if (val === '') {
      const sub = {};
      let j = i + 1;
      while (j < lines.length) {
        const l = lines[j];
        if (l.trim() === '') { j += 1; continue; }
        const sm = l.match(/^[ \t]+([A-Za-z0-9_-]+):\s*(.*)$/);
        if (!sm) break;
        sub[sm[1]] = unquote(sm[2].trim());
        j += 1;
      }
      if (Object.keys(sub).length > 0) { out[key] = sub; i = j; continue; }
      out[key] = '';
      i += 1;
      continue;
    }

    out[key] = unquote(val);
    i += 1;
  }
  return out;
}

function pickVersion(fm) {
  if (fm && typeof fm.version === 'string' && fm.version.length > 0) return fm.version;
  if (fm && fm.metadata && typeof fm.metadata.version === 'string' && fm.metadata.version.length > 0) return fm.metadata.version;
  return null;
}

function displayPath(p, home) {
  if (p.startsWith(home + '/')) return '~/' + p.slice(home.length + 1);
  return p;
}

function shortPath(p, home, project) {
  if (project && p.startsWith(project + '/')) return 'personal/' + p.slice(project.length + 1);
  if (p.startsWith(home + '/')) return '~/' + p.slice(home.length + 1);
  return p.split('/').filter(Boolean).slice(-2).join('/');
}

/** Run `fn` over `items` with at most `limit` in flight, keeping the input order. */
async function mapLimit(items, limit, fn) {
  const out = new Array(items.length);
  let next = 0;
  async function worker() {
    while (next < items.length) {
      const index = next;
      next += 1;
      out[index] = await fn(items[index], index);
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return out;
}

/**
 * Build a scanner bound to one filesystem, one shell and one configuration.
 *
 * @param {object} deps
 * @param {{resolve: Function, listDir: Function, readText: Function, stat?: Function, realpath?: Function}} deps.fs
 * @param {{run: Function}} deps.shell - `run(argv, { workdir, timeoutMs, env })`; never a command string.
 * @param {object} [deps.config] - among others `allowHosts`: hosts a record
 *   inside the scanned tree may name beyond the public forges (`*` for any).
 * @param {{get: Function, set: Function}} [deps.cache] - persistent store for upstream SHAs.
 * @param {boolean} [deps.offline] - answer from the cache only; never touch the network.
 * @param {boolean} [deps.refresh] - ignore cached upstream SHAs that are still fresh.
 * @returns {{ poll: (request?: object) => Promise<object> }}
 */
export function createScanner(deps) {
  const fs = deps.fs;
  const shell = deps.shell;
  const cfg = deps.config ?? {};

  // `process` exists in the Host (Node) context; the guards keep this module
  // importable anywhere else.
  const env = deps.env ?? ((typeof process !== 'undefined' && process.env) ? process.env : {});
  const cwd = deps.cwd ?? ((typeof process !== 'undefined' && process.cwd) ? process.cwd() : undefined);
  const offline = Boolean(deps.offline);
  const refresh = Boolean(deps.refresh);
  const cache = deps.cache;

  const cacheTtlMs = cfg.cacheTtlMs ?? CACHE_TTL_MS;
  const maxSummary = cfg.maxSummary ?? MAX_SUMMARY;
  // Hosts beyond the public forges that a record inside the scanned tree may
  // name; `*` allows any. The user's own records are never held to it.
  const allowedHosts = cfg.allowHosts;

  // Root discovery is async (it probes upward for `.git` and reads the plugin
  // registries) and depends on the session's cwd, so results are cached per
  // effective cwd: successive polls from the same workspace reuse one
  // resolution, and switching workspace re-resolves.
  const layoutCache = new Map();
  async function layout(cwdOverride) {
    const explicitRoots = Array.isArray(cfg.roots) && cfg.roots.length > 0;
    const effective = cfg.project ?? cwdOverride ?? cwd;
    const key = explicitRoots ? '\u0000explicit' : String(effective ?? '');
    let hit = layoutCache.get(key);
    if (hit === undefined) {
      hit = await resolveRoots({ fs, env, cwd: effective, config: cfg });
      layoutCache.set(key, hit);
    }
    return hit;
  }

  // Upstream SHAs are worth remembering across runs: a CLI that re-queries every
  // repository on every call is slow and useless offline. The in-memory layer
  // is what a long-lived host uses; `cache`, when given, is what a short-lived
  // process reads first and writes back to.
  const memory = new Map();
  async function cacheGet(key) {
    const local = memory.get(key);
    if (local !== undefined) return local;
    if (!cache || typeof cache.get !== 'function') return undefined;
    try {
      const entry = await cache.get(key);
      if (entry && typeof entry === 'object' && Number.isFinite(entry.at)) {
        memory.set(key, entry);
        return entry;
      }
    } catch {
      // An unreadable cache costs a network round trip, nothing more.
    }
    return undefined;
  }
  async function cacheSet(key, entry) {
    memory.set(key, entry);
    if (!cache || typeof cache.set !== 'function') return;
    try { await cache.set(key, entry); } catch { /* same as above */ }
  }

  async function run(argv, timeoutMs, workdir) {
    try {
      const res = await shell.run(argv, { workdir, timeoutMs: timeoutMs ?? 12000, env: GIT_ENV });
      return {
        exitCode: res.exitCode,
        stdout: res.stdout && typeof res.stdout.text === 'string' ? res.stdout.text
          : (typeof res.stdout === 'string' ? res.stdout : ''),
        stderr: res.stderr && typeof res.stderr.text === 'string' ? res.stderr.text
          : (typeof res.stderr === 'string' ? res.stderr : ''),
        timedOut: Boolean(res.timedOut),
      };
    } catch (err) {
      return { exitCode: null, stdout: '', stderr: (err && err.message) ? String(err.message) : String(err), timedOut: false };
    }
  }

  /**
   * Object SHA for a ref, via `git ls-remote` — the object SHA, never the ref
   * string, so a renamed branch or tag cannot cause a false verdict.
   *
   * This is the one place a request leaves the machine, so it is also where the
   * line is held. A record that is not the user's own — `trusted` is false,
   * which is the default — may only name a host the user allows; anything else
   * is refused here, before the cache is read, let alone a request made.
   *
   * @param {unknown} repo - as recorded, unvalidated.
   * @param {unknown} ref
   * @param {string} what - names the record, for the error message.
   * @param {boolean} [trusted] - whether the record naming the repository is the user's own.
   * @returns {Promise<{sha: string|null, error: string|null}>}
   */
  async function remoteSha(repo, ref, what = 'the provenance record', trusted = false) {
    const url = normalizeRepo(repo);
    if (!url) return { sha: null, error: 'invalid repo in ' + what };
    const refGiven = typeof ref === 'string' && ref.length > 0;
    // A ref is never quietly replaced by HEAD: a wrong one should be visible.
    if (refGiven && !validRef(ref)) return { sha: null, error: 'invalid ref in ' + what };
    if (!trusted) {
      const refused = hostRefusal(url, allowedHosts);
      if (refused) return { sha: null, error: refused };
    }
    const wantRef = refGiven ? ref : 'HEAD';
    const key = url + '#' + wantRef;

    const hit = await cacheGet(key);
    if (hit && !refresh) {
      const ttl = hit.error ? ERROR_TTL_MS : cacheTtlMs;
      if (offline || Date.now() - hit.at < ttl) return { sha: hit.sha, error: hit.error, cached: true };
    }
    if (offline) return { sha: null, error: 'offline — no cached upstream SHA for ' + url, cached: false };

    const res = await run(['git', 'ls-remote', url, wantRef], 15000);
    let entry;
    if (res.timedOut) {
      entry = { sha: null, error: 'git ls-remote timed out' };
    } else if (res.exitCode === null) {
      entry = { sha: null, error: 'git could not be run: ' + res.stderr.slice(0, 140) };
    } else if (res.exitCode !== 0) {
      const reason = res.stderr.split('\n').map((l) => l.trim()).filter(Boolean).slice(-1)[0] || ('exit ' + res.exitCode);
      entry = { sha: null, error: 'git ls-remote failed: ' + reason.slice(0, 140) };
    } else {
      const line = res.stdout.split('\n').map((l) => l.trim()).filter(Boolean)[0];
      if (!line) entry = { sha: null, error: 'ref not found: ' + wantRef };
      else {
        const sha = line.split(/\s+/)[0];
        entry = isSha(sha)
          ? { sha: sha.toLowerCase(), error: null }
          : { sha: null, error: 'unparseable ls-remote output' };
      }
    }
    await cacheSet(key, { at: Date.now(), sha: entry.sha, error: entry.error });
    return { ...entry, cached: false };
  }

  // ── phase 1: the filesystem ─────────────────────────────────────────────

  async function scanSkill(spec, dirPath, name, realRoot, home) {
    const mdPath = dirPath + '/SKILL.md';
    const text = await readText(fs, mdPath);
    if (text === null) return null;

    const fm = parseFrontmatter(text);
    const description = typeof fm.description === 'string' && fm.description.length > 0
      ? collapse(fm.description).slice(0, 600)
      : null;
    const realDir = await realpathOf(fs, dirPath);

    return {
      name: typeof fm.name === 'string' && fm.name.length > 0 ? fm.name : name,
      version: pickVersion(fm),
      description,
      summary: summarize(description, maxSummary),
      path: mdPath,
      dir: dirPath,
      realDir,
      // Whether THIS entry is a link: compare against the parent's real folder,
      // not against the logical path — on macOS every path under /tmp already
      // differs from its real path.
      link: realDir === null || realRoot === null ? null : realDir !== join(realRoot, name),
      root: spec.path,
      rootDisplay: displayPath(spec.path, home),
      harness: spec.harness.slice(),
      scope: spec.scope,
      origin: spec.plugin ? 'plugin' : 'skill',
      plugin: spec.plugin ? spec.plugin.id : null,
      pluginVersion: spec.plugin && spec.plugin.version ? spec.plugin.version : null,
      manager: null,
      repo: null,
      repoDisplay: null,
      ref: null,
      localSha: null,
      syncedAt: null,
      remoteSha: null,
      status: 'unmanaged',
      detail: null,
      dirty: null,
    };
  }

  /** A folder without a SKILL.md may hold namespaced ones (`@store/skill`, `.system/skill`). */
  async function scanNested(spec, dirPath, home) {
    let entries;
    try {
      entries = await fs.listDir(await fs.resolve(dirPath));
    } catch {
      return [];
    }
    if (!Array.isArray(entries)) return [];
    // A link is judged against the folder it sits in, which for these is `dirPath`.
    const realParent = await realpathOf(fs, dirPath);
    const rows = [];
    for (const e of entries) {
      const nm = e && typeof e.name === 'string' ? e.name : null;
      if (!nm || nm === 'node_modules' || nm.startsWith('.')) continue;
      if (e.type === 'file') continue;
      const row = await scanSkill(spec, dirPath + '/' + nm, nm, realParent, home);
      if (row) rows.push(row);
    }
    return rows;
  }

  async function scanRoot(spec, home) {
    const root = spec.path;
    let dir;
    try {
      dir = await fs.resolve(root);
    } catch {
      return { status: 'absent', rows: [] };
    }
    let entries;
    try {
      entries = await fs.listDir(dir);
    } catch {
      // The real adapter resolves a path WITHOUT requiring it to exist — it
      // returns a target for a directory that was never created — so a failing
      // listDir covers both "never created" and a genuine read failure.
      // stat() is what separates them: its contract is
      // `(target) => Promise<FsInfo | undefined>`, and undefined means absent.
      // Reporting a missing root as `unreadable` claims an I/O problem that
      // never happened, which is how the panel showed `.agents/skills` in a
      // checkout that has no such directory.
      let missing = false;
      if (typeof fs.stat === 'function') {
        try {
          missing = (await fs.stat(dir)) === undefined;
        } catch {
          missing = false;
        }
      }
      return { status: missing ? 'absent' : 'unreadable', rows: [] };
    }
    if (!Array.isArray(entries)) return { status: 'unreadable', rows: [] };

    const realRoot = await realpathOf(fs, root);
    const rows = [];
    for (const e of entries) {
      const nm = e && typeof e.name === 'string' ? e.name : null;
      if (!nm || nm === 'node_modules') continue;
      if (nm.startsWith('.') && !(spec.allowHidden && spec.nested)) continue;
      // Only a plain file is skipped on sight. A symlinked folder can be listed
      // as `other`; what it is called matters less than whether a SKILL.md is in it.
      if (e.type === 'file') continue;
      const dirPath = root + '/' + nm;
      const row = await scanSkill(spec, dirPath, nm, realRoot, home);
      if (row) rows.push(row);
      else if (spec.nested) rows.push(...await scanNested(spec, dirPath, home));
    }
    return { status: 'ok', rows };
  }

  // ── phase 2: provenance ─────────────────────────────────────────────────
  // No network here: this only reads the records that are already on disk.
  //
  // Every `ask` says whether its record is the user's own (`trusted`). A record
  // found inside the scanned tree is not: `fromSourceJson` and a lock entry that
  // came with the project are written by the skill's or the project's author.
  // The flag travels with the ask to `remoteSha`, the one place a request is
  // made, which holds such a record to the hosts the user allows.

  // A refused repository never enters the result. The record is read out of the
  // skill folder, and the result is shown to a user; a value that failed
  // validation has no business travelling further as text.
  function fromSourceJson(row, record) {
    row.manager = 'skills-watch';
    const repo = str(record.repo);
    const ref = str(record.ref);
    row.repo = normalizeRepo(repo) ? repo : null;
    row.ref = (validRef(ref) && ref.length > 0) ? ref : null;
    row.localSha = str(record.local_sha);
    row.syncedAt = str(record.synced_at);
    if (!repo || !row.localSha) {
      row.status = 'unknown';
      row.detail = '.source.json is missing repo or local_sha';
      return null;
    }
    if (!row.repo || (ref && !row.ref)) {
      row.status = 'unknown';
      row.detail = 'invalid ' + (row.repo ? 'ref' : 'repo') + ' in .source.json';
      return null;
    }
    return { repo: row.repo, ref: row.ref ?? 'HEAD', what: '.source.json', trusted: false };
  }

  function fromLock(row, entry, fromProject) {
    row.manager = 'skills';
    const source = str(entry.sourceUrl) ?? str(entry.source);
    row.repo = normalizeRepo(source) ? source : null;
    row.ref = 'HEAD';
    row.localSha = isSha(str(entry.commit)) ? str(entry.commit).toLowerCase() : null;
    row.syncedAt = str(entry.updatedAt) ?? str(entry.installedAt);
    if (!row.repo) {
      row.status = 'unknown';
      row.detail = 'the skills lock entry has no usable source repository';
      return null;
    }
    if (!row.localSha) {
      // Lock entries written before the CLI recorded commits cannot be compared.
      row.status = 'unknown';
      row.detail = 'the skills lock entry records no commit — reinstall it with `npx skills add` to pin one';
      return null;
    }
    return { repo: row.repo, ref: 'HEAD', what: 'the skills lock entry', trusted: !fromProject };
  }

  function fromGit(row, tree) {
    row.manager = 'git';
    // The repository was found, but git could not be let read it as it is.
    if (tree.reason) {
      row.status = 'unknown';
      row.detail = tree.reason;
      return null;
    }
    row.repo = tree.remote;
    row.ref = 'HEAD';
    row.localSha = tree.head;
    row.dirty = tree.dirty;
    if (!tree.remote) {
      row.status = 'unknown';
      row.detail = 'the repository holding this skill has no URL remote';
      return null;
    }
    if (!tree.head) {
      row.status = 'unknown';
      row.detail = 'the repository holding this skill has no commits';
      return null;
    }
    return { repo: tree.remote, ref: 'HEAD', what: 'the git remote', trusted: true };
  }

  async function provenanceOf(row, ctx) {
    if (row.origin === 'plugin') return { kind: 'plugin' };
    const source = await readSourceJson(fs, row.dir);
    if (source.state === 'malformed') {
      // A broken record is still a record: nothing further is guessed about it.
      row.detail = '.source.json is not valid JSON';
      return { kind: 'none' };
    }
    if (source.state === 'ok') return { kind: 'source', record: source.record };
    const entry = lockEntryFor(row, ctx.locks);
    // Which lock file the entry came from decides who wrote it, so it travels
    // with the entry.
    if (entry) return { kind: 'lock', entry, fromProject: lockFromProject(row, ctx.locks) };
    if (!ctx.probeGit) return { kind: 'none' };
    const tree = await gitWorkTree(shell, fs, row.dir, ctx);
    if (!tree) return { kind: 'none' };
    if (tree.inProject) {
      row.dirty = tree.dirty;
      row.detail = 'versioned with this repository' + (tree.remote ? ' (' + repoDisplay(tree.remote) + ')' : '')
        + (tree.reason ? ' — ' + tree.reason : '');
      return { kind: 'none' };
    }
    return { kind: 'git', tree };
  }

  // ── phase 3: upstream ───────────────────────────────────────────────────

  async function classify(row, verdicts, ctx) {
    const kind = row.provenance.kind;
    let ask = null;
    if (kind === 'source') ask = fromSourceJson(row, row.provenance.record);
    else if (kind === 'lock') ask = fromLock(row, row.provenance.entry, row.provenance.fromProject);
    else if (kind === 'git') ask = fromGit(row, row.provenance.tree);
    else if (kind === 'plugin') {
      const p = ctx.plugins.get(row.plugin);
      row.manager = p ? (p.manager ?? p.harness) : null;
      if (!p) { row.detail = 'plugin record is unavailable'; return; }
      let v = verdicts.get(p.id);
      if (v === undefined) {
        // A plugin registry is the user's own record: the host it names is theirs to choose.
        v = await pluginStaleness(p, { shell, remoteSha: (repo, ref) => remoteSha(repo, ref, 'the plugin registry', true) });
        verdicts.set(p.id, v);
      }
      row.repo = v.repo ?? null;
      row.repoDisplay = repoDisplay(normalizeRepo(row.repo));
      row.localSha = v.localSha ?? null;
      row.remoteSha = v.remoteSha ?? null;
      row.status = v.status ?? 'unmanaged';
      row.detail = v.detail ?? null;
      return;
    }
    row.repoDisplay = repoDisplay(normalizeRepo(row.repo));
    if (!ask) return;

    // The record says whether it is the user's own; `remoteSha` holds a record
    // that is not to the hosts the user allows.
    const remote = await remoteSha(ask.repo, ask.ref, ask.what, ask.trusted);
    if (remote.error) {
      row.status = 'unknown';
      row.detail = remote.error;
      return;
    }
    row.remoteSha = remote.sha;
    row.status = remote.sha === String(row.localSha).toLowerCase() ? 'up_to_date' : 'behind';
  }

  /**
   * Scan every root and classify each skill.
   * @param {{cwd?: string}} [request]
   * @returns {Promise<{skills: object[], roots: object[], projectRoot: string|null, summary: object, note: string|null, polledAt: string, targets: string[]}>}
   */
  async function poll(request) {
    // `cwd` comes from the client's current session, so project roots follow the
    // workspace the user is actually in. Absent, the process cwd is used.
    const cwdOverride = (request && typeof request.cwd === 'string' && request.cwd.length > 0)
      ? request.cwd
      : undefined;
    const layoutInfo = await layout(cwdOverride);
    const { specs, home, projectRoot } = layoutInfo;

    const perRoot = [];
    const seen = new Map();
    for (const spec of specs) {
      const r = await scanRoot(spec, home);
      let counted = 0;
      for (const row of r.rows) {
        const first = seen.get(row.name);
        if (first) {
          // The earlier root wins, as it does in every harness. When both paths
          // end in the same folder — one is a link to the other — that is not a
          // second copy but one skill that more harnesses can see.
          if (first.realDir && row.realDir && first.realDir === row.realDir) {
            for (const h of row.harness) if (!first.harness.includes(h)) first.harness.push(h);
          }
          continue;
        }
        seen.set(row.name, row);
        counted += 1;
      }
      perRoot.push({
        root: spec.path,
        display: displayPath(spec.path, home),
        short: spec.plugin ? spec.plugin.id : shortPath(spec.path, home, projectRoot),
        status: r.status,
        found: r.rows.length,
        counted,
        harness: spec.harness.slice(),
        scope: spec.scope,
        plugin: spec.plugin ? spec.plugin.id : null,
      });
    }

    const skills = Array.from(seen.values());

    const ctx = {
      home,
      realHome: await realpathOf(fs, home) ?? home,
      projectRoot,
      probeGit: cfg.probeGit !== false,
      locks: await loadLocks(fs, { agentsHome: layoutInfo.agentsHome, projectRoot }),
      memo: new Map(),
      plugins: new Map(specs.filter((s) => s.plugin).map((s) => [s.plugin.id, s.plugin])),
    };
    await mapLimit(skills, 4, async (row) => { row.provenance = await provenanceOf(row, ctx); });

    const verdicts = new Map();
    await mapLimit(skills, CONCURRENCY, async (row) => { await classify(row, verdicts, ctx); });
    for (const row of skills) delete row.provenance;

    const rank = { behind: 0, unknown: 1, up_to_date: 2, unmanaged: 3 };
    skills.sort((a, b) => (rank[a.status] - rank[b.status]) || a.name.localeCompare(b.name));

    const managed = skills.filter((s) => s.status !== 'unmanaged').length;
    return {
      skills,
      roots: perRoot,
      projectRoot: projectRoot ?? null,
      targets: layoutInfo.targets.slice(),
      summary: {
        total: skills.length,
        managed,
        unmanaged: skills.length - managed,
        behind: skills.filter((s) => s.status === 'behind').length,
        upToDate: skills.filter((s) => s.status === 'up_to_date').length,
        unknown: skills.filter((s) => s.status === 'unknown').length,
        plugins: ctx.plugins.size,
        fromPlugins: skills.filter((s) => s.origin === 'plugin').length,
      },
      note: managed === 0
        ? 'No managed skills yet. A skill becomes managed when skills-watch can tell where it came from: a .source.json beside its SKILL.md, a `skills` CLI lock entry, a git repository with a URL remote, or a plugin registry.'
        : null,
      polledAt: new Date().toISOString(),
    };
  }

  return { poll };
}

export const __internals = { CUT_MARKERS, BLOCK_MARKERS, normalizeRepo, collapse, displayPath, shortPath, STALE_NEVER };
