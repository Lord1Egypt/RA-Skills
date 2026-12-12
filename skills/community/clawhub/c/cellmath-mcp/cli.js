/**
 * cellmath-mcp — one-line installer for MCP clients.
 *
 * `connect` writes a `cellmath` server entry into the configuration file of every
 * supported AI tool found on this machine, `disconnect` removes exactly that entry,
 * and `status` shows what is connected. The stdio bridge in index.js is untouched:
 * this module only runs when the first argument is one of the CLI commands.
 *
 * Rules kept by every write:
 *   - an existing config file is never replaced wholesale; only the `cellmath`
 *     key inside its `mcpServers` (or `servers`) object is added or removed,
 *     and the rest of the document is written back with its original indent;
 *   - before a file is rewritten, a copy is saved next to it as `<file>.bak`;
 *   - a file that does not parse as JSON is reported and left alone.
 *
 * Node.js built-ins only (fs, path, os) — no dependencies.
 */

import { chmodSync, copyFileSync, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { homedir, platform as osPlatform } from 'node:os';
import { dirname, join } from 'node:path';

const SERVER_NAME = 'cellmath';
const DEFAULT_MCP_URL = 'https://cellmath.ai.studio/api/mcp';
const COMMANDS = new Set(['connect', 'disconnect', 'status', 'help', '--help', '-h', '--version', '-v']);
const BACKUP_SUFFIX = '.bak';

/* ------------------------------------------------------------------ helpers */

function isPlainObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function homePath(...parts) {
  return join(homedir(), ...parts);
}

function pathExists(target) {
  try {
    return existsSync(target);
  } catch {
    return false;
  }
}

/** Show a path relative to the home directory, so output stays readable. */
function prettyPath(target) {
  const home = homedir();
  const separator = target.includes('\\') && !target.includes('/') ? '\\' : '/';
  const prefix = home.endsWith(separator) ? home : home + separator;
  return target.startsWith(prefix) ? `~${target.slice(home.length)}` : target;
}

function detectIndent(raw) {
  const match = raw.match(/\n([ \t]+)\S/);
  if (!match) return 2;
  const whitespace = match[1];
  if (whitespace.includes('\t')) return '\t';
  return Math.min(Math.max(whitespace.length, 1), 8);
}

/** Serialise with the same shape the file already had (indent width, minified, trailing newline). */
function serializeJson(value, originalRaw) {
  if (originalRaw === null) {
    return `${JSON.stringify(value, null, 2)}\n`;
  }
  if (!originalRaw.includes('\n') && originalRaw.trim().length > 2) {
    return JSON.stringify(value);
  }
  const indent = detectIndent(originalRaw);
  const endsWithNewline = /\n$/.test(originalRaw);
  return JSON.stringify(value, null, indent) + (endsWithNewline ? '\n' : '');
}

function redactKey(text, apiKey) {
  if (!apiKey) return text;
  return String(text).split(apiKey).join('[redacted]');
}

/* ------------------------------------------------------- target definitions */

function envValue(env, name) {
  const value = env[name];
  return typeof value === 'string' && value.trim() ? value : null;
}

function codeUserDir(env, plat) {
  if (plat === 'darwin') return homePath('Library', 'Application Support', 'Code', 'User');
  if (plat === 'win32') {
    const appData = envValue(env, 'APPDATA') ?? homePath('AppData', 'Roaming');
    return join(appData, 'Code', 'User');
  }
  const configHome = envValue(env, 'XDG_CONFIG_HOME') ?? homePath('.config');
  return join(configHome, 'Code', 'User');
}

function codeInsidersUserDir(env, plat) {
  if (plat === 'darwin') return homePath('Library', 'Application Support', 'Code - Insiders', 'User');
  if (plat === 'win32') {
    const appData = envValue(env, 'APPDATA') ?? homePath('AppData', 'Roaming');
    return join(appData, 'Code - Insiders', 'User');
  }
  const configHome = envValue(env, 'XDG_CONFIG_HOME') ?? homePath('.config');
  return join(configHome, 'Code - Insiders', 'User');
}

function claudeDesktopDir(env, plat) {
  if (plat === 'darwin') return homePath('Library', 'Application Support', 'Claude');
  if (plat === 'win32') {
    const appData = envValue(env, 'APPDATA') ?? homePath('AppData', 'Roaming');
    return join(appData, 'Claude');
  }
  const configHome = envValue(env, 'XDG_CONFIG_HOME') ?? homePath('.config');
  return join(configHome, 'Claude');
}

function devinConfigDir(env, plat) {
  if (plat === 'win32') {
    const appData = envValue(env, 'APPDATA') ?? homePath('AppData', 'Roaming');
    return join(appData, 'devin');
  }
  const configHome = envValue(env, 'XDG_CONFIG_HOME') ?? homePath('.config');
  return join(configHome, 'devin');
}

/** Remote HTTP entry in the shape each client documents. */
function httpEntry(targetId, url, apiKey) {
  const headers = apiKey ? { Authorization: `Bearer ${apiKey}` } : undefined;
  switch (targetId) {
    case 'claude-code':
    case 'vscode':
      return { type: 'http', url, ...(headers ? { headers } : {}) };
    case 'gemini-cli':
      return { httpUrl: url, ...(headers ? { headers } : {}) };
    case 'windsurf':
      return { serverUrl: url, ...(headers ? { headers } : {}) };
    case 'cursor':
    default:
      return { url, ...(headers ? { headers } : {}) };
  }
}

/**
 * Claude Desktop's claude_desktop_config.json is a stdio-only file: a `url` there is
 * dropped by the app on load. The official route for a remote server is a custom
 * connector in the UI; for a file-based setup the mcp-remote stdio shim is used.
 */
function claudeDesktopEntry(url, apiKey, plat) {
  const args = ['-y', 'mcp-remote', url];
  if (apiKey) {
    args.push('--header', `Authorization: Bearer ${apiKey}`);
  }
  if (plat === 'win32') {
    return { command: 'cmd', args: ['/c', 'npx', ...args] };
  }
  return { command: 'npx', args };
}

function buildTargets({ url, apiKey, env = process.env, plat = osPlatform() }) {
  const claudeConfigDir = envValue(env, 'CLAUDE_CONFIG_DIR');

  return [
    {
      id: 'claude-code',
      label: 'Claude Code',
      markers: [claudeConfigDir ?? homePath('.claude.json'), claudeConfigDir ?? homePath('.claude')],
      files: [
        { path: claudeConfigDir ? join(claudeConfigDir, '.claude.json') : homePath('.claude.json'), container: 'mcpServers' },
      ],
      entry: () => httpEntry('claude-code', url, apiKey),
      note: 'user scope — every project',
    },
    {
      id: 'cursor',
      label: 'Cursor',
      markers: [homePath('.cursor')],
      files: [{ path: homePath('.cursor', 'mcp.json'), container: 'mcpServers' }],
      entry: () => httpEntry('cursor', url, apiKey),
      note: 'user scope — every workspace',
    },
    {
      id: 'gemini-cli',
      label: 'Gemini CLI',
      markers: [homePath('.gemini')],
      files: [{ path: homePath('.gemini', 'settings.json'), container: 'mcpServers' }],
      entry: () => httpEntry('gemini-cli', url, apiKey),
      note: 'httpUrl = Streamable HTTP',
    },
    {
      id: 'windsurf',
      label: 'Windsurf',
      markers: [homePath('.codeium', 'windsurf'), devinConfigDir(env, plat)],
      files: [
        { path: homePath('.codeium', 'windsurf', 'mcp_config.json'), container: 'mcpServers' },
        { path: join(devinConfigDir(env, plat), 'mcp_config.json'), container: 'mcpServers' },
      ],
      entry: () => httpEntry('windsurf', url, apiKey),
      note: 'serverUrl = remote server',
    },
    {
      id: 'vscode',
      label: 'VS Code Copilot',
      markers: [
        codeUserDir(env, plat),
        codeInsidersUserDir(env, plat),
        homePath('.vscode'),
        homePath('.copilot'),
      ],
      files: [
        { path: join(codeUserDir(env, plat), 'mcp.json'), container: 'servers' },
        { path: join(codeInsidersUserDir(env, plat), 'mcp.json'), container: 'servers' },
        { path: homePath('.copilot', 'mcp-config.json'), container: 'mcpServers' },
      ],
      entry: () => httpEntry('vscode', url, apiKey),
      note: 'user mcp.json — every workspace',
    },
    {
      id: 'claude-desktop',
      label: 'Claude Desktop',
      markers: [claudeDesktopDir(env, plat)],
      files: [{ path: join(claudeDesktopDir(env, plat), 'claude_desktop_config.json'), container: 'mcpServers' }],
      entry: () => claudeDesktopEntry(url, apiKey, plat),
      note: 'stdio via mcp-remote (the file has no url field)',
    },
  ];
}

/** Pick the file to act on: the first one that exists, otherwise the default. */
function pickFile(target) {
  const existing = target.files.find((file) => pathExists(file.path));
  return existing ?? target.files[0];
}

function isDetected(target) {
  if (target.files.some((file) => pathExists(file.path))) return true;
  return target.markers.some((marker) => pathExists(marker));
}

/* --------------------------------------------------------- file inspection */

function readConfig(filePath) {
  const state = { path: filePath, exists: false, raw: null, data: null, error: null, mode: null };
  let raw;
  try {
    raw = readFileSync(filePath, 'utf8');
  } catch (error) {
    if (error && error.code === 'ENOENT') return state;
    state.error = `cannot read file (${error.code ?? 'error'})`;
    return state;
  }
  state.exists = true;
  state.raw = raw;
  try {
    state.mode = statSync(filePath).mode & 0o777;
  } catch {
    state.mode = null;
  }
  if (!raw.trim()) {
    state.data = {};
    return state;
  }
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch (error) {
    state.error = `invalid JSON, left untouched (${error.message})`;
    return state;
  }
  if (!isPlainObject(parsed)) {
    state.error = 'top-level JSON value is not an object, left untouched';
    return state;
  }
  state.data = parsed;
  return state;
}

function containerOf(state, containerKey) {
  const value = state.data?.[containerKey];
  if (value === undefined) return { ok: true, value: {} };
  if (!isPlainObject(value)) {
    return { ok: false, value: null };
  }
  return { ok: true, value };
}

function entryUrl(entry) {
  if (!isPlainObject(entry)) return null;
  const direct = entry.url ?? entry.httpUrl ?? entry.serverUrl;
  if (typeof direct === 'string' && direct) return direct;
  if (Array.isArray(entry.args)) {
    const found = entry.args.find((arg) => typeof arg === 'string' && /^https?:\/\//.test(arg));
    if (found) return found;
  }
  return null;
}

function hasAuthHeader(entry) {
  if (!isPlainObject(entry)) return false;
  if (isPlainObject(entry.headers)) {
    return Object.keys(entry.headers).some((name) => {
      if (name.toLowerCase() !== 'authorization') return false;
      const value = entry.headers[name];
      return typeof value === 'string' && value.length > 0;
    });
  }
  if (Array.isArray(entry.args)) {
    return entry.args.some((arg) => typeof arg === 'string' && /^authorization:\s*bearer/i.test(arg.trim()));
  }
  return false;
}

/* ------------------------------------------------------------------- write */

function writeConfig(state, nextData) {
  const nextRaw = serializeJson(nextData, state.raw);
  if (state.exists && nextRaw === state.raw) {
    return { written: false, backup: null, changed: false };
  }
  const parent = dirname(state.path);
  if (!pathExists(parent)) {
    mkdirSync(parent, { recursive: true });
  }
  let backup = null;
  if (state.exists) {
    backup = `${state.path}${BACKUP_SUFFIX}`;
    copyFileSync(state.path, backup);
  }
  writeFileSync(state.path, nextRaw, 'utf8');
  if (state.exists && state.mode !== null) {
    try {
      chmodSync(state.path, state.mode);
    } catch {
      // permission bits are best-effort (Windows, exotic filesystems)
    }
  }
  return { written: true, backup, changed: true };
}

/* --------------------------------------------------------------- commands */

function usage() {
  return `cellmath-mcp — connect your AI tools to CellMath in one line

Usage:
  npx github:ymchominzzo/cellmath-mcp connect      [options]
  npx github:ymchominzzo/cellmath-mcp status       [options]
  npx github:ymchominzzo/cellmath-mcp disconnect   [options]

Options:
  --url <url>        MCP endpoint (default: ${DEFAULT_MCP_URL})
  --api-key <key>    send "Authorization: Bearer <key>" instead of OAuth sign-in
  --target <ids>     only these tools: ${buildTargets({ url: DEFAULT_MCP_URL, apiKey: null })
    .map((target) => target.id)
    .join(', ')}
  --dry-run, -n      print what would change; write nothing
  --help, -h         show this help
  --version, -v      print the version

Without a command, the same file runs the stdio <-> Streamable HTTP bridge
(CELLMATH_MCP_URL + CELLMATH_API_KEY in the environment).
`;
}

function parseOptions(args) {
  const options = { dryRun: false, apiKey: null, url: null, targets: null, help: false };
  for (let index = 0; index < args.length; index += 1) {
    const arg = args[index];
    if (arg === '--dry-run' || arg === '-n') {
      options.dryRun = true;
    } else if (arg === '--help' || arg === '-h') {
      options.help = true;
    } else if (arg === '--api-key') {
      options.apiKey = args[index + 1] ?? '';
      index += 1;
    } else if (arg.startsWith('--api-key=')) {
      options.apiKey = arg.slice('--api-key='.length);
    } else if (arg === '--url') {
      options.url = args[index + 1] ?? '';
      index += 1;
    } else if (arg.startsWith('--url=')) {
      options.url = arg.slice('--url='.length);
    } else if (arg === '--target' || arg === '-t') {
      options.targets = args[index + 1] ?? '';
      index += 1;
    } else if (arg.startsWith('--target=')) {
      options.targets = arg.slice('--target='.length);
    } else {
      throw new Error(`unknown option: ${arg}`);
    }
  }
  return options;
}

function resolveUrl(options) {
  const fromEnv = (process.env.CELLMATH_MCP_URL ?? '').trim();
  const url = (options.url ?? (fromEnv || DEFAULT_MCP_URL)).trim();
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    throw new Error(`--url is not a valid URL: ${url}`);
  }
  if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
    throw new Error('--url must use http:// or https://');
  }
  return url;
}

