// Cloud-free true-colour scenes for one square area, one image per date, all on the same Web-Mercator grid.
// Sentinel-2 L2A (Element84 Earth Search, 10 m, 2017+) and Landsat 4/5/7/8/9 C2 L2 (Microsoft Planetary
// Computer, 30 m, 1982+). Both are public and need no account.
import { fromUrl } from "geotiff";
import proj4 from "proj4";
import sharp from "sharp";
import * as turf from "@turf/turf";

const E84 = "https://earth-search.aws.element84.com/v1/search";
const PC = "https://planetarycomputer.microsoft.com/api/stac/v1/search";
const PC_TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2";
const R = 6378137;

const toMerc = ([lng, lat]) => [(lng * Math.PI * R) / 180, R * Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360))];
const toLngLat = ([x, y]) => [(x / R) * (180 / Math.PI), (2 * Math.atan(Math.exp(y / R)) - Math.PI / 2) * (180 / Math.PI)];

async function postJson(url, body) {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal: AbortSignal.timeout(60_000) });
      if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
      return await r.json();
    } catch (e) {
      if (i >= 2) throw new Error(`STAC search ${url} failed: ${e.message}`);
      await new Promise((res) => setTimeout(res, 1000 * 2 ** i));
    }
  }
}

/** "2019" | "2019-06" | "2019-01-01/2019-12-31" → STAC datetime interval. */
export function interval(date) {
  const s = String(date);
  if (s.includes("/")) {
    const [a, b] = s.split("/");
    return `${a.length === 10 ? `${a}T00:00:00Z` : a}/${b.length === 10 ? `${b}T23:59:59Z` : b}`;
  }
  if (/^\d{4}$/.test(s)) return `${s}-01-01T00:00:00Z/${s}-12-31T23:59:59Z`;
  if (/^\d{4}-\d{2}$/.test(s)) {
    const [y, m] = s.split("-").map(Number);
    const last = new Date(Date.UTC(y, m, 0)).getUTCDate();
    return `${s}-01T00:00:00Z/${s}-${String(last).padStart(2, "0")}T23:59:59Z`;
  }
  throw new Error(`satellite: cannot read date "${s}" (use 2019, 2019-06 or 2019-01-01/2019-12-31)`);
}

function landsatPlatforms(start, end) {
  // Landsat 7 after 31 May 2003 has SLC-off stripes; only use it when nothing else flew (gaps are then filled).
  const y0 = Number(start.slice(0, 4)), y1 = Number(end.slice(0, 4));
  const p = new Set();
  if (y0 <= 1993) p.add("landsat-4");
  if (y0 <= 2011 && y1 >= 1984) p.add("landsat-5");
  if (start < "2003-06-01") p.add("landsat-7");
  if (y1 >= 2013) { p.add("landsat-8"); p.add("landsat-9"); }
  if (!p.size || (y0 === 2012 && y1 === 2012)) p.add("landsat-7");
  return [...p];
}

async function search(source, aoi, date, maxCloud) {
  const datetime = interval(date);
  const base = { bbox: aoi, datetime, limit: 100, query: { "eo:cloud_cover": { lt: maxCloud } } };
  if (source === "sentinel-2") {
    const items = [];
    for (const collection of ["sentinel-2-c1-l2a", "sentinel-2-l2a"]) {
      const r = await postJson(E84, { ...base, collections: [collection] });
      items.push(...r.features.filter((f) => f.assets.visual).map((f) => ({ ...f, kind: "s2" })));
      if (items.length) break;
    }
    return items;
  }
  const [start, end] = datetime.split("/");
  const platforms = landsatPlatforms(start, end);
  const query = (p) => postJson(PC, { ...base, collections: ["landsat-c2-l2"], query: { ...base.query, platform: { in: p } } });
  let r = await query(platforms);
  // Some regions have no Landsat 5 at all in the 2000s (no ground station); Landsat 7 is then the only source.
  if (!r.features.length && !platforms.includes("landsat-7") && end >= "1999-04-15" && start <= "2022-04-06") r = await query(["landsat-7"]);
  return r.features.map((f) => ({ ...f, kind: "landsat" }));
}

