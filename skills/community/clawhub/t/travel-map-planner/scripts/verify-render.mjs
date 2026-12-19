// 通用池页验收：滚动全程逐屏核对「带 src ≤2」与底图渲染；滚完后核对全部内容（图/文/链接）。
// 用法：node verify-render.mjs <html> <data.json> <label> [--max 2] [--no-content]
import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync, readFileSync, mkdirSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createServer } from "node:http";

const OUT = "/tmp/pool-verify";
mkdirSync(OUT, { recursive: true });
const UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const htmlPath = process.argv[2];
const dataPath = process.argv[3];
const label = process.argv[4] || "page";
const MAX = Number((process.argv.find((a, i) => process.argv[i - 1] === "--max")) || 2);
const noContent = process.argv.includes("--no-content");
const contentPath = process.argv.find((a, i) => process.argv[i - 1] === "--content") || null;

// 内容层 schema 硬规则：禁止任何位置/时段断言。
// 天序、站序、段距、上午下午都会随重跑变化；写进内容层必然过期（本项目已两次栽在这上面）。
// 位置叙述一律由脚本 roleNote()/dayFacts 按实际数据生成。这条规则可判定，不依赖语义理解。
const VOLATILE = [
  [/Day\s*\d+/i, "Day N"],
  [/第\s*\d+\s*[天站]/, "第N天/第N站"],
  [/第[一二三四五六七八九十]+[天站]/, "第X天/第X站"],
  [/(上午|下午|傍晚|清晨|晚上|夜间|黄昏)/, "时段词"],
  [/(起点|终点|首站|末站|开头|收尾|压轴|后半段|前半段)/, "位置词"],
];
function scanContent(file) {
  if (!file || !existsSync(file)) return { checked: false, issues: [] };
  const j = JSON.parse(readFileSync(file, "utf8"));
  const issues = [];
  const scan = (text, where) => {
    if (typeof text !== "string") return;
    for (const [re, label] of VOLATILE) {
      if (re.test(text)) issues.push(where + " 含" + label + "：" + text.slice(0, 46) + "…");
    }
  };
  scan(j.overview?.lead, "overview.lead");
  (j.overview?.points || []).forEach((b, i) => scan(b.text, "overview.points[" + i + "](" + b.label + ")"));
  Object.entries(j.points || {}).forEach(([id, p]) => { scan(p.why, id + ".why"); scan(p.intro, id + ".intro"); });
  return { checked: true, issues };
}
const contentScan = scanContent(contentPath);
const html = readFileSync(htmlPath, "utf8");
const data = JSON.parse(readFileSync(dataPath, "utf8"));
const allPoints = data.dayPlans ? data.dayPlans.flatMap((d) => d.points) : (data.points || [data.point]);
const expectMaps = data.dayMaps ? data.dayMaps.length : (data.nearby ? 1 + data.nearby.length : 1);

const server = createServer((q, r) => { r.writeHead(200, { "Content-Type": "text/html; charset=utf-8" }); r.end(html); });
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const port = server.address().port;

const BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const profile = mkdtempSync(join(tmpdir(), "pv-"));
const child = spawn(BIN, ["--headless=new", "--disable-gpu", "--enable-unsafe-swiftshader", "--no-first-run",
  "--no-default-browser-check", "--use-mock-keychain", "--password-store=basic",
  `--user-data-dir=${profile}`, "--remote-debugging-port=0", "--window-size=1280,900", "about:blank"],
  { stdio: ["ignore", "ignore", "pipe"] });
