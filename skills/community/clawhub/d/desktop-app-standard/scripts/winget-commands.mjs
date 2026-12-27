import {bashPublication, bashSubmission} from './winget-bash.mjs';

// Inspect the command forms used by the release workflows without executing a shell.
function dialect(shell, runner) {
  const program = String(shell ?? '').split(/\s/)[0].split(/[/\\]/).pop().replace(/\.exe$/i, '').toLowerCase();
  if (program === 'cmd') return 'cmd';
  if (['pwsh', 'powershell'].includes(program)) return 'pwsh';
  if (program && !['bash', 'sh'].includes(program)) return 'other';
  return !program && /windows/i.test(runner) ? 'pwsh' : 'sh';
}

function runShell(step, job, workflow) {
  return step.shell ?? job.defaults?.run?.shell ?? workflow.defaults?.run?.shell;
}

// Windows run steps use a separate command syntax from the Bash AST.
function windowsCommands(script, shell) {
  if (typeof script !== 'string') return [];
  script = script.replace(/\r\n/g, '\n');
  const result = [];
  const escape = {pwsh: '`', cmd: '^'}[shell];
  let words = [], word = '', inWord = false, quote = '', start = 0, previous = '';
  function finishWord() {
    if (inWord) words.push(word);
    word = ''; inWord = false;
  }
  function finish(end, separator) {
    finishWord();
    if (words.length) result.push({words, raw: script.slice(start, end).trim(), previous, separator});
    if (words.length || separator !== '\n') previous = separator;
    words = [];
  }
  for (let i = 0; i < script.length; i++) {
    const ch = script[i], next = script[i + 1];
    if (ch === escape && next && quote !== "'" && !(shell === 'cmd' && quote)) {
      i++;
      if (next !== '\n') { word += next; inWord = true; }
      continue;
    }
    if (ch === quote) { quote = ''; continue; }
    if (!quote && (ch === '"' || (ch === "'" && shell !== 'cmd'))) {
      quote = ch; inWord = true; continue;
    }
    if (!quote) {
      if (shell !== 'cmd' && ch === '#' && !inWord) {
        const end = script.indexOf('\n', i);
        finish(i, '\n'); i = end < 0 ? script.length : end; start = i + 1; continue;
      }
      const pair = script.slice(i, i + 2);
      const chain = pair === '&&' || pair === '||';
      if (chain || ch === '\n' || ch === '|' || (ch === ';' && shell !== 'cmd') ||
          (ch === '&' && shell !== 'pwsh' && !/[<>]/.test(script[i - 1]))) {
        const separator = chain ? pair : ch;
        finish(i, separator); i += separator.length - 1; start = i + 1; continue;
      }
      if (/\s/.test(ch)) { finishWord(); continue; }
    }
    inWord = true; word += ch;
  }
  finish(script.length, '');
  return result;
}

const releaseValues = new Set([
  '-n', '--notes', '-F', '--notes-file', '-t', '--title', '-R', '--repo', '--target',
  '--tag', '--discussion-category', '--notes-start-tag',
]);
const fieldFlags = new Set(['-f', '-F', '--field', '--raw-field']);
const apiValues = new Set([...fieldFlags, '-X', '--method', '-H', '--header', '-q', '--jq',
  '-p', '--preview', '-t', '--template', '--hostname', '--cache', '--input']);

