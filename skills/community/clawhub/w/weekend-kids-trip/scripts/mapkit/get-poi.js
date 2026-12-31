#!/usr/bin/env node
// 取 POI 点位信息：关键词 → 名称、GCJ-02 坐标（及顺带捕获的 POI id/地址）。全自动，免 Key。
// 获取方式：本机起一个真实 Chrome/Chromium 无头浏览器，打开**官方坐标拾取器**
// （https://www.amap.com/ssr/coordinate-picker?from=feature_entry），模拟在它的搜索框
// 输入关键词、点击第一条建议，然后从页面 DOM 里读它显示的坐标（与真人操作拾取器完全一致）。
// 支持 --batch / -q 一次启动浏览器连续拾取多个地点，复用会话，后续每个地点仅 ~0.5s。
// 失败处理：如实报错退出（可稍后重试），绝不转人工、绝不编造坐标。
// 可选：--key 走官方 Web 服务 REST（restapi.amap.com/v3/place/text）自动取。
// 依赖：本机有 Chrome / Chromium（自动探测 macOS / Windows / Linux 的系统级/用户级安装位置及 ms-playwright 缓存；
//   可用 AMAP_BROWSER 指定；探测不到时明确提示，不臆断"未安装"）。
// Node 版本：嵌入/校验/排版脚本 18+ 即可；本脚本的浏览器拾取路径用 Node 内置 WebSocket，需 22+——
//   低版本在启动浏览器前即报错，提示升级或改用 --key 走 REST 兜底。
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
// 坐标校验规则与 build-embed.js 的 checkLngLat 一致：数值合法 + 经纬度顺序 + 范围提醒，
// 不按小数位数判断合法性（116.4,39.9 和 116.397463,39.909187 都放行）
if (flags.paste) {
  const s = flags.paste.trim();
  const idMatch = s.match(/place\/(B0[A-Z0-9]{8,})/i) || s.match(/\b(B0[A-Z0-9]{8,})\b/);
  if (idMatch) {
    console.log(`POI id: ${idMatch[1]}`);
    console.log(`下一步：node build-embed.js place --id ${idMatch[1]} --lng <经度> --lat <纬度> --check --iframe`);
    process.exit(0);
  }
  const segs = s.split(/[,，]/).map((p) => p.trim());
  if (segs.length === 2 && segs.every((p) => p !== "" && Number.isFinite(Number(p)))) {
    const [lng, lat] = [Number(segs[0]), Number(segs[1])];
    if (lng < 60 && lat > 70) {
      console.error(`坐标疑似经纬度顺序颠倒：经度应在前（经度,纬度），收到 ${s}`);
      process.exit(1);
    }
    if (lng < 73 || lng > 136 || lat < 3 || lat > 55) {
      console.error(`提醒：坐标不在中国大陆常见范围（高德 GCJ-02：经度 73-136，纬度 3-55），请确认没拿错坐标系`);
    }
    console.log(`GCJ-02 坐标: ${segs[0]},${segs[1]}`);
    console.log(`下一步：node build-embed.js place --lng ${segs[0]} --lat ${segs[1]} --name "地点名" --check --iframe`);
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
      // 嵌入 URL 一律由 build-embed.js 生成（source 归因、编码、校验都在那边），这里只给下一步命令
      const safeName = (p.name || p.query).replace(/["`$\\]/g, "");
      const nextCmd = p.id
        ? `node build-embed.js place --id ${p.id} --lng ${p.longitude} --lat ${p.latitude} --name "${safeName}" --check --iframe`
        : `node build-embed.js place --lng ${p.longitude} --lat ${p.latitude} --name "${safeName}" --check --iframe`;
      console.log(`${p.name || p.query}\n  ${coordPart}${idPart}${cityPart}${addrPart}${detailPart}\n  下一步: ${nextCmd}`);
    }
  }
}

function findBrowserBinary() {
  const candidates = [];
  if (process.env.AMAP_BROWSER) candidates.push(process.env.AMAP_BROWSER);
  if (process.platform === "win32") {
    // Windows：系统级（Program Files / Program Files (x86)）、用户级（%LOCALAPPDATA%）与 Playwright 缓存
    const pf = process.env["ProgramFiles"] || "C:\\Program Files";
    const pf86 = process.env["ProgramFiles(x86)"] || "C:\\Program Files (x86)";
    const local = process.env.LOCALAPPDATA || join(process.env.USERPROFILE || "", "AppData", "Local");
    const pwCache = join(local, "ms-playwright");
    if (existsSync(pwCache)) {
      const dirs = readdirSync(pwCache)
        .filter((d) => /^chromium-\d+$/.test(d))
        .sort((a, b) => Number(b.split("-")[1]) - Number(a.split("-")[1]));
      for (const d of dirs) {
        for (const sub of ["chrome-win", "chrome-win64"]) candidates.push(join(pwCache, d, sub, "chrome.exe"));
      }
    }
    for (const root of [pf, pf86, local]) {
      candidates.push(join(root, "Google", "Chrome", "Application", "chrome.exe"));
      candidates.push(join(root, "Chromium", "Application", "chrome.exe"));
    }
  } else if (process.platform === "darwin") {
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
  } else {
    for (const bin of ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]) candidates.push(bin);
    const cache = process.env.HOME ? join(process.env.HOME, ".cache/ms-playwright") : "";
    if (cache && existsSync(cache)) {
      const dirs = readdirSync(cache).filter((d) => /^chromium-\d+$/.test(d)).sort((a, b) => Number(b.split("-")[1]) - Number(a.split("-")[1]));
      for (const d of dirs) candidates.push(join(cache, d, "chrome-linux", "chrome"));
    }
    candidates.push("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/snap/bin/chromium");
  }
  return candidates.find((p) => p && (p.includes("/") ? existsSync(p) : true));
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function browserSearchBatch(rawQueries, city) {
  // 启动浏览器前先检查所需 API：内置 WebSocket 是 Node 21 实验/22 正式加入的，
  // Node 18/20 没有，直接报错并给出可执行的降级路径，不白白起一次浏览器
  if (typeof globalThis.WebSocket !== "function") {
    throw new Error(`当前 Node.js ${process.version} 缺少内置 WebSocket：浏览器拾取路径需要 Node.js 22+（升级 Node），或改用 --key <AMap Web服务Key> 走官方 REST 兜底`);
  }
  const bin = findBrowserBinary();
  if (!bin) throw new Error("未探测到可用的 Chrome/Chromium：设 AMAP_BROWSER 指定浏览器路径，或安装 Chrome（macOS /Applications；Windows 系统级 Program Files 或用户级 %LOCALAPPDATA%\\Google\\Chrome）；已有高德 Web 服务 Key 时也可用 --key 走 REST 兜底");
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
      ws.onclose = () => reject(new Error("CDP 连接已关闭"));
    });

    let msgId = 0;
    const pending = new Map();
    let latestTips = [];
    let tipsReceived = false;
    let tipError = "";
    let queryGen = 0;
    const tipReqGen = new Map(); // requestId -> 发起时的 queryGen，防止上一地点的迟到响应串台

    // 断连/出错/浏览器退出时拒绝所有未完成请求，让调用进入 finally 清理，而不是永远挂起
    const failPending = (reason) => {
      for (const entry of pending.values()) entry.reject(new Error(reason));
      pending.clear();
    };
    ws.onclose = () => failPending("CDP 连接已关闭（浏览器可能已退出）");
    ws.onerror = () => failPending("CDP 连接出错");
    child.on("exit", (code) => failPending(`浏览器已退出（code=${code}）`));

    // 每条 CDP 命令都有界超时，防止单条命令挂死整个查询
    const send = (method, params = {}, timeoutMs = 15000) =>
      new Promise((resolve, reject) => {
        const id = ++msgId;
        const timer = setTimeout(() => {
          pending.delete(id);
          reject(new Error(`CDP 命令超时：${method}（${timeoutMs}ms）`));
        }, timeoutMs);
        pending.set(id, {
          resolve: (v) => { clearTimeout(timer); resolve(v); },
          reject: (e) => { clearTimeout(timer); reject(e); },
        });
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
        // 只登记请求，等 loadingFinished（响应体完整到达）后再读，避免读到半截响应
        tipReqGen.set(msg.params.requestId, queryGen);
        return;
      }
      if (msg.method === "Network.loadingFailed" && tipReqGen.has(msg.params?.requestId)) {
        const gen = tipReqGen.get(msg.params.requestId);
        tipReqGen.delete(msg.params.requestId);
        if (gen === queryGen) {
          tipsReceived = true;
          tipError = `请求失败：${msg.params?.errorText || "未知"}`;
        }
        return;
      }
      if (msg.method === "Network.loadingFinished" && tipReqGen.has(msg.params?.requestId)) {
        const gen = tipReqGen.get(msg.params.requestId);
        tipReqGen.delete(msg.params.requestId);
        if (gen !== queryGen) return; // 上一地点的迟到响应，丢弃
        try {
          const bodyRes = await send("Network.getResponseBody", { requestId: msg.params.requestId });
          const parsed = JSON.parse(bodyRes?.body || "{}");
          latestTips = Array.isArray(parsed?.data?.tip_list) ? parsed.data.tip_list : [];
          tipsReceived = true;
          tipError = "";
        } catch (e) {
          tipsReceived = true;
          tipError = e.message; // 保留捕获失败的具体原因，用于归属失败时给出诊断
        }
      }
    };

    await send("Page.enable");
    await send("Network.enable");
    await send("Page.navigate", { url: "https://www.amap.com/ssr/coordinate-picker?from=feature_entry" }, 30000);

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

    for (const rawKw of rawQueries) {
      const searchKw = city && !rawKw.includes(city) ? `${city} ${rawKw}` : rawKw;
      latestTips = [];
      tipsReceived = false;
      tipError = "";
      queryGen++;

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

      // 轮询等待坐标卡片，并确认坐标归属：卡片坐标必须等于本次第一条建议（poiTips 的 x/y）——
      // 2026-12-21 真机取证：拾取器卡片本体只有坐标行，poiTips tip_list[0] 携带选中项精确坐标。
      // 归属以"本次选中的建议"为准，不以轮询次数放行，杜绝上一地点的旧坐标写进当前结果；
      // 重复查询同一地点时，当前建议的 x/y 与卡片值相等，照常认领。
      // tipCoord 每轮重取：等本次建议数据就绪（loadingFinished 后才置位）再比对。
      const CARD_JS = `(() => {
        const row = document.querySelector('[class*="CoordinateCard_coordRow"]');
        if (row) {
          const m = row.innerText.match(/(\\d{2,3}\\.\\d{4,})\\s*[,，]\\s*(\\d{1,2}\\.\\d{4,})/);
          return m ? m[1] + ',' + m[2] : '';
        }
        const lines = (document.body.innerText || '').split('\\n');
        for (let i = 1; i < lines.length; i++) {
          const m = lines[i].match(/(\\d{2,3}\\.\\d{4,})\\s*[,，]\\s*(\\d{1,2}\\.\\d{4,})/);
          if (m) return m[1] + ',' + m[2];
        }
        return '';
      })()`;
      let tip0 = {};
      let card = null;
      let lastSeen = "";
      for (let i = 0; i < 60; i++) {
        tip0 = latestTips[0]?.tip || latestTips[0] || {};
        const tipCoord =
          tip0.x !== undefined && tip0.y !== undefined && Number.isFinite(Number(tip0.x)) && Number.isFinite(Number(tip0.y))
            ? { x: Number(tip0.x), y: Number(tip0.y) }
            : null;
        const r = await send("Runtime.evaluate", { expression: CARD_JS, returnByValue: true });
        const cur = String(r?.result?.value || "");
        lastSeen = cur || lastSeen;
        if (cur && tipCoord) {
          const [lng, lat] = cur.split(",").map(Number);
          if (Number.isFinite(lng) && Number.isFinite(lat) && Math.abs(lng - tipCoord.x) < 1e-6 && Math.abs(lat - tipCoord.y) < 1e-6) {
            card = cur;
            break;
          }
        }
        // 建议数据已就绪却拿不到可用坐标字段：继续轮询也等不到归属依据，提前失败
        if (tipsReceived && !(tip0.x !== undefined && tip0.y !== undefined && Number.isFinite(Number(tip0.x)) && Number.isFinite(Number(tip0.y)))) break;
        await sleep(80);
      }

      if (!card) {
        let diag;
        if (tipError) diag = `建议数据捕获失败：${tipError}`;
        else if (!tipsReceived) diag = "建议数据未到达";
        else if (!latestTips.length) diag = "本次建议数据为空";
        else if (!(tip0.x !== undefined && tip0.y !== undefined && Number.isFinite(Number(tip0.x)) && Number.isFinite(Number(tip0.y)))) diag = "本次建议数据缺少坐标字段";
        else diag = `卡片坐标（${lastSeen || "无"}）与选中建议（${tip0.x},${tip0.y}）不一致，点击可能未生效`;
        results.push({
          query: rawKw,
          error: `选中「${picked.name}」后坐标归属未确认（${diag}）`,
        });
        continue;
      }

      const lnglat = card.split(",");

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
    // 先等浏览器真正退出再删临时目录：Windows 上进程存活或句柄未释放时 rm 会失败
    const exited = new Promise((resolve) => {
      if (child.exitCode !== null || child.signalCode !== null) resolve();
      else child.once("exit", resolve);
    });
    try {
      child.kill("SIGKILL");
    } catch {}
    await Promise.race([exited, sleep(3000)]);
    let rmErr = null;
    let removed = false;
    for (let attempt = 0; attempt < 3 && !removed; attempt++) {
      try {
        rmSync(userDataDir, { recursive: true, force: true });
        removed = true;
      } catch (e) {
        rmErr = e;
        if (attempt < 2) await sleep(300); // Windows 句柄释放延迟，有界重试
      }
    }
    if (!removed) console.error(`提醒：临时目录清理失败（${userDataDir}）：${rmErr?.message || "未知错误"}，可手动删除`);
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
      // 每个关键词单独隔离网络/超时/解析异常，写错误记录后继续处理其余关键词
      try {
        const d = await restSearch(kw, flags.city, flags.limit, flags.key);
        if (d.status !== "1") {
          list.push({ query: kw, error: `API 返回失败：${d.info || JSON.stringify(d)}（infocode=${d.infocode || "?"}）` });
          continue;
        }
        const valid = [];
        const invalid = [];
        for (const p of d.pois || []) {
          const [longitude, latitude] = String(p.location || "").split(",");
          // 坐标无效的 POI 标记为失败，不输出会误判成功的记录
          if (!longitude || !latitude || !Number.isFinite(Number(longitude)) || !Number.isFinite(Number(latitude))) {
            invalid.push({ query: kw, error: `POI「${p.name || p.id || "?"}」返回的坐标无效（location=${p.location || "空"}）` });
            continue;
          }
          valid.push({ query: kw, id: p.id, name: p.name, longitude, latitude, address: p.address, cityname: p.cityname || p.pname });
        }
        if (!valid.length && !invalid.length) list.push({ query: kw, error: `没查到「${kw}」` });
        else {
          list.push(...invalid);
          if (valid.length) list.push(...(targetList.length > 1 ? [valid[0]] : valid));
        }
      } catch (e) {
        list.push({ query: kw, error: `请求失败：${e.message}` });
      }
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