/** Same-day acquisitions that together cover the area, best (most covered, least cloudy) first. */
function candidates(items, aoiPoly) {
  const groups = new Map();
  for (const it of items) {
    const key = `${it.properties.datetime.slice(0, 10)} ${it.properties.platform}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(it);
  }
  const area = turf.area(aoiPoly);
  return [...groups.values()]
    .map((g) => {
      const share = g
        .map((it) => {
          const inter = turf.intersect(turf.featureCollection([turf.feature(it.geometry), aoiPoly]));
          return { it, cov: inter ? turf.area(inter) / area : 0 };
        })
        .filter((x) => x.cov > 0.005)
        .sort((a, b) => b.cov - a.cov);
      if (!share.length) return null;
      // One tile that covers everything is used alone: stitching an overlapping neighbour leaves a seam.
      const touching = share[0].cov > 0.999 ? [share[0].it] : share.map((x) => x.it);
      const union = touching.length === 1 ? touching[0] : turf.union(turf.featureCollection(touching.map((it) => turf.feature(it.geometry))));
      const inter = turf.intersect(turf.featureCollection([turf.feature(union.geometry), aoiPoly]));
      const coverage = inter ? turf.area(inter) / area : 0;
      const cloud = Math.max(...touching.map((it) => it.properties["eo:cloud_cover"] ?? 100));
      return { items: touching, coverage, cloud, date: touching[0].properties.datetime.slice(0, 10), platform: touching[0].properties.platform };
    })
    .filter(Boolean)
    .sort((a, b) => (b.coverage > 0.995) - (a.coverage > 0.995) || a.cloud - b.cloud || b.coverage - a.coverage);
}

const epsgDefs = new Map();
function projFor(epsg) {
  if (!epsgDefs.has(epsg)) {
    const m = String(epsg).match(/^32([67])(\d\d)$/);
    if (!m) throw new Error(`satellite: unsupported CRS EPSG:${epsg} (only UTM WGS84 is handled)`);
    epsgDefs.set(epsg, proj4("EPSG:4326", `+proj=utm +zone=${Number(m[2])}${m[1] === "7" ? " +south" : ""} +datum=WGS84 +units=m +no_defs`));
  }
  return epsgDefs.get(epsg);
}

/**
 * Landsat 7 after 31 May 2003 (SLC-off) misses ~16 % of every pass in stripes. Fill them from the nearest
 * clear Landsat 7 passes of the same window, matched per band on the pixels both have, separately for dark
 * (water) and bright (land) pixels so bright sand does not lift the sea.
 */
async function fillScanGaps(best, cands, grid, token, log) {
  const { rgb, filled } = best.comp;
  const t0 = Date.parse(best.c.date);
  const donors = cands
    .filter((c) => c !== best.c && c.platform === "landsat-7" && c.cloud <= 10)
    .sort((a, b) => Math.abs(Date.parse(a.date) - t0) - Math.abs(Date.parse(b.date) - t0));
  const luma = (a, k) => (a[k * 3] + a[k * 3 + 1] + a[k * 3 + 2]) / 3;
  const items = [...best.c.items];
  for (const donor of donors) {
    if (best.comp.coverage >= 0.999) break;
    const d = await composite(donor, grid, token);
    if (d.cloudy > 0.03) continue;
    const fit = (bright) => {
      const n = [0, 0, 0], sa = [0, 0, 0], sb = [0, 0, 0], sa2 = [0, 0, 0], sb2 = [0, 0, 0];
      for (let k = 0; k < filled.length; k += 3) {
        if (!filled[k] || !d.filled[k] || luma(d.rgb, k) >= 0.06 !== bright) continue;
        for (let ch = 0; ch < 3; ch++) {
          const a = rgb[k * 3 + ch], b = d.rgb[k * 3 + ch];
          n[ch]++; sa[ch] += a; sb[ch] += b; sa2[ch] += a * a; sb2[ch] += b * b;
        }
      }
      if (n[0] < 50) return null;
      return [0, 1, 2].map((ch) => {
        const ma = sa[ch] / n[ch], mb = sb[ch] / n[ch];
        const gain = Math.sqrt(Math.max(1e-8, sa2[ch] / n[ch] - ma * ma)) / Math.sqrt(Math.max(1e-8, sb2[ch] / n[ch] - mb * mb));
        return (v) => ma + (v - mb) * gain;
      });
    };
    const dark = fit(false), bright = fit(true);
    if (!dark && !bright) continue;
    let added = 0;
    for (let k = 0; k < filled.length; k++) {
      if (filled[k] || !d.filled[k]) continue;
      const m = (luma(d.rgb, k) >= 0.06 ? bright : dark) ?? dark ?? bright;
      for (let ch = 0; ch < 3; ch++) rgb[k * 3 + ch] = m[ch](d.rgb[k * 3 + ch]);
      filled[k] = 1;
      added++;
    }
    if (!added) continue;
    items.push(...donor.items);
    best.comp.coverage = filled.reduce((a, b) => a + b, 0) / filled.length;
    log(`scan gaps filled from ${donor.date} → coverage ${(best.comp.coverage * 100).toFixed(2)}%`);
  }
  best.c = { ...best.c, items };
}

/**
 * Read the part of one item covering the output grid. Returns a sampler (x, y in output pixels) → [r, g, b]
 * in reflectance-ish units, or null where the item has no data.
 */
async function openItem(item, grid, token) {
  const hrefs = item.kind === "s2" ? [item.assets.visual.href] : ["red", "green", "blue"].map((b) => `${item.assets[b].href}?${token}`);
  const images = await Promise.all(hrefs.map(async (h) => (await fromUrl(h)).getImage()));
  const img = images[0];
  const epsg = img.geoKeys.ProjectedCSTypeGeoKey;
  const proj = projFor(epsg);
  const [ox, oy] = img.getOrigin();
  const [rx, ry] = img.getResolution();
  const W = img.getWidth(), H = img.getHeight();
  // Source position of every 16th output pixel; everything in between is interpolated.
  const step = 16;
  const gw = Math.ceil(grid.w / step) + 1, gh = Math.ceil(grid.h / step) + 1;
  const sx = new Float64Array(gw * gh), sy = new Float64Array(gw * gh);
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (let j = 0; j < gh; j++) {
    for (let i = 0; i < gw; i++) {
      const mx = grid.mx0 + ((i * step) / grid.w) * (grid.mx1 - grid.mx0);
      const my = grid.my1 - ((j * step) / grid.h) * (grid.my1 - grid.my0);
      const [ux, uy] = proj.forward(toLngLat([mx, my]));
      const px = (ux - ox) / rx, py = (uy - oy) / ry;
      sx[j * gw + i] = px; sy[j * gw + i] = py;
      x0 = Math.min(x0, px); x1 = Math.max(x1, px); y0 = Math.min(y0, py); y1 = Math.max(y1, py);
    }
  }
  const win = [Math.max(0, Math.floor(x0) - 2), Math.max(0, Math.floor(y0) - 2), Math.min(W, Math.ceil(x1) + 2), Math.min(H, Math.ceil(y1) + 2)];
  if (win[2] <= win[0] || win[3] <= win[1]) return null;
  const ww = win[2] - win[0], wh = win[3] - win[1];
  let bands;
  if (item.kind === "s2") {
    const r = await img.readRasters({ window: win });
    bands = [r[0], r[1], r[2]];
  } else {
    bands = await Promise.all(images.map(async (im) => (await im.readRasters({ window: win }))[0]));
  }
  // Landsat C2 L2 surface reflectance = DN × 0.0000275 − 0.2; Sentinel-2 TCI is already 8-bit display RGB.
  const scale = item.kind === "s2" ? (v) => v / 255 : (v) => v * 0.0000275 - 0.2;
  const at = (c, x, y) => bands[c][y * ww + x];
  return (x, y) => {
    const gi = x / step, gj = y / step;
    const i = Math.min(gw - 2, Math.floor(gi)), j = Math.min(gh - 2, Math.floor(gj));
    const fx = gi - i, fy = gj - j;
    const lerp = (a) => (a[j * gw + i] * (1 - fx) + a[j * gw + i + 1] * fx) * (1 - fy) + (a[(j + 1) * gw + i] * (1 - fx) + a[(j + 1) * gw + i + 1] * fx) * fy;
    const px = lerp(sx) - win[0] - 0.5, py = lerp(sy) - win[1] - 0.5;
    const ix = Math.floor(px), iy = Math.floor(py);
    if (ix < 0 || iy < 0 || ix + 1 >= ww || iy + 1 >= wh) return null;
    const tx = px - ix, ty = py - iy;
    const out = [0, 0, 0];
    for (let c = 0; c < 3; c++) {
      const a = at(c, ix, iy), b = at(c, ix + 1, iy), d = at(c, ix, iy + 1), e = at(c, ix + 1, iy + 1);
      if (!a || !b || !d || !e) return null;
      out[c] = scale((a * (1 - tx) + b * tx) * (1 - ty) + (d * (1 - tx) + e * tx) * ty);
    }
    return out;
  };
}

/** Composite one acquisition onto the grid. Returns float RGB, a filled mask and an in-area cloud estimate. */
async function composite(cand, grid, token) {
  const n = grid.w * grid.h;
  const rgb = new Float32Array(n * 3);
  const filled = new Uint8Array(n);
  for (const it of cand.items) {
    const sample = await openItem(it, grid, token);
    if (!sample) continue;
    for (let y = 0, k = 0; y < grid.h; y++) {
      for (let x = 0; x < grid.w; x++, k++) {
        if (filled[k]) continue;
        const v = sample(x, y);
        if (!v) continue;
        rgb[k * 3] = v[0]; rgb[k * 3 + 1] = v[1]; rgb[k * 3 + 2] = v[2];
        filled[k] = 1;
      }
    }
  }
  let have = 0, white = 0;
  const bright = cand.items[0].kind === "s2" ? 0.78 : 0.3;
  for (let k = 0; k < n; k++) {
    if (!filled[k]) continue;
    have++;
    const r = rgb[k * 3], g = rgb[k * 3 + 1], b = rgb[k * 3 + 2];
    if (Math.min(r, g, b) > bright && Math.max(r, g, b) - Math.min(r, g, b) < 0.08 * Math.max(r, g, b) + 0.02) white++;
  }
  return { rgb, filled, coverage: have / n, cloudy: have ? white / have : 1 };
}

/**
 * Per-frame stretch: each channel's own dark point (removes haze and its blue cast), one shared white point
 * (keeps the colour balance). Dates and sensors differ in haze, so a shared stretch would fake change.
 */
function levels(rgb, filled) {
  const ch = [[], [], []];
  for (let k = 0; k < filled.length; k += 7) if (filled[k]) for (let c = 0; c < 3; c++) ch[c].push(rgb[k * 3 + c]);
  for (const v of ch) v.sort((a, b) => a - b);
  const q = (v, p) => v[Math.floor(v.length * p)] ?? 0;
  const lo = ch.map((v) => q(v, 0.005));
  const hi = Math.max(...ch.map((v, c) => q(v, 0.995) - lo[c]));
  return { lo, hi };
}

async function writeJpeg(path, rgb, filled, grid, lv, gamma, bg) {
  const out = Buffer.alloc(grid.w * grid.h * 3);
  for (let k = 0; k < filled.length; k++) {
    for (let c = 0; c < 3; c++) {
      const v = filled[k] ? Math.min(1, Math.max(0, (rgb[k * 3 + c] - lv.lo[c]) / lv.hi)) ** gamma : bg[c] / 255;
      out[k * 3 + c] = Math.round(v * 255);
    }
  }
  await sharp(out, { raw: { width: grid.w, height: grid.h, channels: 3 } }).jpeg({ quality: 90, mozjpeg: true }).toFile(path);
}

/**
 * @param {{center:[number,number], sizeKm:number, frames:{label:string,date:string,source?:string}[],
 *   source?:string, maxCloud?:number, maxPx?:number, gamma?:number}} cfg
 */
export async function prepareSatellite(cfg, outDir, log = console.log) {
  const half = (cfg.sizeKm * 1000) / 2 / Math.cos((cfg.center[1] * Math.PI) / 180);
  const [cx, cy] = toMerc(cfg.center);
  const [w, s] = toLngLat([cx - half, cy - half]);
  const [e, n] = toLngLat([cx + half, cy + half]);
  const aoi = [w, s, e, n];
  const aoiPoly = turf.bboxPolygon(aoi);
  const sources = cfg.frames.map((f) => {
    const src = f.source ?? cfg.source ?? "auto";
    if (src !== "auto") return src;
    return Number(interval(f.date).slice(0, 4)) >= 2017 ? "sentinel-2" : "landsat";
  });
  // Finest native resolution in the set × 2, capped; every frame shares this grid.
  const res = Math.min(...sources.map((s2) => (s2 === "sentinel-2" ? 10 : 30)));
  const px = Math.min(cfg.maxPx ?? 3072, Math.max(1600, Math.round(((cfg.sizeKm * 1000) / res) * 2)));
  const grid = { w: px, h: px, mx0: cx - half, mx1: cx + half, my0: cy - half, my1: cy + half };
  let token = "";
  if (sources.includes("landsat")) token = (await (await fetch(PC_TOKEN)).json()).token;
  // Gaps without imagery: dark, like the imagery around them (overlay text stays light on dark).
  const bg = "#0b1622".match(/\w\w/g).map((h) => parseInt(h, 16));

  const frames = [];
  for (const [i, f] of cfg.frames.entries()) {
    const src = sources[i];
    const items = await search(src, aoi, f.date, cfg.maxCloud ?? 20);
    let cands = candidates(items, aoiPoly);
    if (f.item) cands = cands.filter((c) => c.items.some((it) => it.id === f.item));
    if (!cands.length) {
      throw new Error(`satellite "${f.label}": no ${src} scene over the area in ${f.date} with cloud < ${cfg.maxCloud ?? 20}%. ` +
        `Widen the date (whole year), raise maxCloud, or use source "landsat" for years before 2017.`);
    }
    // Scene cloud cover is for the whole 100 km tile; check the area itself and try the next date if cloudy.
    let best = null;
    for (const c of cands.slice(0, 5)) {
      const comp = await composite(c, grid, token);
      log(`  ${f.label}: ${c.platform} ${c.date} (${c.items.length} tile${c.items.length > 1 ? "s" : ""}) coverage ${(comp.coverage * 100).toFixed(1)}%, cloud-like ${(comp.cloudy * 100).toFixed(1)}%`);
      const score = (x) => (x.coverage >= 0.9995 && x.cloudy < 0.03 ? 1 : 0) + x.coverage - x.cloudy * 2;
      if (!best || score(comp) > score(best.comp)) best = { c, comp };
      if (comp.coverage > 0.995 && comp.cloudy < 0.01) break;
    }
    if (best.c.platform === "landsat-7" && best.comp.coverage < 0.98) await fillScanGaps(best, cands, grid, token, (m) => log(`  ${f.label}: ${m}`));
    if (best.comp.coverage < 0.98) log(`  ! ${f.label}: only ${(best.comp.coverage * 100).toFixed(0)}% of the area has data; the rest is filled with the background colour.`);
    if (best.comp.cloudy > 0.03) log(`  ! ${f.label}: about ${(best.comp.cloudy * 100).toFixed(0)}% looks like cloud; try another date range or "item".`);
    await writeJpeg(`${outDir}/${i}.jpg`, best.comp.rgb, best.comp.filled, grid, levels(best.comp.rgb, best.comp.filled), cfg.gamma ?? 0.9, bg);
    frames.push({
      label: f.label, file: `${i}.jpg`, date: best.c.date, platform: best.c.platform, kind: best.c.items[0].kind,
      items: best.c.items.map((it) => it.id), resolutionM: best.c.items[0].kind === "s2" ? 10 : 30,
      coverage: best.comp.coverage, cloudy: best.comp.cloudy,
    });
  }
  return { bbox: aoi, size: px, frames };
}
