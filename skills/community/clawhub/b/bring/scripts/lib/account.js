'use strict';
/**
 * Where the Bring email and password come from: arguments of `configure`, the BRING_EMAIL and
 * BRING_PASSWORD environment variables, or (email only) a visible prompt on a terminal. The
 * password itself is read by ../secret-input.js and is never taken from the command line.
 */

const readline = require('readline');
const { SecretInputError } = require('../secret-input');
const { isEmail } = require('./validate');

const EMAIL_ENV = 'BRING_EMAIL';
const PASSWORD_ENV = 'BRING_PASSWORD';
const PASSWORD_HELP = `No Bring password available. Set the ${PASSWORD_ENV} environment variable, run `
  + 'configure yourself in a terminal to get a hidden prompt, or pipe the password in with --password-stdin. '
  + 'Never put the password on the command line or in chat.';

/**
 * Parse `configure [email] [--password-stdin]`. A second positional argument used to be the
 * password: it is refused, and neither argument is ever echoed.
 */
function parseConfigureArgs(args) {
  const out = { email: null, passwordStdin: false };
  const positional = [];
  for (const a of args) {
    if (!a.startsWith('--')) { positional.push(a); continue; }
    if (a === '--password-stdin') { out.passwordStdin = true; continue; } // exact match only
    // Messages are fixed text and name only options this CLI defines, never what was typed.
    const name = a.split('=')[0];
    if (/pass/i.test(name)) {
      const what = name === '--password-stdin' ? '--password-stdin takes no value.' : 'Password options are not supported.';
      throw new SecretInputError(`${what} The password is never passed as an argument; `
        + `set ${PASSWORD_ENV} or use --password-stdin.`);
    }
    throw new SecretInputError('Unknown option. Usage: configure [email] [--password-stdin]');
  }
  if (positional.length > 1) {
    throw new SecretInputError('The password is no longer accepted as an argument. Usage: configure [email] '
      + `[--password-stdin]. Set ${PASSWORD_ENV}, run configure in a terminal for a hidden prompt, or use --password-stdin.`);
  }
  out.email = positional[0] || null;
  return out;
}

// Visible prompt on stderr, used only for the email (not a secret).
function promptVisible(question) {
  return new Promise(resolve => {
    const rl = readline.createInterface({ input: process.stdin, output: process.stderr });
    rl.question(question, answer => { rl.close(); resolve(answer.trim()); });
  });
}

// Email: argument > BRING_EMAIL > prompt (terminal only). The email is not a secret. A blank
// BRING_EMAIL counts as unset, as it does at runtime.
async function resolveEmail(argEmail) {
  let email = null;
  if (argEmail) email = argEmail;
  else if (process.env[EMAIL_ENV] && process.env[EMAIL_ENV].trim() !== '') email = process.env[EMAIL_ENV];
  else if (process.stdin.isTTY) email = (await promptVisible('Bring email: ')) || null;
  if (!email) {
    throw new SecretInputError(`No Bring email. Pass it as the argument (configure you@example.com) or set ${EMAIL_ENV}.`);
  }
  if (!isEmail(email)) throw new SecretInputError('That is not a valid email address.');
  return email;
}

// Value of an environment variable; a blank or whitespace-only value counts as unset.
const fromEnv = (name) => {
  const v = process.env[name];
  return v !== undefined && v.trim() !== '' ? v : null;
};

module.exports = {
  EMAIL_ENV,
  PASSWORD_ENV,
  PASSWORD_HELP,
  parseConfigureArgs,
  promptVisible,
  resolveEmail,
  fromEnv
};