const cdpPort = await new Promise((resolve, reject) => {
  let buf = ""; const t = setTimeout(() => reject(new Error("timeout")), 25000);
  child.stderr.on("data", (d) => { buf += d.toString(); const m = buf.match(/DevTools listening on ws:\/\/127\.0\.0.1:(\d+)/); if (m) { clearTimeout(t); resolve(Number(m[1])); } });
});
async function conn(u) {
  const ws = new WebSocket(u);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error("cdp")); });
  let id = 0; const pending = new Map(); const errors = [];
  ws.onmessage = (ev) => { const m = JSON.parse(typeof ev.data === "string" ? ev.data : String(ev.data));
    if (m.id && pending.has(m.id)) { const { resolve, reject } = pending.get(m.id); pending.delete(m.id); m.error ? reject(new Error(m.error.message)) : resolve(m.result); return; }
    if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") errors.push((m.params.args || []).map((a) => a.value ?? a.description ?? "").join(" "));
    if (m.method === "Log.entryAdded" && m.params.entry.level === "error") errors.push(m.params.entry.text);
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => { const mid = ++id; pending.set(mid, { resolve, reject }); ws.send(JSON.stringify({ id: mid, method, params })); });
  return { ws, send, errors };
}
const tl0 = await (await fetch(`http://127.0.0.1:${cdpPort}/json`)).json();
const main = await conn(tl0.find((t) => t.type === "page").webSocketDebuggerUrl);
await main.send("Page.enable"); await main.send("Runtime.enable"); await main.send("Log.enable");
await main.send("Network.enable"); await main.send("Network.setUserAgentOverride", { userAgent: UA });

const MAP_ANALYZE = (b64) => `(() => new Promise((resolve) => {
  const img = new Image();
  img.onload = () => {
    const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
    const g = c.getContext('2d'); g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height).data;
    let map = 0, white = 0, total = 0;
    for (let p = 0; p < d.length; p += 4) {
      const r = d[p], gg = d[p+1], b = d[p+2]; total++;
      const mx = Math.max(r,gg,b), mn = Math.min(r,gg,b);
      if (mx > 238 && mx - mn < 8) { white++; continue; }
      if ((b > r + 6 && b > 195 && gg > 200 && r < 235) || (r > 225 && gg > 218 && b > 200 && b < 238 && r - b > 6)
        || (gg > r + 6 && gg > b + 6 && gg > 195) || (mx > 240 && mx - mn < 14 && mn > 225 && mn <= 238)) map++;
    }
    resolve(JSON.stringify({ mapPct: +(map/total*100).toFixed(2), whitePct: +(white/total*100).toFixed(2) }));
  };
  img.src = 'data:image/png;base64,${b64}';
}))()`;