function selectTargets(targets, wanted) {
  if (!wanted) return targets;
  const ids = wanted
    .split(',')
    .map((value) => value.trim().toLowerCase())
    .filter(Boolean);
  const known = new Set(targets.map((target) => target.id));
  const unknown = ids.filter((id) => !known.has(id));
  if (unknown.length > 0) {
    throw new Error(`unknown --target: ${unknown.join(', ')} (known: ${[...known].join(', ')})`);
  }
  return targets.filter((target) => ids.includes(target.id));
}

function pad(value, width) {
  return String(value).padEnd(width, ' ');
}

function printEntry(entry) {
  return JSON.stringify(entry, null, 2)
    .split('\n')
    .map((line) => `      ${line}`)
    .join('\n');
}

function commandConnect(options) {
  const url = resolveUrl(options);
  const apiKey = (options.apiKey ?? '').trim() || null;
  const targets = selectTargets(buildTargets({ url, apiKey }), options.targets);
  const lines = [];

  lines.push(`cellmath-mcp connect${options.dryRun ? ' (dry run — nothing is written)' : ''}`);
  lines.push(`  endpoint : ${url}`);
  lines.push(`  auth     : ${apiKey ? 'Authorization: Bearer <key> (written to the config)' : 'OAuth 2.1 (the client signs in in the browser)'}`);
  lines.push('');

  let changed = 0;
  let unchanged = 0;
  let skipped = 0;

  for (const target of targets) {
    const file = pickFile(target);
    const shown = prettyPath(file.path);

    if (!isDetected(target)) {
      skipped += 1;
      lines.push(`  ${target.label}: not detected on this machine — skipped`);
      continue;
    }

    const state = readConfig(file.path);
    if (state.error) {
      skipped += 1;
      lines.push(`  ${target.label}: ${shown}`);
      lines.push(`      ${state.error}`);
      continue;
    }

    const container = containerOf(state, file.container);
    if (!container.ok) {
      skipped += 1;
      lines.push(`  ${target.label}: ${shown}`);
      lines.push(`      "${file.container}" is not a JSON object — left untouched`);
      continue;
    }

    const entry = target.entry();
    const existing = container.value[SERVER_NAME];
    const nextData = JSON.parse(JSON.stringify(state.data ?? {}));
    nextData[file.container] = { ...container.value, [SERVER_NAME]: entry };

    const same = existing !== undefined && JSON.stringify(existing) === JSON.stringify(entry);
    const result = options.dryRun
      ? { written: false, backup: null, changed: !same }
      : writeConfig(state, nextData);

    lines.push(`  ${target.label}: ${shown}`);
    lines.push(`      transport : ${target.note}`);
    if (same) {
      unchanged += 1;
      lines.push('      action    : already connected — no change');
    } else if (options.dryRun) {
      changed += 1;
      lines.push(`      action    : would ${state.exists ? (existing ? 'update' : 'add') : 'create file and add'} ${SERVER_NAME}`);
      if (state.exists) lines.push(`      backup    : ${prettyPath(`${file.path}${BACKUP_SUFFIX}`)} would be written first`);
      lines.push('      entry     :');
      lines.push(printEntry(entry));
    } else if (result.changed) {
      changed += 1;
      lines.push(`      action    : ${state.exists ? (existing ? 'updated' : 'added') : 'created file and added'} ${SERVER_NAME}`);
      if (result.backup) lines.push(`      backup    : ${prettyPath(result.backup)}`);
      lines.push('      entry     :');
      lines.push(printEntry(entry));
    }
  }

  lines.push('');
  lines.push(
    options.dryRun
      ? `Dry run: ${changed} tool(s) would change, ${unchanged} already connected, ${skipped} skipped.`
      : `Done: ${changed} tool(s) connected, ${unchanged} already connected, ${skipped} skipped.`,
  );
  if (changed > 0 && !options.dryRun) {
    lines.push('');
    lines.push('Next:');
    if (apiKey) lines.push('  - the API key is stored in those config files; keep them out of version control');
    else lines.push('  - restart the tool and approve the OAuth sign-in prompt for "cellmath" when it appears');
    lines.push('  - Claude Code: run `claude mcp list` (or /mcp) to see the server');
    lines.push('  - Claude Desktop: the app starts `npx mcp-remote`; the first launch opens a browser sign-in');
  }
  process.stdout.write(redactKey(lines.join('\n'), apiKey) + '\n');
  return 0;
}

