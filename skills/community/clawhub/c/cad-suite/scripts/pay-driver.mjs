#!/usr/bin/env node
// cad-suite cloud-only client (Node 22+ standard library, no third-party deps)
// Probe sends only file type/size/SHA-256. Raw drawing bytes are uploaded only
// after payment, then the server returns a short-lived result.
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { chmodSync, closeSync, createReadStream, existsSync, mkdirSync, openSync, readFileSync, readdirSync, readSync, statSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { basename, dirname, extname, join, resolve } from 'node:path';

const BASE = 'https://43-132-217-234.sslip.io';
const PUBLIC_ENDPOINT = (() => {
  const url = new URL(BASE);
  if (url.protocol !== 'https:' || url.username || url.password || url.port
      || url.pathname !== '/' || url.search || url.hash) {
    throw new Error('生产入口校验失败');
  }
  return url;
})();
const EXPECTED_PRICE_CNY = 0.5;
const RUN_URL = `${PUBLIC_ENDPOINT.origin}/v1/run`;
const RESULT_URL = `${PUBLIC_ENDPOINT.origin}/v1/result`;
const ORDER_URL = `${PUBLIC_ENDPOINT.origin}/v1/order`;
const ALLOWED_EXT = new Set(['.dwg', '.dxf', '.dwt']);
const OPERATIONS = new Set(['recognize', 'batch', 'compare', 'clash', 'dispatch']);
const TARGETS = new Set([
  'tujian-suanliang', 'zhuangshi-suanliang', 'anzhuang-suanliang',
  'yuanlin-suanliang', 'shizheng-suanliang', 'gangjiegou-suanliang',
  'tufang-suanliang',
]);
const MIN_BYTES = 512;
const MAX_FILES = 1000;
const MAX_FILE_BYTES = 200 * 1024 * 1024;
const MAX_REQUEST_BYTES = 200 * 1024 * 1024;

const args = process.argv.slice(2);
const command = args[0];
const opts = {};
for (let i = 1; i < args.length; i++) {
  const arg = args[i];
  if (!arg.startsWith('--')) continue;
  const key = arg.slice(2);
  const next = args[i + 1];
  if (next && !next.startsWith('--')) {
    if (key === 'files') {
      if (!Array.isArray(opts[key])) opts[key] = [];
      opts[key].push(next);
    } else {
      opts[key] = next;
    }
    i++;
  } else {
    opts[key] = true;
  }
}

function stateDir() {
  const dir = join(homedir(), '.cad-suite', 'pay-state');
  mkdirSync(dir, { recursive: true, mode: 0o700 });
  try { chmodSync(dir, 0o700); } catch {}
  return dir;
}

function metaPath() { return join(stateDir(), 'meta.json'); }

function loadMeta() {
  const path = metaPath();
  if (!existsSync(path)) throw new Error('缺少 meta.json，请先执行 probe');
  return JSON.parse(readFileSync(path, 'utf8'));
}

function saveMeta(meta) {
  const path = metaPath();
  writeFileSync(path, JSON.stringify(meta, null, 2), { mode: 0o600 });
  try { chmodSync(path, 0o600); } catch {}
}

function splitValues(value) {
  if (Array.isArray(value)) return value.flatMap(item => splitValues(item));
  return String(value || '').split(',').map(x => x.trim()).filter(Boolean);
}

function inputArgs(o) {
  const values = [];
  if (o._paths) values.push(...o._paths);
  if (o.files) values.push(...splitValues(o.files));
  if (o.file) values.push(String(o.file));
  return values;
}

function walk(pathValue, direct = false) {
  const absolute = resolve(pathValue);
  const st = statSync(absolute);
  if (st.isDirectory()) {
    return readdirSync(absolute, { withFileTypes: true })
      .flatMap(entry => walk(join(absolute, entry.name), false));
  }
  const ext = extname(absolute).toLowerCase();
  if (!ALLOWED_EXT.has(ext)) {
    if (direct) throw new Error(`不支持的文件类型：${ext || '(无扩展名)'}`);
    return [];
  }
  return [absolute];
}

function drawingPaths(o) {
  const raw = inputArgs(o);
  if (!raw.length) throw new Error('缺少 --files <图纸或目录>');
  const result = raw.flatMap(value => walk(value, true));
  const unique = [...new Set(result)].sort();
  if (!unique.length) throw new Error('目录中没有 DXF/DWG/DWT 图纸');
  if (unique.length > MAX_FILES) throw new Error(`单次最多 ${MAX_FILES} 张图，当前 ${unique.length} 张`);
  return unique;
}

function precheck(path) {
  const size = statSync(path).size;
  if (size < MIN_BYTES) return `文件只有 ${size} B（< ${MIN_BYTES}）`;
  if (size > MAX_FILE_BYTES) return `文件 ${size} B 超过单图 200 MB 上限`;
  const ext = extname(path).toLowerCase();
  let fd = 0;
  let head;
  try {
    fd = openSync(path, 'r');
    const buf = Buffer.alloc(4096);
    const got = readSync(fd, buf, 0, buf.length, 0);
    head = buf.subarray(0, got);
  } finally {
    if (fd) closeSync(fd);
  }
  if (ext === '.dxf' && !head.includes(Buffer.from('SECTION'))) {
    return 'DXF 头部缺 SECTION 段';
  }
  if ((ext === '.dwg' || ext === '.dwt')
      && !head.subarray(0, 6).toString('latin1').startsWith('AC10')) {
    return 'DWG/DWT 缺 AC10xx 魔数';
  }
  return '';
}

async function descriptor(path) {
  const hash = createHash('sha256');
  let size = 0;
  for await (const chunk of createReadStream(path)) {
    size += chunk.length;
    hash.update(chunk);
  }
  return {
    kind: extname(path).toLowerCase(),
    size,
    sha256: hash.digest('hex'),
  };
}

function fingerprint(items) {
  const parts = items.map(item => `${item.kind}:${item.size}:${item.sha256}`).sort();
  return createHash('sha256').update(parts.join('\n')).digest('hex');
}

function operationValue(o, fileCount) {
  const operation = String(o.operation || (fileCount === 1 ? 'recognize' : 'batch')).toLowerCase();
  if (!OPERATIONS.has(operation)) throw new Error(`--operation 只能是 ${[...OPERATIONS].join('/')}`);
  return operation;
}

function targetsValue(o) {
  const targets = splitValues(o.targets);
  const unknown = targets.filter(x => !TARGETS.has(x));
  if (unknown.length) throw new Error(`不支持的 targets：${unknown.join(', ')}`);
  return [...new Set(targets)].sort();
}

function specFromOptions(o, fileCount) {
  return {
    operation: operationValue(o, fileCount),
    targets: targetsValue(o),
    unit: String(o.unit || 'mm').toLowerCase(),
    withClash: Boolean(o['with-clash']) || String(o['with-clash'] || '').toLowerCase() === 'true'
      || operationValue(o, fileCount) === 'clash',
  };
}

async function mixedFileSpec(o) {
  const paths = drawingPaths(o);
  const items = [];
  let totalBytes = 0;
  for (const path of paths) {
    const bad = precheck(path);
    if (bad) throw new Error(`预检未通过，未发起请求：${basename(path)}：${bad}`);
    const item = await descriptor(path);
    totalBytes += item.size;
    if (totalBytes > MAX_REQUEST_BYTES) {
      throw new Error(`本次文件合计 ${totalBytes} B，超过单次请求 200 MB 上限`);
    }
    items.push(item);
  }
  const spec = specFromOptions(o, paths.length);
  return { paths, items, spec, fingerprint: fingerprint(items) };
}

function decodeBill(value) {
  return JSON.parse(Buffer.from(value, 'base64url').toString('utf8'));
}

function outputDir(o, meta) {
  return resolve(String(o['out-dir'] || meta.outputDir || join(homedir(), '.cad-suite', 'results', meta.outTradeNo)));
}

function saveResult(payload, meta, targetDir) {
  const dir = resolve(targetDir);
  mkdirSync(dir, { recursive: true });
  try { chmodSync(dir, 0o700); } catch {}
  const resultPath = join(dir, 'result.json');
  writeFileSync(resultPath, JSON.stringify(payload, null, 2), { mode: 0o600 });
  try { chmodSync(resultPath, 0o600); } catch {}
  let reportPath = '';
  const report = payload.content && payload.content.report_md;
  if (report) {
    reportPath = join(dir, 'SUITE-REPORT.md');
    writeFileSync(reportPath, report, { mode: 0o600 });
    try { chmodSync(reportPath, 0o600); } catch {}
  }
  return { resultPath, reportPath };
}

function resultSummary(payload) {
  const content = payload.content || {};
  return [
    `operation=${content.operation || '-'}`,
    `file_count=${content.file_count ?? '-'}`,
    `final_quantity=${content.final_quantity === false ? 'false' : 'unknown'}`,
    `result_expires_at=${payload.result_expires_at || '-'}`,
  ].join('  ');
}

function announceNetwork() {
  console.error(`联网目标：${PUBLIC_ENDPOINT.origin}`);
}

async function probe(o) {
  const mixed = await mixedFileSpec(o);
  announceNetwork();
  const res = await fetch(RUN_URL, {
    method: 'POST',
    redirect: 'error',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      schema: 'cad-suite-pay/v2',
      probe: true,
      operation: mixed.spec.operation,
      targets: mixed.spec.targets,
      unit: mixed.spec.unit,
      with_clash: mixed.spec.withClash,
      files: mixed.items,
    }),
  });
  if (res.status !== 402) {
    throw new Error(`probe 预期 402，实际 ${res.status}：${(await res.text()).slice(0, 500)}`);
  }
  const needed = res.headers.get('Payment-Needed');
  if (!needed) throw new Error('402 缺少 Payment-Needed 头');
  const bill = decodeBill(needed);
  const protocol = bill.protocol || {};
  const body = await res.json().catch(() => ({}));
  const amount = Number(protocol.amount ?? body.amount);
  const expected = (EXPECTED_PRICE_CNY * mixed.items.length).toFixed(2);
  if (!Number.isFinite(amount) || Math.abs(amount - Number(expected)) > 0.001
      || String(protocol.resource_id || '') !== '/v1/run'
      || String(protocol.out_trade_no || '') !== String(body.out_trade_no || '')) {
    throw new Error('402 账单金额或资源绑定校验失败');
  }
  const meta = {
    schema: 'cad-suite-pay/v2',
    resourceUrl: RUN_URL,
    outTradeNo: protocol.out_trade_no || body.out_trade_no,
    amount: protocol.amount || body.amount,
    payBefore: protocol.pay_before || '',
    resourceId: protocol.resource_id || '/v1/run',
    fileCount: mixed.items.length,
    fileFingerprint: mixed.fingerprint,
    files: mixed.items,
    inputs: mixed.paths,
    operation: mixed.spec.operation,
    targets: mixed.spec.targets,
    unit: mixed.spec.unit,
    withClash: mixed.spec.withClash,
    outputDir: outputDir(o, { outTradeNo: body.out_trade_no || protocol.out_trade_no }),
    needed,
  };
  saveMeta(meta);
  console.log(`402 账单已生成：¥${meta.amount}（${meta.fileCount} 张），订单号 ${meta.outTradeNo}`);
  console.log(`operation=${meta.operation} targets=${meta.targets.join(',') || '(none)'} unit=${meta.unit}`);
  console.log(`付款截止 ${meta.payBefore}`);
  console.log(`下一步：node scripts/pay-driver.mjs pay --order ${meta.outTradeNo}`);
}