export function parseGhRelease(args) {
  const [subcommand, operation] = args;
  const api = subcommand === 'api';
  if (!api && subcommand !== 'release') return;
  let draft = api || operation === 'edit';
  let endpoint, method, input, fields = false;
  const values = api ? apiValues : releaseValues;
  for (let i = api ? 1 : 2; i < args.length; i++) {
    const arg = args[i];
    if (arg === '--') break;
    const attached = api && /^(-[XFf])([^=].*)$/s.exec(arg);
    const [flag, inline] = attached ? attached.slice(1) : arg.split(/=(.*)/s);
    if (flag === '--help' || flag === '-h') return;
    if (values.has(flag)) {
      const value = inline ?? args[++i];
      if (value === undefined) return;
      if (flag === '-X' || flag === '--method') method = value.toUpperCase();
      if (flag === '--input') input = value;
      if (api && fieldFlags.has(flag)) fields = true;
      if (api && fieldFlags.has(flag) && value?.startsWith('draft=')) draft = value !== 'draft=false' || ['-f', '--raw-field'].includes(flag);
    } else if (!api && (flag === '--draft' || (operation === 'create' && flag === '-d'))) {
      draft = inline !== 'false';
    } else if (api && !arg.startsWith('-') && !endpoint) endpoint = arg;
  }
  if (api) method ??= fields || input ? 'POST' : 'GET';
  return {api, operation, draft, endpoint, method, input};
}

