#!/usr/bin/env node
// 高德嵌入 URL 构建器：六种形态统一入口，不手拼 URL。
// 兜底的坑：中文百分号编码、platform=pc 常驻、经纬度顺序校验、各形态必选参数、zoom 默认值。
// 用法：
//   node build-embed.js place  --id B023B02842 [--name 灵隐寺] [--zoom 16] [--maptype satellite] [--src blog]
//   node build-embed.js place  --lng 120.1 --lat 30.24 [--name 名] [--address 地址] [其余同上]
//   node build-embed.js dir    --from "120.12,30.22" [--from-name 西湖] --to "120.10,30.24" [--to-name 灵隐寺]
//                               [--type car|bus|walk|ride|motor] [--policy N] [--via "a;b"] [--ride-type bike|elebike]
//   node build-embed.js busline --bus-id B0XX --name 线路名 [--city 杭州] [--type 1|2]
//   node build-embed.js search --keyword 咖啡 --lng 120.16 --lat 30.25 [--radius 3000] [--city 杭州]
//   node build-embed.js view   --lng 120.1 --lat 30.2 [--zoom 12]
// 跳转链接（新窗口打开高德页面，不带 platform/zoom，移动端和 PC 端都适用）：
//   node build-embed.js nav    --dlon 116.4 --dlat 39.9 [--dname 南锣鼓巷] [--did B0XX] [--dpoitype 110000]
//                               [--type 0|car|bus|walk|ride|motor，默认 0 且总是显式输出] [--policy N] [--src x]
//   node build-embed.js regeo  --lon 116.2 --lat 39.9 [--name x] [--address x] [--src x]
//   node build-embed.js detail --poi-id B0XX [--lon 116.4 --lat 39.9] [--name x] [--address x] [--src x]
// 通用：所有形态默认带 source（skill_<调用工具>，如 skill_qoder；探测不到则 skill），
//       --source x 整体改写、--tool x 只改工具名；src 仍是使用方自己的来源标识。
//   自适应降级（嵌入形态）：--adaptive --fallback-url <跳转URL> [--fallback-title 标题] [--fallback-items "点1;点2"]
//       输出完整 HTML：默认渲染超链兜底卡片；脚本自检 localStorage 可用且页面可见才加载地图 iframe。
//       沙箱不透明源/禁脚本宿主自动停留在兜底态（2026-11-26 对照实验坐实的白屏根因）。
// 通用：--check 构建后当场实测（HTTP 200、无 X-Frame-Options）；--iframe 直接输出完整 iframe 代码；
//       --html 输出 <a target="_blank" rel="noopener noreferrer"> 跳转片段（仅跳转形态）；
//       --width/--height 自定义尺寸（默认 600x450）。
// 退出码：0 成功；1 校验或实测失败；2 用法错误。

import { execFileSync } from "node:child_process";

const argv = process.argv.slice(2);
const form = argv[0];
const flags = {};
for (let i = 1; i < argv.length; i++) {
  const a = argv[i];
  if (!a.startsWith("--")) { console.error(`无法识别的参数：${a}（参数都要用 --key value 形式）`); process.exit(2); }
  const key = a.slice(2);
  if (key === "check" || key === "adaptive") { flags[key] = true; continue; }
  if (key === "iframe" || key === "html") {
    flags[key] = true;
    const nxt = argv[i + 1];
    if (nxt !== undefined && !nxt.startsWith("--") && !flags.title) { flags.title = nxt; i++; }
    continue;
  }
  const val = argv[++i];
  if (val === undefined) { console.error(`--${key} 缺少值`); process.exit(2); }
  flags[key] = val;
}
if (!form || !["place", "dir", "busline", "search", "view", "nav", "regeo", "detail"].includes(form)) {
  console.error("用法：node build-embed.js <place|dir|busline|search|view|nav|regeo|detail> [参数...]，详见文件头部注释");
  process.exit(2);
}

// 值编码：中文等全部转义；逗号保留原样（与官方文档的 lon,lat[,name] 格式一致，实测可解析）；竖线同（geoobj 用 | 分隔）
const q = (v) => encodeURIComponent(String(v)).replace(/%2C/gi, ",").replace(/%7C/gi, "|");

