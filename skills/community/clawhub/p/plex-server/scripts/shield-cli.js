#!/usr/bin/env node
/**
 * Nvidia Shield & Plex Media Server CLI
 * Usage: node shield-cli.js <command> [args]
 *
 * The Plex token never goes on the command line or into a URL. It comes from the PLEX_TOKEN
 * environment variable, a hidden prompt, or stdin (--token-stdin), and is sent to Plex only in
 * the X-Plex-Token request header. Requires Node.js 18+ (built-in fetch).
 *
 * This file is the entry point: it checks the stored config and the token, then hands each
 * command to its handler. The code lives in small modules under lib/:
 *   lib/output.js      redaction of everything printed
 *   lib/config.js      config.json storage and the runtime token
 *   lib/validate.js    shape checks for hosts, ports, URLs and tokens
 *   lib/args.js        flag parsing and token input for discover/setup/configure
 *   lib/plex-http.js   requests to plex.tv and the Plex server (token in a header only)
 *   lib/adb.js         adb helpers (Shield only, without the token in the environment)
 *   lib/usage.js       usage text
 *   lib/messages.js    error messages of the entry point
 *   lib/cmd-*.js       one handler per command
 */

const { guardOutput, outputSecrets } = require('./lib/output');
const { loadConfig, runtimeToken, TOKEN_ENV, TOKEN_HELP, ARG_HAS_TOKEN } = require('./lib/config');
const { isHost, isPort, isPlexUrl, isTokenShape } = require('./lib/validate');
const { printUsage } = require('./lib/usage');
const messages = require('./lib/messages');
const { discover, setupOrConfigure } = require('./lib/cmd-setup');
const plexCommands = require('./lib/cmd-plex');
const adbCommands = require('./lib/cmd-adb');
const { search, format } = require('./lib/cmd-search');

// Commands that run after the token and config checks below: name -> handler(args, config).
// A Map, so only these exact names are found.
const COMMANDS = new Map([
  ['health', plexCommands.health],
  ['plex-status', plexCommands['plex-status']],
  ['sessions', plexCommands.sessions],
  ['libraries', plexCommands.libraries],
  ['scan', plexCommands.scan],
  ['recently-added', plexCommands['recently-added']],
  ['updater-status', plexCommands['updater-status']],
  ['connect', adbCommands.connect],
  ['adb-health', adbCommands['adb-health']],
  ['reboot', adbCommands.reboot],
  ['restart-plex', adbCommands['restart-plex']],
  ['search', search],
  ['format', format]
]);
// Commands that talk to the Shield over adb (they need shield_ip).
const ADB_COMMANDS = new Set(['connect', 'adb-health', 'reboot', 'restart-plex']);

// Checks for every command except discover/setup/configure. Exits on the first failure.
function checkRuntime(command, args, config) {
  if (!runtimeToken(config)) {
    console.error(messages.noToken(TOKEN_HELP));
    process.exit(1);
  }
  if (!isTokenShape(runtimeToken(config))) {
    console.error(messages.badTokenShape(TOKEN_ENV));
    process.exit(1);
  }
  outputSecrets.add(runtimeToken(config));
  // e.g. a search query that contains the token would put it into a request URL and the output
  if (args.some(a => a.includes(runtimeToken(config)))) {
    console.error(messages.error(ARG_HAS_TOKEN));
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
  if ((config.shield_ip != null && !isHost(config.shield_ip)) || !isPort(config.adb_port == null ? 5555 : config.adb_port)) {
    console.error('Error: shield_ip or adb_port in config.json is not valid. Run configure again.');
    process.exit(1);
  }

  // Commands that need ADB
  if (ADB_COMMANDS.has(command) && !config.shield_ip) {
    console.error('Error: Shield IP not configured. Run: node shield-cli.js setup --shield-ip IP');
    process.exit(1);
  }
}

async function main() {
  guardOutput();
  const command = process.argv[2];
  const args = process.argv.slice(3);

  if (!command) {
    printUsage();
    process.exit(1);
  }

  if (command === 'discover') {
    await discover(args);
    return;
  }

  if (command === 'configure' || command === 'setup') {
    await setupOrConfigure(command, args);
    return;
  }

  const config = loadConfig();
  checkRuntime(command, args, config);

  try {
    const handler = COMMANDS.get(command);
    if (!handler) {
      console.error('Unknown command. Run without arguments for usage.');
      process.exit(1);
    }
    await handler(args, config);
  } catch (e) {
    console.error(messages.error(e.message));
    process.exit(1);
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
