#!/usr/bin/env node
// 取 POI 点位信息：关键词 → 名称、GCJ-02 坐标（及顺带捕获的 POI id/地址）。全自动，免 Key。
// 获取方式：本机起一个真实 Chrome/Chromium 无头浏览器，打开**官方坐标拾取器**
// （https://www.amap.com/ssr/coordinate-picker?from=feature_entry），模拟在它的搜索框
// 输入关键词、点击第一条建议，然后从页面 DOM 里读它显示的坐标（与真人操作拾取器完全一致）。
// 支持 --batch / -q 一次启动浏览器连续拾取多个地点，复用会话，后续每个地点仅 ~0.5s。
// 失败处理：如实报错退出（可稍后重试），绝不转人工、绝不编造坐标。
// 可选：--key 走官方 Web 服务 REST（restapi.amap.com/v3/place/text）自动取。
// 依赖：本机有 Chrome / Chromium（自动探测，含 ms-playwright 缓存；可用 AMAP_BROWSER 指定）。
// 注意：启动参数带 --use-mock-keychain --password-store=basic，不碰 macOS 钥匙串。
//   Chromium 默认用钥匙串项 "Chromium Safe Storage" 存加密密钥，每次用新的 --user-data-dir
//   启动都会弹一次「想要使用...Chromium Safe Storage 中的机密信息」授权框；
//   自动化里反复启动就会反复弹，用户必须手动点「始终允许」才不弹。mock 掉即可根治。
// 用法：
//   node get-poi.js "地点关键词" [--city 城市] [--limit N] [--json] [--key KEY]
//   node get-poi.js --batch "地点1" "地点2" "地点3" [--city 城市] [--json]
//   node get-poi.js -q "地点1" -q "地点2" [--json]
//   node get-poi.js --paste "116.397463,39.909187"                        # 校验用户自带坐标，给下一步命令
//   node get-poi.js --paste "https://www.amap.com/place/B023B02842?x=1"   # 从详情页 URL 提取 POI id
// 退出码：0 成功；1 没查到或失败；2 用法错误。

import { spawn } from "node:child_process";
import { mkdtempSync, rmSync, readdirSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const args = process.argv.slice(2);
const flags = { city: "", limit: 5, json: false, key: process.env.AMAP_KEY || "", paste: "", batch: false };
const queries = [];
const positional = [];

for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === "--city") flags.city = args[++i] || "";
  else if (a === "--limit") flags.limit = parseInt(args[++i] || "5", 10) || 5;
  else if (a === "--json") flags.json = true;
  else if (a === "--key") flags.key = args[++i] || "";
  else if (a === "--paste") flags.paste = args[++i] || "";
  else if (a === "--batch") flags.batch = true;
  else if (a === "-q" || a === "--query") {
    const v = args[++i];
    if (v) queries.push(v);
  } else if (a === "--queries") {
    const v = args[++i] || "";
    for (const part of v.split("|").map((s) => s.trim()).filter(Boolean)) queries.push(part);
  } else {
    positional.push(a);
  }
}

// --paste：校验用户自带的坐标 / 提取详情页 URL 里的 POI id，并给出下一步命令
if (flags.paste) {
  const s = flags.paste.trim();
  const idMatch = s.match(/place\/(B0[A-Z0-9]{8,})/i) || s.match(/\b(B0[A-Z0-9]{8,})\b/);
  if (idMatch) {
    console.log(`POI id: ${idMatch[1]}`);
    console.log(`下一步：node build-embed.js place --id ${idMatch[1]} --lng <经度> --lat <纬度> --check --iframe`);
    process.exit(0);
  }
  const coord = s.match(/^\s*(\d{1,3}\.\d{3,})\s*[,，]\s*(\d{1,3}\.\d{3,})\s*$/);
  if (coord) {
    const [lng, lat] = [coord[1], coord[2]];
    if (Number(lng) < 60 && Number(lat) > 70) {
      console.error(`坐标疑似经纬度顺序颠倒：经度应在前（经度,纬度），收到 ${s}`);
      process.exit(1);
    }
    console.log(`GCJ-02 坐标: ${lng},${lat}`);
    console.log(`下一步：node build-embed.js place --lng ${lng} --lat ${lat} --name "地点名" --check --iframe`);
    process.exit(0);
  }
  console.error(`无法识别的粘贴内容：${s}（要「经度,纬度」坐标或 amap.com 详情页链接）`);
  process.exit(1);
}

