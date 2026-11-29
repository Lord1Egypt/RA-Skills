'use strict';
/**
 * Secret input without the command line.
 *
 * Resolution order for a secret:
 *   1. environment variable
 *   2. stdin, only when the caller passed an explicit --*-stdin flag and stdin is not a terminal
 *      (a terminal would echo the secret); only the first line is read
 *   3. no-echo prompt, only when stdin is an interactive terminal
 * Anything else fails fast with a SecretInputError, so a non-interactive caller (an agent)
 * never hangs waiting for input. Secrets are never read from argv, never echoed, never logged.
 */

class SecretInputError extends Error {}

/**
 * Read the first line of stdin: up to the first newline, or EOF if there is none. It does not wait
 * for EOF once the line is complete, so a parent that writes the line and keeps its pipe open
 * until the CLI exits does not deadlock. The line ending (\n or \r\n) is removed, nothing else.
 */
function readStdinFirstLine(input = process.stdin) {
  return new Promise((resolve, reject) => {
    let data = '';
    let settled = false;
    const done = (line) => {
      if (settled) return;
      settled = true;
      input.removeListener('data', onData);
      input.removeListener('end', onEnd);
      input.removeListener('error', onError);
      input.pause();
      if (typeof input.unref === 'function') input.unref(); // an open pipe must not keep the CLI alive
      resolve(line.endsWith('\r') ? line.slice(0, -1) : line);
    };
    const onData = (chunk) => {
      data += chunk;
      const nl = data.indexOf('\n');
      if (nl !== -1) done(data.slice(0, nl));
    };
    const onEnd = () => done(data);
    const onError = (err) => { if (!settled) { settled = true; reject(err); } };
    input.setEncoding('utf8');
    input.on('data', onData);
    input.on('end', onEnd);
    input.on('error', onError);
  });
}

/**
 * Prompt on stderr and read a line from the terminal without echoing it.
 *
 * Escape sequences are parsed with a small state machine that survives across chunks, so an
 * arrow key split over two reads is still ignored. CSI (ESC [ ...) and SS3 (ESC O x) sequences
 * are dropped; other ESC+key pairs (Alt+key) are dropped too. Bracketed paste
 * (ESC[200~ ... ESC[201~) is treated as text: the content is kept, the markers are dropped, and
 * control characters inside the paste (such as a copied trailing newline) are ignored.
 */
function promptHidden(question, { input = process.stdin, output = process.stderr } = {}) {
  return new Promise((resolve, reject) => {
    if (!input.isTTY || typeof input.setRawMode !== 'function') {
      reject(new SecretInputError('No interactive terminal available for a hidden prompt.'));
      return;
    }
    let value = '';
    let esc = 'none'; // 'none' | 'esc' (after ESC) | 'csi' (after ESC [) | 'ss3' (after ESC O)
    let csiParams = '';
    let pasting = false;
    let done = false;
    const finish = (err) => {
      done = true;
      input.removeListener('data', onData);
      input.setRawMode(false);
      input.pause();
      output.write('\n');
      if (err) reject(err); else resolve(value);
    };
    // Returns true when the character was consumed by escape-sequence parsing.
    const escapeStep = (ch) => {
      if (esc === 'none') {
        if (ch !== '\u001b') return false;
        esc = 'esc';
        return true;
      }
      if (esc === 'esc') {
        if (ch === '[') { esc = 'csi'; csiParams = ''; } else if (ch === 'O') { esc = 'ss3'; } else { esc = 'none'; }
        return true;
      }
      if (esc === 'ss3') { esc = 'none'; return true; }
      // CSI: parameter and intermediate bytes 0x20-0x3F, then one final byte 0x40-0x7E.
      const code = ch.codePointAt(0);
      if (code >= 0x20 && code <= 0x3f) { csiParams += ch; return true; }
      esc = 'none';
      if (ch === '~' && csiParams === '200') pasting = true;
      else if (ch === '~' && csiParams === '201') pasting = false;
      return true; // final byte, or a malformed byte that ends the sequence: dropped either way
    };
    const onData = (chunk) => {
      for (const ch of chunk) {
        if (done) return;
        if (escapeStep(ch)) continue;
        if (pasting) {
          if (ch >= ' ' && ch !== '\u007f') value += ch; // pasted text; control characters ignored
          continue;
        }
        if (ch === '\r' || ch === '\n') { finish(); return; }
        if (ch === '\u0003') { finish(new SecretInputError('Cancelled.')); return; } // Ctrl+C
        if (ch === '\u0004') { // Ctrl+D
          if (value === '') { finish(new SecretInputError('Cancelled.')); return; }
          finish(); return;
        }
        if (ch === '\u007f' || ch === '\b') { // remove one whole character, not half a surrogate pair
          value = Array.from(value).slice(0, -1).join('');
          continue;
        }
        if (ch < ' ') continue; // other control characters
        value += ch;
      }
    };
    output.write(question);
    input.setEncoding('utf8');
    input.setRawMode(true);
    input.resume();
    input.on('data', onData);
  });
}

const isBlank = (v) => v === undefined || v === null || v.trim() === '';

/**
 * Resolve one secret.
 * @param {object} o
 * @param {string} o.envName       environment variable checked first
 * @param {boolean} o.useStdin     the caller passed the explicit --*-stdin flag
 * @param {string} o.promptText    hidden prompt shown on a terminal
 * @param {string} o.missingHelp   message when no source is available (must not contain secrets)
 * @returns {Promise<{value: string, source: 'env'|'stdin'|'prompt'}>}
 *
 * An empty or whitespace-only value from any source counts as missing. Values are otherwise
 * returned as given (only the stdin line ending is removed), because passwords may start or end
 * with spaces; callers that know their secret has no spaces (such as a token) may trim it.
 */
async function resolveSecret({ envName, useStdin, promptText, missingHelp,
  env = process.env, input = process.stdin, output = process.stderr }) {
  const fromEnv = env[envName];
  if (!isBlank(fromEnv)) return { value: fromEnv, source: 'env' };
  if (useStdin) {
    // A terminal would echo what is typed; the hidden prompt is the way to type a secret.
    if (input.isTTY) {
      throw new SecretInputError('The stdin option expects piped input, not a terminal. '
        + 'Run the command without it to get a hidden prompt.');
    }
    const value = await readStdinFirstLine(input);
    if (isBlank(value)) throw new SecretInputError(missingHelp);
    return { value, source: 'stdin' };
  }
  if (input.isTTY) {
    const value = await promptHidden(promptText, { input, output });
    if (isBlank(value)) throw new SecretInputError(missingHelp);
    return { value, source: 'prompt' };
  }
  throw new SecretInputError(missingHelp);
}

/** A copy of process.env without the named variables, for child processes. */
// Names are compared case-insensitively: Windows environment names are case-insensitive, so a
// variable stored as "plex_token" is the same variable as PLEX_TOKEN there and must go too.
function envWithout(names, env = process.env) {
  const drop = new Set(names.map(n => n.toUpperCase()));
  const copy = {};
  for (const [key, value] of Object.entries(env)) {
    if (!drop.has(key.toUpperCase())) copy[key] = value;
  }
  return copy;
}

module.exports = { SecretInputError, resolveSecret, promptHidden, readStdinFirstLine, envWithout };
