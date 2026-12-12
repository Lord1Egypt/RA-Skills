// The core's `fs` and `shell`, backed by the real machine.
//
// The contracts are DSH's, deliberately. One core and one test suite serve both
// platforms only if this adapter keeps the properties the core relies on:
//
//   resolve() resolves and never stats — it succeeds for a path that is absent;
//   stat()   answers undefined for a missing path, which is the absence signal;
//   listDir() throws for what cannot be listed, and says nothing about why;
//   run()    takes an argv, and starts git with it — no shell anywhere, and
//            no other program. For a repository the scan is inspecting
//            (`options.repo`), git answers from a view of it that carries
//            none of its configuration: a repository's settings can name
//            programs for git to run, and a skill folder can arrive with one.
//            A call with no directory of its own — the upstream check — is
//            started in no directory the scanner was called from, for the same
//            reason: that one can be inside such a repository too.
//
// The last point is the whole reason the core speaks argv. A repository URL is
// read out of a skill folder, i.e. out of something being inspected, and the
// only string that cannot be turned into a command is one that never reaches a
// shell. `gitArgs` is asked here as well, at the boundary, so that it cannot
// turn into another program either.

import { stat, readdir, readFile, realpath } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { gitArgs } from './validate.js';
import { openGitView } from './gitview.js';

const MAX_OUTPUT = 4 * 1024 * 1024;

function typeOf(s) {
  return s.isDirectory() ? 'directory' : (s.isFile() ? 'file' : 'other');
}

/** What a call about a repository answers when no view of it could be made: nothing was run. */
function noView() {
  return {
    exitCode: null, stdout: '', timedOut: false, refused: true,
    stderr: 'skills-watch: refused — the repository could not be prepared for reading without its own configuration',
  };
}

/**
 * Start git and collect it. Always resolves: a missing executable, a refused
 * directory and a timeout are answers, not exceptions. `args` has been through
 * `gitArgs`; the program is not a parameter because it is not a choice.
 *
 * On a timeout the whole process group goes, not just git. `git ls-remote` hands
 * the connection to helper processes that inherit the output pipes, so killing
 * git alone leaves them holding the pipes open and the "closed" event never
 * comes — which is how the first real run hung for minutes on a network where
 * GitHub takes 75 seconds to refuse a connection.
 */
function runProcess(args, { workdir, timeoutMs, env }) {
  return new Promise((resolve) => {
    // A new process group is what makes "kill everything git started" possible.
    const grouped = process.platform !== 'win32';
    let child;
    try {
      child = spawn('git', args, {
        cwd: workdir, env, stdio: ['ignore', 'pipe', 'pipe'], shell: false, windowsHide: true, detached: grouped,
      });
    } catch (err) {
      resolve({ exitCode: null, stdout: '', stderr: String(err && err.message ? err.message : err), timedOut: false });
      return;
    }
    let out = '';
    let errText = '';
    let timedOut = false;
    let settled = false;
    const finish = (result) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve(result);
    };
    const killTree = () => {
      try {
        if (grouped) process.kill(-child.pid, 'SIGKILL');
        else child.kill('SIGKILL');
      } catch {
        // already gone
      }
    };
    const timer = setTimeout(() => {
      timedOut = true;
      killTree();
    }, timeoutMs);
    child.stdout.on('data', (chunk) => { if (out.length < MAX_OUTPUT) out += chunk; });
    child.stderr.on('data', (chunk) => { if (errText.length < MAX_OUTPUT) errText += chunk; });
    child.on('error', (err) => finish({
      exitCode: null, stdout: out,
      stderr: String(err && err.message ? err.message : err),
      timedOut: false,
    }));
    // `exit` fires when git itself is gone, whether or not a helper still holds
    // the pipes; that is the event a timeout must not wait past.
    child.on('exit', () => {
      if (!timedOut) return;
      child.stdout.destroy();
      child.stderr.destroy();
      finish({ exitCode: null, stdout: out, stderr: errText, timedOut: true });
    });
    child.on('close', (code) => finish({ exitCode: code, stdout: out, stderr: errText, timedOut }));
  });
}

/**
 * The filesystem provider the core expects.
 */
export function createNodeFs() {
  return {
    async resolve(p) {
      return { path: p };
    },
    async stat(target) {
      try {
        const s = await stat(target.path);
        return { type: typeOf(s), size: s.size };
      } catch {
        return undefined;
      }
    },
    async listDir(target) {
      let entries;
      try {
        entries = await readdir(target.path, { withFileTypes: true });
      } catch (err) {
        const code = err && err.code === 'ENOENT' ? 'not found' : (err && err.code) || 'failed';
        throw new Error('cannot list "' + target.path + '": ' + code);
      }
      const out = [];
      for (const entry of entries) {
        const path = join(target.path, entry.name);
        let type;
        if (entry.isSymbolicLink()) {
          // A link is whatever it points at. Every harness follows links out of
          // its skills folder, so an unreadable or dangling one is `other`.
          try {
            type = typeOf(await stat(path));
          } catch {
            type = 'other';
          }
        } else {
          type = typeOf(entry);
        }
        out.push({ name: entry.name, type, target: { path } });
      }
      return out;
    },
    async readText(target) {
      return readFile(target.path, 'utf8');
    },
    async realpath(target) {
      return realpath(target.path);
    },
  };
}

/**
 * The shell the core expects: `run(argv, options)`.
 *
 * @param {{workdir?: string, env?: Record<string, string>}} [defaults]
 */
export function createNodeShell(defaults = {}) {
  return {
    async run(argv, options = {}) {
      // Asked here, where the process starts, so that it holds whatever a
      // caller passes: this adapter starts git, and only with text arguments.
      const args = gitArgs(argv);
      if (!args) {
        return {
          exitCode: null, stdout: '', timedOut: false,
          stderr: 'skills-watch: refused — this adapter starts git, and only with text arguments',
        };
      }
      const env = { ...(defaults.env ?? process.env), ...(options.env ?? {}) };
      const timeoutMs = options.timeoutMs ?? 12000;
      // A repository the scan is inspecting is never run in. Its configuration
      // can name programs for git to run, so git answers from a view of it
      // that carries none — and from no directory of the repository itself.
      if (options.repo) {
        let view;
        try {
          view = await openGitView(options.repo);
        } catch {
          return noView();
        }
        try {
          return await runProcess(['--git-dir=' + view.gitDir, '--work-tree=' + view.workTree, ...args], {
            workdir: view.gitDir, timeoutMs, env: view.env(env),
          });
        } finally {
          await view.dispose();
        }
      }
      // A call with no directory of its own — the upstream check — runs in the
      // user's home directory, as it does under DSH, and never in the directory
      // the scanner was started from. Git follows the settings of whatever
      // repository that directory is in for every command, `ls-remote` included,
      // and settings can name programs to run: `core.sshCommand`, or a
      // `url.<…>.insteadOf` that turns the address into an `ext::` helper.
      return runProcess(args, {
        workdir: options.workdir || defaults.workdir || homedir(),
        timeoutMs,
        env,
      });
    },
  };
}
