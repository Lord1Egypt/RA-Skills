#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  PACE_SEC_PER_KM,
  normalizeStops,
  resolveHeadingMode,
  resolveMapStyle,
  resolveTravelMode,
  validateBrief,
} from "./pace.mjs";
import { assessQuality, resolveClarity, resolveSmooth } from "./quality.mjs";
import { timelineDurationSec, validateTimelineBrief } from "./timeline.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const briefIn = path.join(root, "brief.json");
const briefExample = path.join(root, "brief.example.json");
const credIn = path.join(root, "credentials.json");
const credExample = path.join(root, "credentials.example.json");
const outDir = path.join(root, "runtime");
const outFile = path.join(outDir, "config.js");

function readJson(p) {
  return JSON.parse(fs.readFileSync(p, "utf8"));
}

function ensureLocalFiles() {
  if (!fs.existsSync(briefIn)) {
    fs.copyFileSync(briefExample, briefIn);
    console.log("已创建 brief.json（来自 brief.example.json），请按本片修改");
  }
  if (!fs.existsSync(credIn)) {
    fs.copyFileSync(credExample, credIn);
    console.log("已创建 credentials.json（来自示例），请填入真实 Key 后重跑");
  }
}

/**
 * Keys are machine-wide, not per-film: empty or placeholder fields in the work's credentials.json are
 * filled from ~/.cache/geo-viz/credentials.json (GEO_VIZ_CACHE override aware), so a user configures
 * once and every later film — in any session — finds the keys. Per-film real values always win.
 */
function mergeMachineCredentials() {
  const cache = (process.env.GEO_VIZ_CACHE || "").trim() || path.join(process.env.HOME || process.env.USERPROFILE || "", ".cache", "geo-viz");
  const machineFile = path.join(cache, "credentials.json");
  if (!fs.existsSync(machineFile)) return;
  const blank = (v) => !v || String(v).includes("你的");
  try {
    const local = readJson(credIn);
    const machine = readJson(machineFile);
    let changed = false;
    for (const k of ["amapWebKey", "amapSecurityJsCode", "amapWebServiceKey", "tiandituTk"]) {
      if (blank(local[k]) && !blank(machine[k])) {
        local[k] = machine[k];
        changed = true;
      }
    }
    if (changed) {
      fs.writeFileSync(credIn, JSON.stringify(local, null, 2));
      console.log("credentials.json：已从机器级存储（~/.cache/geo-viz）补齐 Key");
    }
  } catch {
    /* malformed machine file: ignore, per-film config still applies */
  }
}

async function geocode(address, serviceKey) {
  const key = encodeURIComponent(serviceKey);
  const u = `https://restapi.amap.com/v3/geocode/geo?address=${encodeURIComponent(address)}&key=${key}`;
  const r = await fetch(u);
  const j = await r.json();
  if (j.status !== "1" || !j.geocodes?.[0]?.location) {
    throw new Error(`地理编码失败: ${address} (${j.info || j.status})`);
  }
  const loc = j.geocodes[0].location.split(",").map(Number);
  return { lng: loc[0], lat: loc[1], location: j.geocodes[0].location };
}

function directionUrl(travelMode, origin, dest, key, waypoints) {
  const k = encodeURIComponent(key);
  if (travelMode === "walking") {
    return `https://restapi.amap.com/v3/direction/walking?origin=${origin}&destination=${dest}&key=${k}`;
  }
  if (travelMode === "riding") {
    return `https://restapi.amap.com/v4/direction/bicycling?origin=${origin}&destination=${dest}&key=${k}`;
  }
  let u = `https://restapi.amap.com/v3/direction/driving?origin=${origin}&destination=${dest}&key=${k}`;
  if (waypoints) u += `&waypoints=${encodeURIComponent(waypoints)}`;
  return u;
}

