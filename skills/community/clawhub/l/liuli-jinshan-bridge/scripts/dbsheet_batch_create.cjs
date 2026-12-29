'use strict';
// 琉璃金山桥 · 高速批量写记录（HTTPS keep-alive + 可调批大小 + 大批量被拒自动折半 + 严格串行保序）
// 用法: [BATCH=40] [GAP_MS=80] node scripts/dbsheet_batch_create.cjs <file_id> <sheet_id> <rows.json> <ids_out.json>
// rows.json 为记录对象数组（每项即 fields_value 内的字段字典）；不打印任何 token/secret 明文。
const https = require('https'), fs = require('fs');
const { ensureToken } = require('./wps_auth.cjs');
const agent = new https.Agent({ keepAlive: true, maxSockets: 4 });
const BATCH = Math.max(1, parseInt(process.env.BATCH || '40', 10));
const GAP_MS = Math.max(0, parseInt(process.env.GAP_MS || '80', 10));
const RETRY_GAP = Math.max(100, parseInt(process.env.RETRY_GAP || '600', 10));

function post(pth, tok, obj) {
  return new Promise(res => {
    const body = JSON.stringify(obj);
    const r = https.request({ host: 'openapi.wps.cn', path: pth, method: 'POST', agent,
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + tok, 'Content-Length': Buffer.byteLength(body) } },
      x => { let d = ''; x.on('data', c => d += c); x.on('end', () => { let o = {}; try { o = JSON.parse(d); } catch (e) { o._raw = d.slice(0, 300); } res({ status: x.statusCode, o }); }); });
    r.on('error', e => res({ err: e.message })); r.write(body); r.end();
  });
}
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const [FILE, SHEET, rowsFile, idsOut] = process.argv.slice(2);
  if (!FILE || !SHEET || !rowsFile || !idsOut) {
    console.error('用法: node dbsheet_batch_create.cjs <file_id> <sheet_id> <rows.json> <ids_out.json>'); process.exit(2);
  }
  const rows = JSON.parse(fs.readFileSync(rowsFile, 'utf-8'));
  if (!Array.isArray(rows) || !rows.length) { console.error('rows.json 须为非空数组'); process.exit(2); }
  const tok = await ensureToken();
  const url = `/v7/coop/dbsheet/${FILE}/sheets/${SHEET}/records/create`;
  const ids = [], fail = [];
  const t0 = Date.now();
  let i = 0, batches = 0;
  while (i < rows.length) {
    let size = Math.min(BATCH, rows.length - i), ok = false, tries = 0;
    while (!ok && size >= 1 && tries < 4) {
      const chunk = rows.slice(i, i + size);
      const recs = chunk.map(r => ({ fields_value: JSON.stringify(r) }));
      const res = await post(url, tok, { records: recs });
      const data = (res.o && res.o.data) || {};
      const created = data.records || data || [];
      if (res.status === 200 && (res.o && res.o.code === 0 || res.o && res.o.success !== false) && Array.isArray(created) && created.length === chunk.length) {
        created.forEach(c => ids.push(c.id || c.record_id || ''));
        i += size; ok = true; batches++;
      } else {
        tries++;
        console.error(`  起序${chunk[0]['序号'] ?? i} size=${size} 重试${tries}:`, res.status, JSON.stringify(res.o).slice(0, 160));
        size = Math.max(1, Math.floor(size / 2));
        await sleep(RETRY_GAP);
      }
    }
    if (!ok) { fail.push(i); console.error('  停止于', i, '已成功', ids.length, '/', rows.length); break; }
    process.stdout.write(`\r进度 ${i}/${rows.length} (${batches}批, ${((Date.now() - t0) / 1000).toFixed(1)}s)`);
    if (GAP_MS) await sleep(GAP_MS);
  }
  fs.writeFileSync(idsOut, JSON.stringify({ rows: rows.length, created: ids.length, ids, fail }, null, 1));
  console.log(`\n完成 灌入 ${ids.length}/${rows.length} | 失败批 ${fail.length} | 用时 ${((Date.now() - t0) / 1000).toFixed(1)}s | ids落盘 ${idsOut}`);
  if (fail.length || ids.length !== rows.length) process.exitCode = 1;
})().catch(e => { console.error('ERROR:', e.message); process.exitCode = 1; });
