'use strict';
/**
 * Flag parsing for discover/setup/configure and reading the token for them. The token never
 * comes from argv: only from PLEX_TOKEN, a hidden prompt, or stdin with --token-stdin.
 */
const { SecretInputError, resolveSecret } = require('../secret-input');
const { TOKEN_ENV, TOKEN_HELP, ARG_HAS_TOKEN } = require('./config');
const { isTokenShape, TOKEN_SHAPE_HELP } = require('./validate');
const { outputSecrets } = require('./output');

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
    if (a === '--allow-http' && allowed.includes(a)) { out.allowHttp = true; continue; }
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

// The token for discover/setup/configure. Throws SecretInputError with fixed text on any problem.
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

module.exports = { parseSetupArgs, setupToken };
