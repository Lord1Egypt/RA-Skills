#!/usr/bin/env node
/**
 * Nvidia Shield & Plex Media Server CLI
 * Usage: node shield-cli.js <command> [args]
 *
 * The Plex token never goes on the command line or into a URL. It comes from the PLEX_TOKEN
 * environment variable, a hidden prompt, or stdin (--token-stdin), and is sent to Plex only in
 * the X-Plex-Token request header. Requires Node.js 18+ (built-in fetch).
 */

const { spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');
const util = require('util');
const { SecretInputError, resolveSecret, envWithout } = require('./secret-input');

// Tokens this process knows about. Everything the CLI prints goes through redactSecrets() with
// them as a last step, so a token that only appears after a response is parsed (JSON \u escapes,
// for example) is still never printed.
const outputSecrets = new Set();
let outputGuarded = false;
function guardOutput() {
  if (outputGuarded) return;
  outputGuarded = true;
  for (const name of ['log', 'error']) {
    const original = console[name].bind(console);
    console[name] = (...parts) => {
      let text = util.format(...parts);
      for (const secret of outputSecrets) text = redactSecrets(text, secret);
      original(redactSecrets(text, null));
    };
  }
}

const ARG_HAS_TOKEN = 'An argument contains the Plex token. The token is never passed as an argument; '
  + 'nothing was stored or sent.';

const CONFIG_DIR = path.join(os.homedir(), '.openclaw', 'shield');
const CONFIG_FILE = path.join(CONFIG_DIR, 'config.json');
const TOKEN_ENV = 'PLEX_TOKEN';
const HTTP_TIMEOUT_MS = 15000;
let plexTvResourcesUrl = 'https://plex.tv/api/resources';

const TOKEN_HELP = `No Plex token available. Set the ${TOKEN_ENV} environment variable, run this command `
  + 'yourself in a terminal to get a hidden prompt, or pipe the token in with --token-stdin. '
  + 'Never put the token on the command line or in chat.';

function loadConfig() {
  if (fs.existsSync(CONFIG_FILE)) {
    const config = JSON.parse(fs.readFileSync(CONFIG_FILE, 'utf8'));
    // Older versions stored base URLs with a trailing slash: drop one, so every caller (and the
    // runtime shape check) sees http(s)://host[:port].
    if (typeof config.plex_url === 'string') config.plex_url = config.plex_url.replace(/\/$/, '');
    return config;
  }
  return { shield_ip: null, adb_port: 5555, plex_token: null, plex_url: null };
}

function saveConfig(config) {
  fs.mkdirSync(CONFIG_DIR, { recursive: true });
  fs.writeFileSync(CONFIG_FILE, JSON.stringify(config, null, 2));
  fs.chmodSync(CONFIG_FILE, 0o600);
}

// Token for normal commands: environment first, then the stored config. A blank or
// whitespace-only value from either source counts as unset, as it does during setup.
function runtimeToken(config) {
  const fromEnv = (process.env[TOKEN_ENV] || '').trim();
  const stored = typeof config.plex_token === 'string' ? config.plex_token.trim() : '';
  return fromEnv || stored || null;
}

// adb never needs the Plex token, so child processes don't inherit it.
function childEnv() {
  return envWithout([TOKEN_ENV]);
}

function adb(args) {
  const config = loadConfig();
  const target = `${config.shield_ip}:${config.adb_port}`;
  const result = spawnSync('adb', ['-s', target, ...args], {
    encoding: 'utf8',
    timeout: 15000,
    env: childEnv()
  });
  return { stdout: result.stdout?.trim() || '', stderr: result.stderr?.trim() || '', status: result.status };
}

function adbShell(cmd) {
  return adb(['shell', cmd]);
}

function adbConnect() {
  const config = loadConfig();
  const target = `${config.shield_ip}:${config.adb_port}`;
  const result = spawnSync('adb', ['connect', target], { encoding: 'utf8', timeout: 10000, env: childEnv() });
  const out = (result.stdout + result.stderr).trim();
  if (out.includes('connected') || out.includes('already connected')) {
    return { connected: true, message: out };
  }
  return { connected: false, message: out };
}

// One HTTP request with the token in a header. Never throws: network errors come back as
// { stdout: '', status: 0 } so callers keep their existing "could not parse" handling.
// Redirects are refused: fetch would forward the X-Plex-Token header to the new location, even
// on another origin, and none of the Plex endpoints used here redirect.
const REDIRECT_REFUSED = 'The server answered with a redirect. Redirects are not followed, so the '
  + 'Plex token is not sent to another address. Check the configured URL.';

/**
 * Remove credentials from a response body before anything parses or prints it. Plex servers put
 * X-Plex-Token into some URLs they return (update download links, for example), plex.tv's device
 * list carries accessToken attributes, and an error page may echo the request. The token we sent
 * is replaced wherever it appears, and so are token-shaped fields for other servers.
 */
function redactSecrets(text, token) {
  let out = text;
  // isTokenShape() guarantees accepted tokens have at least 8 characters; the guard only keeps a
  // stray short value from garbling the output.
  if (typeof token === 'string' && token.length >= 8) out = out.split(token).join('***');
  return out
    .replace(/(X-Plex-Token["']?\s*[:=]\s*["']?)[^&"'<>\s,;}]+/gi, '$1***')
    .replace(/(\b(?:accessToken|authToken|authenticationToken|token)\s*=\s*")[^"]*"/gi, '$1***"')
    .replace(/("(?:accessToken|authToken|authenticationToken|token)"\s*:\s*")[^"]*"/gi, '$1***"');
}

async function httpRequest(url, token, { method = 'GET', accept } = {}) {
  const headers = { 'X-Plex-Token': token };
  if (accept) headers.Accept = accept;
  try {
    const res = await fetch(url, { method, headers, redirect: 'error', signal: AbortSignal.timeout(HTTP_TIMEOUT_MS) });
    return { stdout: redactSecrets((await res.text()).trim(), token), stderr: '', status: res.status };
  } catch (e) {
    const redirected = /redirect/i.test(String(e.cause?.message || ''));
    return { stdout: '', stderr: redirected ? REDIRECT_REFUSED : redactSecrets(String(e.message), token), status: 0 };
  }
}

/**
 * The request URL for an endpoint on the configured server, or null. The endpoint must be an
 * absolute path, and the result must keep the server's origin with no user info, so nothing
 * (including values taken from server responses) can send the token anywhere else.
 */
function buildPlexUrl(base, endpoint) {
  if (typeof endpoint !== 'string' || !endpoint.startsWith('/') || endpoint.startsWith('//')
    || /[\s\\]/.test(endpoint)) return null;
  try {
    const origin = new URL(base);
    const url = new URL(base + endpoint);
    if (url.origin !== origin.origin || url.username || url.password) return null;
    return url.href;
  } catch (_) {
    return null;
  }
}

const ENDPOINT_REFUSED = 'Request refused: it would not go to the configured Plex server.';

async function plexApi(endpoint, method = 'GET', rawXml = false) {
  const config = loadConfig();
  const url = buildPlexUrl(config.plex_url, endpoint);
  if (!url) return { stdout: '', stderr: ENDPOINT_REFUSED, status: 0 };
  return httpRequest(url, runtimeToken(config), {
    method,
    accept: rawXml ? undefined : 'application/json'
  });
}

// List the account's devices from plex.tv. Returns the XML text or throws with a token-free message.
async function fetchResources(token) {
  const result = await httpRequest(plexTvResourcesUrl, token);
  if (result.status === 401) throw new Error('plex.tv rejected the token (HTTP 401).');
  if (result.status < 200 || result.status >= 300) {
    throw new Error(result.status ? `plex.tv returned HTTP ${result.status}.` : `Could not reach plex.tv: ${result.stderr}`);
  }
  return result.stdout;
}

// Strict shapes for every value that is stored or used to build a request. Error messages that
// use them are fixed text: they may name an option this CLI defines, never what the user typed.
const HOSTNAME = /^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$/;
const IPV4 = /^(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$/;

// IPv4 address or hostname. All-numeric dotted names must be a valid IPv4 address.
function isHost(value) {
  if (typeof value !== 'string') return false;
  if (/^[\d.]+$/.test(value)) return IPV4.test(value);
  return HOSTNAME.test(value);
}

function isPort(value) {
  return /^\d{1,5}$/.test(String(value)) && Number(value) >= 1 && Number(value) <= 65535;
}

// http(s)://host[:port] and nothing else: no user info, path, query or fragment. That keeps a URL
// carrying X-Plex-Token (or anything else) out of the config, request URLs and argv.
function isPlexUrl(value) {
  if (typeof value !== 'string') return false;
  const m = /^https?:\/\/([^/?#@:\s]+|\[[0-9A-Fa-f:.]+\])(?::(\d{1,5}))?$/.exec(value);
  if (!m) return false;
  if (m[2] !== undefined && !isPort(m[2])) return false;
  if (!m[1].startsWith('[') && !isHost(m[1])) return false;
  // It must also be a URL fetch can use (this catches malformed IPv6 literals such as "[.]").
  try {
    const url = new URL(value);
    return url.pathname === '/' && !url.search && !url.hash && !url.username && !url.password;
  } catch (_) {
    return false;
  }
}

/**
 * Parse flags for discover/setup/configure. Positional arguments are refused outright: in
 * earlier versions the first one was the Plex token, and it must never be accepted (or echoed).
 * Messages are fixed text and name only options this CLI defines.
 */
function parseSetupArgs(args, allowed) {
  const out = { tokenStdin: false };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (!a.startsWith('--')) {
      throw new SecretInputError('Positional arguments are no longer accepted here. The Plex token is never '
        + `passed as an argument: set ${TOKEN_ENV}, run the command in a terminal for a hidden prompt, `
        + 'or use --token-stdin. Other options are flags, see the usage text.');
    }
    // exact match only: "--token-stdin=..." falls through to the rejection below
    if (a === '--token-stdin' && allowed.includes(a)) { out.tokenStdin = true; continue; }
    const name = a.split('=')[0];
    if (/token/i.test(name)) {
      const what = name === '--token-stdin' ? '--token-stdin takes no value.' : 'Token options are not supported.';
      throw new SecretInputError(`${what} The Plex token is never passed as an argument; `
        + `set ${TOKEN_ENV} or use --token-stdin.`);
    }
    if (!allowed.includes(name)) throw new SecretInputError('Unknown option. Run without arguments for usage.');
    const value = a.includes('=') ? a.slice(a.indexOf('=') + 1) : args[++i];
    // A missing value, or one that looks like another option, is refused without echoing it.
    if (value === undefined || value === '' || value.startsWith('-')) {
      throw new SecretInputError(`${name} needs a value.`);
    }
    out[name.slice(2)] = value;
  }
  return out;
}

async function setupToken(tokenStdin) {
  const { value } = await resolveSecret({
    envName: TOKEN_ENV,
    useStdin: tokenStdin,
    promptText: 'Plex token (input hidden): ',
    missingHelp: TOKEN_HELP
  });
  const token = value.trim();
  if (!isTokenShape(token)) throw new SecretInputError(TOKEN_SHAPE_HELP);
  outputSecrets.add(token);
  // The token must not ride along in any other argument (it would be stored, printed or sent).
  if (process.argv.slice(2).some(a => a.includes(token))) throw new SecretInputError(ARG_HAS_TOKEN);
  return token;
}

// Plex tokens (classic ~20-character tokens and JWT-style ones) use only URL-safe characters.
// Requiring that shape guarantees every accepted token is long enough for redactSecrets() and
// looks the same in a response whether it appears raw, URL-encoded, JSON- or XML-escaped.
const TOKEN_SHAPE_HELP = 'That does not look like a Plex token (8-512 letters, digits, ".", "_", "~" or "-"). '
  + 'Nothing was stored or sent.';
function isTokenShape(token) {
  return typeof token === 'string' && /^[A-Za-z0-9._~-]{8,512}$/.test(token);
}

async function main() {
  guardOutput();
  const command = process.argv[2];
  const args = process.argv.slice(3);

  if (!command) {
    console.error('Usage: node shield-cli.js <command> [args]');
    console.error('\nThe Plex token comes from PLEX_TOKEN, a hidden prompt (run in a terminal), or --token-stdin.');
    console.error('It is never passed as an argument.');
    console.error('\nPlex Commands (no ADB needed):');
    console.error('  discover [--token-stdin]                         - List all Plex servers on account');
    console.error('  setup [--server N] [--shield-ip IP] [--token-stdin]');
    console.error('                                                   - Auto-discover + configure (default: first server)');
    console.error('  configure --shield-ip IP [--plex-url URL] [--token-stdin]');
    console.error('                                                   - Manual config (skip auto-discovery)');
    console.error('  plex-status                                      - Plex server version + platform');
    console.error('  search <query>                                   - Search with full metadata');
    console.error('  format                                           - Format search JSON → readable text');
    console.error('  sessions                                         - Active streams');
    console.error('  libraries                                        - Library sections with IDs');
    console.error('  scan <section_id>                                - Refresh a library');
    console.error('  recently-added                                   - Last 20 additions');
    console.error('  updater-status                                   - Check for Plex updates');
    console.error('  health                                           - Plex status + sessions (+ ADB if configured)');
    console.error('\nShield ADB Commands (require shield_ip):');
    console.error('  connect                                          - ADB connect');
    console.error('  adb-health                                       - Device health (uptime, mem, disk)');
    console.error('  reboot                                           - Reboot Shield');
    console.error('  restart-plex                                     - Force stop + start Plex app');
    process.exit(1);
  }

  if (command === 'discover') {
    let token;
    try {
      const opts = parseSetupArgs(args, ['--token-stdin']);
      token = await setupToken(opts.tokenStdin);
    } catch (e) {
      if (!(e instanceof SecretInputError)) throw e;
      console.log(JSON.stringify({ error: e.message }));
      process.exit(2);
    }
    console.error('🔍 Discovering Plex servers...');
    try {
      const xml = await fetchResources(token);

      // Split by Device blocks to correctly associate connections
      const deviceBlocks = xml.split(/<Device /).slice(1); // skip XML header
      const servers = [];
      
      for (const block of deviceBlocks) {
        // Extract device tag (up to the closing >)
        const tagEnd = block.indexOf('>');
        const tag = '<Device ' + block.slice(0, tagEnd);
        
        // Only interested in owned servers
        if (!/provides="[^"]*server[^"]*"/.test(tag) || !/owned="1"/.test(tag)) continue;
        
        const extract = (attr) => {
          const m = tag.match(new RegExp(attr + '="([^"]*)"'));
          return m ? m[1] : 'unknown';
        };
        
        const server = {
          index: servers.length,
          name: extract('name'),
          product: extract('product'),
          version: extract('productVersion'),
          platform: extract('platform'),
          connections: []
        };
        
        // Extract connections from this device block (up to </Device>)
        const deviceEnd = block.indexOf('</Device>');
        const deviceContent = deviceEnd > 0 ? block.slice(0, deviceEnd) : block;
        const connRegex = /<Connection[^>]*address="([^"]+)"[^>]*port="([^"]+)"[^>]*uri="([^"]+)"[^>]*local="([01])"[^>]*>/g;
        let cm;
        while ((cm = connRegex.exec(deviceContent)) !== null) {
          server.connections.push({
            address: cm[1],
            port: cm[2],
            uri: cm[3],
            local: cm[4] === '1'
          });
        }
        
        const local = server.connections.find(c => c.local);
        server.localUrl = local ? local.uri : (server.connections[0]?.uri || 'unknown');
        servers.push(server);
      }
      
      if (servers.length === 0) {
        console.log(JSON.stringify({ error: 'No Plex servers found on this account.' }));
        process.exit(1);
      }
      
      console.log(JSON.stringify({ count: servers.length, servers }, null, 2));
    } catch (e) {
      console.log(JSON.stringify({ error: e.message }));
      process.exit(1);
    }
    return;
  }

  if (command === 'configure' || command === 'setup') {
    const allowed = command === 'configure'
      ? ['--shield-ip', '--plex-url', '--token-stdin']
      : ['--server', '--shield-ip', '--token-stdin'];
    let opts;
    const config = loadConfig();
    try {
      opts = parseSetupArgs(args, allowed);
      if (opts.server !== undefined && !/^\d{1,4}$/.test(opts.server)) {
        throw new SecretInputError('--server must be a server index (0 = first).');
      }
      if (opts['shield-ip'] !== undefined && !isHost(opts['shield-ip'])) {
        throw new SecretInputError('--shield-ip must be an IPv4 address or a hostname.');
      }
      if (opts['plex-url'] !== undefined && !isPlexUrl(opts['plex-url'].replace(/\/$/, ''))) {
        throw new SecretInputError('--plex-url must be http(s)://host[:port] with no path, query, '
          + 'user info or fragment.');
      }
      if (command === 'configure' && !opts['shield-ip']) {
        throw new SecretInputError('configure requires --shield-ip IP (and optionally --plex-url URL).');
      }
      // Checked before the token is read, so a rejected call stores nothing and sends nothing.
      config.plex_token = await setupToken(opts.tokenStdin);
    } catch (e) {
      if (!(e instanceof SecretInputError)) throw e;
      console.log(JSON.stringify({ error: e.message }));
      process.exit(2);
    }

    if (command === 'configure') {
      // Manual: user provides IP
      config.shield_ip = opts['shield-ip'];
      config.plex_url = opts['plex-url'] ? opts['plex-url'].replace(/\/$/, '') : `http://${opts['shield-ip']}:32400`;
    } else {
      // setup: auto-discover Plex server
      const serverIndex = parseInt(opts.server, 10) || 0;
      const shieldIp = opts['shield-ip'];

      console.error('🔍 Discovering Plex servers...');
      try {
        const xml = await fetchResources(config.plex_token);
        
        // Find all owned server devices
        const serverRegex = /<Device[^>]*name="([^"]+)"[^>]*provides="[^"]*server[^"]*"[^>]*owned="1"[^>]*>/g;
        const servers = [];
        let match;
        while ((match = serverRegex.exec(xml)) !== null) {
          const tag = match[0];
          const extract = (attr) => {
            const m = tag.match(new RegExp(attr + '="([^"]*)"'));
            return m ? m[1] : 'unknown';
          };
          servers.push({
            name: match[1],
            product: extract('product'),
            version: extract('productVersion'),
            platform: extract('platform')
          });
        }
        
        if (servers.length === 0) {
          console.error('❌ No Plex servers found on your account.');
          process.exit(1);
        }
        
        if (serverIndex >= servers.length) {
          console.error(`❌ --server is out of range. Found ${servers.length} server(s).`);
          console.error('Run: node shield-cli.js discover   to see all servers.');
          process.exit(1);
        }
        
        const chosen = servers[serverIndex];
        
        // Find local connection for the chosen server
        // Strategy: find the N-th occurrence of local connection on port 32400
        const allLocalConns = [...xml.matchAll(/<Connection[^>]*address="([^"]+)"[^>]*port="32400"[^>]*local="1"[^>]*>/g)];
        let localUrl;
        if (allLocalConns[serverIndex]) {
          localUrl = `http://${allLocalConns[serverIndex][1]}:32400`;
          config.shield_ip = allLocalConns[serverIndex][1];
        } else {
          // Fallback: any local connection
          const anyLocal = [...xml.matchAll(/<Connection[^>]*address="([^"]+)"[^>]*port="([^"]+)"[^>]*local="1"[^>]*>/g)];
          if (anyLocal[serverIndex]) {
            localUrl = `http://${anyLocal[serverIndex][1]}:${anyLocal[serverIndex][2]}`;
            config.shield_ip = anyLocal[serverIndex][1];
          } else if (anyLocal[0]) {
            localUrl = `http://${anyLocal[0][1]}:${anyLocal[0][2]}`;
            config.shield_ip = anyLocal[0][1];
          } else {
            console.error('❌ Could not determine local IP. Use configure instead.');
            process.exit(1);
          }
        }
        // The address comes from plex.tv: check its shape before storing it.
        if (!isPlexUrl(localUrl) || !isHost(config.shield_ip)) {
          console.error('❌ plex.tv returned a server address that is not a plain host and port. Use configure instead.');
          process.exit(1);
        }
        config.plex_url = localUrl;

        if (servers.length > 1) {
          console.error(`✅ Selected server ${serverIndex}: "${chosen.name}" (${chosen.platform}) at ${config.plex_url}`);
        } else {
          console.error(`✅ Found "${chosen.name}" (${chosen.platform}) at ${config.plex_url}`);
        }
        
        // Optional Shield IP for ADB
        if (shieldIp) {
          config.shield_ip = shieldIp;
          console.error(`📱 Shield ADB target: ${shieldIp}:${config.adb_port}`);
        }
      } catch (e) {
        console.error(`❌ Auto-discovery failed: ${e.message}`);
        console.error('Use configure --shield-ip IP for manual setup.');
        process.exit(1);
      }
    }
    
    saveConfig(config);
    console.log(JSON.stringify({ status: 'configured', plex_url: config.plex_url, shield_ip: config.shield_ip, plex_token: '***' }, null, 2));
    return;
  }

  const config = loadConfig();
  if (!runtimeToken(config)) {
    console.error(`Error: ${TOKEN_HELP} Then run: node shield-cli.js setup`);
    process.exit(1);
  }
  if (!isTokenShape(runtimeToken(config))) {
    console.error(`Error: the Plex token (${TOKEN_ENV} or config.json) does not look like a Plex token `
      + '(8-512 letters, digits, ".", "_", "~" or "-"). Nothing was sent.');
    process.exit(1);
  }
  outputSecrets.add(runtimeToken(config));
  // e.g. a search query that contains the token would put it into a request URL and the output
  if (args.some(a => a.includes(runtimeToken(config)))) {
    console.error(`Error: ${ARG_HAS_TOKEN}`);
    process.exit(2);
  }
  if (!config.plex_url) {
    console.error('Error: Not configured. Run: node shield-cli.js setup');
    process.exit(1);
  }
  // Values loaded from config.json get the same shape checks as on the command line.
  if (!isPlexUrl(config.plex_url)) {
    console.error('Error: plex_url in config.json must be http(s)://host[:port] with no path, query, '
      + 'user info or fragment. Run configure again.');
    process.exit(1);
  }
  if ((config.shield_ip != null && !isHost(config.shield_ip)) || !isPort(config.adb_port ?? 5555)) {
    console.error('Error: shield_ip or adb_port in config.json is not valid. Run configure again.');
    process.exit(1);
  }

  // Commands that need ADB
  const adbCommands = ['connect', 'adb-health', 'reboot', 'restart-plex'];
  if (adbCommands.includes(command) && !config.shield_ip) {
    console.error('Error: Shield IP not configured. Run: node shield-cli.js setup --shield-ip IP');
    process.exit(1);
  }

  try {
    switch (command) {
      case 'connect': {
        const result = adbConnect();
        console.log(JSON.stringify(result, null, 2));
        break;
      }

      case 'health': {
        const output = {};

        // ADB health
        const conn = adbConnect();
        output.adb_connected = conn.connected;
        output.adb_message = conn.message;

        if (conn.connected) {
          const uptime = adbShell('uptime');
          output.uptime = uptime.stdout;

          const mem = adbShell('dumpsys meminfo | grep "Used RAM"');
          output.memory = mem.stdout;

          const disk = adbShell('df -h /data /sdcard 2>/dev/null');
          output.disk = disk.stdout;

          const plexProc = adbShell('ps -A | grep -i plex');
          output.plex_process = plexProc.stdout || 'NOT RUNNING';

          const battery = adbShell('dumpsys battery | grep -E "level|temperature|status"');
          output.battery = battery.stdout;
        }

        // Plex health
        const plexStatus = await plexApi('/');
        try {
          const status = JSON.parse(plexStatus.stdout);
          output.plex = {
            friendlyName: status.MediaContainer?.friendlyName,
            version: status.MediaContainer?.version,
            platform: status.MediaContainer?.platform,
            size: status.MediaContainer?.size
          };
        } catch (_) {
          output.plex = { error: 'Could not reach Plex', raw: plexStatus.stdout?.slice(0, 200) };
        }

        // Plex sessions
        const sessions = await plexApi('/status/sessions');
        try {
          const sess = JSON.parse(sessions.stdout);
          output.active_sessions = (sess.MediaContainer?.Metadata || []).map(s => ({
            title: s.title,
            type: s.type,
            user: s.User?.title,
            player: s.Player?.title,
            state: s.Player?.state,
            progress: s.viewOffset ? `${Math.round(s.viewOffset / 60000)}min / ${Math.round(s.duration / 60000)}min` : 'N/A'
          }));
        } catch (_) {
          output.active_sessions = [];
        }

        console.log(JSON.stringify(output, null, 2));
        break;
      }

      case 'adb-health': {
        const conn = adbConnect();
        if (!conn.connected) {
          console.log(JSON.stringify({ error: 'ADB not connected', message: conn.message }));
          process.exit(1);
        }

        const output = {};
        output.uptime = adbShell('uptime').stdout;
        output.memory = adbShell('dumpsys meminfo | grep "Used RAM"').stdout;
        output.disk = adbShell('df -h /data /sdcard 2>/dev/null').stdout;
        output.plex_process = adbShell('ps -A | grep -i plex').stdout || 'NOT RUNNING';
        output.battery = adbShell('dumpsys battery | grep -E "level|temperature|status"').stdout;
        console.log(JSON.stringify(output, null, 2));
        break;
      }

      case 'plex-status': {
        const result = await plexApi('/');
        try {
          const status = JSON.parse(result.stdout);
          console.log(JSON.stringify({
            friendlyName: status.MediaContainer?.friendlyName,
            version: status.MediaContainer?.version,
            platform: status.MediaContainer?.platform,
            machineIdentifier: status.MediaContainer?.machineIdentifier,
            size: status.MediaContainer?.size
          }, null, 2));
        } catch (_) {
          console.log(JSON.stringify({ error: 'Could not parse Plex response', raw: result.stdout?.slice(0, 300) }));
        }
        break;
      }

      case 'sessions': {
        const result = await plexApi('/status/sessions');
        try {
          const data = JSON.parse(result.stdout);
          const sessions = (data.MediaContainer?.Metadata || []).map(s => ({
            title: s.title,
            grandparentTitle: s.grandparentTitle || null,
            type: s.type,
            user: s.User?.title,
            player: s.Player?.title,
            device: s.Player?.device,
            state: s.Player?.state,
            progress: s.viewOffset ? `${Math.round(s.viewOffset / 60000)}min / ${Math.round(s.duration / 60000)}min` : 'N/A',
            transcoding: s.TranscodeSession ? {
              videoDecision: s.TranscodeSession?.videoDecision,
              audioDecision: s.TranscodeSession?.audioDecision
            } : null
          }));
          console.log(JSON.stringify({ count: sessions.length, sessions }, null, 2));
        } catch (_) {
          console.log(JSON.stringify({ count: 0, sessions: [] }));
        }
        break;
      }

      case 'libraries': {
        const result = await plexApi('/library/sections');
        try {
          const data = JSON.parse(result.stdout);
          const libs = (data.MediaContainer?.Directory || []).map(d => ({
            key: d.key,
            title: d.title,
            type: d.type,
            path: d.Location?.map(l => l.path)
          }));
          console.log(JSON.stringify(libs, null, 2));
        } catch (_) {
          console.log(JSON.stringify({ error: 'Could not fetch libraries' }));
        }
        break;
      }

      case 'search': {
        const query = args.join(' ');
        if (!query) {
          console.error('Usage: search <query>');
          process.exit(1);
        }
        // Free text, URL-encoded below; still bounded and free of control characters.
        if (!query.trim() || query.length > 200 || /[\u0000-\u001f\u007f]/.test(query)) {
          console.error('Error: the search query must be 1-200 characters of plain text.');
          process.exit(1);
        }
        const result = await plexApi(`/search?query=${encodeURIComponent(query)}`);
        try {
          const data = JSON.parse(result.stdout);
          const items = data.MediaContainer?.Metadata || [];
          
          // Fetch full metadata for each local result to get quality, audio, etc.
          const results = [];
          for (const r of items) {
            const isLocal = !!r.librarySectionTitle;
            const base = {
              title: r.title,
              type: r.type,
              year: r.year,
              source: isLocal ? 'local' : 'streaming',
              libraryTitle: r.librarySectionTitle || 'Plex Online / Streaming',
              summary: r.summary?.slice(0, 200)
            };
            
            // Get detailed metadata for local items. ratingKey comes from the server's response
            // and goes into a request path: digits only.
            if (isLocal && /^\d{1,12}$/.test(String(r.ratingKey ?? ''))) {
              try {
                const metaResult = await plexApi(`/library/metadata/${r.ratingKey}`);
                const meta = JSON.parse(metaResult.stdout);
                const m = meta.MediaContainer?.Metadata?.[0];
                if (m) {
                  base.duration = m.duration ? `${Math.round(m.duration / 60000)} min` : null;
                  base.studio = m.studio;
                  base.contentRating = m.contentRating;
                  base.rating = m.rating;
                  base.originallyAvailableAt = m.originallyAvailableAt;
                  base.viewCount = m.viewCount;
                  if (m.Genre?.length) {
                    base.genres = m.Genre.map(g => g.tag);
                  }
                  if (m.Media?.length) {
                    base.media = m.Media.map(med => ({
                      resolution: med.videoResolution,
                      width: med.width,
                      height: med.height,
                      videoCodec: med.videoCodec,
                      audioCodec: med.audioCodec,
                      audioChannels: med.audioChannels,
                      container: med.container,
                      bitrate: med.bitrate ? `${Math.round(med.bitrate / 1000)} Mbps` : null,
                      file: med.Part?.[0]?.file?.split('/').pop() || null,
                      size: med.Part?.[0]?.size ? `${(med.Part[0].size / 1024 / 1024 / 1024).toFixed(1)} GB` : null
                    }));
                  }
                  
                  // Fetch XML for stream details (languages)
                  try {
                    const xmlResult = await plexApi(`/library/metadata/${r.ratingKey}`, 'GET', true);
                    const xml = xmlResult.stdout;
                    const streamRegex = /<Stream[^>]*streamType="(\d+)"[^>]*codec="([^"]+)"[^>]*language="([^"]+)"[^>]*displayTitle="([^"]*)"[^>]*>/g;
                    let smatch;
                    const streams = { audio: [], subtitles: [] };
                    while ((smatch = streamRegex.exec(xml)) !== null) {
                      if (smatch[1] === '2') {
                        streams.audio.push({ codec: smatch[2], language: smatch[3], displayTitle: smatch[4] });
                      } else if (smatch[1] === '3') {
                        streams.subtitles.push({ codec: smatch[2], language: smatch[3], displayTitle: smatch[4] });
                      }
                    }
                    if (streams.audio.length) base.audioLanguages = streams.audio;
                    if (streams.subtitles.length) base.subtitleLanguages = streams.subtitles;
                  } catch (_) { /* skip stream details */ }
                }
              } catch (_) { /* skip metadata enrichment */ }
            }
            results.push(base);
          }
          console.log(JSON.stringify({ query, count: results.length, results }, null, 2));
        } catch (_) {
          console.log(JSON.stringify({ query, count: 0, results: [] }));
        }
        break;
      }

      case 'scan': {
        const sectionId = args[0];
        if (!sectionId) {
          console.error('Usage: scan <section_id>');
          process.exit(1);
        }
        // The section id goes into the request path: digits only.
        if (!/^\d{1,9}$/.test(sectionId)) {
          console.error('Error: section_id must be a number (see: libraries).');
          process.exit(1);
        }
        const result = await plexApi(`/library/sections/${sectionId}/refresh`, 'PUT');
        console.log(JSON.stringify({ status: 'scan_started', section_id: sectionId, response: result.status }));
        break;
      }

      case 'recently-added': {
        const result = await plexApi('/library/recentlyAdded');
        try {
          const data = JSON.parse(result.stdout);
          const items = (data.MediaContainer?.Metadata || []).slice(0, 20).map(r => ({
            title: r.title,
            type: r.type,
            year: r.year,
            addedAt: new Date(r.addedAt * 1000).toISOString().split('T')[0],
            libraryTitle: r.librarySectionTitle
          }));
          console.log(JSON.stringify({ count: items.length, items }, null, 2));
        } catch (_) {
          console.log(JSON.stringify({ count: 0, items: [] }));
        }
        break;
      }

      case 'updater-status': {
        const result = await plexApi('/updater/status');
        console.log(result.stdout || JSON.stringify({ status: 'no_update_info' }));
        break;
      }

      case 'reboot': {
        const conn = adbConnect();
        if (!conn.connected) {
          console.log(JSON.stringify({ error: 'ADB not connected', message: conn.message }));
          process.exit(1);
        }
        console.log(JSON.stringify({ status: 'rebooting' }));
        adb(['reboot']);
        break;
      }

      case 'restart-plex': {
        const conn = adbConnect();
        if (!conn.connected) {
          console.log(JSON.stringify({ error: 'ADB not connected', message: conn.message }));
          process.exit(1);
        }
        adbShell('am force-stop com.plexapp.mediaserver.smb');
        console.log(JSON.stringify({ status: 'plex_stopped' }));
        // Give it a moment, then start
        await new Promise(r => setTimeout(r, 2000));
        adbShell('am start -n com.plexapp.mediaserver.smb/.MainActivity');
        console.log(JSON.stringify({ status: 'plex_restarted' }));
        break;
      }

      case 'format': {
        // Read JSON from stdin and produce human-readable output
        const chunks = [];
        process.stdin.setEncoding('utf8');
        for await (const chunk of process.stdin) {
          chunks.push(chunk);
        }
        const input = JSON.parse(chunks.join(''));
        const lines = [];
        
        const emoji = { movie: '🎬', show: '📺', artist: '🎵', album: '💿', track: '🎧' };
        const resEmoji = { '4k': '📺', '1080': '🖥️', '720': '💻', '480': '📱', 'sd': '📱' };
        
        const query = input.query || '';
        const results = input.results || [];
        const localResults = results.filter(r => r.source === 'local');
        const streamingResults = results.filter(r => r.source === 'streaming');
        
        if (results.length === 0) {
          lines.push(`🔍 **${query}** — nessun risultato trovato.`);
        } else {
          const icon = emoji[results[0]?.type] || '🎞️';
          lines.push(`${icon} **${query}** — ${results.length} risultato${results.length !== 1 ? 'i' : ''} trovato${results.length !== 1 ? 'i' : ''}`);
          lines.push('');
        }
        
        for (const r of results) {
          const typeLabel = r.type === 'movie' ? 'Film' : r.type === 'show' ? 'Serie TV' : r.type;
          const sourceLabel = r.source === 'local' ? `📁 ${r.libraryTitle}` : '🌐 Plex Online';
          
          lines.push(`**${r.title}** (${r.year || '?'})`);
          lines.push(`- 🎞️ ${typeLabel} · ${sourceLabel}`);
          
          const details = [];
          if (r.duration) details.push(`⏱️ ${r.duration}`);
          if (r.genres?.length) details.push(`🏷️ ${r.genres.join(', ')}`);
          if (r.studio) details.push(`🏢 ${r.studio}`);
          if (r.contentRating) details.push(`🎬 ${r.contentRating}`);
          if (details.length) lines.push(`- ${details.join(' · ')}`);
          
          const ratings = [];
          if (r.rating) ratings.push(`⭐ ${r.rating}`);
          if (r.viewCount > 0) ratings.push(`👁️ Visto ${r.viewCount} volt${r.viewCount !== 1 ? 'e' : 'a'}`);
          if (ratings.length) lines.push(`- ${ratings.join(' · ')}`);
          
          if (r.media?.length) {
            for (const med of r.media) {
              const qual = [];
              if (med.resolution) qual.push(`${resEmoji[med.resolution] || '📺'} ${med.resolution.toUpperCase()}`);
              if (med.width && med.height) qual.push(`${med.width}×${med.height}`);
              if (med.videoCodec) qual.push(med.videoCodec.toUpperCase());
              if (med.bitrate) qual.push(med.bitrate);
              if (med.container) qual.push(med.container.toUpperCase());
              if (med.size) qual.push(med.size);
              lines.push(`- **📺 Qualità:** ${qual.join(' · ')}`);
            }
          }
          
          if (r.audioLanguages?.length) {
            const audio = r.audioLanguages.map(a => a.displayTitle || `${a.language} (${a.codec})`);
            lines.push(`- **🔊 Audio:** ${audio.join(' · ')}`);
          }
          
          if (r.subtitleLanguages?.length) {
            const subs = r.subtitleLanguages.map(s => {
              const title = (s.displayTitle || s.language)
                .replace(/&#241;/g, 'ñ')
                .replace(/&#231;/g, 'ç')
                .replace(/&#233;/g, 'é')
                .replace(/&#224;/g, 'à')
                .replace(/&#232;/g, 'è')
                .replace(/&#242;/g, 'ò')
                .replace(/&#249;/g, 'ù')
                .replace(/&#243;/g, 'ó')
                .replace(/&#237;/g, 'í')
                .replace(/&#225;/g, 'á')
                .replace(/&#250;/g, 'ú');
              return title;
            });
            const uniqueSubs = [...new Set(subs)];
            lines.push(`- **💬 Sottotitoli:** ${uniqueSubs.join(' · ')}`);
          }
          
          if (r.summary) {
            lines.push(`- 📝 ${r.summary}`);
          }
          
          lines.push('');
        }
        
        // Streaming results summary
        if (streamingResults.length > 0) {
          lines.push(`🌐 **Disponibile in streaming:** ${streamingResults.map(r => r.title).join(', ')}`);
          lines.push('');
        }
        
        console.log(lines.join('\n'));
        break;
      }

      default:
        console.error('Unknown command. Run without arguments for usage.');
        process.exit(1);
    }
  } catch (e) {
    console.error(`Error: ${e.message}`);
    process.exit(1);
  }
}

if (require.main === module) {
  main().catch(err => {
    console.error(err);
    process.exit(1);
  });
}

module.exports = {
  main,
  parseSetupArgs,
  fetchResources,
  plexApi,
  buildPlexUrl,
  runtimeToken,
  redactSecrets,
  // Tests point discovery at a local mock server. Deliberately not configurable through the
  // environment or argv, so nothing outside this process can redirect the token elsewhere.
  _test: { setPlexTvResourcesUrl(url) { plexTvResourcesUrl = url; } }
};
