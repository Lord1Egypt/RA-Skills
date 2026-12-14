'use strict';
const { randomBytes } = require('node:crypto');
const { getConfig, requestOptions, check, SyncError } = require('./config');
const { search } = require('./shopee-client');
const { notionClient } = require('./notion-client');

function failure(error) {
  return error instanceof SyncError ? error.code : 'UNEXPECTED_ERROR';
}

async function sync(input, ask, config = getConfig()) {
  const options = requestOptions(input);
  const products = await search(config, options);
  const summary = { target: options.target, criados: 0, atualizados: 0, falhas: 0 };
  if (!products.length) return { status: 'empty', ...summary };

  const notion = notionClient(config);
  const sourceId = await notion.source();
  const plan = [];
  for (const product of products) {
    plan.push({ product, existing: await notion.find(sourceId, product.id) });
  }
  const code = randomBytes(8).toString('hex');
  const preview = {
    status: 'preview', target: options.target, category: 'Shopee',
    items: plan.map(({ product, existing }) => ({
      action: existing ? 'update' : 'create', ...product
    })),
    confirmationCode: code, expiresInSeconds: 180
  };
  const answer = await ask(preview);
  if (!answer || typeof answer !== 'object' || Object.keys(answer).length !== 1 ||
      answer.confirm !== code) return { status: 'cancelled', ...summary };

  check(await notion.source() === sourceId, 'PREVIEW_OUTDATED');
  const errors = [];
  for (const row of plan) {
    try {
      await notion.write(sourceId, row);
      if (row.existing) summary.atualizados++;
      else summary.criados++;
    } catch (error) {
      summary.falhas++;
      errors.push({ id: row.product.id, code: failure(error) });
      // A network error may mean a write succeeded without a reply. Never retry blindly.
      if (errors.at(-1).code !== 'PREVIEW_OUTDATED') break;
    }
  }
  const skipped = plan.length - summary.criados - summary.atualizados - summary.falhas;
  return { status: errors.length ? 'incomplete' : 'completed', ...summary, skipped, errors };
}

function readLine(timeoutMs) {
  const stream = process.stdin;
  return new Promise(resolve => {
    if (stream.readableEnded || stream.destroyed) return resolve(null);
    const timer = setTimeout(() => done(null), timeoutMs);
    let line = '';
    function done(value) {
      clearTimeout(timer);
      stream.pause();
      stream.off('data', receive);
      stream.off('end', stop);
      stream.off('error', stop);
      resolve(value);
    }
    function stop() { done(null); }
    function receive(chunk) {
      if (line.length + chunk.length > 4096) return stop();
      line += chunk;
      const end = line.indexOf('\n');
      if (end === -1) return;
      if (line.slice(end + 1).trim()) return stop();
      try { done(JSON.parse(line.slice(0, end))); }
      catch { stop(); }
    }
    stream.setEncoding('utf8');
    stream.once('end', stop);
    stream.once('error', stop);
    stream.on('data', receive);
    stream.resume();
  });
}

function emit(value) {
  process.stdout.write(JSON.stringify(value) + '\n');
}

async function main() {
  check(process.argv.length === 2, 'USE_JSON_STDIN');
  const input = await readLine(60000);
  check(input, 'EXPECTED_JSON_LINE');
  const result = await sync(input, preview => {
    emit(preview);
    return readLine(preview.expiresInSeconds * 1000);
  });
  emit(result);
  if (result.falhas) process.exitCode = 1;
}

if (require.main === module) {
  main().catch(error => {
    emit({ status: 'error', code: failure(error) });
    process.exitCode = 1;
  }).finally(() => process.stdin.destroy());
}

module.exports = { sync };
