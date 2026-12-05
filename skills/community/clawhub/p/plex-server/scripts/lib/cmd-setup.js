'use strict';
/**
 * `discover`, `setup` and `configure`: the commands that read the token (PLEX_TOKEN, hidden
 * prompt or --token-stdin) and, for setup/configure, store it with the server address.
 */
const { SecretInputError } = require('../secret-input');
const { parseResources, chooseConnection } = require('../plex-resources');
const { loadConfig, saveConfig } = require('./config');
const { isHost, isPlexUrl } = require('./validate');
const { parseSetupArgs, setupToken } = require('./args');
const { fetchResources } = require('./plex-http');

async function discover(args) {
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

    // Each server with its own connections (read from inside its <Device> element).
    const servers = parseResources(xml).map(server => {
      const best = chooseConnection(server, { allowHttp: true });
      return { ...server, localUrl: best ? best.uri : 'unknown' };
    });
    if (servers.length === 0) {
      console.log(JSON.stringify({ error: 'No Plex servers found on this account.' }));
      process.exit(1);
    }

    console.log(JSON.stringify({ count: servers.length, servers }, null, 2));
  } catch (e) {
    console.log(JSON.stringify({ error: e.message }));
    process.exit(1);
  }
}

// setup: find the server through plex.tv and store its address (HTTPS unless --allow-http).
async function autoDiscover(config, opts) {
  const serverIndex = parseInt(opts.server, 10) || 0;
  const shieldIp = opts['shield-ip'];

  console.error('🔍 Discovering Plex servers...');
  try {
    const xml = await fetchResources(config.plex_token);

    const servers = parseResources(xml);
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
    // Only the chosen server's own connections are considered. HTTPS (plex.direct) first;
    // plain HTTP would expose the token on the network path, so it needs --allow-http.
    const conn = chooseConnection(chosen, { allowHttp: Boolean(opts.allowHttp) });
    if (!conn) {
      const hasHttp = chosen.connections.some(c => c.protocol === 'http');
      console.error(hasHttp
        ? '❌ This server offers no HTTPS connection. Enable "Secure connections" in Plex, or rerun '
          + 'setup with --allow-http to accept plain HTTP (the token is then readable on your network).'
        : '❌ plex.tv lists no usable connection for this server. Use configure instead.');
      process.exit(1);
    }
    const localUrl = conn.uri.replace(/\/$/, '');
    // The address comes from plex.tv: check its shape before storing it.
    if (!isPlexUrl(localUrl)) {
      console.error('❌ plex.tv returned a server address that is not a plain host and port. Use configure instead.');
      process.exit(1);
    }
    config.plex_url = localUrl;
    if (conn.protocol === 'http') {
      console.error('⚠️  Using plain HTTP (--allow-http): the Plex token is sent unencrypted on your network.');
    }

    if (servers.length > 1) {
      console.error(`✅ Selected server ${serverIndex}: "${chosen.name}" (${chosen.platform}) at ${config.plex_url}`);
    } else {
      console.error(`✅ Found "${chosen.name}" (${chosen.platform}) at ${config.plex_url}`);
    }

    // ADB is only set up when asked for: setup never turns the Plex server's address into an
    // ADB target on its own.
    // A target left in config.json by an older setup (which copied the Plex address there) is
    // cleared too: after setup, ADB is enabled exactly when --shield-ip was given.
    config.shield_ip = shieldIp || null;
    if (shieldIp) {
      console.error(`📱 Shield ADB target: ${shieldIp}:${config.adb_port}`);
    }
  } catch (e) {
    console.error(`❌ Auto-discovery failed: ${e.message}`);
    console.error('Use configure --shield-ip IP for manual setup.');
    process.exit(1);
  }
}

// `setup` and `configure`. Every option is checked before the token is read.
async function setupOrConfigure(command, args) {
  const allowed = command === 'configure'
    ? ['--shield-ip', '--plex-url', '--token-stdin']
    : ['--server', '--shield-ip', '--allow-http', '--token-stdin'];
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
    if (config.plex_url.startsWith('http:')) {
      console.error('⚠️  plex_url uses plain HTTP: the Plex token is sent unencrypted on your network. '
        + 'Prefer setup (HTTPS via plex.direct) or --plex-url https://...');
    }
  } else {
    await autoDiscover(config, opts);
  }

  saveConfig(config);
  console.log(JSON.stringify({ status: 'configured', plex_url: config.plex_url, shield_ip: config.shield_ip, plex_token: '***' }, null, 2));
}

module.exports = { discover, setupOrConfigure };