async function run(width, height, mobile, tag) {
  main.errors.length = 0;
  await main.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile });
  await main.send("Page.navigate", { url: `http://127.0.0.1:${port}/` });
  await sleep(9000);

  // 地图容器：池页用 [data-pool-frame]，单图页（citywalk）是裸 iframe。
  // 必须兼容两者——否则单图页的地图循环为空、mapsOk 空数组恒真，等于没验地图。
  const frames = JSON.parse((await main.send("Runtime.evaluate", { expression: `(() => {
    const pools=[...document.querySelectorAll('[data-pool-frame]')];
    const els = pools.length ? pools : [...document.querySelectorAll('iframe')];
    return JSON.stringify(els.map(f=>{const r=f.getBoundingClientRect();
      return {top:r.top+window.scrollY,height:r.height};}));
  })()`, returnByValue: true })).result.value);
  const docH = JSON.parse((await main.send("Runtime.evaluate", { expression: `JSON.stringify({h:document.documentElement.scrollHeight})`, returnByValue: true })).result.value).h;

  // 逐个地图：滚到框中心对齐视口中心 → 等加载 → 查 src 数 + 截视口按框裁剪分析
  const mapResults = [];
  for (let i = 0; i < frames.length; i++) {
    const f = frames[i];
    const targetY = Math.max(0, Math.min(f.top + f.height / 2 - height / 2, docH - height));
    await main.send("Runtime.evaluate", { expression: `window.scrollTo(0,${targetY})` });
    await sleep(9000);
    const state = JSON.parse((await main.send("Runtime.evaluate", { expression: `(() => {
      const pools=[...document.querySelectorAll('[data-pool-frame]')];
      const fs = pools.length ? pools.map(p=>p.querySelector('iframe')) : [...document.querySelectorAll('iframe')];
      const withSrc=fs.filter(x=>x.getAttribute('src')).length;
      const me=fs[${i}];
      const r=me.getBoundingClientRect();
      return JSON.stringify({withSrc,total:fs.length,meHasSrc:!!me.getAttribute('src'),
        rect:{x:Math.max(0,r.x),y:Math.max(0,r.y),width:r.width,height:Math.min(r.height,window.innerHeight-Math.max(0,r.y))},
        visible:r.top<window.innerHeight&&r.bottom>0});
    })()`, returnByValue: true })).result.value);
    const shot = await main.send("Page.captureScreenshot", { format: "png" });
    // 裁剪分析
    await main.send("Page.navigate", { url: "about:blank" }); await sleep(500);
    const crop = JSON.parse((await main.send("Runtime.evaluate", { expression: `(() => new Promise((resolve) => {
      const R=${JSON.stringify(state.rect)}; const img=new Image();
      img.onload=()=>{const c=document.createElement('canvas');c.width=Math.round(R.width);c.height=Math.round(R.height);
        const g=c.getContext('2d');g.drawImage(img,Math.round(R.x),Math.round(R.y),c.width,c.height,0,0,c.width,c.height);
        resolve(JSON.stringify({b64:c.toDataURL('image/png').split(',')[1]}));};
      img.src='data:image/png;base64,${shot.data}';}))()`, returnByValue: true, awaitPromise: true })).result.value);
    let px = JSON.parse((await main.send("Runtime.evaluate", { expression: MAP_ANALYZE(crop.b64), returnByValue: true, awaitPromise: true })).result.value);
    let bestCrop = crop.b64, attempts = 1;
    // 底图瓦片可能比路线层晚到（实测移动端骑行图首测 2.23%、桌面同图 64%）。
    // 未达判定线时再等再测，最多 3 次；区分「加载慢」与「真的不渲染」，避免假失败。
    while (px.mapPct <= 3 && attempts < 3) {
      attempts++;
      await main.send("Page.navigate", { url: `http://127.0.0.1:${port}/` }); await sleep(7000);
      await main.send("Runtime.evaluate", { expression: `window.scrollTo(0,${targetY})` });
      await sleep(12000);
      const s2 = await main.send("Page.captureScreenshot", { format: "png" });
      await main.send("Page.navigate", { url: "about:blank" }); await sleep(500);
      const c2 = JSON.parse((await main.send("Runtime.evaluate", { expression: `(() => new Promise((resolve) => {
        const R=${JSON.stringify(state.rect)}; const img=new Image();
        img.onload=()=>{const c=document.createElement('canvas');c.width=Math.round(R.width);c.height=Math.round(R.height);
          const g=c.getContext('2d');g.drawImage(img,Math.round(R.x),Math.round(R.y),c.width,c.height,0,0,c.width,c.height);
          resolve(JSON.stringify({b64:c.toDataURL('image/png').split(',')[1]}));};
        img.src='data:image/png;base64,${s2.data}';}))()`, returnByValue: true, awaitPromise: true })).result.value);
      const p2 = JSON.parse((await main.send("Runtime.evaluate", { expression: MAP_ANALYZE(c2.b64), returnByValue: true, awaitPromise: true })).result.value);
      if (p2.mapPct > px.mapPct) { px = p2; bestCrop = c2.b64; }
    }
    writeFileSync(join(OUT, `${label}-${tag}-map${i + 1}.png`), Buffer.from(bestCrop, "base64"));
    await main.send("Page.navigate", { url: `http://127.0.0.1:${port}/` }); await sleep(7000);
    mapResults.push({ i: i + 1, ...state, ...px, attempts });
    console.log(`  [${tag}] 地图${i + 1}: 带src=${state.withSrc}/${state.total} 本图带src=${state.meHasSrc} 底图=${px.mapPct}% 纯白=${px.whitePct}%${attempts > 1 ? `（第 ${attempts} 次测得，首测瓦片未到）` : ""}`);
  }

  // 滚完全页触发 lazy 图：慢滚 + 轮询等到全部加载完成（固定 sleep 在长页上会假失败）
  for (let y = 0; y < docH; y += Math.floor(height * 0.7)) {
    await main.send("Runtime.evaluate", { expression: `window.scrollTo(0,${y})` });
    await sleep(1600);
  }
  let shots = [];
  for (let attempt = 0; attempt < 20; attempt++) {
    shots = JSON.parse((await main.send("Runtime.evaluate", { expression: `JSON.stringify([...document.querySelectorAll('.shot img, .hero img:not([data-cover])')].map(i=>({ok:i.complete&&i.naturalWidth>0})))`, returnByValue: true })).result.value);
    if (shots.length && shots.every((s) => s.ok)) break;
    // 未加载完：滚到第一张未加载的图，再等
    await main.send("Runtime.evaluate", { expression: `(()=>{const i=[...document.querySelectorAll('.shot img, .hero img:not([data-cover])')].find(x=>!(x.complete&&x.naturalWidth>0));if(i)i.scrollIntoView({block:'center'});})()` });
    await sleep(2000);
  }
  await main.send("Runtime.evaluate", { expression: `window.scrollTo(0,0)` }); await sleep(1500);
  const content = JSON.parse((await main.send("Runtime.evaluate", { expression: `(() => {
    const names=${JSON.stringify(allPoints.map((p) => p.label || p.name))};
    const txt=document.body.innerText||'';
    return JSON.stringify({
      scrollW:document.documentElement.scrollWidth,innerW:window.innerWidth,
      shots:[...document.querySelectorAll('.shot img, .hero img:not([data-cover])')].map(i=>({ok:i.complete&&i.naturalWidth>0,complete:i.complete,nw:i.naturalWidth,src:(i.currentSrc||i.src||'').slice(-42)})),
      intros:document.querySelectorAll('.intro').length,
      whys:document.querySelectorAll('.why').length,
      srcLinks:document.querySelectorAll('.src a').length,
      stops:document.querySelectorAll('.stop').length,
      namesHit:names.filter(n=>txt.includes(n)).length,namesTotal:names.length,
      links:document.querySelectorAll('a[target=_blank]').length,
      relOk:[...document.querySelectorAll('a[target=_blank]')].every(a=>(a.rel||'').includes('noopener')),
      transfers:document.querySelectorAll('.transfer').length,
      busAlts:document.querySelectorAll('.bus-alt').length,
      days:document.querySelectorAll('.day').length,
      leadLen:(document.querySelector('.lead')?.innerText||'').trim().length,
      briefItems:document.querySelectorAll('.brief > div').length,
      rateNodes:document.querySelectorAll('.rate, .reviews, .meta').length,
      officialTagRows:document.querySelectorAll('.tags.official').length,
      authoredTagRows:document.querySelectorAll('.tags:not(.official)').length,
      roleNotes:document.querySelectorAll('.why .role').length,
      failedLegs:(txt.match(/算路失败/g)||[]).length,
      transferFailed:document.querySelectorAll('.transfer-failed').length,
      departShown:/出发/.test(txt),
      leadText:(document.querySelector('.lead')?.innerText||'').trim(),
      whyTexts:[...document.querySelectorAll('.why')].map(e=>e.innerText||''),
      briefTexts:[...document.querySelectorAll('.brief dd')].map(e=>e.innerText||''),
      autoBriefTexts:[...document.querySelectorAll('.brief [data-auto] dd')].map(e=>e.innerText||''),
      legAltRows:document.querySelectorAll('.leg-alts').length,
      legWhyRows:document.querySelectorAll('.leg-why').length,
      imgResources:performance.getEntriesByType('resource').filter(r=>/showpic/.test(r.name)).map(r=>({name:r.name.slice(-30),dur:Math.round(r.duration),size:r.transferSize,status:r.responseStatus??null})),
      reviewText:/条评价/.test(txt)
    });
  })()`, returnByValue: true })).result.value);
  const full = await main.send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
  writeFileSync(join(OUT, `${label}-${tag}-full.png`), Buffer.from(full.data, "base64"));

  const webgl = main.errors.filter((e) => /WebGL|OES_element|ANGLE_instanced/i.test(e)).length;
  const overflow = content.scrollW > content.innerW + 1;
  const mapsOk = mapResults.length === expectMaps && mapResults.every((m) => m.withSrc <= MAX && m.meHasSrc && m.mapPct > 3);
  // 照片数应等于「有 photo 的站点数」，不是站点总数——否则任一站缺图即假失败
  const withPhoto = allPoints.filter((p) => p.photo).length;
  let shotsOk = content.shots.length === withPhoto && content.shots.every((s) => s.ok);
  let neededRetry = false;
  // 内容-数据一致性：有内容时每站必须有 intro/why/位置句/来源；无内容时不得出现编造内容
  const n = allPoints.length;
  const withIntro = allPoints.filter((p) => p.intro).length;
  const contentOk = content.namesHit === content.namesTotal && content.relOk
    && (noContent
      ? (content.intros === 0 && content.srcLinks === 0)
      : (content.intros === withIntro && content.whys === n && content.roleNotes === n && content.srcLinks > 0
         && content.officialTagRows === allPoints.filter((p) => (p.officialTags || []).length).length
         && content.authoredTagRows === allPoints.filter((p) => (p.tags || []).length).length));
  // 结构一致性：天数块 / 转移块 / 段失败标注 与 data.json 对齐
  const expectDays = data.dayPlans ? data.dayPlans.length : 0;
  const expectTransfers = data.transfers ? data.transfers.length : 0;
  const expectFailed = (data.dayPlans ? data.dayPlans.flatMap((d) => d.legs) : (data.legs || [])).filter((l) => l.failed || l.meters == null).length
    + (data.transfers || []).filter((t) => t.failed).length;
  const structOk = content.days === expectDays && content.transfers === expectTransfers
    && content.transferFailed === (data.transfers || []).filter((t) => t.failed).length
    && content.failedLegs >= expectFailed;
  const departOk = data.depart ? content.departShown : true;
  // 行程整体介绍必须存在且有实质文字；评分/评价数必须已彻底移除
  const overviewOk = content.leadLen >= 40;
  const ratingsRemoved = content.rateNodes === 0 && !content.reviewText;
  const schemaOk = !contentScan.checked || contentScan.issues.length === 0;
  // 脚本自生成事实的准确性：长段提示里的「N 段超预算 / 其中 M 段已附公交」必须与 data.json 一致。
  // 这类错误本项目犯过（文案写死「已附公交替代」而实际 busAlt 全为 null），故加断言而非只靠人眼。
  const allLegs = data.dayPlans ? data.dayPlans.flatMap((d) => d.legs) : (data.legs || []);
  // 只扫脚本生成的 brief 项（data-auto），避免内容层文本干扰。
  // 用 length 判断回落：空数组是 truthy，`[] || fallback` 不会回落（旧产物会因此假 FAIL）。
  const autoTexts = content.autoBriefTexts || [];
  const briefJoined = (autoTexts.length ? autoTexts : (content.briefTexts || [])).join(" ");
  // 脚本事实核对：日卡声称的「各方式段数」必须与 data.json 的实际采用方式一致。
  const MODES = { 步行: "walk", 骑行: "ride", 公交: "bus", 驾车: "car", 摩托车: "motor" };
  const actual = {};
  allLegs.forEach((l) => { const m = l.recommend?.mode || l.mode; if (m) actual[m] = (actual[m] || 0) + 1; });
  const claimed = {};
  for (const [label, key] of Object.entries(MODES)) {
    const n = [...briefJoined.matchAll(new RegExp(label + "\\s*(\\d+)\\s*段", "g"))].reduce((s, m) => s + Number(m[1]), 0);
    if (n) claimed[key] = n;
  }
  const keys = new Set([...Object.keys(actual), ...Object.keys(claimed)]);
  const factsOk = [...keys].every((k) => (actual[k] || 0) === (claimed[k] || 0));
  const factDetail = [...keys].map((k) => `${k} 声称${claimed[k] || 0}/实际${actual[k] || 0}`).join("，") || "无段";
  // 多方式对照必须与 data 的 alternatives 数量一致（有候选就要展示出来）
  const altRows = content.legAltRows ?? 0;
  const expectAltRows = allLegs.filter((l) => (l.alternatives || []).length > 1).length;
  const altsOk = altRows === expectAltRows;
  if (!shotsOk) {
    console.log("        未加载图片明细（区分网络抖动与真实回归）：");
    content.shots.forEach((s, i) => { if (!s.ok) console.log(`          图${i + 1} complete=${s.complete} naturalWidth=${s.nw} src=…${s.src}`); });
    console.log("        图片资源计时（status/duration/transferSize）：");
    (content.imgResources || []).slice(0, 10).forEach((r) => console.log(`          …${r.name} status=${r.status} ${r.dur}ms ${r.size}B`));
    // 整页 reload 重试一次：能把「请求挂起」与「轮询逻辑」区分开
    console.log("        整页 reload 重试一次…");
    await main.send("Page.navigate", { url: `http://127.0.0.1:${port}/` });
    await sleep(8000);
    for (let y = 0; y < docH; y += Math.floor(height * 0.7)) {
      await main.send("Runtime.evaluate", { expression: `window.scrollTo(0,${y})` });
      await sleep(1600);
    }
    await sleep(4000);
    const retry = JSON.parse((await main.send("Runtime.evaluate", { expression: `JSON.stringify([...document.querySelectorAll('.shot img, .hero img:not([data-cover])')].map(i=>({ok:i.complete&&i.naturalWidth>0})))`, returnByValue: true })).result.value);
    const retryOk = retry.length === withPhoto && retry.every((s) => s.ok);
    console.log(`        重试结果：${retry.filter((s) => s.ok).length}/${retry.length} 加载 → ${retryOk ? "重试通过（首次属请求挂起/轮询抖动）" : "重试仍失败（更可能是真实回归）"}`);
    if (retryOk) { content.shots = retry; shotsOk = true; neededRetry = true; }
  }
  const ok = mapsOk && shotsOk && contentOk && structOk && departOk && overviewOk && ratingsRemoved && schemaOk && factsOk && altsOk && !overflow && webgl === 0;
  console.log(`  [${tag}] ${ok ? "PASS" : "FAIL"}  图${content.shots.filter((s) => s.ok).length}/${content.shots.length}真加载 点名${content.namesHit}/${content.namesTotal} 介绍${content.intros} 理由${content.whys} 史料${content.srcLinks} 外链relOk=${content.relOk} 溢出=${overflow} WebGL=${webgl}${content.days ? ` 天数块=${content.days} 转移=${content.transfers} 公交替代=${content.busAlts}` : ""}`);
  console.log(`        导语${content.leadLen}字 要点${content.briefItems}项 | 评分残留=${content.rateNodes} 评价文案=${content.reviewText} | 照片${content.shots.length}/应有${withPhoto}`);
  console.log(`        内容一致=${contentOk}（intro ${content.intros}/${withIntro} why ${content.whys}/${n} 位置句 ${content.roleNotes}/${n} 官方标签行 ${content.officialTagRows} 归纳行 ${content.authoredTagRows}）结构一致=${structOk}（天 ${content.days}/${expectDays} 转移 ${content.transfers}/${expectTransfers} 失败标注 ${content.failedLegs}≥${expectFailed}）出发时刻声明=${departOk}`);
  console.log("        脚本事实核对=" + (factsOk ? "一致" : "不一致") + `（${factDetail}）｜多方式对照 ${altRows}/${expectAltRows} 段=${altsOk ? "齐" : "缺"}｜推荐说明 ${content.legWhyRows ?? 0} 条` + (neededRetry ? " | 图片首次未加载，reload 重试后通过" : ""));
  if (contentScan.checked) {
    console.log("        内容 schema（禁位置/时段断言）=" + (schemaOk ? "通过" : "违反 " + contentScan.issues.length + " 处"));
    contentScan.issues.slice(0, 8).forEach((x) => console.log("          - " + x));
  }
  return { tag, ok, mapResults, content };
}

const rs = [];
rs.push(await run(1280, 900, false, "desktop"));
rs.push(await run(390, 844, true, "mobile"));
console.log(`\n=== ${label} ===`);
for (const r of rs) console.log(`${r.ok ? "PASS" : "FAIL"}  ${r.tag}`);
console.log(`截图: ${OUT}`);
main.ws.close(); child.kill(); server.close(); await sleep(900);
process.exit(rs.every((r) => r.ok) ? 0 : 1);