// Shared helpers: where things live, which project we are in, safe file writes.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';

export const DEFAULTS = {
  paused: false,        // true: record nothing and show nothing, everywhere
  briefChars: 3500,     // upper limit for the text added when a session starts
  nudge: true,          // point at an old record when a prompt clearly touches it
  keepDays: 0,          // delete session records older than this; 0 keeps them
  searchAllProjects: false, // let the agent (not just you) search other projects
  ignore: [],           // extra path patterns that are never recorded
};

export const home = () => path.resolve(process.env.HINDCRAFT_HOME || path.join(os.homedir(), '.hindcraft'));
export const sha = (s) => crypto.createHash('sha256').update(s).digest('hex');

export function readText(file) {
  try { return fs.readFileSync(file, 'utf8'); } catch { return null; }
}

export function readJson(file, fallback) {
  try { return JSON.parse(fs.readFileSync(file, 'utf8')); } catch { return fallback; }
}

export function makeDir(dir) {
  fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
  return dir;
}

// Write beside the target, then rename, so a reader never sees half a file.
export function writeFile(file, text) {
  makeDir(path.dirname(file));
  const temp = `${file}.${process.pid}.${crypto.randomBytes(3).toString('hex')}.tmp`;
  fs.writeFileSync(temp, text, { mode: 0o600 });
  fs.renameSync(temp, file);
}

export const writeJson = (file, value) => writeFile(file, JSON.stringify(value, null, 2) + '\n');

export const configPath = () => path.join(home(), 'config.json');

export function config() {
  const saved = readJson(configPath(), {});
  const merged = { ...DEFAULTS };
  for (const key of Object.keys(DEFAULTS)) {
    if (typeof saved?.[key] === typeof DEFAULTS[key]) merged[key] = saved[key];
  }
  if (!Array.isArray(merged.ignore)) merged.ignore = [];
  return merged;
}

export function setConfig(changes) {
  writeJson(configPath(), { ...readJson(configPath(), {}), ...changes });
}

const real = (p) => { try { return fs.realpathSync(p); } catch { return path.resolve(p); } };

// Walk up to the git folder. Linked worktrees share the main checkout's memory.
function gitInfo(start) {
  for (let dir = start; ; dir = path.dirname(dir)) {
    const dot = path.join(dir, '.git');
    let stat = null;
    try { stat = fs.statSync(dot); } catch { /* keep walking */ }
    if (stat?.isDirectory()) return { top: dir, root: dir, gitDir: dot };
    if (stat?.isFile()) {
      const target = /^gitdir:\s*(.+)$/m.exec(readText(dot) || '')?.[1]?.trim();
      if (target) {
        const gitDir = path.resolve(dir, target);
        const common = readText(path.join(gitDir, 'commondir'))?.trim();
        const root = common ? path.dirname(path.resolve(gitDir, common)) : dir;
        return { top: dir, root: real(root), gitDir };
      }
    }
    if (path.dirname(dir) === dir) return null;
  }
}

export function projectFor(cwd) {
  const here = real(cwd || process.cwd());
  const git = gitInfo(here);
  const root = git?.root || real(process.env.CLAUDE_PROJECT_DIR || here);
  const name = path.basename(root) || 'root';
  const slug = name.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '').slice(0, 40) || 'project';
  const dir = path.join(home(), 'projects', `${slug}-${sha(root).slice(0, 8)}`);
  const head = git && readText(path.join(git.gitDir, 'HEAD'));
  return {
    name, root, dir,
    top: git?.top || root, // the checkout being worked in; differs from root in a worktree
    branch: head?.startsWith('ref: refs/heads/') ? head.slice(16).trim() : null,
  };
}

export const projectMeta = (project) => readJson(path.join(project.dir, 'project.json'), {});

export function saveProjectMeta(project, changes = {}) {
  const now = { name: project.name, root: project.root };
  writeJson(path.join(project.dir, 'project.json'), { ...now, ...projectMeta(project), ...changes });
}

export function allProjects() {
  const base = path.join(home(), 'projects');
  let names = [];
  try { names = fs.readdirSync(base); } catch { /* nothing recorded yet */ }
  return names
    .map((n) => ({ dir: path.join(base, n), ...readJson(path.join(base, n, 'project.json'), {}) }))
    .filter((p) => p.name)
    .map((p) => ({ ...p, top: p.root }));
}

export function isOff(project, settings = config()) {
  if (process.env.HINDCRAFT_OFF === '1') return 'HINDCRAFT_OFF is set';
  if (settings.paused) return 'paused everywhere';
  if (projectMeta(project).paused) return 'paused for this project';
  return null;
}

export function clip(text, max) {
  const flat = String(text ?? '').replace(/\s+/g, ' ').trim();
  if (flat.length <= max) return flat;
  const cut = flat.slice(0, max - 1);
  const space = cut.lastIndexOf(' ');
  return (space > max * 0.6 ? cut.slice(0, space) : cut).replace(/[\s,;:]+$/, '') + '…';
}

export const day = (iso) => {
  const d = new Date(iso);
  return Number.isNaN(+d) ? 'undated' : d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
};

export function logError(error) {
  try {
    const file = path.join(makeDir(home()), 'errors.log');
    if ((fs.statSync(file, { throwIfNoEntry: false })?.size || 0) > 100_000) fs.rmSync(file);
    // Stack only: messages can quote the input that caused them.
    const where = String(error?.stack || '').split('\n').filter((l) => /^\s+at /.test(l)).slice(0, 4).join('\n');
    fs.appendFileSync(file, `${new Date().toISOString()} ${error?.name || 'Error'} ${error?.code || ''}\n${where}\n`, { mode: 0o600 });
  } catch { /* a memory tool must never break the session */ }
}
