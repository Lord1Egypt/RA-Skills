// Validation of what reaches git from a skill folder: a repository, a ref, and
// the command line itself.
//
// The first two are read out of files inside a skill folder — from the very
// thing being inspected — so a crafted `.source.json` must not be able to turn
// into either a shell command or a git option. Nothing that fails here is ever
// quoted and passed on: a refusal means no command is built at all.
//
// The third is asked by both shell adapters, at the process boundary: they
// start git and nothing else, and only with text arguments.
//
// Pure: no Node APIs.

const REPO_CHARS = /^[A-Za-z0-9._~:\/?#@&=%+-]+$/;
const REPO_SHORTHAND = /^[\w.-]+\/[\w.-]+$/;
const REPO_URL = /^(https?|ssh|git|file):\/\/./;
const REPO_SCP = /^git@[\w.-]+:[\w./~-]+$/;
const SHA = /^[0-9a-f]{7,64}$/i;
const REF = /^[A-Za-z0-9_][A-Za-z0-9_./-]*$/;
const GIT_URL_PARTS = /^(?:https?:\/\/|ssh:\/\/(?:git@)?|git@)([^/:]+)[/:](.+?)(?:\.git)?\/?$/;
const REPO_MAX = 2048;
/** The one program a shell adapter starts. */
const PROGRAM = 'git';
/** No call the core makes comes near these; a runaway is refused, not passed on. */
const MAX_ARGUMENTS = 64;
const MAX_ARGUMENT = 8192;

/**
 * Normalize a repository reference to a URL git accepts, or return null.
 *
 * Accepted: a full `https://`, `http://`, `ssh://`, `git://` or `git@host:` URL,
 * a `file:///` URL (a local mirror), or the GitHub shorthand `owner/name`.
 * Refused: anything with whitespace, a control character, a shell
 * metacharacter, a bare path, or another scheme.
 *
 * @param {unknown} repo
 * @returns {string|null}
 */
export function normalizeRepo(repo) {
  if (typeof repo !== 'string' || repo.length === 0 || repo.length > REPO_MAX) return null;
  const s = repo.trim();
  if (!REPO_CHARS.test(s)) return null;
  if (REPO_URL.test(s) || REPO_SCP.test(s)) return s;
  if (REPO_SHORTHAND.test(s)) return 'https://github.com/' + s + '.git';
  return null;
}

/**
 * What a shell adapter may start: `git`, and nothing else, every argument a
 * string of a sane length without a NUL byte. Both adapters ask this before any
 * process exists, so the guarantee does not rest on the caller: whatever folder
 * a skill lives under, a value read out of it can become neither another
 * program nor something no process API takes.
 *
 * What this does not cover is git's own options — an argument git reads as an
 * option is git's to act on. `normalizeRepo` and `validRef` are what keep a
 * leading dash out of the two values that come from a skill folder.
 *
 * @param {unknown} argv
 * @returns {string[]|null} the arguments after `git`, or null when refused.
 */
export function gitArgs(argv) {
  if (!Array.isArray(argv) || argv.length === 0 || argv.length > MAX_ARGUMENTS) return null;
  if (argv[0] !== PROGRAM) return null;
  const args = argv.slice(1);
  if (!args.every((a) => typeof a === 'string' && a.length <= MAX_ARGUMENT && !a.includes('\0'))) return null;
  return args;
}

/**
 * A ref safe to hand to git: non-empty, no leading dash (so git can never read
 * it as an option), and nothing a shell would care about.
 * @param {unknown} ref
 * @returns {boolean}
 */
export function validRef(ref) {
  return typeof ref === 'string' && REF.test(ref);
}

/**
 * A commit id as git prints it: 7 to 64 hex digits (SHA-1 or SHA-256).
 * @param {unknown} sha
 * @returns {boolean}
 */
export function isSha(sha) {
  return typeof sha === 'string' && SHA.test(sha);
}

/**
 * Hosts a record found inside the scanned tree may name without asking. The
 * public forges: anyone can keep a repository there, which is exactly what
 * makes them the ones a skill author has no reason not to use.
 *
 * The three alternates are those forges' own SSH endpoints on port 443, for
 * networks that block port 22 — each one documented by its forge. Nothing else
 * is included: not a mirror, not a proxy, not a look-alike subdomain.
 */
const DEFAULT_HOSTS = [
  'github.com', 'ssh.github.com',
  'gitlab.com', 'altssh.gitlab.com',
  'bitbucket.org', 'altssh.bitbucket.org',
  'gitee.com',
  'codeberg.org',
];

/**
 * The host a repository address names, lowercased; null for `file://`, which
 * has none and never leaves the machine; '' when it cannot be told — which is
 * never allowed, because a refusal is the safe way to be wrong.
 * @param {unknown} repo
 * @returns {string|null}
 */
export function repoHost(repo) {
  if (typeof repo !== 'string' || repo.length === 0) return '';
  if (/^file:/i.test(repo)) return null;
  const scp = repo.match(/^[^@/:]+@([^:/]+):/);                 // git@host:path
  if (scp) return scp[1].toLowerCase();
  const url = repo.match(/^[a-z][a-z0-9+.-]*:\/\/([^/?#]*)/i);
  if (!url) return '';
  // After the LAST `@` of the authority come host and port — the way git's HTTP
  // client reads it, so a user-info part can never pass another host off as this
  // one. The port is not the host.
  const authority = url[1];
  return authority.slice(authority.lastIndexOf('@') + 1).replace(/:\d*$/, '').toLowerCase();
}

/**
 * Why a repository named by a record inside the scanned tree may not be
 * contacted, or null when it may.
 *
 * Such a record — a skill's own `.source.json`, or a lock file that came with
 * a project — was written by whoever made the skill or the project, so the
 * host it names is not the user's choice. Left alone it is a way to make every
 * machine that scans the folder send a request to a host of the author's
 * choosing. So anything but the public forges is refused here, before any
 * request exists, and the report says which host was held back.
 *
 * Records in the user's own configuration — plugin registries, the global
 * skills lock, the remote of a repository they cloned — never come here.
 *
 * @param {unknown} repo - a repository address, normalized or not.
 * @param {unknown} allowedHosts - more hosts the user allows; `*` allows any.
 * @returns {string|null} the reason, or null.
 */
export function hostRefusal(repo, allowedHosts) {
  const host = repoHost(normalizeRepo(repo) ?? repo);
  if (host === null) return null;
  const extra = Array.isArray(allowedHosts) ? allowedHosts.map(normalizeHost) : [];
  if (extra.includes('*') || DEFAULT_HOSTS.includes(host) || extra.includes(host)) return null;
  return 'host not allowed: ' + host + ' — it is named by a record inside the scanned folder, so nothing was '
    + 'requested. To allow it: --allow-host ' + host + ' (CLI) or "allowHosts" (DSH plugin settings)';
}

/** A host as compared: one case, no trailing dot. */
function normalizeHost(host) {
  return typeof host === 'string' ? host.trim().toLowerCase().replace(/\.+$/, '') : '';
}

/**
 * The short form shown in place of a URL: `owner/name` for a GitHub URL, the
 * decoded path of a local mirror, or the original string.
 *
 * A mirror is written percent-encoded, the way a URL has to be; what a person
 * recognizes is the path behind it.
 *
 * @param {string|null} repo - a normalized URL.
 * @returns {string|null}
 */
export function repoDisplay(repo) {
  if (!repo) return null;
  const m = repo.match(GIT_URL_PARTS);
  if (m) return m[2];
  return repo.startsWith('file://') ? mirrorPath(repo) : repo;
}

/** The path of a `file://` URL, decoded; the URL itself when it does not parse. */
function mirrorPath(repo) {
  try {
    const u = new URL(repo);
    const target = (u.hostname && u.hostname !== 'localhost') ? u.href : u.pathname;
    return decodeURIComponent(target);
  } catch {
    return repo;
  }
}

/**
 * Read a string, a finite number, or nothing from a parsed JSON value.
 * @param {unknown} v
 * @returns {string|null}
 */
export function str(v) {
  if (v === null || v === undefined) return null;
  if (typeof v === 'string') return v;
  if (typeof v === 'number') return Number.isFinite(v) ? String(v) : null;
  return null;
}
