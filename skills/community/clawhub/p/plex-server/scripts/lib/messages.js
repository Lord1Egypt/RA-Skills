'use strict';
/**
 * Error messages printed by the entry point (scripts/shield-cli.js). Pure functions: they only
 * build text, never print, read or run anything. The token itself never appears in them; output
 * is redacted by lib/output.js as well.
 */

function noToken(tokenHelp) {
  return `Error: ${tokenHelp} Then run: node shield-cli.js setup`;
}

function badTokenShape(tokenEnv) {
  return `Error: the Plex token (${tokenEnv} or config.json) does not look like a Plex token `
    + '(8-512 letters, digits, ".", "_", "~" or "-"). Nothing was sent.';
}

function error(text) {
  return `Error: ${text}`;
}

module.exports = { noToken, badTokenShape, error };
