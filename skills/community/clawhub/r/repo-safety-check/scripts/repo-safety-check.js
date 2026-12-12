#!/usr/bin/env node
'use strict';
// repo-safety-check: a read-only audit of your public GitHub repositories.
// It never changes a repository, a setting or visibility, and never runs code from a scanned repository.
// It reports, and suggests the fix.

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const util = require('./lib/util');
const gitlib = require('./lib/git');
const content = require('./lib/content');
const secrets = require('./lib/secrets');
const github = require('./lib/github');
const sites = require('./lib/sites');
const { buildReport, renderText } = require('./lib/report');

const VERSION = require('../package.json').version;
const SCAN_BUDGET_BYTES = 400 * 1024 * 1024;

const HELP = `repo-safety-check ${VERSION}
Read-only check of your public GitHub repositories for things you probably did not mean to publish.
It never changes anything and never runs code from the repositories it checks: it reports, and suggests the fix.

Usage:
  repo-safety-check                         all your public repositories (not forks, not archived)
  repo-safety-check --repo owner/name ...   only these (repeatable)
  repo-safety-check --user NAME             the public repositories of one account
  repo-safety-check --local PATH            a clone on this machine (add --repo owner/name for the GitHub checks too)

Options:
  --json             machine-readable report (same masking as the text report)
  --include-forks    include forks when listing repositories
  --gists            also check your public gists (secret gists are never listed or read)
  --name "First Last"  also look for this name (repeatable); or list words in a config file
  --config FILE      JSON file: { "name": "First Last", "words": ["..."] }
                     (default: ~/.config/repo-safety-check/config.json if it exists)
  --no-site-probes   do not send HEAD/GET requests to live sites (GitHub Pages, hosted service addresses).
                     GitHub itself is still contacted: gh api (api.github.com) and git clone (github.com,
                     gist.github.com). For no network at all: --local PATH --no-site-probes, without --repo.
  --no-network       deprecated alias of --no-site-probes (same meaning; GitHub is still contacted)
  --strict           exit 1 for tidy-up findings too
  --quiet            no progress messages
  -h, --help         this text
  --version          version

Exit codes: 0 nothing that needs attention, 1 findings (High or Worth a look), 2 could not run.
Needs: git, and gh (signed in) for anything on GitHub. Uses gitleaks when installed.
`;

class UsageError extends Error {}

function parseArgs(argv) {
  const o = { repos: [], names: [], user: null, local: null, json: false, includeForks: false,
    gists: false, config: null, probes: true, strict: false, quiet: false, help: false, version: false };
  const need = (i, flag) => {
    if (i + 1 >= argv.length) throw new UsageError(`${flag} needs a value.`);
    return argv[i + 1];
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    switch (a) {
      case '--json': o.json = true; break;
      case '--deep': case '--no-build':
        throw new UsageError(`${a} was removed in 0.1.1: this tool never installs, builds or runs a scanned repository's code.`);
      case '--include-forks': o.includeForks = true; break;
      case '--gists': o.gists = true; break;
      case '--no-site-probes': case '--no-network': o.probes = false; break; // --no-network: deprecated alias, same meaning
      case '--strict': o.strict = true; break;
      case '--quiet': o.quiet = true; break;
      case '-h': case '--help': o.help = true; break;
      case '--version': o.version = true; break;
      case '--repo': o.repos.push(need(i, a)); i++; break;
      case '--user': o.user = need(i, a); i++; break;
      case '--local': o.local = need(i, a); i++; break;
      case '--name': o.names.push(need(i, a)); i++; break;
      case '--config': o.config = need(i, a); i++; break;
      default: throw new UsageError(`Unknown option: ${util.safeText(a, 60)}`);
    }
  }
  for (const r of o.repos) if (!github.REPO_RE.test(r)) throw new UsageError(`--repo must look like owner/name, got: ${util.safeText(r, 80)}`);
  if (o.user !== null && !github.USER_RE.test(o.user)) throw new UsageError('--user must be a GitHub account name.');
  if (o.user && o.repos.length) throw new UsageError('Use either --user or --repo, not both.');
  if (o.local && (o.user || o.repos.length > 1)) throw new UsageError('--local takes at most one --repo (the GitHub name of that clone) and no --user.');
  for (const n of o.names) if (n.trim().length < 3) throw new UsageError('--name needs at least 3 characters.');
  return o;
}