const targetList = flags.batch
  ? [...queries, ...positional].map((s) => s.trim()).filter(Boolean)
  : queries.length
    ? [...queries, ...(positional.length ? [positional.join(" ").trim()] : [])].filter(Boolean)
    : positional.length
      ? [positional.join(" ").trim()].filter(Boolean)
      : [];

if (!targetList.length) {
  console.error('用法：node get-poi.js "地点关键词" [--city 城市] [--limit N] [--json] [--key KEY] | --batch "地点1" "地点2" ... | --paste <坐标或详情页URL>');
  process.exit(2);
}

function output(list) {
  if (flags.json) {
    console.log(JSON.stringify(list, null, 2));
  } else {
    for (const p of list.slice(0, Math.max(flags.limit, list.length))) {
      if (p.error) {
        console.log(`${p.query}\n  失败: ${p.error}`);
        continue;
      }
      const coordPart = `GCJ-02: ${p.longitude},${p.latitude}`;
      const idPart = p.id ? `  id: ${p.id}` : "";
      const cityPart = p.cityname ? `  城市: ${p.cityname}` : "";
      const addrPart = p.address ? `\n  地址: ${p.address}` : "";
      const detailPart = p.id ? `\n  详情核对: https://www.amap.com/place/${p.id}` : "";
      const embedPart = p.id
        ? `\n  单点嵌入: https://www.amap.com/ssr/embed/place?id=${p.id}&lng=${p.longitude}&lat=${p.latitude}&zoom=16&platform=pc`
        : `\n  单点嵌入: https://www.amap.com/ssr/embed/place?lng=${p.longitude}&lat=${p.latitude}&name=${encodeURIComponent(p.name || p.query)}&zoom=16&platform=pc`;
      console.log(`${p.name || p.query}\n  ${coordPart}${idPart}${cityPart}${addrPart}${detailPart}${embedPart}`);
    }
  }
}