function ghPublication(args) {
  const parsed = parseGhRelease(args);
  if (!parsed) return 'none';
  const {api, operation, draft, method, input} = parsed;
  if (!api && !['create', 'edit'].includes(operation)) return 'none';
  if (api && !draft) {
    let {endpoint} = parsed;
    // With --input fields go in the query string. GET fields are also query parameters.
    if (input || !endpoint) return 'none';
    let dynamicHost = false;
    const absolute = /^([a-z][a-z0-9+.-]*):\/\/([^/?#]*)(.*)$/i.exec(endpoint);
    if (absolute) {
      const [, scheme, authority, rest] = absolute;
      if (scheme.toLowerCase() !== 'https') return 'none';
      dynamicHost = authority.includes('$');
      if (dynamicHost) {
        if (authority.includes('@')) return 'none';
        endpoint = rest;
      } else {
        if (!URL.canParse(endpoint)) return 'none';
        const url = new URL(endpoint);
        if (url.origin !== 'https://api.github.com' || url.username || url.password) return 'none';
        endpoint = url.pathname;
      }
    }
    const path = endpoint.split(/[?#]/, 1)[0].replace(/^\//, '');
    const release = /^repos\/(?:[^/?#]+\/[^/?#]+|\$GITHUB_REPOSITORY|\$\{GITHUB_REPOSITORY\}|\$env:GITHUB_REPOSITORY)\/releases(?:\/([^/?#]+))?$/.exec(path);
    if (release) {
      const create = !release[1] && method === 'POST';
      const edit = method === 'PATCH' && /^(?:\d+|\$\w+|\$\{\w+\})$/.test(release[1]);
      if (create || edit) return dynamicHost ? 'unknown' : 'public';
    }
    return ['PATCH', 'POST'].includes(method) && path.includes('$') ? 'unknown' : 'none';
  }
  return draft ? 'none' : 'public';
}

function windowsExecutable(command, shell) {
  let {words, raw} = command;
  if (shell === 'pwsh') {
    const assignment = /^\$[\w:]+\s*=\s*/.exec(raw);
    if (assignment) {
      raw = raw.slice(assignment[0].length);
      words = windowsCommands(raw, shell)[0]?.words ?? [];
    }
    if (words[0] === '&') return words.slice(1);
    if (/^['"]/.test(raw)) return [];
  }
  return words;
}

function publishes([program, ...args]) {
  if (/^(?:gh|gh\.exe)$/i.test(program)) return ghPublication(args);
  if (/^node(?:\.exe)?$/i.test(program) && /(?:^|[/\\])release-state\.mjs$/i.test(args[0]) &&
      args[1] === 'publish') return 'public';
  const scriptArgs = /^(?:pwsh|powershell)(?:\.exe)?$/i.test(program) ? args : [program, ...args];
  const offset = /^-File$/i.test(scriptArgs[0]) ? 1 : 0;
  if (/(?:^|[/\\])publish-release\.ps1$/i.test(scriptArgs[offset]) &&
      scriptArgs.some((arg, i) => /^-Phase$/i.test(arg) && /^Publish$/i.test(scriptArgs[i + 1]))) return 'public';
  return 'none';
}

function windowsPublication(script, shell, builtin) {
  const list = windowsCommands(script, shell);
  // Literal Write-Host messages leave the runner's $LASTEXITCODE untouched.
  let lastNative = list.length - 1;
  if (shell === 'pwsh' && builtin) {
    while (lastNative >= 0 && /^Write-Host(?:\s+(?:[\w.-]+|'[^']*'|"[^"$`]*"))*\s*$/i.test(list[lastNative].raw))
      lastNative--;
  }
  let result = 'none';
  let tail = lastNative;
  while (tail > 0 && list[tail].previous === '&&') tail--;
  const requiredChain = tail < lastNative && !['||', '|'].includes(list[tail].previous);
  for (const [i, command] of list.entries()) {
    const status = publishes(windowsExecutable(command, shell));
    if (status === 'none') continue;
    const required = i === lastNative && !['||', '&&', '|'].includes(command.previous);
    if (status === 'public' && (shell !== 'pwsh' || builtin) && !['||', '|', '&'].includes(list[lastNative]?.separator) &&
        (required || (requiredChain && i >= tail && i <= lastNative))) return 'public';
    result = 'unknown';
  }
  return result;
}

export function runPublication(step, job, workflow) {
  const configured = runShell(step, job, workflow);
  const shell = dialect(configured, job['runs-on']);
  if (shell === 'sh') return bashPublication(step.run, configured, publishes);
  if (shell === 'other') return /\bgh\b.*\b(?:release|api)\b|release-state\.mjs|publish-release\.ps1/i.test(step.run) ? 'unknown' : 'none';
  return windowsPublication(step.run, shell, !configured || /^(?:pwsh|powershell|cmd)$/i.test(configured));
}

const hasSubmitFlag = args => args.includes('--submit') || args.includes('-s');

function submits([path, operation, ...args]) {
  const tool = path?.split(/[/\\]/).pop().toLowerCase().replace(/\.exe$/, '');
  if (!['komac', 'wingetcreate'].includes(tool) || args.some(arg => ['-h', '--help', '--dry-run'].includes(arg))) return false;
  if (operation === 'submit') return true;
  return ['new', 'update'].includes(operation) && hasSubmitFlag(args);
}

export function jobSubmission(job, workflow) {
  let status = 'none';
  for (const step of job?.steps ?? []) {
    if (/\/winget-releaser@/i.test(step.uses)) return 'submit';
    const retry = /^nick-fields\/retry@/i.test(step.uses);
    const inputs = step.with ?? {};
    const shell = dialect(retry ? inputs.shell : runShell(step, job, workflow), job['runs-on']);
    const scripts = retry ? [inputs.command, inputs.on_retry_command, inputs.new_command_on_retry] : [step.run];
    for (const script of scripts) {
      if (typeof script !== 'string') continue;
      if (shell === 'other') {
        // A quoted argument may contain semicolons. This is only a submission hint.
        const hints = script.replace(/"(?:\\.|[^"\\\r\n])*"|'[^'\r\n]*'/g, arg => arg.replaceAll(';', ' '));
        for (const [, tail] of hints.matchAll(/\b(?:komac|wingetcreate)\b([^;\r\n]*)/gi)) {
          const tokens = tail.match(/[\w.-]+/g) ?? [];
          if (tokens.includes('submit') || hasSubmitFlag(tokens)) status = 'unknown';
        }
      } else if (shell === 'sh') {
        const evidence = bashSubmission(script, submits);
        if (evidence === 'submit') return evidence;
        if (evidence === 'unknown') status = evidence;
      } else if (windowsCommands(script, shell).some(command => submits(windowsExecutable(command, shell)))) return 'submit';
    }
  }
  return status;
}