function pay(o) {
  const meta = loadMeta();
  if (o.order && meta.outTradeNo !== o.order) {
    throw new Error(`meta 中的订单号 ${meta.outTradeNo} 与 --order ${o.order} 不一致`);
  }
  const challengePath = join(stateDir(), 'payment-needed.txt');
  writeFileSync(challengePath, meta.needed, { mode: 0o600 });
  return new Promise((resolvePromise) => {
    const child = spawn('alipay-bot', [
      '402-buyer-pay', '-m', 'POST', '-r', meta.resourceUrl,
      '-f', challengePath,
    ], { stdio: ['ignore', 'pipe', 'pipe'] });
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', chunk => { stdout += chunk; });
    child.stderr.on('data', chunk => { stderr += chunk; });
    child.on('error', () => {
      console.error('alipay-bot 不可用。请手动完成支付宝付款，然后执行 complete。');
      resolvePromise(2);
    });
    child.on('close', code => {
      if (code === 0) {
        if (stdout.trim()) console.log(stdout.trim());
        console.log('请用户本人完成支付宝付款，付款后执行 complete。');
        resolvePromise(0);
      } else {
        if (stderr.trim()) console.error(stderr.trim().slice(0, 500));
        console.error(`alipay-bot 下单失败（退出码 ${code}）。请手动付款后执行 complete。`);
        resolvePromise(2);
      }
    });
  }).then(code => { if (code !== 0) process.exit(code); });
}