function findBrowserBinary() {
  const candidates = [];
  if (process.env.AMAP_BROWSER) candidates.push(process.env.AMAP_BROWSER);
  const cache = process.env.HOME ? join(process.env.HOME, "Library/Caches/ms-playwright") : "";
  if (cache && existsSync(cache)) {
    const dirs = readdirSync(cache)
      .filter((d) => /^chromium-\d+$/.test(d))
      .sort((a, b) => Number(b.split("-")[1]) - Number(a.split("-")[1]));
    for (const d of dirs) {
      candidates.push(join(cache, d, "chrome-mac-arm64", "Google Chrome for Testing.app", "Contents", "MacOS", "Google Chrome for Testing"));
      candidates.push(join(cache, d, "chrome-mac-x64", "Google Chrome for Testing.app", "Contents", "MacOS", "Google Chrome for Testing"));
    }
  }
  candidates.push("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome");
  candidates.push("/Applications/Chromium.app/Contents/MacOS/Chromium");
  return candidates.find((p) => existsSync(p));
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function browserSearchBatch(rawQueries, city) {
  const bin = findBrowserBinary();
  if (!bin) throw new Error("未找到本机 Chrome/Chromium（可设 AMAP_BROWSER 指定路径）");
  const userDataDir = mkdtempSync(join(tmpdir(), "amap-poi-"));
  const child = spawn(
    bin,
    [
      "--headless=new",
      "--disable-gpu",
      "--no-first-run",
      "--no-default-browser-check",
      // 关键：不碰 macOS 钥匙串。Chromium 默认用 "Chromium Safe Storage" 钥匙串项加密凭据，
      // 每次用新的 --user-data-dir 启动都会弹一次授权框（「想要使用...Chromium Safe Storage 中的机密信息」），
      // 自动化里反复启动就会反复弹，用户必须手动点「始终允许」才不弹。
      // --use-mock-keychain 用内存里的假钥匙串顶替，--password-store=basic 禁止走钥匙串存密码，
      // 两者一起加就彻底不再触发系统授权弹窗。
      "--use-mock-keychain",
      "--password-store=basic",
      `--user-data-dir=${userDataDir}`,
      "--remote-debugging-port=0",
      "about:blank",
    ],
    { stdio: ["ignore", "ignore", "pipe"] }
  );

  try {
    const port = await new Promise((resolve, reject) => {
      let buf = "";
      const timer = setTimeout(() => reject(new Error("浏览器启动超时")), 20000);
      child.stderr.on("data", (d) => {
        buf += d.toString();
        const m = buf.match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/);
        if (m) {
          clearTimeout(timer);
          resolve(Number(m[1]));
        }
      });
      child.on("exit", (code) => {
        clearTimeout(timer);
        reject(new Error(`浏览器异常退出（code=${code}）`));
      });
    });

    const targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
    const pageTarget = targets.find((t) => t.type === "page");
    if (!pageTarget) throw new Error("未找到浏览器页面目标");

    const ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
    await new Promise((resolve, reject) => {
      ws.onopen = resolve;
      ws.onerror = () => reject(new Error("CDP 连接失败"));
    });

    let msgId = 0;
    const pending = new Map();
    let latestTips = [];
    let tipsReceived = false;

    const send = (method, params = {}) =>
      new Promise((resolve, reject) => {
        const id = ++msgId;
        pending.set(id, { resolve, reject });
        ws.send(JSON.stringify({ id, method, params }));
      });

    ws.onmessage = async (ev) => {
      const msg = JSON.parse(typeof ev.data === "string" ? ev.data : String(ev.data));
      if (msg.id && pending.has(msg.id)) {
        const { resolve, reject } = pending.get(msg.id);
        pending.delete(msg.id);
        msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result);
        return;
      }
      if (msg.method === "Network.responseReceived" && msg.params?.response?.url?.includes("/service/poiTips")) {
        try {
          const bodyRes = await send("Network.getResponseBody", { requestId: msg.params.requestId });
          const parsed = JSON.parse(bodyRes?.body || "{}");
          latestTips = Array.isArray(parsed?.data?.tip_list) ? parsed.data.tip_list : [];
          tipsReceived = true;
        } catch {}
      }
    };

    await send("Page.enable");
    await send("Network.enable");
    await send("Page.navigate", { url: "https://www.amap.com/ssr/coordinate-picker?from=feature_entry" });

    // 等待搜索框出现并完成 React hydration
    let inputReady = false;
    for (let i = 0; i < 80; i++) {
      const r = await send("Runtime.evaluate", {
        expression: `!!document.querySelector('#rc_select_0, input[type="search"]')`,
        returnByValue: true,
      });
      if (r?.result?.value) {
        inputReady = true;
        break;
      }
      await sleep(100);
    }
    if (!inputReady) throw new Error("找不到拾取器搜索框（页面结构可能变化或加载超时）");
    await sleep(600); // 等 React 事件与地图实例挂载完成

    const results = [];
    let prevCoord = "";

    for (const rawKw of rawQueries) {
      const searchKw = city && !rawKw.includes(city) ? `${city} ${rawKw}` : rawKw;
      latestTips = [];
      tipsReceived = false;

      // 聚焦并清空上一次输入
      await send("Runtime.evaluate", {
        expression: `(() => {
          const inp = document.querySelector('#rc_select_0, input[type="search"]');
          if (!inp) return;
          inp.focus();
          inp.click();
          inp.select();
        })()`,
      });
      await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Backspace", code: "Backspace", windowsVirtualKeyCode: 8 });
      await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Backspace", code: "Backspace", windowsVirtualKeyCode: 8 });
      await sleep(120);

      // 真实输入关键词
      await send("Input.insertText", { text: searchKw });

      // 轮询等待有效建议项（跳过 __loading__ / 搜索中…）
      let picked = null;
      let noResult = false;
      for (let i = 0; i < 100; i++) {
        const r = await send("Runtime.evaluate", {
          expression: `(() => {
            const items = [...document.querySelectorAll('[class*="CoordinateSearchPanel_tipItem"]')];
            if (!items.length) return null;
            const first = items[0];
            const rect = first.getBoundingClientRect();
            if (rect.width === 0 || rect.height === 0) return null;
            const name = first.querySelector('[class*="tipName"]')?.innerText?.trim() || (first.innerText || '').split('\\n')[0].trim();
            const sub = first.querySelector('[class*="tipSub"]')?.innerText?.trim() || '';
            return JSON.stringify({ name, sub, x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 });
          })()`,
          returnByValue: true,
        });
        if (r?.result?.value) {
          picked = JSON.parse(r.result.value);
          break;
        }
        if (tipsReceived && latestTips.length === 0) {
          noResult = true;
          break;
        }
        await sleep(80);
      }

      if (noResult || !picked) {
        results.push({ query: rawKw, error: `拾取器没有给出「${searchKw}」的建议结果，换个更精确的名称重试` });
        continue;
      }

      // 用真实鼠标事件点击第一条建议
      await send("Input.dispatchMouseEvent", { type: "mousePressed", x: picked.x, y: picked.y, button: "left", clickCount: 1 });
      await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: picked.x, y: picked.y, button: "left", clickCount: 1 });

      // 轮询等待坐标卡片更新
      let lnglat = null;
      for (let i = 0; i < 60; i++) {
        const r = await send("Runtime.evaluate", {
          expression: `(() => {
            const m = (document.body.innerText || '').match(/坐标[\\s\\n]*(\\d{2,3}\\.\\d{4,})\\s*[,，]\\s*(\\d{1,2}\\.\\d{4,})/);
            return m ? m[1] + ',' + m[2] : '';
          })()`,
          returnByValue: true,
        });
        const cur = String(r?.result?.value || "");
        if (cur && (cur !== prevCoord || i >= 8)) {
          lnglat = cur.split(",");
          prevCoord = cur;
          break;
        }
        await sleep(80);
      }

      if (!lnglat) {
        results.push({ query: rawKw, error: `选中「${picked.name}」后拾取器未显示坐标` });
        continue;
      }

      const tip0 = latestTips[0]?.tip || latestTips[0] || {};
      const realId = typeof tip0.poiid === "string" && /^B0[A-Z0-9]+$/i.test(tip0.poiid) ? tip0.poiid : "";
      results.push({
        query: rawKw,
        id: realId,
        name: picked.name || rawKw,
        longitude: lnglat[0],
        latitude: lnglat[1],
        address: tip0.address || picked.sub || "",
        cityname: tip0.district || city || "",
      });
    }

    return results;
  } finally {
    try {
      child.kill("SIGKILL");
    } catch {}
    try {
      rmSync(userDataDir, { recursive: true, force: true });
    } catch {}
  }
}

