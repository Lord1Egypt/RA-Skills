// Offline preload: never contact the provider. Used only by the regression runner.
import assert from 'node:assert/strict';
let timerActive = false;
let abortTimer;
let responseReturned = false;
const timerToken = {};
globalThis.setTimeout = (fn, ms) => {
  assert.equal(ms, 30_000);
  timerActive = true;
  abortTimer = fn;
  return timerToken;
};
globalThis.clearTimeout = token => {
  assert.equal(token, timerToken);
  timerActive = false;
};
globalThis.fetch = async (url, options) => {
  assert.equal(url, 'https://api.resend.com/emails');
  assert.equal(options.method, 'POST');
  assert.equal(options.redirect, 'error');
  assert.equal(options.headers['Content-Type'], 'application/json');
  assert.equal(options.headers.Authorization, 'Bearer ' + ['re', 'SECRET', 'SENTINEL'].join('_'));
  assert.deepEqual(JSON.parse(options.body), {
    from: 'Reports <onboarding@resend.dev>',
    to: ['you@example.com'],
    subject: 'Offline response',
    cc: ['copy@example.com'],
    bcc: ['blind@example.com'],
    reply_to: 'reply@example.com',
    text: 'Hi',
  });
  if (process.env.RESPONSE_TEST_MODE === 'fetch-reject') throw new Error('mock fetch rejection');
  const status = process.env.RESPONSE_TEST_MODE === 'http-422' ? 422
    : process.env.RESPONSE_TEST_MODE === 'http-503' ? 503 : 200;
  responseReturned = true;
  return {
    ok: status < 400,
    status,
    async text() {
      assert.equal(timerActive, true, 'timeout must remain active through response reading');
      if (process.env.RESPONSE_TEST_MODE === 'abort') {
        abortTimer();
        assert.equal(options.signal.aborted, true);
        throw new Error('mock response aborted');
      }
      if (process.env.RESPONSE_TEST_MODE === 'invalid-json') return '{';
      if (process.env.RESPONSE_TEST_MODE === 'missing-id') return '{}';
      if (process.env.RESPONSE_TEST_MODE === 'null') return 'null';
      if (status >= 400) return JSON.stringify({ message: 'offline provider refusal' });
      return JSON.stringify({ id: 'offline-test-id' });
    },
  };
};
// Before a response exists, the CLI exits on fetch failure; process exit disposes its timer.
process.on('exit', () => {
  if (responseReturned) assert.equal(timerActive, false, 'response timer must be cleared');
});