function loadWords(o) {
  const words = [...o.names];
  const file = o.config || process.env.REPO_SAFETY_CHECK_CONFIG || path.join(os.homedir(), '.config', 'repo-safety-check', 'config.json');
  if (fs.existsSync(file)) {
    let cfg;
    try { cfg = JSON.parse(fs.readFileSync(file, 'utf8')); } catch { throw new UsageError(`The config file is not valid JSON: ${file}`); }
    if (cfg && typeof cfg.name === 'string') words.push(cfg.name);
    if (cfg && Array.isArray(cfg.words)) for (const w of cfg.words) if (typeof w === 'string') words.push(w);
  } else if (o.config) {
    throw new UsageError(`Config file not found: ${o.config}`);
  }
  return [...new Set(words.map((w) => w.trim()).filter((w) => w.length >= 3))].slice(0, 50);
}

// ---------- temporary files: one private folder, always removed ----------

let scratchRoot = null;
function cleanup() {
  if (scratchRoot) {
    try { fs.rmSync(scratchRoot, { recursive: true, force: true, maxRetries: 3 }); } catch { /* best effort */ }
    scratchRoot = null;
  }
}
process.on('exit', cleanup);
for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(sig, () => { cleanup(); process.exit(2); });

// ---------- one repository ----------

/** Let the event loop turn, so that Ctrl-C or a stop signal is acted on between steps. */
const breathe = () => new Promise((resolve) => setImmediate(resolve));

async function checkRepository(target, ctx) {
  const { o, say } = ctx;
  const result = { name: target.name, url: target.url, findings: [], notes: [], advice: [], failed: false };
  const repoForFix = target.ghName || 'OWNER/REPO';
  const scratch = fs.mkdtempSync(path.join(scratchRoot, 'repo-'));
  const gitDir = path.join(scratch, 'clone.git');
  try {
    say(`Checking ${target.name}: copying history…`);
    const cloned = gitlib.cloneBare(target.source, gitDir, { local: target.local });
    if (!cloned.ok) {
      result.failed = true;
      result.notes.push(cloned.timedOut ? 'Copying the repository took too long; it was skipped.' : 'Could not copy this repository (does it exist, and is it public?).');
      return result;
    }
    if (!gitlib.hasCommits(gitDir)) {
      result.notes.push('The repository is empty: there is nothing to check.');
      return result;
    }
    await breathe();
    const history = gitlib.readHistory(gitDir);
    const head = gitlib.readHead(gitDir);
    const extra = gitlib.addUnseenObjects(gitDir, history);
    const allOids = [...new Set([...history.blobs.keys(), ...head.values(), ...extra])];
    const sizes = gitlib.objectSizes(gitDir, allOids);
    const headOids = new Map();
    for (const [p, oid] of head) if (!headOids.has(oid)) headOids.set(oid, p);

    await breathe();
    // 1. Secrets (gitleaks over every commit, when available)
    let leaks = null;
    if (ctx.gitleaks) {
      say(`Checking ${target.name}: looking for secrets in every commit…`);
      leaks = secrets.runGitleaks(gitDir, scratch);
      if (!leaks.ok) {
        result.notes.push('gitleaks did not finish on this repository, so the weaker built-in secret check was used.');
        leaks = null;
      }
    }

    await breathe();
    // File contents, read once: current files and every older version still in history.
    say(`Checking ${target.name}: reading files…`);
    const scanner = content.createContentScanner({ words: ctx.words, builtinSecrets: !leaks, knownSecrets: leaks ? leaks.known : [] });
    const textOids = [];
    let budget = SCAN_BUDGET_BYTES;
    let overBudget = 0;
    for (const oid of allOids) {
      const info = sizes.get(oid);
      if (!info || info.type !== 'blob') continue;
      if (info.size > content.MAX_TEXT_BLOB) { scanner.acc.skippedLarge++; continue; }
      if (budget - info.size < 0 && !headOids.has(oid)) { overBudget++; continue; }
      budget -= info.size;
      textOids.push(oid);
    }
    gitlib.readBlobs(gitDir, textOids, sizes, (oid, buf) => {
      const inHead = headOids.has(oid);
      const known = history.blobs.get(oid);
      const p = inHead ? headOids.get(oid) : known ? known.path : '(a file added in a merge)';
      scanner.scan(buf, { path: p, inHead, date: known ? known.date : '' });
    });
    if (overBudget) result.notes.push(`This repository has a very large history: ${overBudget} older file versions were not read.`);
    const acc = scanner.acc;
    const readBlob = (oid) => gitlib.readOneBlob(gitDir, oid);

    if (leaks) result.findings.push(...secrets.gitleaksFindings(leaks, acc, repoForFix, ctx.gitleaks));
    else result.findings.push(...content.builtinSecretFindings({ acc, repo: repoForFix }));
    if (leaks) { leaks.known.length = 0; for (const g of leaks.groups) g.secret = ''; }

    await breathe();
    // 2. Risky files, 3. personal details, 4. commit identity, 8. internal documents
    result.findings.push(...content.riskyFileFindings({ history, head, sizes, acc, repo: repoForFix }));
    result.findings.push(...content.personalFindings({ acc, repo: repoForFix }));
    result.findings.push(...github.identityFinding(history, ctx.who));
    result.findings.push(...content.internalDocFindings({ history, head, repo: repoForFix }));

    // 5. Live sites
    if (target.ghName) {
      const pages = github.pagesInfo(target.ghName);
      if (pages.unknown) result.notes.push('Could not tell whether GitHub Pages is on.');
      if (pages.enabled) {
        say(`Checking ${target.name}: looking at the live site…`);
        let files = head;
        if (pages.buildType === 'legacy' && /^[A-Za-z0-9._\/-]+$/.test(pages.branch) && !pages.branch.includes('..')) {
          files = gitlib.readTree(gitDir, `refs/heads/${pages.branch}`) || head;
        }
        result.findings.push(...await sites.pagesFindings({ repo: target.ghName, pages, files, readBlob, network: o.probes }));
      }
    }
    result.findings.push(...await sites.serviceFindings({ acc, network: o.probes }));

    await breathe();
    // 6. GitHub settings
    if (target.ghName && target.meta) {
      const s = github.settingsFindings(target.ghName, target.meta, head);
      result.findings.push(...s.findings);
      result.notes.push(...s.notes);
    }

    if (result.findings.some((f) => ['secrets', 'risky-files', 'personal', 'internal-docs'].includes(f.check))) {
      result.advice.push(content.historyAdvice(repoForFix));
    }
    if (target.local && !process.env.REPO_SAFETY_CHECK_MIRROR) result.notes.push('Only what has been committed in this clone was checked, not uncommitted or ignored files.');
    if (acc.skippedLarge) result.notes.push(`${util.plural(acc.skippedLarge, 'file version')} over 1.5 MB ${acc.skippedLarge === 1 ? 'was' : 'were'} not read for personal details.`);
    return result;
  } catch (error) {
    result.failed = true;
    result.notes.push(`The check stopped unexpectedly (${util.safeText(error && error.code ? error.code : (error && error.name) || 'error', 40)}).`);
    return result;
  } finally {
    try { fs.rmSync(scratch, { recursive: true, force: true, maxRetries: 3 }); } catch { /* removed with the root folder */ }
  }
}

