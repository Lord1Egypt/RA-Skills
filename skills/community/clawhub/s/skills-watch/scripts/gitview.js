// A read-only view of a repository, for git to answer from.
//
// Why a view: git acts on the configuration of the repository it is pointed
// at, and several settings make it run a program — `core.fsmonitor` while it
// reports status, `filter.<name>.clean` while it compares a file with the
// index. A skill folder can arrive with a repository in it, so that
// configuration is whoever made the skill's, not the user's. The view has what
// git needs in order to read — the head, the index, the references, the
// objects — and none of that configuration: only the few settings that say how
// to read, taken from the configuration file as text.
//
// Nothing here runs a program, and nothing here writes to the repository. The
// view is a private folder under the system's temporary directory: small files
// are copied into it, the large directories are reached through links, and it
// is removed once git has answered.
//
// Used by both shell adapters, at the boundary where the process starts.

import { copyFile, mkdir, mkdtemp, readFile, readdir, realpath, rm, stat, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { viewConfig } from './gitconfig.js';

const PREFIX = 'skills-watch-view-';
/** A file larger than this is left out rather than copied. */
const MAX_COPY_BYTES = 64 * 1024 * 1024;
/** Reached through a link: an object store can be large, and git only reads from it here. */
const LINKED = ['objects', 'refs', 'reftable'];
/** Copied, so that nothing under the repository is touched when git reads them. */
const COPIED = ['packed-refs', 'shallow', 'info/exclude'];
/** The `GIT_*` variables of the caller's environment that a view keeps: where their own configuration lives, and tracing. */
const KEPT_ENV = /^GIT_(CONFIG_(GLOBAL|SYSTEM|NOSYSTEM)|ATTR_NOSYSTEM|TERMINAL_PROMPT|OPTIONAL_LOCKS|TRACE.*)$/;
/** A view lives for one git command; one this old was left by a run that was killed. */
const STALE_MS = 60 * 60 * 1000;

const text = (path) => readFile(path, 'utf8').catch(() => '');

async function kind(path) {
  try {
    const s = await stat(path);
    return s.isDirectory() ? 'directory' : (s.isFile() ? 'file' : 'other');
  } catch {
    return null;
  }
}

/** Copy one regular file of a sane size; say so when there was nothing to copy. */
async function copy(from, to) {
  const s = await stat(from).catch(() => null);
  if (!s || !s.isFile() || s.size > MAX_COPY_BYTES) return false;
  await copyFile(from, to);
  return true;
}

async function link(from, to) {
  // A junction is the one link Windows makes without asking for a privilege.
  await symlink(from, to, process.platform === 'win32' ? 'junction' : 'dir');
}

let swept = false;
/** Remove views that a killed run left behind. Once a process is enough. */
async function sweep(tmp) {
  if (swept) return;
  swept = true;
  try {
    for (const name of await readdir(tmp)) {
      if (!name.startsWith(PREFIX)) continue;
      const path = join(tmp, name);
      const s = await stat(path).catch(() => null);
      if (s && s.isDirectory() && Date.now() - s.mtimeMs > STALE_MS) await rm(path, { recursive: true, force: true });
    }
  } catch {
    // A temporary directory that cannot be listed is not this tool's to tidy.
  }
}

/**
 * Make the view of a repository.
 *
 * @param {{gitDir: string, commonDir?: string, workTree: string}} repo - as the core found them.
 * @param {{tmp?: string}} [options]
 * @returns {Promise<{gitDir: string, workTree: string, env: (env: object) => object, dispose: () => Promise<void>}>}
 *          `env` keeps the caller's environment minus every `GIT_*` variable
 *          that could point git at another repository than the view.
 * @throws when the view cannot be made — then git is not run against that repository at all.
 */
export async function openGitView(repo, { tmp = tmpdir() } = {}) {
  const gitDir = await realpath(repo.gitDir);
  const commonDir = await realpath(repo.commonDir ?? repo.gitDir);
  const workTree = await realpath(repo.workTree);
  const root = await mkdtemp(join(tmp, PREFIX));
  // The one folder removed is the one mkdtemp just made.
  const remove = () => rm(root, { recursive: true, force: true });
  try {
    await sweep(tmp);
    const common = join(root, 'common');
    await mkdir(common, { mode: 0o700 });
    for (const name of LINKED) {
      if (await kind(join(commonDir, name)) === 'directory') await link(join(commonDir, name), join(common, name));
    }
    for (const name of COPIED) {
      const to = join(common, name);
      await mkdir(dirname(to), { recursive: true, mode: 0o700 });
      await copy(join(commonDir, name), to);
    }
    // Without an object store git will not know this for a repository, and there is nothing to read from one that has none.
    if (await kind(join(common, 'objects')) !== 'directory') throw new Error('the repository has no object store');
    await writeFile(join(common, 'config'), viewConfig([
      await text(join(commonDir, 'config')),
      await text(join(gitDir, 'config.worktree')),
    ]), { mode: 0o600 });
    // A linked work tree keeps its head and index apart from what it shares.
    let per = common;
    if (gitDir !== commonDir) {
      per = join(root, 'worktree');
      await mkdir(per, { mode: 0o700 });
      await writeFile(join(per, 'commondir'), common + '\n', { mode: 0o600 });
    }
    if (!(await copy(join(gitDir, 'HEAD'), join(per, 'HEAD')))) throw new Error('the repository has no head to read');
    await copy(join(gitDir, 'index'), join(per, 'index'));
    let disposed = false;
    return {
      gitDir: per,
      workTree,
      env: (env) => Object.fromEntries(Object.entries(env ?? {}).filter(([name]) => !name.startsWith('GIT_') || KEPT_ENV.test(name))),
      dispose: async () => {
        if (disposed) return;
        disposed = true;
        await remove();
      },
    };
  } catch (err) {
    await remove();
    throw err;
  }
}
