/**
 * 天地图高清卫星瓦片（img_w，EPSG:3857）。仅取数阶段调用。
 * Key：作品 credentials.json 的 tiandituTk，或环境变量 TIANDITU_TK（tianditu.gov.cn 免费申请）。
 *
 * 分工：天地图瓦片坐标（CGCS2000）与 OSM / 公开 DEM / Natural Earth 的 WGS-84 在瓦片精度内天然对齐，
 * 国内城市与地标细节远好于 EOX Sentinel-2 2016（约 10 米），且影像年份新得多；海外出口可能被 418
 * 拦截或无高清覆盖——调用方按瓦片逐个回退 EOX，连续失败即熔断，整段改走 EOX。
 */
import { readFile } from "node:fs/promises";
import { join } from "node:path";

/** Machine-wide key store: works regardless of where the work dir or the skill lives. */
const machineCredentials = () => {
  const cache = (process.env.GEO_VIZ_CACHE || "").trim() || join(process.env.HOME || process.env.USERPROFILE || "", ".cache", "geo-viz");
  return join(cache, "credentials.json");
};

export async function loadTiandituTk(root) {
  const env = (process.env.TIANDITU_TK || "").trim();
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
      const k = String(j.tiandituTk || "").trim();
      if (k && !k.includes("你的") && k.length > 8) return k;
    } catch {
      /* skip */
    }
  }
  return "";
}

/** img_w DataServer tile endpoint; sub domains t0–t7 spread the load. */
export const tiandituUrl = (tk, z, x, y, sub = 0) =>
  `https://t${sub}.tianditu.gov.cn/DataServer?T=img_w&x=${x}&y=${y}&l=${z}&tk=${tk}`;

/** A tianditu error comes back as XML/text with a 200-ish status; real tiles start with the JPEG magic. */
export const looksLikeJpeg = (buf) => buf && buf.length > 200 && buf[0] === 0xff && buf[1] === 0xd8;

/** Rough land/sea extent of China incl. the South China Sea — tiles inside it are the ones tianditu
 * actually serves in high resolution; elsewhere the fallback almost always wins anyway. */
export const inChinaExtent = ([lng, lat]) => lng >= 73 && lng <= 135.5 && lat >= 2.5 && lat <= 54;