// ---------- which repositories ----------

/**
 * --local only ever reads the git history of the folder it is given. As a second guard, refuse the home folder
 * itself and the usual places for keys and settings, so a mistyped path can never pull those into a report.
 */
const PRIVATE_DIRS = ['.ssh', '.aws', '.gnupg', '.config', '.kube', '.docker', '.azure', '.netrc', 'Library'];
function isPrivateLocation(abs) {
  const home = (() => { try { return fs.realpathSync(os.homedir()); } catch { return os.homedir(); } })();
  if (abs === home || abs === path.parse(abs).root) return true;
  const rel = path.relative(home, abs);
  if (rel.startsWith('..') || path.isAbsolute(rel)) return false;
  return PRIVATE_DIRS.includes(rel.split(path.sep)[0]);
}

function resolveTargets(o, ctx) {
  const targets = [];
  const problems = [];
  const mirror = process.env.REPO_SAFETY_CHECK_MIRROR || '';
  const sourceFor = (name) => (mirror
    ? { source: path.resolve(mirror, name), local: true }
    : { source: `https://github.com/${name}.git`, local: false });
  const needGh = !o.local || o.repos.length > 0;
  if (needGh) {
    const who = github.whoAmI();
    if (!who.ok) {
      throw new UsageError(who.missing
        ? 'The GitHub CLI (gh) is not installed. Install it from https://cli.github.com and run: gh auth login'
        : 'The GitHub CLI (gh) is not signed in. Run: gh auth login');
    }
    ctx.who = who;
  }
  const addNamed = (name, extra = {}) => {
    const meta = github.repoMeta(name);
    if (!meta.ok) { problems.push(`${name}: not found, or not visible to your gh sign-in. Skipped.`); return; }
    if (meta.data.private !== false) { problems.push(`${name}: this repository is private. Only public repositories are checked. Skipped.`); return; }
    targets.push({ name, ghName: name, url: `https://github.com/${name}`, meta: meta.data, ...sourceFor(name), ...extra });
  };
  if (o.local) {
    const abs = path.resolve(o.local);
    if (!fs.existsSync(abs) || !gitlib.isLocalRepo(abs)) throw new UsageError(`--local: not a git repository: ${abs}`);
    if (isPrivateLocation(fs.realpathSync(abs))) throw new UsageError('--local: point it at a project folder, not your home folder or a folder of keys or settings.');
    if (o.repos.length) addNamed(o.repos[0], { source: abs, local: true });
    else targets.push({ name: path.basename(abs), ghName: null, url: null, meta: null, source: abs, local: true });
    return { targets, problems };
  }
  if (o.repos.length) {
    for (const name of o.repos) addNamed(name);
  } else {
    const names = github.listPublicRepos({ user: o.user, includeForks: o.includeForks });
    if (!names) throw new UsageError('Could not list repositories with gh. Check: gh auth status');
    for (const name of names) addNamed(name);
  }
  if (o.gists) {
    const gists = github.listPublicGists(ctx.who && ctx.who.login);
    if (!gists) problems.push('Could not list gists.');
    else for (const id of gists) {
      targets.push({ name: `gist ${id}`, ghName: null, url: `https://gist.github.com/${id}`, meta: null,
        ...(mirror ? { source: path.resolve(mirror, 'gist', id), local: true } : { source: `https://gist.github.com/${id}.git`, local: false }) });
    }
  }
  return { targets, problems };
}

