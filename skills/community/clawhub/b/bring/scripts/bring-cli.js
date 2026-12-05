#!/usr/bin/env node
/**
 * Bring Shopping List CLI
 * Requires: bring-shopping npm package
 * Usage: node bring-cli.js <command> [args]
 *
 * The password never goes on the command line. It comes from the BRING_PASSWORD environment
 * variable, a hidden prompt, or stdin (--password-stdin).
 *
 * This file is the entry point: it checks the setup, logs in (or reuses the cached session) and
 * hands the command to a handler. The pieces live in ./lib:
 *   storage.js            config.json / token.json, owner-only file modes, local error message
 *   validate.js           shape checks for emails, list UUIDs, locales and item names
 *   account.js            email and password sources (arguments, environment, prompt)
 *   bring-api.js          bring-shopping client, cached session, list output, language detection
 *   configure.js          the configure command
 *   list-commands.js      lists, items and catalog commands
 *   settings-commands.js  default list and list language commands
 *   usage.js              usage text
 *   messages.js           the entry point's fixed error messages
 */

const { BringApi, applyTokenCache } = require('./lib/bring-api');
const storage = require('./lib/storage');
const { isEmail, checkCommandArgs } = require('./lib/validate');
const { EMAIL_ENV, PASSWORD_ENV, fromEnv } = require('./lib/account');
const { runConfigure } = require('./lib/configure');
const { printUsage } = require('./lib/usage');
const messages = require('./lib/messages');
const listCommands = require('./lib/list-commands');
const settingsCommands = require('./lib/settings-commands');

const { isLocalFsError, LOCAL_FS_MSG } = storage;

// Command name -> handler. A Map, so only these exact names are found.
const HANDLERS = new Map([
  ['renew', listCommands.renew],
  ['lists', listCommands.lists],
  ['findlist', listCommands.findlist],
  ['catalog', listCommands.catalog],
  ['translations', listCommands.translations],
  ['smartadd', listCommands.smartadd],
  ['items', listCommands.items],
  ['add', listCommands.add],
  ['remove', listCommands.remove],
  ['details', listCommands.details],
  ['setdefault', settingsCommands.setdefault],
  ['detectlang', settingsCommands.detectlang],
  ['setlang', settingsCommands.setlang],
  ['getlang', settingsCommands.getlang]
]);

// Log in, or put the cached session on the client. Exits on a failed login.
async function startSession(bring, email) {
  const tokenCache = storage.loadTokenCache(email);
  if (tokenCache) {
    applyTokenCache(bring, tokenCache);
    return;
  }
  try {
    await bring.login();
  } catch (e) {
    console.error('Login failed (wrong email or password, or Bring is unreachable). Run configure again if the password changed.');
    process.exit(1);
  }
  try {
    storage.saveTokenCache(email, bring.uuid, bring.bearerToken, bring.refreshToken);
  } catch (e) {
    if (!isLocalFsError(e)) throw e;
    // The command can still run with this session; it just logs in again next time.
    console.error('Warning: the session could not be cached in ~/.openclaw/bring (permissions or disk space).');
  }
}

async function main() {
  const command = process.argv[2];
  const args = process.argv.slice(3);
  // Inside main(), so a failure here (for example ~/.openclaw being a file) reaches the fixed-text
  // local-file handler instead of printing a raw error with an absolute path.
  storage.prepareConfigDir();

  if (!command) {
    printUsage();
    process.exit(1);
  }

  const config = storage.loadConfig();

  // Handle configure command without requiring login
  if (command === 'configure') {
    await runConfigure(args, config);
    return;
  }

  // All other commands require credentials: environment first, then the stored config. A blank
  // or whitespace-only variable counts as unset, as it does during configure.
  const email = fromEnv(EMAIL_ENV) || config.email;
  const password = fromEnv(PASSWORD_ENV) || config.password;
  if (!email || !password) {
    console.error(messages.notConfigured(EMAIL_ENV, PASSWORD_ENV));
    process.exit(1);
  }
  if (!isEmail(email)) {
    console.error(messages.invalidEmail(EMAIL_ENV));
    process.exit(1);
  }
  // Values for list commands are checked before any login or request.
  const argError = checkCommandArgs(command, args, config);
  if (argError) {
    console.error(argError);
    process.exit(1);
  }

  const bring = new BringApi({ mail: email, password });
  // Try cached token first
  await startSession(bring, email);

  try {
    const handler = HANDLERS.get(command);
    if (!handler) {
      console.error('Unknown command. Run without arguments for usage.');
      process.exit(1);
    }
    await handler({ bring, args, config, email });
  } catch (e) {
    if (isLocalFsError(e)) {
      console.error(LOCAL_FS_MSG);
      process.exit(1);
    }
    // Fixed text: the library's message can repeat the item name, note or list UUID.
    console.error(messages.requestFailed(command));
    process.exit(1);
  }
}

main().catch((e) => {
  console.error(isLocalFsError(e) ? LOCAL_FS_MSG : 'Error: unexpected failure.');
  process.exit(1);
});
