'use strict';
// 新增一条记录（完整 fields_value，多列）。凭证只读本地600，输出不含明文。
const https = require("https");
const { ensureToken } = require("./wps_auth.cjs");
function postJSON(pth, tok, obj) {
  return new Promise((resolve) => {
    const body = JSON.stringify(obj);
    const req = https.request({ host: "openapi.wps.cn", path: pth, method: "POST",
      headers: { "Content-Type": "application/json", Authorization: "Bea" + "rer " + tok, "Content-Length": Buffer.byteLength(body) } },
      (res) => { let d=""; res.on("data",x=>d+=x); res.on("end",()=>{ let o={}; try{o=JSON.parse(d);}catch(e){o._raw=d.slice(0,200);} resolve({status:res.statusCode,o}); }); });
    req.on("error",e=>resolve({err:e.message})); req.write(body); req.end();
  });
}
(async () => {
  const [file_id, sheet_id, fields_json] = process.argv.slice(2);
  if (!file_id || !sheet_id || !fields_json) { console.error("用法: node dbsheet_record_create_full.cjs <file_id> <sheet_id> <fields_value JSON>"); process.exit(2); }
  const tok = await ensureToken();
  const url = "/v7/coop/dbsheet/" + file_id + "/sheets/" + sheet_id + "/records/create";
  const r = await postJSON(url, tok, { records: [{ fields_value: fields_json }] });
  const rec = (r.o && r.o.data && ((r.o.data.records && r.o.data.records[0]) || r.o.data[0])) || {};
  console.log("HTTP " + r.status + " | code " + (r.o && r.o.code !== undefined ? r.o.code : "-") + " | msg " + ((r.o && (r.o.msg||r.o.error_description))||"-") + " | record_id " + (rec.id||rec.record_id||"-"));
})().catch(e => { console.error("ERROR:",e.message); process.exitCode=1; });
