'use strict';
/**
 * The `configure` command: read the email and password, test the login, and only then store the
 * email (and the password, unless it came from BRING_PASSWORD) in config.json.
 */

const { SecretInputError, resolveSecret } = require('../secret-input');
const { PASSWORD_ENV, PASSWORD_HELP, parseConfigureArgs, resolveEmail } = require('./account');
const { BringApi } = require('./bring-api');
const { saveConfig } = require('./storage');

async function runConfigure(args, config) {
  let email;
  let secret;
  try {
    const opts = parseConfigureArgs(args);
    email = await resolveEmail(opts.email);
    secret = await resolveSecret({
      envName: PASSWORD_ENV,
      useStdin: opts.passwordStdin,
      promptText: 'Bring password (input hidden): ',
      missingHelp: PASSWORD_HELP
    });
  } catch (e) {
    if (!(e instanceof SecretInputError)) throw e;
    console.error(`✗ ${e.message}`);
    process.exit(2);
  }
  // Test the login first; the stored config only changes once it succeeds, so a wrong
  // BRING_PASSWORD or a temporary outage never replaces working stored credentials.
  let bring;
  try {
    bring = new BringApi({ mail: email, password: secret.value });
    await bring.login();
  } catch (e) {
    // bring-shopping's error messages can carry request values (email, item names, notes), so
    // only fixed text is printed for library errors.
    console.error('✗ Login failed (wrong email or password, or Bring is unreachable). The stored configuration was not changed.');
    process.exit(1);
  }
  config.email = email;
  // A password that lives in the environment is not copied to disk.
  config.password = secret.source === 'env' ? null : secret.value;
  saveConfig(config);
  if (secret.source === 'env') {
    console.error(`Password taken from ${PASSWORD_ENV} and not stored; keep ${PASSWORD_ENV} set for future logins.`);
  }
  console.log(`✓ Successfully configured and logged in as ${bring.name}`);
}

module.exports = { runConfigure };
