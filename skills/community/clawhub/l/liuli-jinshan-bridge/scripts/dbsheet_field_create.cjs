'use strict';
// 琉璃金山桥 · 新增字段/加列（POST /v7/coop/dbsheet/<file>/sheets/<sheet>/fields）
// body {"fields":[{"name":"<列名>","type":"<类型>"}]}；非幂等，重复调用会重复建列，先查 schema 再决定。
// 用法: node dbsheet_field_create.cjs <file_id> <sheet_id> '<列名>' [类型枚举，默认 SingleLineText]
const https = require('https');
const { ensureToken } = require('./wps_auth.cjs');
function post(pth, tok, obj) {
  return new Promise(resolve => {
    const body = JSON.stringify(obj);
    const r = https.request({ host: 'openapi.wps.cn', path: pth, method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + tok, 'Content-Length': Buffer.byteLength(body) } },
      res => { let d = ''; res.on('data', x => d += x); res.on('end', () => { let o = {}; try { o = JSON.parse(d); } catch (e) { o._raw = d.slice(0, 300); } resolve({ status: res.statusCode, o }); }); });
    r.on('error', e => resolve({ err: e.message })); r.write(body); r.end();
  });
}
(async () => {
  const [FILE, SHEET, NAME, TYPE] = process.argv.slice(2);
  if (!FILE || !SHEET || !NAME) { console.error('用法: node dbsheet_field_create.cjs <file_id> <sheet_id> \'<列名>\' [类型]'); process.exit(2); }
  const tok = await ensureToken();
  const r = await post(`/v7/coop/dbsheet/${FILE}/sheets/${SHEET}/fields`, tok,
    { fields: [{ name: NAME, type: TYPE || 'SingleLineText' }] });
  console.log('加列 HTTP ' + r.status + ' code ' + (r.o && r.o.code) + ' name=' + NAME);
  if (r.status !== 200 || (r.o && r.o.code !== 0)) process.exitCode = 1;
})().catch(e => { console.error('ERROR:', e.message); process.exitCode = 1; });
