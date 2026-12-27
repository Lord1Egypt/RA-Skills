#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { spawnSync } = require('node:child_process');
const { parseArgs } = require('node:util');
const { setTimeout: sleep } = require('node:timers/promises');

const usage = [
  'node compare.cjs plan --models ID,ID,... --prompt-file FILE --ratio 16:9 --out NEW_DIR',
  'node compare.cjs run DIR --approve PLAN_ID',
  'node compare.cjs resume DIR',
  'node compare.cjs sheet --item "Label=path" --item "Label=path" --out NEW.jpg'
].join('\n');

function check(ok, message) {
  if (!ok) throw Error(message);
}
function json(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}
function save(file, data) {
  const tmp = file + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2) + '\n', { mode: 0o600, flag: 'wx' });
  fs.renameSync(tmp, file);
}
function cli(...args) {
  // CLI stderr can include signed asset URLs. Never persist it or echo the full response.
  const result = spawnSync('imagifly', args, {
    encoding: 'utf8', timeout: 210000, stdio: ['ignore', 'pipe', 'ignore']
  });
  if (result.error) throw Error('imagifly ' + result.error.code);
  let body;
  try { body = JSON.parse(result.stdout); } catch { throw Error('Invalid CLI response'); }
  if (result.status !== 0 || body?.ok !== true) {
    const code = /^[A-Z0-9_]{1,64}$/.test(body?.error) ? body.error : 'CLI_ERROR';
    throw Error(code);
  }
  return body;
}

function quote(ids, ratio) {
  check(ids.length >= 2 && ids.length <= 8 && new Set(ids).size === ids.length,
    'Choose 2 to 8 distinct live model IDs.');
  const catalog = cli('models', 'image').models;
  return ids.map(id => {
    const m = catalog.find(model => model.id === id);
    check(m && /^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$/.test(id), 'Unavailable model. Check imagifly models image.');
    check(id !== 'Qwen-Image-Edit', 'This comparison accepts text-to-image models only.');
    const ratios = ['1:1', '16:9', '9:16'];
    if (['nano-banana-2', 'gpt-image-2', 'doubao-seedream-5-5', 'grok-imagine-image'].includes(id)) {
      ratios.push('4:3', '3:4');
      if (id !== 'grok-imagine-image') ratios.push('3:2', '2:3');
    }
    check(ratios.includes(ratio), 'Unverified ratio for ' + id + '. Supported here: ' + ratios.join(', '));
    check(m.resolutionTiers?.includes('1k') && m.defaultResolutionTier === '1k'
      && Number.isFinite(m.credits) && m.credits > 0, 'No default 1K quote for ' + id);
    return { id, label: m.label || id, credits: m.credits };
  });
}

function planId(dir, plan) {
  return createHash('sha256').update(JSON.stringify([dir, plan])).digest('hex').slice(0, 16);
}

function plan(args) {
  check(args.models && args['prompt-file'] && args.out, usage);
  const prompt = fs.readFileSync(args['prompt-file'], 'utf8').trim();
  check(prompt && !prompt.includes('\0'), 'Provide a single nonempty prompt.');
  const ratio = args.ratio || '1:1';
  const models = quote(args.models.split(',').map(id => id.trim()), ratio);
  const total = Number(models.reduce((sum, m) => sum + m.credits, 0).toFixed(2));
  const spec = { prompt, ratio, tier: '1k', models, total };
  const dir = path.resolve(args.out);
  fs.mkdirSync(dir, { mode: 0o700 });
  save(path.join(dir, 'plan.json'), spec);
  return { dir, ...spec, planId: planId(dir, spec), submitted: 0 };
}

function renderer() {
  try { return require('./sheet.cjs'); }
  catch { throw Error('Install sharp from the skill package.json before generating or making a sheet.'); }
}

async function collect(job, dir, timeout) {
  const pending = path.join(dir, job.id + '.download');
  const deadline = Date.now() + timeout * 1000;
  for (;;) {
    let result;
    try {
      result = cli('image', 'get', '--id', job.generationId, '--out', pending);
    } catch (err) {
      if (err.message !== 'NOT_READY') throw err;
      if (Date.now() >= deadline) throw Error('POLL_TIMEOUT');
      await sleep(3000);
      continue;
    }
    const g = result.generation;
    check(g?.id === job.generationId && g.status === 'success', 'UNEXPECTED_RESULT');
    const { format, width, height } = await renderer().inspect(pending);
    const file = job.id + '.' + (format === 'jpeg' ? 'jpg' : format);
    fs.renameSync(pending, path.join(dir, file));
    Object.assign(job, { file, width, height, status: 'saved' });
    if (Number.isFinite(g.cost)) job.cost = g.cost;
    return;
  }
}