function parseDirectionJson(travelMode, j) {
  if (travelMode === "riding") {
    // v4 bicycling: { errcode, data: { paths: [{ distance, duration, steps:[{polyline}]}] } }
    if (j.errcode != null && Number(j.errcode) !== 0) {
      return { ok: false, info: j.errmsg || String(j.errcode) };
    }
    const path0 = j.data?.paths?.[0];
    if (!path0) return { ok: false, info: j.errmsg || "no path" };
    const path = [];
    for (const step of path0.steps || []) {
      for (const pair of String(step.polyline || "").split(";")) {
        if (!pair) continue;
        const [lng, lat] = pair.split(",").map(Number);
        if (!Number.isNaN(lng) && !Number.isNaN(lat)) path.push([lng, lat]);
      }
    }
    return {
      ok: true,
      distanceKm: Number(path0.distance) / 1000,
      path: path.length >= 2 ? path : null,
    };
  }
  if (j.status !== "1" || !j.route?.paths?.[0]) {
    return { ok: false, info: j.info || j.status };
  }
  const path = [];
  for (const step of j.route.paths[0].steps || []) {
    for (const pair of String(step.polyline || "").split(";")) {
      if (!pair) continue;
      const [lng, lat] = pair.split(",").map(Number);
      if (!Number.isNaN(lng) && !Number.isNaN(lat)) path.push([lng, lat]);
    }
  }
  return {
    ok: true,
    distanceKm: Number(j.route.paths[0].distance) / 1000,
    path: path.length >= 2 ? path : null,
  };
}

async function fetchRouteMeta(brief, serviceKey, travelMode, stopLngLats) {
  if (!serviceKey) return null;
  try {
    const o = await geocode(brief.from, serviceKey);
    const d = await geocode(brief.to, serviceKey);
    // 驾车可将途经标注编入 waypoints（步行/骑行 REST 途经支持弱，仅标记）
    const via =
      travelMode === "driving" && Array.isArray(stopLngLats) && stopLngLats.length
        ? stopLngLats
            .slice(0, 16)
            .map((p) => `${p[0]},${p[1]}`)
            .join(";")
        : "";
    const url = directionUrl(travelMode, o.location, d.location, serviceKey, via || null);
    const r = await fetch(url);
    const j = await r.json();
    const parsed = parseDirectionJson(travelMode, j);
    if (!parsed.ok) {
      console.warn("prepare: 路径规划未返回，仅写入起终点坐标", parsed.info);
      return {
        fromLngLat: [o.lng, o.lat],
        toLngLat: [d.lng, d.lat],
        distanceKm: null,
        path: null,
      };
    }
    return {
      fromLngLat: [o.lng, o.lat],
      toLngLat: [d.lng, d.lat],
      distanceKm: parsed.distanceKm,
      path: parsed.path,
    };
  } catch (e) {
    console.warn("prepare: 预取路线失败，留给浏览器端", e.message || e);
    return null;
  }
}

async function resolveStops(stops, serviceKey) {
  const list = normalizeStops(stops);
  if (!list.length) return [];
  const out = [];
  for (const s of list) {
    if (s.lngLat) {
      out.push({ name: s.name, lngLat: s.lngLat });
      continue;
    }
    if (!serviceKey || !s.address) {
      console.warn("prepare: stop 缺坐标且无法编码，跳过", s.name);
      continue;
    }
    try {
      const g = await geocode(s.address, serviceKey);
      out.push({ name: s.name, lngLat: [g.lng, g.lat] });
    } catch (e) {
      console.warn("prepare: stop 编码失败", s.name, e.message || e);
    }
  }
  return out;
}

ensureLocalFiles();
mergeMachineCredentials();
const brief = readJson(briefIn);
const cred = readJson(credIn);
const travelMode = resolveTravelMode(brief);
const timelineMode = Array.isArray(brief.timeline) && brief.timeline.length >= 2;

if (!cred.amapWebKey || String(cred.amapWebKey).includes("你的")) {
  console.error("credentials.json 中 amapWebKey 未配置");
  process.exit(1);
}
if (!cred.amapSecurityJsCode || String(cred.amapSecurityJsCode).includes("你的")) {
  console.error("credentials.json 中 amapSecurityJsCode 未配置");
  process.exit(1);
}

let distanceKm = brief.distanceKm != null ? Number(brief.distanceKm) : null;
let fromLngLat = Array.isArray(brief.fromLngLat) ? brief.fromLngLat : null;
let toLngLat = Array.isArray(brief.toLngLat) ? brief.toLngLat : null;
let preparedPath = Array.isArray(brief.path) ? brief.path : null;
let preparedStops = normalizeStops(brief.stops).filter((s) => s.lngLat);
let preparedTimeline = null;

if (timelineMode) {
  const tv = validateTimelineBrief(brief);
  for (const w of tv.warnings) console.warn("prepare warn:", w);
  if (tv.errors.length) {
    for (const e of tv.errors) console.error("prepare failed:", e);
    process.exit(1);
  }
  preparedTimeline = tv.timeline;
}