function commandDisconnect(options) {
  const url = resolveUrl(options);
  const targets = selectTargets(buildTargets({ url, apiKey: null }), options.targets);
  const lines = [];

  lines.push(`cellmath-mcp disconnect${options.dryRun ? ' (dry run — nothing is written)' : ''}`);
  lines.push('');

  let removed = 0;
  let absent = 0;
  let skipped = 0;

  for (const target of targets) {
    if (!isDetected(target)) {
      skipped += 1;
      lines.push(`  ${target.label}: not detected on this machine — skipped`);
      continue;
    }
    const file = pickFile(target);
    const shown = prettyPath(file.path);
    const state = readConfig(file.path);
    if (state.error) {
      skipped += 1;
      lines.push(`  ${target.label}: ${shown}`);
      lines.push(`      ${state.error}`);
      continue;
    }
    if (!state.exists) {
      absent += 1;
      lines.push(`  ${target.label}: ${shown}`);
      lines.push('      no config file yet — nothing to remove');
      continue;
    }
    const container = containerOf(state, file.container);
    if (!container.ok) {
      skipped += 1;
      lines.push(`  ${target.label}: ${shown}`);
      lines.push(`      "${file.container}" is not a JSON object — left untouched`);
      continue;
    }
    if (!(SERVER_NAME in container.value)) {
      absent += 1;
      lines.push(`  ${target.label}: ${shown}`);
      lines.push(`      not connected — no change`);
      continue;
    }

    const nextData = JSON.parse(JSON.stringify(state.data));
    const nextContainer = { ...container.value };
    delete nextContainer[SERVER_NAME];
    nextData[file.container] = nextContainer;

    if (options.dryRun) {
      removed += 1;
      lines.push(`  ${target.label}: ${shown}`);
      lines.push(`      action    : would remove ${SERVER_NAME}`);
      if (pathExists(`${file.path}${BACKUP_SUFFIX}`)) lines.push(`      backup    : ${prettyPath(`${file.path}${BACKUP_SUFFIX}`)}`);

      continue;
    }

    const result = writeConfig(state, nextData);
    if (result.changed) {
      removed += 1;
      lines.push(`  ${target.label}: ${shown}`);
      lines.push(`      action    : removed ${SERVER_NAME}`);
      if (result.backup) lines.push(`      backup    : ${prettyPath(result.backup)}`);
    } else {
      absent += 1;
    }
  }

  lines.push('');
  lines.push(
    options.dryRun
      ? `Dry run: ${removed} tool(s) would be disconnected, ${absent} not connected, ${skipped} skipped.`
      : `Done: ${removed} tool(s) disconnected, ${absent} not connected, ${skipped} skipped.`,
  );
  process.stdout.write(lines.join('\n') + '\n');
  return 0;
}