async function execute(dir, approval, timeout) {
  const spec = json(path.join(dir, 'plan.json'));
  const stateFile = path.join(dir, 'jobs.json');
  const { sheet } = renderer();
  let jobs;
  if (approval !== undefined) {
    check(approval === planId(dir, spec), 'Mismatch. Review the exact quote before running.');
    check(!fs.existsSync(stateFile), 'Already started. Use resume, which never submits.');
    const prices = quote(spec.models.map(m => m.id), spec.ratio);
    check(JSON.stringify(prices) === JSON.stringify(spec.models) && spec.tier === '1k',
      'Catalog changed. Create a fresh quote and request approval.');
    jobs = prices.map(m => ({ ...m, status: 'unsubmitted' }));
    // Exclusive create before any charge. Two processes cannot spend the same approval twice.
    fs.writeFileSync(stateFile, JSON.stringify(jobs), { flag: 'wx', mode: 0o600 });
  } else {
    jobs = json(stateFile);
    check(jobs.every((j, i) => j.id === spec.models[i]?.id && /^[a-z0-9][a-z0-9_.-]*$/i.test(j.id)),
      'Job IDs do not match the plan.');
  }
  let halted = false;
  for (const job of jobs) {
    try {
      if (approval !== undefined && !halted && job.status === 'unsubmitted') {
        // Save before POST, then again as soon as the server returns an ID.
        job.status = 'submission_unknown';
        save(stateFile, jobs);
        const { generation: g, settings } = cli('image', 'generate', '--model', job.id,
          '--prompt', spec.prompt, '--ratio', spec.ratio, '--resolution-tier', spec.tier);
        check(typeof g?.id === 'string' && g.id, 'NO_GENERATION_ID');
        Object.assign(job, { generationId: g.id, status: 'pending', cost: g.cost });
        save(stateFile, jobs);
        if (settings?.model !== job.id || settings?.resolutionTier !== spec.tier ||
            settings?.ratio !== spec.ratio || g.cost !== job.credits) {
          job.warning = 'Check returned settings and cost. Remaining submissions stopped.';
          job.actual = { model: settings?.model, tier: settings?.resolutionTier, ratio: settings?.ratio };
          halted = true;
        }
      }
      if (job.status === 'pending') {
        delete job.error;
        await collect(job, dir, timeout);
        if (job.cost !== job.credits) {
          job.warning = 'Price mismatch. Remaining submissions stopped.';
          halted = true;
        }
        save(stateFile, jobs);
      }
    } catch (err) {
      job.error = err.message;
      if (job.status === 'submission_unknown' && [
        'UNAUTHORIZED', 'PAID_PLAN_REQUIRED', 'INSUFFICIENT_CREDITS', 'INVALID_IMAGE_REQUEST',
        'BAD_ARGS', 'CONCURRENCY_LIMIT', 'MODEL_MODERATION_CIRCUIT_OPEN'
      ].includes(err.message)) job.status = 'rejected';
      if (err.message === 'GENERATION_FAILED') job.status = 'failed';
      else halted = true;
      save(stateFile, jobs);
    }
  }
  const items = jobs.filter(j => j.status === 'saved' && !j.warning)
    .map(j => ({ label: j.label, file: path.join(dir, j.file) }));
  const complete = items.length === jobs.length;
  const out = path.join(dir, complete ? 'comparison.jpg' : 'partial-' + items.length + '.jpg');
  if (items.length >= 2 && !fs.existsSync(out)) await sheet(items, out);
  if (!complete) process.exitCode = 2;
  return { dir, complete, jobs, sheet: items.length >= 2 ? out : null };
}

async function main([command, ...argv]) {
  const str = { type: 'string' };
  const modes = {
    plan: { models: str, 'prompt-file': str, ratio: str, out: str },
    run: { approve: str, timeout: str }, resume: { timeout: str },
    sheet: { item: { type: 'string', multiple: true }, out: str }
  };
  if (!command || command === '--help') return console.log(usage);
  check(Object.hasOwn(modes, command), usage);
  const { values: args, positionals } = parseArgs({ args: argv, options: modes[command], allowPositionals: true });
  const batch = command === 'run' || command === 'resume';
  check(positionals.length === (batch ? 1 : 0), usage);
  if (command === 'plan') return plan(args);
  if (command === 'sheet') {
    check(args.item && /\.jpe?g$/i.test(args.out || ''), usage);
    return renderer().sheet(args.item.map(item => {
      const i = item.indexOf('=');
      check(i > 0 && i < item.length - 1, usage);
      return { label: item.slice(0, i), file: item.slice(i + 1) };
    }), args.out);
  }
  check(command !== 'run' || args.approve, 'Approval required before generation.');
  const timeout = Number(args.timeout ?? 300);
  check(Number.isInteger(timeout) && timeout > 0 && timeout <= 3600, 'Use a timeout of 1 to 3600 seconds.');
  return execute(path.resolve(positionals[0]), args.approve, timeout);
}

main(process.argv.slice(2)).then(result => {
  if (result) console.log(JSON.stringify(result, null, 2));
}).catch(err => {
  console.error(err.message);
  process.exitCode = 1;
});
