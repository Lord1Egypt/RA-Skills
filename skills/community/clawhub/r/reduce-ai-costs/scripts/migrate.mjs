import { randomUUID } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { lstat, mkdtemp, open, readFile, realpath, rename, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { basename, join } from 'node:path';
import { parseArgs } from 'node:util';
import { pathToFileURL } from 'node:url';
import { scan } from './scan.mjs';
import { compare } from './compare.mjs';

const help = `reduce-ai-costs migrate [--root DIR] [--catalog FILE] [--model ID] [--apply [--pr]]
Preview a reversible patch. No source uploads or writes by default.
--catalog FILE  Use local prices instead of fetching the public catalog.
--model ID      Limit the patch to this exact application model ID.
--apply         Edit eligible files locally. The existing route stays on by default.
--pr            Also push a new branch to GitHub origin and open a draft PR.
                Requires --apply, a clean default branch, Git and authenticated gh.
Enable on a canary with CHEAPER_INFERENCE_ENABLED=1 and CHEAPER_INFERENCE_API_KEY.
Unset the flag and restart to roll back.`;

// Use the canonical HTTPS origin for both SDKs and resolve paths as URLs.
const apiOrigin = new URL('https://api.cheaperinference.com').origin;
const sensitive = /sk-[\w-]+|ci_(?:live|test)_|gh[pousr]_|AKIA[A-Z0-9]+|AIza\w+|-----BEGIN .*PRIVATE KEY|api[_-]?key|auth[_-]?token|bearer\s|authorization|password|secret|credential|access[_-]?token|token['"]?\s*[:=]\s*['"]/i;
const unsafe = /CHEAPER_INFERENCE|cheaperinference\.com|_ci_os|\bprocess\b|base_?url|extra_(?:headers|query|body)|default_?headers|\bheaders\b|\bfetchOptions\b|\b(?:eval|exec|globals|getattr|locals)\s*\(|\uFFFD|\0/i;

async function prices(file) {
  if (file !== undefined) return JSON.parse(await readFile(file, 'utf8'));
  const response = await fetch(new URL('/public/models', apiOrigin).href, {
    redirect: 'error', credentials: 'omit', signal: AbortSignal.timeout(20000),
    headers: { accept: 'application/json' },
  });
  if (!response.ok) throw new Error();
  return response.json();
}

function replacement(python, name, sdk, before, options) {
  const anthropic = sdk.endsWith('Anthropic');
  const url = anthropic ? apiOrigin : new URL('/v1', apiOrigin).href;
  const original = anthropic ? 'ANTHROPIC_API_KEY' : 'OPENAI_API_KEY';
  if (python) return [
    'import os as _ci_os',
    'if _ci_os.environ.get("CHEAPER_INFERENCE_ENABLED") == "1":',
    '    if (not _ci_os.environ.get("CHEAPER_INFERENCE_API_KEY", "").strip() or',
    '            _ci_os.environ["CHEAPER_INFERENCE_API_KEY"] == _ci_os.environ.get("' + original + '")):',
    '        raise RuntimeError("Set a dedicated CHEAPER_INFERENCE_API_KEY")',
    ...(anthropic ? ['    if _ci_os.environ.get("ANTHROPIC_AUTH_TOKEN"):',
      '        raise RuntimeError("Isolate the canary from ANTHROPIC_AUTH_TOKEN")'] : []),
    '    ' + name + ' = ' + sdk + '(',
    '        base_url="' + url + '", api_key=_ci_os.environ["CHEAPER_INFERENCE_API_KEY"]',
    '    )',
    'else:',
    '    ' + before,
  ];
  return [
    'const ' + name + ' = (() => {',
    '  if (process.env.CHEAPER_INFERENCE_ENABLED !== "1") return new ' + sdk + '(' + options + ');',
    '  const key = process.env.CHEAPER_INFERENCE_API_KEY;',
    '  if (!key?.trim() || key === process.env.' + original + ') {',
    '    throw new Error("Set a dedicated CHEAPER_INFERENCE_API_KEY");',
    '  }',
    ...(anthropic ? ['  if (process.env.ANTHROPIC_AUTH_TOKEN) {',
      '    throw new Error("Isolate the canary from ANTHROPIC_AUTH_TOKEN");', '  }'] : []),
    '  return new ' + sdk + '({ baseURL: "' + url + '", apiKey: key });',
    '})();',
  ];
}

// Recognize only the native SDK's own environment variable. Never copy an
// arbitrary constructor argument (which could be a literal key) into a diff.
function nativeOptions(python, provider, options, imports) {
  if (!options.trim()) return true;
  const key = provider.toUpperCase() + '_API_KEY';
  if (python) {
    if (!imports.some(line => /^import os\s*$/.test(line))) return false;
    const env = /^\s*api_key\s*=\s*os\.environ\[\s*(["'])([A-Z_]+)\1\s*\]\s*,?\s*$/.exec(options)
      ?? /^\s*api_key\s*=\s*os\.(?:getenv|environ\.get)\(\s*(["'])([A-Z_]+)\1\s*\)\s*,?\s*$/.exec(options);
    return env?.[2] === key;
  }
  const env = /^\s*\{\s*apiKey\s*:\s*process\.env\.([A-Z_]+)\s*,?\s*\}\s*,?\s*$/.exec(options);
  return env?.[1] === key;
}

// Permit a single direct recorder call immediately after client creation. A
// callback with a similar name must not qualify as a verified SDK reference.
function directRecorder(python, imports, instructions, name, source) {
  const identifier = python ? 'track_usage' : 'trackUsage';
  const binding = python ? /^from reduce_ai_costs import track_usage\s*$/
    : /^import \{\s*trackUsage\s*\} from (["'])reduce-ai-costs\1;?\s*$/;
  if (!imports.some(line => binding.test(line)) ||
      (source.match(new RegExp('\\b' + identifier + '\\b', 'g')) ?? []).length !== 2) return false;
  const statement = instructions.find(line => line.trim() && !(python ? /^#/ : /^\/\//).test(line));
  const call = new RegExp('^' + identifier + '\\(\\s*' + name + '\\s*\\);?\\s*$');
  return call.test(statement);
}

// Distinguish nested message arrays from a second SDK options argument.
// Refuse comments, regular expressions and templates with interpolation in
// this small grammar rather than guessing where the first argument ends.
function singleRequest(lines, at, ref) {
  const line = lines[at], match = ref.exec(line);
  if (!match) return false;
  const closers = [];
  let key = true, quote = '', complete = false, comma = false;
  for (let i = at; i < lines.length; i++) {
    const text = lines[i];
    for (let j = i === at ? match.index + match[0].length : 0; j < text.length; j++) {
      const c = text[j];
      // Accessors and computed or escaped keys can silently override the model
      // or pricing tier. Arrays and indexing in property values are fine.
      if (closers.length === 1 && key && (c === '\\' || (!quote && (c === '[' || c === '(')))) return false;
      if (quote) {
        if (c === '\\') j++;
        else if (c === quote) quote = '';
        else if (quote === '`' && c === '$' && text[j + 1] === '{') return false;
        continue;
      }
      if (/\s/.test(c)) continue;
      if (complete) {
        if (c === ',' && !comma) { comma = true; continue; }
        return c === ')';
      }
      if (!closers.length && c !== '{') return false;
      if (c === '/') return false;
      if (closers.length === 1 && (c === ':' || c === ',')) key = c === ',';
      if (c === '"' || c === "'" || c === '`') quote = c;
      else if (c === '{' || c === '[' || c === '(') closers.push(c === '{' ? '}' : c === '[' ? ']' : ')');
      else if (c === '}' || c === ']' || c === ')') {
        if (closers.pop() !== c) return false;
        complete = !closers.length;
      }
    }
  }
  return false;
}

// The scanner establishes pricing and capability checks. Independently prove the
// constructor and every local reference fit a much smaller patchable grammar.
function plan(source, path, entries) {
  const { call, row } = entries[0];
  if (entries.some(e => e.row !== row || e.call.endpoint !== call.endpoint ||
    e.call.provider !== call.provider || e.call.sdk !== call.sdk)) return 'mixed routes';
  if (row.issues.length || !call.keepSdk || call.customBase || !row.model) return 'unverified or custom route';
  if (['input', 'output'].some(k => !Number.isFinite(row.quote?.[k]))) return 'missing token rates';
  const python = path.endsWith('.py');
  if (!python && !/\.(?:m?js|ts)$/.test(path)) return 'unsupported language';
  if (/\r(?!\n)/.test(source) || (source.includes('\r\n') && /(?<!\r)\n/.test(source))) return 'mixed line endings';
  const lines = source.split(/\r?\n/);
  const ctor = python
    ? /^([a-zA-Z_]\w*)\s*=\s*((?:Async)?(?:OpenAI|Anthropic))\((.*)\)\s*$/
    : /^const\s+([a-zA-Z_]\w*)\s*=\s*new\s+(OpenAI|Anthropic)\((.*)\);?\s*$/;
  const at = lines.findIndex(line => ctor.test(line));
  if (at < 0) return 'requires a standalone default client';
  const [, name, sdk, options] = ctor.exec(lines[at]);
  const provider = sdk.endsWith('Anthropic') ? 'anthropic' : 'openai';
  const library = !python && provider === 'anthropic' ? '@anthropic-ai/sdk' : provider;
  const prefix = lines.slice(0, at).filter(line => line.trim() && !(python ? /^#/ : /^\/\//).test(line));
  if (!nativeOptions(python, provider, options, prefix)) return 'requires default credentials or a native environment key';
  // Skip only the verified environment expression when checking for secrets
  // and custom routes. Names, imports, comments and every other line count.
  const remainder = [...lines.slice(0, at), name, ...lines.slice(at + 1)].join('\n');
  if (sensitive.test(remainder) || unsafe.test(remainder)) return 'sensitive or custom configuration';
  const imported = python ? new RegExp('^from ' + library + ' import ' + sdk + '\\s*$')
    : new RegExp('^import (?:' + sdk + '|\\{\\s*' + sdk + '\\s*\\}) from ["\']' + library + '["\'];?\\s*$');
  if (provider !== call.provider || library !== call.sdk || !prefix.some(line => imported.test(line)) ||
      !prefix.every(line => python ? /^(?:from [\w.]+ )?import [\w., ]+$/.test(line)
        : /^import [\w{}, ]+ from ["'][\w@./-]+["'];?\s*$/.test(line))) return 'ambiguous SDK binding';
  const method = { chat: 'chat.completions', messages: 'messages', responses: 'responses' }[call.endpoint];
  const recorded = directRecorder(python, prefix, lines.slice(at + 1), name, source);
  const references = lines.slice(at).join('\n').match(new RegExp('\\b' + name + '\\b', 'g')) ?? [];
  const binding = new RegExp('\\b' + name + '\\b');
  if (!method || (source.match(/\b(?:Async)?(?:Anthropic|OpenAI)\b/g) ?? []).length !== 2 ||
      prefix.some(line => binding.test(python ? line.replace(/^from [\w.]+ import /, '') : line.split(' from ')[0])) ||
      references.length !== entries.length + 1 + Number(recorded) ||
      new Set(entries.map(e => e.call.line)).size !== entries.length) return 'shared or indirect client';
  const ref = new RegExp('(?:^|[\\s=(])' + name + '\\.' + method.replace('.', '\\.') + '\\.create\\s*\\(');
  if (entries.some(e => e.call.line <= at + 1 || !ref.test(lines[e.call.line - 1]))) return 'indirect call';
  if (!python && entries.some(e => !singleRequest(lines, e.call.line - 1, ref))) return 'dynamic model or request options';
  const literals = [...source.matchAll(/\bmodel["']?\s*[:=]\s*["']([\w./:-]+)["']\s*(?=[,})])/g)];
  if (literals.length !== entries.length || literals.some(m => m[1] !== row.model) ||
      (source.match(/\bmodel["']?\s*[:=]/g) ?? []).length !== entries.length) return 'dynamic model or request options';
  const before = lines[at];
  const add = replacement(python, name, sdk, before, options);
  lines.splice(at, 1, ...add);
  const edit = { path, model: row.model, provider, endpoint: call.endpoint,
    diff: ['--- a/' + path, '+++ b/' + path, '@@ -' + (at + 1) + ',1 +' + (at + 1) + ',' + add.length + ' @@',
      '-' + before, ...add.map(line => '+' + line)].join('\n') };
  // Raw file contents stay local and are omitted by JSON.stringify.
  return Object.defineProperties(edit, {
    source: { value: source },
    after: { value: lines.join(source.includes('\r\n') ? '\r\n' : '\n') },
  });
}

async function readSource(file) {
  const stat = await lstat(file);
  if (!stat.isFile() || stat.nlink !== 1 || stat.size > 1024 * 1024 || await realpath(file) !== file) throw new Error();
  return { source: await readFile(file, 'utf8'), mode: stat.mode & 0o777 };
}

function safePath(path) {
  return typeof path === 'string' && /^[\w][\w. /-]*$/.test(path) &&
    !path.split('/').some(part => !part || part === '..' || part === '.') && !sensitive.test(path);
}

export async function applyEdit(root, edit) {
  if (!safePath(edit?.path) || typeof edit.source !== 'string' || typeof edit.after !== 'string' ||
      !(await lstat(root)).isDirectory()) throw new Error('Unsafe migration target.');
  const file = join(await realpath(root), edit.path);
  const { source, mode } = await readSource(file);
  if (source !== edit.source) throw new Error('Source changed. Preview again before applying.');
  const temp = file + '.' + randomUUID();
  const handle = await open(temp, 'wx', 0o600);
  try {
    try { await handle.writeFile(edit.after); await handle.chmod(mode); }
    finally { await handle.close(); }
    if ((await readSource(file)).source !== source) throw new Error('Source changed while applying.');
    await rename(temp, file);
  } finally { await rm(temp, { force: true }); }
}

// Only --apply --pr may reach Git/GitHub. Build from the verified remote tip
// and approved in-memory blobs. Never stage the working tree or push local history.
async function preparePR(root, edits) {
  const env = { ...process.env, GH_HOST: 'github.com', GH_PROMPT_DISABLED: '1', GIT_TERMINAL_PROMPT: '0' };
  const run = (cmd, args, input) => execFileSync(cmd, args, {
    cwd: root, env, input, encoding: 'utf8', stdio: ['pipe', 'pipe', 'pipe'], timeout: 60000,
  }).trim();
  const git = (...args) => run('git', ['-c', 'core.fsmonitor=false', ...args]);
  const gh = (...args) => run('gh', args);
  const remote = git('remote', 'get-url', '--push', '--all', 'origin');
  const match = /^(?:https:\/\/github\.com\/|git@github\.com:)([\w-]+\/[\w.-]+?)(?:\.git)?$/.exec(remote);
  if (!match || git('rev-parse', '--show-toplevel') !== root || git('status', '--porcelain')) throw new Error();
  const repo = match[1];
  const base = git('symbolic-ref', '--short', 'HEAD');
  const parent = git('rev-parse', 'HEAD');
  if (!/^[\w][\w./-]*$/.test(base) || !/^[0-9a-f]{40}$/.test(parent) ||
      gh('repo', 'view', repo, '--json', 'defaultBranchRef', '--jq', '.defaultBranchRef.name') !== base ||
      gh('api', 'repos/' + repo + '/commits/' + base, '--jq', '.sha') !== parent) throw new Error();
  const directory = await mkdtemp(join(tmpdir(), 'reduce-ai-costs-'));
  const branch = 'cheaper-inference-' + randomUUID();
  const title = 'Add opt-in Cheaper Inference routing';
  let commit;
  try {
    env.GIT_INDEX_FILE = join(directory, 'index');
    git('read-tree', parent);
    for (const edit of edits) {
      const mode = git('ls-tree', parent, '--', edit.path).split(' ')[0];
      if (!/^100(?:644|755)$/.test(mode) ||
          git('rev-parse', parent + ':' + edit.path) !== run('git', ['hash-object', '--stdin'], edit.source)) throw new Error();
      const oid = run('git', ['hash-object', '-w', '--stdin'], edit.after);
      git('update-index', '--cacheinfo', mode, oid, edit.path);
    }
    commit = git('commit-tree', git('write-tree'), '-p', parent, '-m', title);
  } finally { await rm(directory, { recursive: true, force: true }); }
  return () => {
    console.log('Publishing branch ' + branch + ' to ' + repo + '.');
    git('push', '--no-follow-tags', '--recurse-submodules=no', remote, commit + ':refs/heads/' + branch);
    const url = gh('pr', 'create', '--draft', '--repo', repo, '--base', base, '--head', branch,
      '--title', title, '--body', 'Off by default. Verify SDK compatibility and billing before enabling on one worker. Unset CHEAPER_INFERENCE_ENABLED and restart to roll back.');
    console.log(/^https:\/\/github\.com\/[\w-]+\/[\w.-]+\/pull\/\d+$/.test(url) ? url : 'Draft PR created.');
  };
}

export async function planMigration(root, catalog, model, auditedCalls) {
  const { isDeepStrictEqual } = await import('node:util');
  const sources = new Map(), imported = new Set(['__init__']);
  function onSource(source, path) {
    sources.set(path, source);
    if (!path.endsWith('.py')) return;
    // Python exposes module-level clients even without an explicit export.
    for (const line of source.matchAll(/\b(?:from|import)\s+[\w., ()\\]+/g)) {
      for (const word of line[0].match(/\w+/g)) imported.add(word);
    }
  }
  let result, inventory;
  try {
    inventory = await scan(root, {}, { onSource });
    root = await realpath(root);
    result = compare(inventory, catalog);
  } catch { throw new Error('Cannot scan the application or read the catalog. Check --root and --catalog.'); }
  if (auditedCalls && !isDeepStrictEqual(auditedCalls, inventory.calls))
    throw new Error('Source calls changed during the audit. Review the files and repeat the preview.');
  if (result.warnings.length) throw new Error('Incomplete scan. Resolve skipped files before automatic migration.');
  const files = new Map();
  for (const row of result.rows) for (const call of row.calls) {
    if (!files.has(call.path)) files.set(call.path, []);
    files.get(call.path).push({ row, call });
  }
  const edits = [], skipped = [];
  for (const [path, entries] of files) {
    if (model !== undefined && !entries.some(e => e.row.model === model)) continue;
    if (!safePath(path)) {
      skipped.push({ path: null, reason: 'unsafe path' });
      continue;
    }
    let edit;
    try {
      if (path.endsWith('.py') && imported.has(basename(path, '.py'))) edit = 'potentially shared Python module';
      else {
        const { source } = await readSource(join(root, path));
        if (source !== sources.get(path)) throw new Error();
        edit = plan(source, path, entries);
      }
    } catch { edit = 'unreadable, changed or unsafe file'; }
    if (typeof edit === 'string') skipped.push({ path, reason: edit });
    else edits.push(edit);
  }
  return { edits, skipped };
}

export async function runMigration(argv) {
  let args;
  try {
    args = parseArgs({ args: argv, options: {
      root: { type: 'string', default: '.' }, catalog: { type: 'string' }, model: { type: 'string' },
      apply: { type: 'boolean' }, pr: { type: 'boolean' }, help: { type: 'boolean' },
    } }).values;
  } catch { throw new Error('Invalid migration options. See migrate --help.'); }
  if (args.help) return console.log(help);
  if (args.pr && !args.apply) throw new Error('--pr requires --apply and permission to publish a branch.');
  let catalog, root;
  try {
    catalog = await prices(args.catalog);
    root = await realpath(args.root);
  } catch { throw new Error('Cannot load the application or catalog. Check --root and --catalog.'); }
  const { edits, skipped } = await planMigration(args.root, catalog, args.model);
  for (const { path, reason } of skipped)
    console.log(path ? 'Skipped ' + path + ' (' + reason + ').' : 'Skipped an unsafe path.');
  if (!edits.length) return console.log('No eligible clients. Review the audit and isolate a supported client manually.');
  for (const edit of edits) console.log(edit.diff);
  if (!args.apply) return console.log('Preview only. Review prices and client scope, then use --apply to write locally.');
  if (!args.model && new Set(edits.map(e => e.model)).size > 1) {
    throw new Error('Several models qualify. Use --model ID to apply one at a time.');
  }
  let publish;
  if (args.pr) {
    try { publish = await preparePR(root, edits); }
    catch { throw new Error('PR preflight failed. Use a clean, up-to-date GitHub default branch, tracked files and authenticated gh.'); }
  }
  for (const edit of edits) {
    try { await applyEdit(root, edit); }
    catch { throw new Error('Write stopped. Check permissions and review any changes already applied.'); }
    console.log('Updated ' + edit.path);
  }
  console.log('Off by default. Set CHEAPER_INFERENCE_API_KEY and CHEAPER_INFERENCE_ENABLED=1 on one worker. Unset the flag and restart to roll back.');
  if (publish) {
    try { publish(); }
    catch { throw new Error('Local changes applied. Check the remote branch and PR before retrying publication.'); }
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  runMigration(process.argv.slice(2)).catch(err => { console.error(err.message); process.exitCode = 1; });
}