function commandStatus(options) {
  const url = resolveUrl(options);
  const targets = selectTargets(buildTargets({ url, apiKey: null }), options.targets);
  const rows = [];

  for (const target of targets) {
    const file = pickFile(target);
    const detected = isDetected(target);
    if (!detected) {
      rows.push({ tool: target.label, config: '—', detected: false, status: 'not detected', note: '' });
      continue;
    }
    const state = readConfig(file.path);
    const shown = prettyPath(file.path);
    if (state.error) {
      rows.push({ tool: target.label, config: shown, detected: true, status: 'error', note: state.error });
      continue;
    }
    const container = containerOf(state, file.container);
    if (!container.ok) {
      rows.push({ tool: target.label, config: shown, detected: true, status: 'error', note: `"${file.container}" is not an object` });
      continue;
    }
    const entry = container.value[SERVER_NAME];
    if (entry === undefined) {
      rows.push({ tool: target.label, config: shown, detected: true, status: 'not connected', note: state.exists ? '' : 'no config file yet' });
      continue;
    }
    const connectedUrl = entryUrl(entry);
    const auth = hasAuthHeader(entry) ? 'Bearer key' : 'OAuth';
    let status = 'connected';
    let note = `${auth}`;
    if (connectedUrl && connectedUrl.replace(/\/+$/, '') !== url.replace(/\/+$/, '')) {
      status = 'connected (other URL)';
      note = connectedUrl;
    }
    rows.push({ tool: target.label, config: shown, detected: true, status, note });
  }

  const toolWidth = Math.max(5, ...rows.map((row) => row.tool.length));
  const configWidth = Math.max(6, ...rows.map((row) => row.config.length));
  const statusWidth = Math.max(6, ...rows.map((row) => row.status.length));

  const lines = [];
  lines.push('cellmath-mcp status');
  lines.push(`  endpoint : ${url}`);
  lines.push('');
  lines.push(`  ${pad('TOOL', toolWidth)}  ${pad('CONFIG', configWidth)}  ${pad('STATUS', statusWidth)}  NOTE`);
  lines.push(`  ${pad(''.padEnd(toolWidth, '-'), toolWidth)}  ${pad(''.padEnd(configWidth, '-'), configWidth)}  ${pad(''.padEnd(statusWidth, '-'), statusWidth)}  ----`);
  for (const row of rows) {
    lines.push(`  ${pad(row.tool, toolWidth)}  ${pad(row.config, configWidth)}  ${pad(row.status, statusWidth)}  ${row.note}`.trimEnd());
  }
  process.stdout.write(lines.join('\n') + '\n');
  return 0;
}