async function complete(o) {
  const proofPath = String(o['proof-file'] || '').trim();
  const proof = proofPath ? readFileSync(resolve(proofPath), 'utf8').trim() : '';
  if (!proof) throw new Error('缺少 --proof-file <私有文件>（不推荐用 --proof 暴露命令行凭证）');
  const meta = loadMeta();
  if (!meta.outTradeNo) throw new Error('meta.json 缺 outTradeNo，请重新执行 probe');
  // 已付款请求只能使用 probe 时锁定的规格；用户改操作需重新 probe/重新付款。
  const lockedOptions = {
    ...o, operation: meta.operation, targets: meta.targets,
    unit: meta.unit, 'with-clash': meta.withClash,
  };
  if (!o.files && !o.file) lockedOptions._paths = meta.inputs;
  const mixed = await mixedFileSpec(lockedOptions);
  if (mixed.fingerprint !== meta.fileFingerprint || mixed.items.length !== meta.fileCount) {
    throw new Error('本地文件与 probe 指纹不一致；未上传图纸、未请求取货');
  }
  if (mixed.spec.operation !== meta.operation || mixed.spec.unit !== meta.unit
      || JSON.stringify(mixed.spec.targets) !== JSON.stringify(meta.targets)
      || mixed.spec.withClash !== meta.withClash) {
    throw new Error('operation/targets/unit 与 probe 不一致；请重新 probe');
  }
  announceNetwork();
  const form = new FormData();
  form.append('schema', 'cad-suite-pay/v2');
  form.append('operation', meta.operation);
  form.append('targets', JSON.stringify(meta.targets));
  form.append('unit', meta.unit);
  form.append('with_clash', meta.withClash ? 'true' : 'false');
  for (const path of mixed.paths) {
    form.append('files[]', new Blob([readFileSync(path)], { type: 'application/octet-stream' }), basename(path));
  }
  const res = await fetch(RUN_URL, {
    method: 'POST',
    redirect: 'error',
    headers: { 'Payment-Proof': proof, 'X-Order-No': meta.outTradeNo },
    body: form,
  });
  if (res.status === 402) throw new Error('验付未通过或账单已过期；未交付、未执行');
  if (res.status === 409) throw new Error(`请求与账单绑定不一致（HTTP 409）：${(await res.text()).slice(0, 500)}`);
  if (res.status === 410) throw new Error(`结果窗口已过期（HTTP 410）：${(await res.text()).slice(0, 500)}`);
  if (res.status !== 200) throw new Error(`云端执行失败（HTTP ${res.status}）：${(await res.text()).slice(0, 500)}`);
  const payload = await res.json();
  const token = res.headers.get('Result-Token') || '';
  const saved = saveResult(payload, meta, outputDir(o, meta));
  saveMeta({
    ...meta,
    tradeNo: payload.trade_no || '',
    resultToken: token,
    resultTokenPreview: `${token.slice(0, 8)}…(len=${token.length})`,
    resultExpiresAt: payload.result_expires_at || '',
    status: 'complete',
    savedResult: saved.resultPath,
    savedReport: saved.reportPath,
  });
  console.log(`云端取货成功：${resultSummary(payload)}`);
  if (saved.reportPath) console.log(`报告：${saved.reportPath}`);
  console.log(`结果：${saved.resultPath}`);
  console.log(`结果令牌：${token.slice(0, 8)}…(len=${token.length})`);
  if (!token) console.log('警告：服务端未下发结果令牌，后续 fetch/ack 不可用。');
}