if (!timelineMode && cred.amapWebServiceKey) {
  preparedStops = await resolveStops(brief.stops, cred.amapWebServiceKey);
  const viaPts = preparedStops.map((s) => s.lngLat).filter(Boolean);
  const meta = await fetchRouteMeta(brief, cred.amapWebServiceKey, travelMode, viaPts);
  if (meta) {
    fromLngLat = meta.fromLngLat;
    toLngLat = meta.toLngLat;
    if (meta.path) preparedPath = meta.path;
    if (meta.distanceKm != null && (distanceKm == null || Number.isNaN(distanceKm))) {
      distanceKm = meta.distanceKm;
    }
  }
} else if (timelineMode && cred.amapWebServiceKey && Array.isArray(brief.stops) && brief.stops.length) {
  preparedStops = await resolveStops(brief.stops, cred.amapWebServiceKey);
}

const { errors, warnings, shots, stops, resolved, km } = validateBrief(brief, distanceKm);
const pace = (resolved && resolved.pace) || brief.pace || "normal";
const secPerKm =
  (resolved && resolved.secPerKm) || PACE_SEC_PER_KM[pace] || PACE_SEC_PER_KM.normal;
let durationSec = resolved
  ? resolved.durationSec
  : brief.durationSec != null
    ? Number(brief.durationSec)
    : 90;
if (preparedTimeline) {
  durationSec = timelineDurationSec(preparedTimeline, durationSec);
}
const mapStyle = resolveMapStyle(brief);
const smooth = resolveSmooth(brief);
const clarity = resolveClarity(brief);
const quality = assessQuality(brief, {
  shots: timelineMode ? [] : shots,
  durationSec,
  mapStyle,
  secPerKm,
  timeline: preparedTimeline,
});

for (const w of [...warnings, ...quality.warnings]) console.warn("prepare warn:", w);
const allErrors = [...errors, ...quality.errors];
if (allErrors.length) {
  for (const e of allErrors) console.error("prepare failed:", e);
  process.exit(1);
}

const titleFallback = timelineMode
  ? brief.title || "地图推镜"
  : brief.title || `${brief.from} → ${brief.to}`;

const runtime = {
  title: titleFallback,
  from: brief.from || null,
  to: brief.to || null,
  travelMode,
  traffic: !!brief.traffic,
  roadNet: !!brief.roadNet,
  poi: !!brief.poi,
  stops: preparedStops.length ? preparedStops : stops.filter((s) => s.lngLat),
  pace,
  secPerKm,
  // preview 仅 Node 校验（pace=fast 须 preview:true），不下发浏览器
  durationSec,
  _explicitDuration: !!(resolved?.explicit || brief.durationSec != null || preparedTimeline),
  distanceKm: km,
  fromLngLat,
  toLngLat,
  path: preparedPath,
  timeline: preparedTimeline,
  theme: brief.theme || brief.mapTheme || "normal",
  mapStyle,
  headingMode: resolveHeadingMode(brief),
  // mapMode → 开场默认皮肤（不永久锁；之后跟 timeline/shots.skin）；与 skin 同枚举
  mapMode: brief.mapMode || null,
  // pathSmooth / lookAhead：仅路线→时间轴烘焙用；交片按时间轴逐帧线性插值
  smooth: {
    name: smooth.name,
    edge: smooth.edge,
    pathSmooth: smooth.pathSmooth || 0,
    lookAhead: smooth.lookAhead || 0.01,
  },
  clarity: {
    width: clarity.width,
    height: clarity.height,
    recQuery: clarity.recQuery,
    minBitrateMbps: clarity.minBitrateMbps,
  },
  shots,
  // 浏览器 runtime 只放 JS API 所需字段；Web 服务 Key 仅 Node prepare 使用，勿下发
  credentials: {
    amapWebKey: cred.amapWebKey,
    amapSecurityJsCode: cred.amapSecurityJsCode,
  },
};

fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(
  outFile,
  `window.__MAP_LIVE__ = ${JSON.stringify(runtime, null, 2)};\n`,
  "utf8"
);
console.log("wrote", path.relative(process.cwd(), outFile));
console.log(
  (preparedTimeline
    ? `mode=timeline keys=${preparedTimeline.length}`
    : `mode=route travelMode=${travelMode}`) +
    ` durationSec=${runtime.durationSec}` +
    (km != null ? ` distanceKm=${km.toFixed(2)}` : preparedTimeline ? "" : " (距离待浏览器规划)") +
    (runtime.stops?.length ? ` stops=${runtime.stops.length}` : "") +
    (runtime.traffic ? " traffic=on" : "") +
    ` theme=${runtime.theme}`
);
console.log(`clarity open http://127.0.0.1:8765/?${clarity.recQuery}`);