async function restSearch(keywords, city, limit, key) {
  const qs = new URLSearchParams({
    key,
    keywords,
    offset: String(Math.min(Math.max(limit, 1), 25)),
    page: "1",
    extensions: "base",
  });
  if (city) qs.set("city", city);
  const res = await fetch(`https://restapi.amap.com/v3/place/text?${qs}`, {
    signal: AbortSignal.timeout(15000),
  });
  return res.json();
}

try {
  let list = [];
  if (flags.key) {
    for (const kw of targetList) {
      const d = await restSearch(kw, flags.city, flags.limit, flags.key);
      if (d.status !== "1") {
        list.push({ query: kw, error: `API 返回失败：${d.info || JSON.stringify(d)}（infocode=${d.infocode || "?"}）` });
        continue;
      }
      const pois = (d.pois || []).map((p) => {
        const [longitude, latitude] = String(p.location || ",").split(",");
        return { query: kw, id: p.id, name: p.name, longitude, latitude, address: p.address, cityname: p.cityname || p.pname };
      });
      if (!pois.length) list.push({ query: kw, error: `没查到「${kw}」` });
      else list.push(...(targetList.length > 1 ? [pois[0]] : pois));
    }
  } else {
    list = await browserSearchBatch(targetList, flags.city);
  }

  const failures = list.filter((x) => x.error);
  const successes = list.filter((x) => !x.error);
  if (!successes.length) {
    console.error(`查询失败：${failures[0]?.error || "无结果"}`);
    process.exit(1);
  }
  output(list);
  if (failures.length) {
    for (const f of failures) console.error(`部分失败 [${f.query}]：${f.error}`);
    process.exit(1);
  }
} catch (e) {
  console.error(`查询失败：${e.message}`);
  process.exit(1);
}