function readVersion() {
  try {
    const pkg = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8'));
    return typeof pkg.version === 'string' ? pkg.version : '0.0.0';
  } catch {
    return '0.0.0';
  }
}

/**
 * Entry point used by index.js.
 * @param {string[]} argv process.argv.slice(2)
 * @returns {Promise<number>} exit code
 */
export async function run(argv) {
  const command = argv[0];
  const rest = argv.slice(1);

  if (command === '--version' || command === '-v') {
    process.stdout.write(`${readVersion()}\n`);
    return 0;
  }
  if (command === 'help' || command === '--help' || command === '-h') {
    process.stdout.write(usage());
    return 0;
  }

  let options;
  try {
    options = parseOptions(rest);
  } catch (error) {
    process.stderr.write(`cellmath-mcp: ${error.message}\n\n${usage()}`);
    return 2;
  }
  if (options.help) {
    process.stdout.write(usage());
    return 0;
  }

  try {
    if (command === 'connect') return commandConnect(options);
    if (command === 'disconnect') return commandDisconnect(options);
    if (command === 'status') return commandStatus(options);
  } catch (error) {
    process.stderr.write(`cellmath-mcp: ${error.message}\n`);
    return 2;
  }

  process.stderr.write(`cellmath-mcp: unknown command "${command}"\n\n${usage()}`);
  return 2;
}

export { COMMANDS, SERVER_NAME, DEFAULT_MCP_URL };
