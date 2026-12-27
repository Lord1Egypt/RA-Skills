import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';
import {fileURLToPath} from 'node:url';

const translator = new URL('../translate.mjs', import.meta.url).href;
const checker = fileURLToPath(new URL('../check-translation.mjs', import.meta.url));
const key = 'fixture-key:fx';

function fixture(t) {
  const cwd = mkdtempSync(join(tmpdir(), 'translation-test-'));
  t.after(() => rmSync(cwd, {force: true, recursive: true}));
  return cwd;
}

function translate(cwd, args, mock, env = {}) {
  return spawnSync(process.execPath, ['--input-type=module', '--eval', `
    import assert from 'node:assert/strict';
    process.argv = ['node', 'translate.mjs', ...${JSON.stringify(args)}];
    globalThis.fetch = () => { throw Error('unexpected network request'); };
    ${mock}
    await import(${JSON.stringify(translator)});
  `], {cwd, encoding: 'utf8', timeout: 5000,
    env: {...process.env, DEEPL_API_KEY: key, DEEPL_API_HOST: '', ...env}});
}

test('translation sends one source passage to the selected official host and keeps data and output spacing', t => {
  const cwd = fixture(t);
  const text = '  Hello {name}.\n\n--t  ';
  for (const [host, source] of [['', ''], ['API.DEEPL.COM', ' EN ']]) {
    const args = ['--target-lang', 'ZH-HANS', '-t=' + text, '--glossary', 'API=$&;malformed'];
    if (source) args.push('--source-lang', source);
    const result = translate(cwd, args, `
      const originalTimeout = AbortSignal.timeout;
      AbortSignal.timeout = seconds => {
        assert.equal(seconds, 60000);
        return originalTimeout(seconds);
      };
      globalThis.fetch = async (url, options) => {
        assert.equal(url, ${JSON.stringify('https://' + (host.toLowerCase() || 'api-free.deepl.com') + '/v2/translate')});
        assert.equal(options.redirect, 'error');
        assert.equal(options.method, 'POST');
        assert.equal(options.headers.Authorization, 'DeepL-Auth-Key ' + process.env.DEEPL_API_KEY);
        assert.deepEqual(JSON.parse(options.body), ${JSON.stringify({
          text: [text], target_lang: 'ZH-HANS', ...(source ? {source_lang: source.trim()} : {}),
        })});
        return new Response(JSON.stringify({translations: [{text: ${JSON.stringify('  API {name}。\n\n--t  ' + (source ? '\n' : ''))}}]}));
      };
    `, {DEEPL_API_HOST: host});
    assert.equal(result.status, 0, result.stderr);
    assert.equal(result.stdout, '  $& {name}。\n\n--t  \n');
    assert.match(result.stderr, /WARNING: glossary pair/);
  }
});

test('translation rejects missing credentials, invalid destinations and invalid arguments without sending', t => {
  const cwd = fixture(t);
  const valid = ['--target', 'EN-US', '--text=--help'];
  for (const [args, env, message] of [
    [valid, {DEEPL_API_KEY: ''}, /DEEPL_API_KEY is not set/],
    [valid, {DEEPL_API_HOST: 'api.deepl.com/anything'}, /bare DEEPL_API_HOST/],
    [valid, {DEEPL_API_HOST: 'invalid.example'}, /bare DEEPL_API_HOST/],
    [['--target'], {}, /needs a value/],
    [['--target', 'EN', '--text', '  \n  '], {}, /No text provided/],
    [['--target', 'EN', '--text', 'a', '--source='], {}, /source needs a language/],
  ]) {
    const result = translate(cwd, args, '', env);
    assert.equal(result.status, 1, result.stderr);
    assert.equal(result.stdout, '');
    assert.match(result.stderr, message);
    assert.doesNotMatch(result.stderr, /unexpected network request/);
  }
});

test('translation failures emit no result or credential', t => {
  const cwd = fixture(t);
  for (const [handler, message] of [
    ["return new Response(process.env.DEEPL_API_KEY, {status: 400});", /HTTP 400.*redacted/],
    ["return new Response(null, {status: 403});", /403 Forbidden/],
    ["return new Response(null, {status: 456});", /456.*usage limit/],
    ["return new Response('bad JSON');", /Invalid JSON/],
    ['return new Response(JSON.stringify({translations: [{text: "A"}, {text: "B"}]}));', /no translation/],
    ['return new Response(JSON.stringify({translations: [{text: " "}]}));', /no translation/],
    ["throw new DOMException('timeout', 'TimeoutError');", /within 60s/],
    ["return {ok:true, json:async () => {throw Error('aborted')}};", /response never finished/],
    ["throw Error(process.env.DEEPL_API_KEY);", /request failed.*redacted/],
  ]) {
    const result = translate(cwd, ['--target', 'EN', '--text=--help'], 'globalThis.fetch = async () => {' + handler + '};');
    assert.equal(result.status, 1, result.stderr);
    assert.equal(result.stdout, '');
    assert.match(result.stderr, message);
    assert.ok(!result.stderr.includes(key));
  }
  const removed = translate(cwd, ['--target', 'EN', '--text=--help', '--glossary', 'A='],
    'globalThis.fetch = async () => new Response(JSON.stringify({translations: [{text: "A"}]}));');
  assert.equal(removed.status, 1, removed.stderr);
  assert.equal(removed.stdout, '');
  assert.match(removed.stderr, /removed the entire translation/);
});

test('printf tokens can touch units without becoming numeric text', t => {
  const cwd = fixture(t);
  writeFileSync(join(cwd, 'source.txt'), '100%%done, 50%%ID%, 50%discount: %1$dkg / %sGB');
  for (const [text, status] of [['%1$d 千克 / %s GB', 0], ['1 千克 / GB', 1], ['%1$dkg / GB', 1]]) {
    writeFileSync(join(cwd, 'translation.txt'), '完成 100%%，50% %ID%，折扣 50% ' + text);
    const result = spawnSync(process.execPath, [checker, 'source.txt', 'translation.txt'], {cwd, encoding: 'utf8'});
    assert.equal(result.status, status, result.stderr);
    if (status) assert.match(result.stderr, /placeholder tokens/);
  }
});

test('checks line structure, literal tokens and their multiplicity in actual target files', t => {
  const cwd = fixture(t);
  writeFileSync(join(cwd, 'source.txt'), 'Give {name} 2 × 2 and 12.5%.\r\n\r\nUse {{item}} %s.\r\n');
  for (const [translation, status, message] of [
    ['给{name}共2 × 2，比例12.5%。\n\n使用%s {{item}}。', 0, /PASS:/],
    ['给{name}共2 × 2，比例12.5%。\n使用%s {{item}}。', 1, /line breaks/],
    ['给{name}共2，比例12.5%。\n\n使用%s {{item}}。', 1, /line 1: numeric tokens/],
    ['给{other}共2 × 2，比例12.5%。\n\n使用%s {{item}}。', 1, /line 1: placeholder tokens/],
    ['给%s共2 × 2，比例12.5%。\n\n使用{name} {{item}}。', 1, /line 1: placeholder tokens/],
    [Buffer.from([0xff]), 1, /UTF-8/i],
  ]) {
    writeFileSync(join(cwd, 'translation.txt'), translation);
    const result = spawnSync(process.execPath, [checker, 'source.txt', 'translation.txt'], {cwd, encoding: 'utf8'});
    assert.equal(result.status, status, result.stderr);
    assert.match(result.stdout + result.stderr, message);
  }
});
