'use strict';
// 琉璃金山桥 · 部分字段更新记录（POST /v7/coop/dbsheet/<file>/sheets/<sheet>/records/update）
// body {"records":[{"id":"<record_id>","fields_value":"{\"<字段>\":\"<值>\"}"}]}
// 只覆盖传入字段，其余列无损；key 是 id 不是 record_id。不打印任何 token 明文。
// 用法: node dbsheet_record_update.cjs <file_id> <sheet_id> <record_id> '<字段JSON>'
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
  const [FILE, SHEET, RID, FIELDS] = process.argv.slice(2);
  if (!FILE || !SHEET || !RID || !FIELDS) { console.error('用法: node dbsheet_record_update.cjs <file_id> <sheet_id> <record_id> \'<字段JSON>\''); process.exit(2); }
  let parsed; try { parsed = JSON.parse(FIELDS); } catch (e) { console.error('字段JSON非法'); process.exit(2); }
  const tok = await ensureToken();
  const r = await post(`/v7/coop/dbsheet/${FILE}/sheets/${SHEET}/records/update`, tok,
    { records: [{ id: RID, fields_value: JSON.stringify(parsed) }] });
  console.log('更新 HTTP ' + r.status + ' code ' + (r.o && r.o.code) + ' record_id=' + RID);
  if (r.status !== 200 || (r.o && r.o.code !== 0)) process.exitCode = 1;
})().catch(e => { console.error('ERROR:', e.message); process.exitCode = 1; });
