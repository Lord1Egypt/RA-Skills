'use strict';
const { SyncError, check } = require('./config');

async function request(service, url, method, headers, body) {
  try {
    const response = await fetch(url, {
      method, headers, body, redirect: 'error', signal: AbortSignal.timeout(15000)
    });
    if (!response.ok) {
      await response.body?.cancel();
      throw new SyncError(service + '_HTTP_' + response.status);
    }
    let bytes = 0;
    const parts = [];
    for await (const part of response.body) {
      bytes += part.length;
      check(bytes <= 2 * 1024 * 1024, service + '_RESPONSE_TOO_LARGE');
      parts.push(part);
    }
    return JSON.parse(Buffer.concat(parts).toString('utf8'));
  } catch (error) {
    if (error instanceof SyncError) throw error;
    throw new SyncError(service + '_REQUEST_FAILED');
  }
}
module.exports = { request };
