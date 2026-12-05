'use strict';
/**
 * Fixed error messages printed by the entry point (scripts/bring-cli.js). Pure functions: they only
 * build text, never print, read or run anything. They name environment variables and the
 * command, never a value the user passed (no email, password, list UUID or item name).
 */

function notConfigured(emailEnv, passwordEnv) {
  return `Error: Not configured. Set ${emailEnv}/${passwordEnv}, or run configure yourself in a terminal: `
    + 'node bring-cli.js configure you@example.com';
}

function invalidEmail(emailEnv) {
  return `Error: the Bring email (${emailEnv} or config.json) is not a valid email address.`;
}

// `command` is one of the known command names: unknown ones are refused before this is used.
function requestFailed(command) {
  return `Error: the Bring request for "${command}" failed (unknown list, network error, or the session expired: try renew).`;
}

module.exports = { notConfigured, invalidEmail, requestFailed };
