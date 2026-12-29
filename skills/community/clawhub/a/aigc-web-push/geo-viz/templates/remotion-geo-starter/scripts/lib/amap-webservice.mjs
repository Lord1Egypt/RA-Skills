/**
 * 高德 Web 服务（地理编码 / 路径）。仅取数阶段调用；坐标对外统一 WGS-84。
 * Key：作品 credentials.json 的 amapWebServiceKey，或环境变量 AMAP_WEB_SERVICE_KEY。
 */
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { gcj02ToWgs84, wgs84ToGcj02 } from "./china-coords.mjs";

/** Machine-wide key store: works regardless of where the work dir or the skill lives. */
const machineCredentials = () => {
  const cache = (process.env.GEO_VIZ_CACHE || "").trim() || join(process.env.HOME || process.env.USERPROFILE || "", ".cache", "geo-viz");
  return join(cache, "credentials.json");
};

export async function loadAmapWebServiceKey(root) {
  const env = (process.env.AMAP_WEB_SERVICE_KEY || "").trim();
  if (env && !env.includes("你的")) return env;
  const candidates = [
    join(root, "credentials.json"),
    join(root, "..", "credentials.json"),
    join(root, "..", "map-live", "credentials.json"),
    machineCredentials(),
  ];
  for (const p of candidates) {
    try {
      const j = JSON.parse(await readFile(p, "utf8"));
      const k = String(j.amapWebServiceKey || "").trim();
      if (k && !k.includes("你的") && k.length > 8) return k;
    } catch {
      /* skip */
    }
  }
  return "";
}

function fmtGcj(coordWgs) {
  const [lng, lat] = wgs84ToGcj02(coordWgs);
  return `${lng.toFixed(6)},${lat.toFixed(6)}`;
}

function parsePolylineGcj(polyline) {
  const out = [];
  for (const pair of String(polyline || "").split(";")) {
    if (!pair) continue;
    const [lng, lat] = pair.split(",").map(Number);
    if (Number.isNaN(lng) || Number.isNaN(lat)) continue;
    out.push(gcj02ToWgs84([lng, lat]));
  }
  return out;
}

/**
 * 统一出行方式名：对外/缓存只用 driving|walking|cycling。
 * bike/riding/bicycle → cycling；walk/foot → walking；car/drive → driving。
 */
export function normalizeRouteProfile(profile) {
  const x = String(profile || "driving").toLowerCase();
  if (["walking", "walk", "foot"].includes(x)) return "walking";
  if (["cycling", "bike", "riding", "bicycle"].includes(x)) return "cycling";
  if (["driving", "drive", "car"].includes(x)) return "driving";
  return "driving";
}

/** profile: driving | walking | cycling（先经 normalizeRouteProfile） */
function directionUrl(profile, originGcj, destGcj, key, waypointsGcj) {
  const k = encodeURIComponent(key);
  if (profile === "walking") {
    return `https://restapi.amap.com/v3/direction/walking?origin=${originGcj}&destination=${destGcj}&key=${k}`;
  }
  if (profile === "cycling") {
    return `https://restapi.amap.com/v4/direction/bicycling?origin=${originGcj}&destination=${destGcj}&key=${k}`;
  }
  let u = `https://restapi.amap.com/v3/direction/driving?origin=${originGcj}&destination=${destGcj}&key=${k}`;
  // 途经点：驾车支持；步行/骑行高德 REST 途经弱，忽略 via
  if (waypointsGcj) u += `&waypoints=${encodeURIComponent(waypointsGcj)}`;
  return u;
}

function parseDirection(profile, j) {
  if (profile === "cycling") {
    if (j.errcode != null && Number(j.errcode) !== 0) {
      return { ok: false, info: j.errmsg || String(j.errcode) };
    }
    const path0 = j.data?.paths?.[0];
    if (!path0) return { ok: false, info: j.errmsg || "no path" };
    const coords = [];
    for (const step of path0.steps || []) coords.push(...parsePolylineGcj(step.polyline));
    return {
      ok: coords.length >= 2,
      coords,
      distance_m: Number(path0.distance) || 0,
      duration_s: Number(path0.duration) || 0,
      info: j.errmsg,
    };
  }
  if (j.status !== "1" || !j.route?.paths?.[0]) {
    return { ok: false, info: j.info || j.status };
  }
  const path0 = j.route.paths[0];
  const coords = [];
  for (const step of path0.steps || []) coords.push(...parsePolylineGcj(step.polyline));
  return {
    ok: coords.length >= 2,
    coords,
    distance_m: Number(path0.distance) || 0,
    duration_s: Number(path0.duration) || 0,
    info: j.info,
  };
}

/**
 * @param {{ from: number[], via?: number[][], to: number[], profile?: string }} opts 均为 WGS-84
 * @returns {{ coords: number[][], distance_m: number, duration_s: number }}
 */
export async function amapRoute(opts, serviceKey) {
  const profile = normalizeRouteProfile(opts.profile);
  const origin = fmtGcj(opts.from);
  const dest = fmtGcj(opts.to);
  const via =
    profile === "driving"
      ? (opts.via || [])
          .slice(0, 16)
          .map((c) => fmtGcj(c))
          .join(";")
      : "";
  const url = directionUrl(profile, origin, dest, serviceKey, via || null);
  const r = await fetch(url);
  const j = await r.json();
  const parsed = parseDirection(profile, j);
  if (!parsed.ok) {
    throw new Error(`高德路径失败: ${parsed.info || "unknown"}`);
  }
  return {
    coords: parsed.coords,
    distance_m: parsed.distance_m,
    duration_s: parsed.duration_s,
  };
}

export async function amapGeocode(address, serviceKey) {
  const u = `https://restapi.amap.com/v3/geocode/geo?address=${encodeURIComponent(address)}&key=${encodeURIComponent(serviceKey)}`;
  const r = await fetch(u);
  const j = await r.json();
  if (j.status !== "1" || !j.geocodes?.[0]?.location) {
    throw new Error(`高德地理编码失败: ${address} (${j.info || j.status})`);
  }
  const [lng, lat] = j.geocodes[0].location.split(",").map(Number);
  return gcj02ToWgs84([lng, lat]);
}