function notCheckedList(o, anyGithub) {
  const list = [
    'Private repositories: never looked at.',
    o.gists ? 'Secret (unlisted) gists.' : 'Gists (add --gists for your public ones).',
    'Repositories that belong to an organisation, unless you name them with --repo.',
    o.includeForks ? 'Archived repositories, unless named with --repo.' : 'Forks and archived repositories (use --include-forks, or name one with --repo).',
    'The contents of images, PDFs, archives and other binary files, including hidden data inside photos.',
    'Issues, pull requests, discussions, wikis, releases and their attachments; pull requests from other people.',
    'Copies that already exist elsewhere: search engines, archive sites, forks and clones made by other people. If something was public, treat it as copied.',
    'Whether a key that was found still works: assume it does until you have rotated it.',
  ];
  if (!anyGithub) list.push('GitHub settings and GitHub Pages (a local clone was checked without --repo owner/name).');
  if (!o.probes) list.push('Whether live sites still answer (--no-site-probes).');
  list.push('Whether the project installs, builds and passes its tests, or whether its dependency files are sound: out of scope, and this tool never runs a scanned repository\'s code.');
  return list;
}

async function main() {
  let o;
  try {
    o = parseArgs(process.argv.slice(2));
  } catch (error) {
    process.stderr.write(`${error.message}\n\n${HELP}`);
    return 2;
  }
  if (o.help) { process.stdout.write(HELP); return 0; }
  if (o.version) { process.stdout.write(`${VERSION}\n`); return 0; }

  const say = (m) => { if (!o.quiet) process.stderr.write(`${util.maskEmailsIn(util.safeText(m, 300))}\n`); };
  try {
    if (!gitlib.gitAvailable()) throw new UsageError('git is not installed. Install git and try again.');
    const ctx = { o, say, who: null, words: loadWords(o), gitleaks: secrets.gitleaksVersion() };
    if (!ctx.gitleaks) say('gitleaks is not installed: using the weaker built-in secret patterns. Install it (macOS: brew install gitleaks; others: https://github.com/gitleaks/gitleaks#installing) for a proper scan.');
    const { targets, problems } = resolveTargets(o, ctx);
    if (!targets.length) {
      for (const p of problems) process.stderr.write(`${p}\n`);
      process.stderr.write('No public repositories to check.\n');
      return problems.length ? 2 : 0;
    }
    scratchRoot = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), 'repo-safety-check-'));
    fs.chmodSync(scratchRoot, 0o700);
    const results = [];
    for (const target of targets) results.push(await checkRepository(target, ctx));
    cleanup();

    const report = buildReport({
      version: VERSION,
      results,
      problems,
      scanner: ctx.gitleaks ? { engine: 'gitleaks', version: ctx.gitleaks } : { engine: 'built-in patterns (weaker; install gitleaks)', version: VERSION },
      notChecked: notCheckedList(o, targets.some((t) => t.ghName)),
    });
    process.stdout.write(o.json ? JSON.stringify(report, null, 2) + '\n' : renderText(report));
    if (report.summary.checked === 0) return 2;
    const tidy = report.repositories.some((r) => r.counts.tidyUp > 0);
    return report.summary.needAttention > 0 || (o.strict && tidy) ? 1 : 0;
  } catch (error) {
    cleanup();
    if (error instanceof UsageError) process.stderr.write(`${error.message}\n`);
    else process.stderr.write(`repo-safety-check could not run (${util.safeText((error && error.code) || (error && error.name) || 'error', 60)}).\n`);
    return 2;
  }
}

main().then((code) => { process.exitCode = code; });
