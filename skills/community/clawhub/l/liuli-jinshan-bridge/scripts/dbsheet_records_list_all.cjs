'use strict';
// 琉璃金山桥 · 全量分页列举记录（POST /v7/coop/dbsheet/<file>/sheets/<sheet>/records）
// 游标字段为 data.page_token（不是 has_more/next_page_token）；循环至记录数<page_size 或无 page_token。
// 用法: node dbsheet_records_list_all.cjs <file_id> <sheet_id> [--out <all.json>] [--page-size 100] [--quiet]
// 注意：金山读取层存在随机损坏（字段名 U+FFFD、序号随机归零），连续多次拉同一页结果不一致即读取假象，严禁追着补数据。
const https = require('https'), fs = require('fs');
const { ensureToken } = require('./wps_auth.cjs');
const agent = new https.Agent({ keepAlive: true, maxSockets: 4 });

function post(pth, tok, obj) {
  return new Promise(resolve => {
    const body = JSON.stringify(obj);
    const r = https.request({ host: 'openapi.wps.cn', path: pth, method: 'POST', agent,
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + tok, 'Content-Length': Buffer.byteLength(body) } },
      res => { let d = ''; res.on('data', x => d += x); res.on('end', () => { let o = {}; try { o = JSON.parse(d); } catch (e) { o._raw = d.slice(0, 300); } resolve({ status: res.statusCode, o }); }); });
    r.on('error', e => resolve({ err: e.message })); r.write(body); r.end();
  });
}
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const a = process.argv.slice(2);
  const FILE = a[0], SHEET = a[1];
  if (!FILE || !SHEET) { console.error('用法: node dbsheet_records_list_all.cjs <file_id> <sheet_id> [--out all.json] [--page-size 100] [--quiet]'); process.exit(2); }
  const opt = (k, d) => { const i = a.indexOf('--' + k); return i >= 0 ? a[i + 1] : d; };
  const out = opt('out', null), pageSize = Math.min(500, Math.max(1, parseInt(opt('page-size', '100'), 10))), quiet = a.includes('--quiet');
  const tok = await ensureToken();
  const url = `/v7/coop/dbsheet/${FILE}/sheets/${SHEET}/records`;
  const all = [];
  let pageToken = '', pages = 0;
  const t0 = Date.now();
  while (true) {
    let ok = false;
    for (let retry = 0; retry < 5 && !ok; retry++) {
      const r = await post(url, tok, { page_size: pageSize, page_token: pageToken, text_value: 'text' });
      const data = (r.o && r.o.data) || {};
      const recs = data.records || [];
      if (r.status === 200 && (r.o && r.o.code === 0 || r.o && r.o.success !== false)) {
        for (const rec of recs) {
          let fields = rec.fields;
          if (typeof fields === 'string') { try { fields = JSON.parse(fields); } catch (e) { fields = {}; } }
          all.push({ id: rec.id || rec.record_id || '', fields });
          if (!quiet) console.log('REC ' + (rec.id || '-') + ' ' + JSON.stringify(fields));
        }
        pageToken = data.page_token || '';
        pages++;
        ok = true;
        if (recs.length < pageSize || !pageToken) { pageToken = ''; break; }
      } else {
        console.error(`  页${pages + 1} 重试${retry + 1}:`, r.status, JSON.stringify(r.o).slice(0, 160));
        await sleep(600 * (retry + 1));
      }
    }
    if (!ok) { console.error('分页拉取失败，停止于第', pages + 1, '页'); process.exitCode = 1; break; }
    if (!pageToken) break;
  }
  if (out) fs.writeFileSync(out, JSON.stringify(all, null, 1));
  console.log(`共 ${all.length} 条 | ${pages} 页 | 用时 ${((Date.now() - t0) / 1000).toFixed(1)}s${out ? ' | 落盘 ' + out : ''} | 如字段乱码/序号归零请多次同页比对排除读取假象`);
})().catch(e => { console.error('ERROR:', e.message); process.exitCode = 1; });