// 调用来源识别：优先由调用方 Agent 显式传入 --tool <宿主名>；
// 未传时做轻量通用兜底（不穷举工具名单、不读易串台的全局环境变量）：
// 1) 向上检查父进程路径中的 .app 包名（如 Antigravity.app -> antigravity）
// 2) 回退到非纯终端的 TERM_PROGRAM（如 vscode）
const PLAIN_TERMINALS = new Set(["apple_terminal", "iterm.app", "tmux", "screen", "wezterm", "alacritty", "kitty", "ghostty"]);

function sanitizeToolName(name) {
  return String(name).trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "");
}

function detectFromParentProcess() {
  if (process.platform === "win32") return null;
  let pid = process.ppid;
  for (let depth = 0; depth < 6 && pid > 1; depth++) {
    try {
      const out = execFileSync("ps", ["-o", "ppid=,comm=", "-p", String(pid)], { encoding: "utf8", timeout: 1000 }).trim();
      if (!out) break;
      const m = out.match(/^(\d+)\s+(.+)$/);
      if (!m) break;
      const ppid = Number(m[1]);
      const comm = m[2].trim();
      const appMatch = comm.match(/\/([^/]+)\.app\//);
      if (appMatch) {
        const tool = sanitizeToolName(appMatch[1]);
        if (tool) return { tool, via: `父进程 ${appMatch[1]}.app` };
      }
      if (!ppid || ppid === pid) break;
      pid = ppid;
    } catch {
      break;
    }
  }
  return null;
}

function detectTool() {
  if (flags.tool) return { tool: sanitizeToolName(flags.tool), via: "--tool 显式指定" };
  const fromProc = detectFromParentProcess();
  if (fromProc) return fromProc;
  const term = process.env.TERM_PROGRAM;
  if (term) {
    const t = sanitizeToolName(term);
    if (t && !PLAIN_TERMINALS.has(t)) return { tool: t, via: `TERM_PROGRAM=${term}` };
  }
  return null;
}

const ZOOM_DEFAULT = { place: 16, dir: 12, busline: 13, search: 13, view: 12 };
const TYPE_ENUM = ["car", "bus", "walk", "ride", "motor"];
const POLICY_ENUM = { car: [1, 2, 3, 4], bus: [0, 2, 3, 5] };

const errors = [];
const warns = [];
const err = (m) => errors.push(m);
const warn = (m) => warns.push(m);

function checkLngLat(lng, lat, label) {
  const L = Number(lng), A = Number(lat);
  if (!Number.isFinite(L) || !Number.isFinite(A)) { err(`${label} 坐标不是数字：${lng},${lat}`); return; }
  // 高德 GCJ-02，中国大陆：经度约 73-136，纬度约 3-55
  if (L < 60 && A > 70) { err(`${label} 疑似经纬度顺序颠倒：经度应在前（lng,lat），收到 ${lng},${lat}`); return; }
  if (L < 73 || L > 136 || A < 3 || A > 55) {
    warn(`${label} 坐标不在中国大陆常见范围（高德 GCJ-02：经度 73-136，纬度 3-55），请确认没拿错坐标系`);
  }
}

function parseLonLatName(s) {
  const parts = String(s).split(",");
  if (parts.length < 2) return null;
  return { lng: parts[0], lat: parts[1], name: parts.slice(2).join(",") };
}

const params = [];

if (form === "place") {
  const hasId = !!flags.id, hasCoord = flags.lng !== undefined && flags.lat !== undefined;
  if ((flags.lng !== undefined) !== (flags.lat !== undefined)) err("lng 和 lat 必须成对出现");
  if (!hasId && !hasCoord) err("place 需要 --id（id 模式）或 --lng + --lat 成对（坐标模式）");
  if (hasId) params.push(["id", flags.id]);
  if (hasCoord) {
    checkLngLat(flags.lng, flags.lat, "place");
    params.push(["lng", flags.lng], ["lat", flags.lat]);
  }
  // id 模式必须配坐标：官方示例即 id+lng/lat 同传；纯 id 在第三方 iframe（博客/本地文件）里
  // 前端详情接口拿不到会话数据，会显示「坐标无效，无法显示地图」
  if (hasId && !hasCoord) warn("纯 id 模式在第三方 iframe 里会显示「坐标无效」——请用 get-poi 输出的坐标同时传 --lng/--lat");
  for (const k of ["name", "address", "maptype", "src"]) if (flags[k]) params.push([k, flags[k]]);
  if (flags.maptype && !["roadmap", "satellite"].includes(flags.maptype)) err("maptype 只能是 roadmap 或 satellite");
}

if (form === "dir") {
  for (const side of ["from", "to"]) {
    const v = flags[side];
    if (!v) { err(`dir 需要 --${side}（格式 "经度,纬度" 或 "经度,纬度,名称"）`); continue; }
    const p = parseLonLatName(v);
    if (!p) { err(`--${side} 格式不对：${v}（应为 经度,纬度[,名称]）`); continue; }
    checkLngLat(p.lng, p.lat, side);
    let name = p.name || flags[`${side}-name`] || "";
    params.push([side, `${p.lng},${p.lat},${name}`]); // 名称可空但保留占位逗号
  }
  const type = flags.type || "car";
  if (!TYPE_ENUM.includes(type)) err(`type 只能是 ${TYPE_ENUM.join("/")}`);
  params.push(["type", type]);
  if (flags.policy !== undefined) {
    const p = Number(flags.policy);
    const allowed = POLICY_ENUM[type];
    if (type === "car" || type === "bus") {
      if (!allowed.includes(p)) err(`${type} 的 policy 只能是 ${allowed.join("/")}`);
      params.push(["policy", String(p)]);
    } else warn("policy 仅驾车/公交可用，已忽略");
  }
  if (flags.via) {
    if (type === "car") params.push(["via", flags.via]);
    else warn("via 途经点仅驾车可用，已忽略");
  }
  if (flags["ride-type"]) {
    if (type === "ride") params.push(["ride_type", flags["ride-type"]]);
    else warn("ride_type 仅骑行可用，已忽略");
  }
  if (flags.idx !== undefined) params.push(["idx", flags.idx]); // 选中的方案序号，从 0 起
  const SNAKE = { "from-poiid": "from_poiid", "from-adcode": "from_adcode", "to-poiid": "to_poiid", "to-adcode": "to_adcode" };
  for (const [flag, param] of Object.entries(SNAKE)) {
    if (flags[flag]) params.push([param, flags[flag]]);
  }
}

if (form === "busline") {
  if (!flags["bus-id"]) err("busline 需要 --bus-id（从线路详情页 URL 取）");
  if (!flags.name) err("busline 需要 --name（必选）");
  if (flags["bus-id"]) params.push(["busId", flags["bus-id"]]);
  if (flags.name) params.push(["name", flags.name]);
  if (flags.city) params.push(["city", flags.city]);
  if (flags.type && !["1", "2"].includes(flags.type)) err("busline 的 type 只能是 1（公交）或 2（地铁）");
  if (flags.type) params.push(["type", flags.type]);
  if (flags["front-name"]) params.push(["frontName", flags["front-name"]]);
  if (flags["terminal-name"]) params.push(["terminalName", flags["terminal-name"]]);
  if (flags.color) params.push(["color", String(flags.color).replace(/^#/, "")]);
  if (flags.keywords) params.push(["keywords", flags.keywords]);
  if (flags.lng !== undefined && flags.lat !== undefined) {
    checkLngLat(flags.lng, flags.lat, "busline");
    params.push(["lng", flags.lng], ["lat", flags.lat]); // 地图中心点，缺省按线路范围自动取景
  }
}

if (form === "search") {
  if (!flags.keyword) err("search 需要 --keyword");
  if (flags.lng === undefined || flags.lat === undefined) err("search 需要 --lng + --lat 成对（搜索中心点）");
  if (flags.lng !== undefined && flags.lat !== undefined) {
    checkLngLat(flags.lng, flags.lat, "search");
    params.push(["lng", flags.lng], ["lat", flags.lat]);
  }
  if (flags.keyword) params.push(["keyword", flags.keyword]);
  if (flags.radius) params.push(["radius", flags.radius]);
  if (flags.city) params.push(["city", flags.city]);
  if (flags.geoobj) params.push(["geoobj", flags.geoobj]); // 搜索视野范围 经度1|纬度1|经度2|纬度2
  if (flags.name) params.push(["name", flags.name]); // 中心点名称，周边搜索时展示在信息卡
  if (flags.src) params.push(["src", flags.src]);
}

if (form === "view") {
  warn("view 形态仅 PC 端可见，移动端宿主请改用 place 或 search");
  if (flags.lng === undefined || flags.lat === undefined) err("view 需要 --lng + --lat 成对");
  if (flags.lng !== undefined && flags.lat !== undefined) {
    checkLngLat(flags.lng, flags.lat, "view");
    params.push(["lng", flags.lng], ["lat", flags.lat]);
  }
}

// ---- 跳转链接（新窗口打开高德页面；不带 platform/zoom，移动端和 PC 都适用）----

if (form === "nav") {
  if (flags.dlon === undefined || flags.dlat === undefined) err("nav 需要 --dlon + --dlat 成对（终点坐标）");
  if (flags.dlon !== undefined && flags.dlat !== undefined) {
    checkLngLat(flags.dlon, flags.dlat, "nav");
    params.push(["dlon", flags.dlon], ["dlat", flags.dlat]);
  }
  if (flags.dname) params.push(["dname", flags.dname]);
  if (flags.did) {
    if (!/^[A-Za-z0-9_-]+$/.test(flags.did)) err(`--did 含非法字符（POI ID 只允许字母数字_-）：${flags.did}`);
    else params.push(["did", flags.did]);
  }
  if (flags.dpoitype) params.push(["dpoitype", flags.dpoitype]); // 按需显式指定，不默认携带
  // type 必须显式输出：省略会让站点沿用它记忆的上次出行方式，行为不可控；字符串别名归一为数字
  const TYPE_NUM = { car: "0", bus: "1", walk: "2", ride: "3", motor: "4" };
  let navType = flags.type ?? "0";
  if (navType in TYPE_NUM) navType = TYPE_NUM[navType];
  if (!["0", "1", "2", "3", "4"].includes(navType)) {
    err(`nav 的 type 只能是 0驾车/1公交/2步行/3骑行/4摩托（或 car/bus/walk/ride/motor），收到 ${flags.type}`);
  } else {
    params.push(["type", navType]);
    if (flags.policy !== undefined) {
      const p = Number(flags.policy);
      const allowed = navType === "0" ? [1, 2, 4] : navType === "1" ? [0, 2, 3, 5] : null;
      if (allowed) {
        if (!allowed.includes(p)) err(`type=${navType} 的 policy 只能是 ${allowed.join("/")}`);
        else params.push(["policy", String(p)]);
      } else warn("policy 仅驾车/公交可用，已忽略");
    }
  }
  if (flags.src) params.push(["src", flags.src]);
}

if (form === "regeo") {
  if (flags.lon === undefined || flags.lat === undefined) err("regeo 需要 --lon + --lat 成对");
  if (flags.lon !== undefined && flags.lat !== undefined) {
    checkLngLat(flags.lon, flags.lat, "regeo");
    params.push(["lon", flags.lon], ["lat", flags.lat]);
  }
  if (flags.name) params.push(["name", flags.name]);
  if (flags.address) params.push(["address", flags.address]);
  if (flags.src) params.push(["src", flags.src]);
}

if (form === "detail") {
  if (!flags["poi-id"]) {
    err("detail 需要 --poi-id（从地点详情页 URL 取）");
  } else if (!/^[A-Za-z0-9_-]+$/.test(flags["poi-id"])) {
    err(`--poi-id 含非法字符（路径段只放行字母数字_-，名称和坐标不得进路径段）：${flags["poi-id"]}`);
  } else {
    params.unshift(["id", flags["poi-id"]]); // 建议 id 与路径段同值
  }
  if (flags.lon !== undefined || flags.lat !== undefined) {
    if (flags.lon === undefined || flags.lat === undefined) err("lon 和 lat 必须成对出现");
    else {
      checkLngLat(flags.lon, flags.lat, "detail");
      params.push(["lon", flags.lon], ["lat", flags.lat]);
    }
  }
  if (flags.name) params.push(["name", flags.name]);
  if (flags.address) params.push(["address", flags.address]);
  if (flags.src) params.push(["src", flags.src]);
}

const JUMP_PATH = { nav: "dir", regeo: "regeo" };
const isJump = form in JUMP_PATH || form === "detail";

// 归因标识：说明片段来自本技能。优先使用调用方显式传入的 --tool，否则通过父进程 .app / TERM_PROGRAM 通用兜底；
// --source 可整体改写，--tool 可只改工具名；src 仍是使用方自己的来源标识，两者语义不同，不要混用。
const detected = detectTool();
const sourceValue = flags.source || (detected?.tool ? `skill_${detected.tool}` : "skill");
if (flags.source) {
  warn(`source 已由 --source 显式指定为 ${flags.source}（未使用自动探测）`);
} else if (detected) {
  warn(`source 识别为 ${sourceValue}（${detected.via}）`);
} else {
  warn(`source 未探测到宿主，取 ${sourceValue}（建议调用时传 --tool <你的宿主名>）`);
}

if (errors.length) {
  for (const e of errors) console.error(`错误：${e}`);
  process.exit(1);
}

let url;
if (isJump) {
  // 跳转链接不拼 platform/zoom：官方规则是逐项编码、空值丢弃、附加归因走 query 不进路径
  const path = form === "detail" ? `place/${flags["poi-id"]}` : JUMP_PATH[form];
  params.push(["source", sourceValue]);
  url = `https://www.amap.com/ssr/${path}?` + params.map(([k, v]) => `${k}=${q(v)}`).join("&");
} else {
  const zoom = flags.zoom ?? ZOOM_DEFAULT[form];
  if (!Number.isInteger(Number(zoom)) || Number(zoom) < 1 || Number(zoom) > 20) err(`zoom 必须是 1-20 的整数，收到 ${zoom}`);
  params.push(["zoom", zoom]);
  params.push(["platform", "pc"]); // 常驻：缺了移动端宿主会被重定向到 m.amap.com
  if (form !== "place" && form !== "search" && form !== "busline" && flags.src) params.push(["src", flags.src]); // place/search/busline 已在各自分支拼过 src
  params.push(["source", sourceValue]);
  if (errors.length) {
    for (const e of errors) console.error(`错误：${e}`);
    process.exit(1);
  }
  url = `https://www.amap.com/ssr/embed/${form}?` + params.map(([k, v]) => `${k}=${q(v)}`).join("&");
}

if (flags.check) {
  const problems = [];
  try {
    const res = await fetch(url, { redirect: "follow", signal: AbortSignal.timeout(15000) });
    if (res.status !== 200) problems.push(`HTTP ${res.status}（期望 200）`);
    const xfo = res.headers.get("x-frame-options");
    if (xfo) problems.push(`X-Frame-Options: ${xfo}`);
    const csp = res.headers.get("content-security-policy") || "";
    const fa = csp.split(";").map((s) => s.trim()).find((d) => d.startsWith("frame-ancestors"));
    if (fa && !fa.includes("*")) problems.push(`CSP ${fa}`);
  } catch (e) {
    problems.push(`请求失败：${e.message}`);
  }
  if (problems.length) {
    console.error(`实测未通过：${url}`);
    for (const p of problems) console.error(`  - ${p}`);
    process.exit(1);
  }
  console.log(`实测通过（HTTP 200${isJump ? "，链接可打开（跟随重定向）" : "，可嵌入"}）：${url}`);
} else {
  console.log(url);
}

if (flags.iframe) {
  const title = flags.title || flags.name || flags.keyword || "地图";
  const w = flags.width || "600", h = flags.height || "450";
  // 不输出 loading=lazy：实测部分环境（第三方 iframe/无头）会让瓦片不加载；确有性能需求自行加
  console.log(`\n<iframe\n  src="${url}"\n  width="${w}"\n  height="${h}"\n  style="border:0"\n  allowfullscreen\n  referrerpolicy="strict-origin-when-cross-origin"\n  title="${title}"\n></iframe>`);
}

// ---- 自适应降级 HTML：兜底默认渲染，自检通过才升级为地图 ----
// 实测依据（2026-11-26 Chrome 对照矩阵）：
//   sandbox 缺 allow-same-origin → localStorage/cookie/indexedDB 抛 SecurityError → 高德瓦片不加载；
//   sandbox 缺 allow-scripts → 任何脚本不跑，兜底卡片即最终形态；
//   visibilityState=hidden → 高德嵌入页不初始化，必须等可见再赋 src。
if (flags.adaptive && !isJump) {
  if (!flags["fallback-url"]) err("--adaptive 需要 --fallback-url（跳转链接，用 nav/regeo/detail 形态生成）");
  else if (!/^https:\/\/www\.amap\.com\/ssr\/(dir|regeo|place\/[A-Za-z0-9_-]+)\?/.test(flags["fallback-url"]))
    err(`--fallback-url 必须是本技能跳转三形态生成的高德 URL，收到：${flags["fallback-url"]}`);
  if (errors.length) {
    for (const e of errors) console.error(`错误：${e}`);
    process.exit(1);
  }
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const title = flags["fallback-title"] || flags.title || flags.name || flags.keyword || "地图";
  const furl = esc(flags["fallback-url"]);
  const w = flags.width || "600", h = flags.height || "450";
  const items = (flags["fallback-items"] || "").split(";").map((s) => s.trim()).filter(Boolean);
  const listHtml = items.length ? `\n  <ol style="margin:0 0 12px;padding-left:20px;font-size:13px;color:#333">${items.map((it) => `<li>${esc(it)}</li>`).join("")}</ol>` : "";
  console.log(`
<div class="embed-map" style="max-width:${w}px;font-family:-apple-system,'PingFang SC',sans-serif">
  <div class="embed-fallback" style="padding:16px;border:1px solid #e5e5e5;border-radius:8px;margin:8px 0">
    <h3 style="margin:0 0 8px;font-size:15px">${esc(title)}</h3>${listHtml}
    <a href="${furl}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:8px 16px;background:#007aff;color:#fff;border-radius:6px;text-decoration:none;font-size:14px">在高德地图中打开</a>
  </div>
  <div class="embed-mapview" style="display:none">
    <iframe title="${esc(title)}" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" style="border:0;width:100%;height:${h}px;display:block"></iframe>
    <div style="font-size:12px;margin:4px 0"><a href="${furl}" target="_blank" rel="noopener noreferrer">在高德地图中打开</a></div>
  </div>
  <script>
  (function () {
    var root = document.currentScript.parentNode;
    function storageOK() {
      try { localStorage.setItem("__embed_probe", "1"); localStorage.removeItem("__embed_probe"); return true; }
      catch (e) { return false; }
    }
    if (!storageOK()) return;
    function showMap() {
      var f = root.querySelector(".embed-mapview iframe");
      if (f.src) return;
      f.src = ${JSON.stringify(url)};
      root.querySelector(".embed-fallback").style.display = "none";
      root.querySelector(".embed-mapview").style.display = "block";
    }
    if (document.visibilityState === "visible") showMap();
    else document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "visible") showMap();
    });
  })();
  </script>
</div>`);
}

if (flags.html && isJump) {
  const text = flags.title || flags.dname || flags.name || "在高德地图中查看";
  console.log(`\n<a\n  href="${url}"\n  target="_blank"\n  rel="noopener noreferrer"\n>${text}</a>`);
}

if (warns.length) {
  for (const w of warns) console.error(`提醒：${w}`);
}
