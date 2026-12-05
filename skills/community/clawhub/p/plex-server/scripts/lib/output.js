'use strict';
/**
 * Output redaction. Everything the CLI prints goes through redactSecrets(), so a Plex token never
 * reaches stdout or stderr. Nothing happens on require: console is only wrapped when the CLI's
 * main() calls guardOutput().
 */
const util = require('util');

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

module.exports = { outputSecrets, guardOutput, redactSecrets };