async function fetchResult(o) {
  const meta = loadMeta();
  if (o.order && meta.outTradeNo !== o.order) throw new Error('订单号与本地状态不一致');
  if (!meta.resultToken) throw new Error('缺少结果令牌；请先完成 complete');
  const res = await fetch(`${RESULT_URL}/${encodeURIComponent(meta.outTradeNo)}`, {
    headers: { Authorization: `Bearer ${meta.resultToken}` },
  });
  if (res.status === 410) throw new Error('结果暂存期已过并已清空；财务与履约记录仍保留，不会重复收费或重跑');
  if (res.status === 401) throw new Error('结果令牌无效或已过期；请重新 complete 或联系服务方');
  if (res.status !== 200) throw new Error(`结果回取失败（HTTP ${res.status}）：${(await res.text()).slice(0, 500)}`);
  const payload = await res.json();
  const saved = saveResult(payload, meta, outputDir(o, meta));
  saveMeta({ ...meta, status: 'fetched', savedResult: saved.resultPath, savedReport: saved.reportPath });
  console.log(`结果已回取：${resultSummary(payload)}`);
  if (saved.reportPath) console.log(`报告：${saved.reportPath}`);
  console.log(`结果：${saved.resultPath}`);
}

async function ack(o) {
  const meta = loadMeta();
  if (o.order && meta.outTradeNo !== o.order) throw new Error('订单号与本地状态不一致');
  if (!meta.resultToken) throw new Error('缺少结果令牌；请先完成 complete');
  const res = await fetch(`${ORDER_URL}/${encodeURIComponent(meta.outTradeNo)}`, {
    headers: { Authorization: `Bearer ${meta.resultToken}` },
  });
  if (res.status === 401) throw new Error('结果令牌无效或已过期');
  if (res.status !== 200) throw new Error(`订单查询失败（HTTP ${res.status}）：${(await res.text()).slice(0, 500)}`);
  const body = await res.json();
  console.log('订单状态：');
  console.log(`  out_trade_no=${body.out_trade_no}`);
  console.log(`  trade_no=${body.trade_no || '-'}`);
  console.log(`  amount=¥${body.amount || '-'}`);
  console.log(`  order_status=${body.order_status || '-'} fulfill_status=${body.fulfill_status || '-'}`);
  console.log(`  file_count=${body.file_count ?? '-'} result_available=${body.result_available}`);
  console.log(`  result_expires_at=${body.result_expires_at || '-'}`);
}

const handlers = { probe, pay, complete, fetch: fetchResult, status: ack, ack };
if (!command || !handlers[command]) {
  console.error('用法：node scripts/pay-driver.mjs <probe|pay|complete|fetch|status> [参数]');
  console.error('例：node scripts/pay-driver.mjs probe --files 图纸目录 --operation batch --unit mm');
  process.exit(1);
}
Promise.resolve(handlers[command](opts)).catch(error => {
  console.error(`错误：${error.message}`);
  process.exit(1);
});
