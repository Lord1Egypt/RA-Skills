#!/usr/bin/env node
// Prepare every asset the scenes need into public/geo/ (and the MapLibre worker into public/vendor/).
// After this script succeeds, rendering needs no network.
//   node scripts/fetch-data.mjs            # all scenes
//   node scripts/fetch-data.mjs route      # only some sections (see SECTIONS below); "film" fetches what film.json uses
//   ("blender" needs "flyover" first; flyover, blender, space and layers download hundreds to thousands of tiles, so fetch them only when used.)
import { copyFile, mkdir, readFile, rm, stat, writeFile } from "node:fs/promises";
import { homedir } from "node:os";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import * as turf from "@turf/turf";
import { gunzipSync } from "node:zlib";
import { PbfReader } from "pbf";
import { VectorTile } from "@mapbox/vector-tile";
import { toWgs84 } from "./lib/china-coords.mjs";
import { amapRoute, loadAmapWebServiceKey, normalizeRouteProfile } from "./lib/amap-webservice.mjs";
import { inChinaExtent, loadTiandituTk, looksLikeJpeg, tiandituUrl } from "./lib/imagery.mjs";
import { zhName } from "./lib/zh-names.mjs";
import { resolveTheme } from "./lib/theme.mjs";
import { bboxOf, fitZoom, growBBox, planRoute, planTerrain, project, tilesForBBox, unionBBox, unproject } from "./lib/plan.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const PUB = join(ROOT, "public");
const GEO = join(PUB, "geo");
/** Machine cache at $HOME/.cache/geo-viz (override with GEO_VIZ_CACHE). */
const SHARED = (process.env.GEO_VIZ_CACHE || "").trim() || join(homedir(), ".cache", "geo-viz");
let cacheHits = 0, cacheStores = 0;
const cfg = JSON.parse(await readFile(join(ROOT, "scenes.config.json"), "utf8"));
/** Tianditu tk (empty = no key): high-res China imagery, per-tile EOX fallback. */
const TDTK = await loadTiandituTk(ROOT);
const THEME = resolveTheme(cfg.theme);
/** Vector basemap when route/city give no styleUrl: OpenFreeMap's dark or light style, matching the palette. */
const BASEMAP_STYLE = `https://tiles.openfreemap.org/styles/${THEME.light ? "positron" : "dark"}`;
const LOCALE = cfg.locale ?? "zh-CN";
const ZH = LOCALE.toLowerCase().startsWith("zh");
/** OSM name tag in the film language, e.g. name:zh, name:en. */
const NAME_TAG = `name:${LOCALE.split("-")[0].toLowerCase()}`;
const SECTIONS = ["choropleth", "globe", "bubble", "flow", "river", "china", "chinadata", "route", "city", "terrain", "flyover", "landmark", "blender", "satellite", "density", "space", "track", "cityplan", "rings", "network", "dashboard", "earth", "layers"];
const only = new Set(process.argv.slice(2).map((s) => s.toLowerCase()));
if (only.delete("film")) {
  // Every section the shots of film.json need, read from scene-list.json.
  const { filmTimeline, resolveScenes } = await import("./lib/film.mjs");
  const sceneList = resolveScenes(JSON.parse(await readFile(join(ROOT, "src/scene-list.json"), "utf8")), cfg);
  const film = filmTimeline(JSON.parse(await readFile(join(ROOT, "film.json"), "utf8")), sceneList);
  for (const { shot } of film.shots) {
    if (shot.card?.visual === "globe") only.add("earth");
    else if (!shot.card) for (const d of sceneList.find((s) => s.id === shot.scene).data) only.add(d);
  }
  console.log(`film.json needs: ${[...only].join(" ") || "nothing"}`);
  if (only.size === 0) process.exit(0);
}
const unknown = [...only].filter((s) => !SECTIONS.includes(s));
if (unknown.length) throw new Error(`Unknown section ${unknown.join(", ")}. Use film or any of: ${SECTIONS.join(" ")}`);
const want = (s) => only.size === 0 || only.has(s);
/** Config coordinates may come from Chinese web maps; everything downstream is WGS-84. */
const wgs = (coord, crs) => toWgs84(coord, crs ?? cfg.crs ?? "wgs84");

const UA = "remotion-geo-starter/1.0 (geo-viz skill; one-off offline preparation)";
const CONCURRENCY = 4;
const MAX_TILES_PER_SOURCE = 3000;
const manifest = await readJson(join(GEO, "manifest.json"), { assets: [] });

async function readJson(p, fallback) {
  try { return JSON.parse(await readFile(p, "utf8")); } catch { return fallback; }
}
async function exists(p) {
  try { return (await stat(p)).size > 0; } catch { return false; }
}
async function save(p, data) {
  await mkdir(dirname(p), { recursive: true });
  await writeFile(p, typeof data === "string" || data instanceof Uint8Array ? data : JSON.stringify(data));
}
/** Twin path under the machine cache for anything under GEO. */
function sharedOf(geoPath) {
  const rel = relative(GEO, geoPath);
  if (!rel || rel.startsWith("..")) return null;
  return join(SHARED, rel);
}
/** Work copy first; else restore from machine cache into the work geo/. Existing work copies also backfill the machine cache. */
async function restoreFromCache(geoPath) {
  if (await exists(geoPath)) {
    const shared = sharedOf(geoPath);
    if (shared && !(await exists(shared))) {
      await mkdir(dirname(shared), { recursive: true });
      await copyFile(geoPath, shared);
      cacheStores++;
    }
    if (shared && (await exists(geoPath + ".src")) && !(await exists(shared + ".src"))) {
      await mkdir(dirname(shared), { recursive: true });
      await copyFile(geoPath + ".src", shared + ".src");
    }
    return true;
  }
  const shared = sharedOf(geoPath);
  if (!shared || !(await exists(shared))) return false;
  await mkdir(dirname(geoPath), { recursive: true });
  await copyFile(shared, geoPath);
  if (await exists(shared + ".src")) await copyFile(shared + ".src", geoPath + ".src");
  cacheHits++;
  return true;
}
/** Write into the work geo/ and mirror into the machine cache. */
async function saveCached(geoPath, data) {
  await save(geoPath, data);
  const shared = sharedOf(geoPath);
  if (!shared) return;
  await mkdir(dirname(shared), { recursive: true });
  await copyFile(geoPath, shared);
  cacheStores++;
}
/** Imagery tiles record their source beside the work tile and in the machine cache so copied works and re-runs retain source counts. */
async function saveSource(geoPath, src) {
  await writeFile(geoPath + ".src", src);
  const shared = sharedOf(geoPath);
  if (!shared) return;
  await mkdir(dirname(shared), { recursive: true });
  await writeFile(shared + ".src", src);
}
async function readSource(geoPath) {
  try { return (await readFile(geoPath + ".src", "utf8")).trim(); } catch {}
  const shared = sharedOf(geoPath);
  if (!shared) return null;
  try { return (await readFile(shared + ".src", "utf8")).trim(); } catch { return null; }
}
async function get(url, { retries = 3, timeoutMs = 60_000 } = {}) {
  for (let i = 0; ; i++) {
    try {
      // Without a timeout a stalled connection hangs forever and never reaches the retry.
      const r = await fetch(url, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(timeoutMs) });
      if (r.status === 404 || r.status === 204) return null;
      if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
      return new Uint8Array(await r.arrayBuffer());
    } catch (e) {
      if (i >= retries) throw new Error(`GET ${url} failed: ${e.message}`);
      await new Promise((res) => setTimeout(res, 800 * 2 ** i));
    }
  }
}
const getJson = async (url) => JSON.parse(new TextDecoder().decode(await get(url)));
function record(asset) {
  manifest.assets = manifest.assets.filter((a) => a.id !== asset.id);
  manifest.assets.push({ retrieved: new Date().toISOString().slice(0, 10), ...asset });
}

console.log(`machine cache: ${SHARED}`);

async function downloadTiles(label, template, tiles, dir, ext, max = MAX_TILES_PER_SOURCE) {
  if (tiles.length > max) {
    throw new Error(`${label}: ${tiles.length} tiles exceeds ${max}. Shrink the area/zoom or use a regional PMTiles extract.`);
  }
  let done = 0, missing = 0, i = 0;
  const worker = async () => {
    while (i < tiles.length) {
      const t = tiles[i++];
      const out = join(dir, `${t.z}/${t.x}/${t.y}.${ext}`);
      if (!(await restoreFromCache(out))) {
        const buf = await get(template.replace("{z}", t.z).replace("{x}", t.x).replace("{y}", t.y));
        if (buf) await saveCached(out, buf); else missing++;
      }
      done++;
    }
  };
  await Promise.all(Array.from({ length: CONCURRENCY }, worker));
  console.log(`  ${label}: ${done} tiles (${missing} empty/absent)`);
}

const EOX_TEMPLATE = "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg";

/**
 * Satellite imagery selection: with a tianditu `tk` every tile without cached tianditu tries img_w first
 * (sharper and far more recent over China, CGCS2000 aligns with WGS-84 data at tile precision) and falls
 * back to EOX Sentinel-2 2016 per tile. With a tk, cached tianditu is reused and cached EOX is only a
 * fallback after the tianditu attempt; without a tk only EOX cache is reused. Cached tiles without a
 * source marker are fetched again. A run of consecutive failures (invalid key, overseas 418 block) trips
 * a breaker and the rest go straight to EOX. Returns source counts for the manifest and mixed-source warning.
 */
async function downloadImagery(label, tiles, dir, max = MAX_TILES_PER_SOURCE) {
  if (tiles.length > max) {
    throw new Error(`${label}: ${tiles.length} tiles exceeds ${max}. Shrink the area/zoom or use a regional PMTiles extract.`);
  }
  let done = 0, missing = 0, td = 0, eox = 0, fails = 0, breaker = false, i = 0;
  const worker = async () => {
    while (i < tiles.length) {
      const t = tiles[i++];
      const out = join(dir, `${t.z}/${t.x}/${t.y}.jpg`);
      if (!(await exists(out))) await rm(out + ".src", { force: true });
      const cachedSrc = (await readSource(out)) || "unknown";
      // Cache follows the selected baseline: with a tk, cached EOX is only a fallback after the tianditu
      // attempt; without a tk, cached tianditu is not used.
      const directSrc = TDTK ? "tianditu" : "eox";
      if (cachedSrc === directSrc && (await restoreFromCache(out))) {
        if (!(await exists(out + ".src"))) await saveSource(out, cachedSrc);
        if (cachedSrc === "tianditu") td++;
        else eox++;
        done++;
        continue;
      }
      if (!TDTK && cachedSrc === "tianditu") {
        await rm(out, { force: true });
        await rm(out + ".src", { force: true });
      }

      let buf = null;
      let fetchedSrc = null;
      let usedCachedEox = false;
      if (TDTK && !breaker) {
        try {
          const cand = await get(tiandituUrl(TDTK, t.z, t.x, t.y, (t.x + t.y) % 8), { retries: 1, timeoutMs: 20_000 });
          if (looksLikeJpeg(cand)) {
            buf = cand;
            fetchedSrc = "tianditu";
            td++;
            fails = 0;
          } else fails++;
        } catch {
          fails++;
        }
        if (fails >= 8) {
          breaker = true;
          console.log("  tianditu unreachable or blocked (bad tk / overseas 418) — rest falls back to EOX");
        }
      }
      if (!buf && TDTK && cachedSrc === "eox" && (await restoreFromCache(out))) {
        usedCachedEox = true;
        eox++;
        if (!(await exists(out + ".src"))) await saveSource(out, "eox");
      } else if (!buf) {
        try {
          buf = await get(EOX_TEMPLATE.replace("{z}", t.z).replace("{x}", t.x).replace("{y}", t.y));
          if (buf) {
            eox++;
            fetchedSrc = "eox";
          }
        } catch {
          buf = null;
        }
      }
      if (buf) {
        await saveCached(out, buf);
        if (fetchedSrc) await saveSource(out, fetchedSrc);
      } else if (!usedCachedEox) {
        missing++;
      }
      done++;
    }
  };
  await Promise.all(Array.from({ length: CONCURRENCY }, worker));
  console.log(`  ${label}: ${done} tiles (tianditu ${td}, eox ${eox}, empty/absent ${missing})`);
  if (td > 0 && eox > 0) {
    console.log("  WARNING: mixed tianditu/EOX imagery can show patchwork seams; inspect representative stills. If seams are visible, rerun without tiandituTk, lower the maximum imagery zoom, or change the framing.");
  }
  return { tianditu: td, eox };
}

/** Manifest entries matching what downloadImagery actually fetched (mixed sources possible). */
function recordImagery(part, zoom, stats) {
  if (stats.eox > 0) {
    record({
      id: `imagery-eox-s2cloudless-2016-${part}`, file: "geo/imagery/tiles/", source: EOX_TEMPLATE,
      versionOrDate: "Sentinel-2 cloudless 2016", license: "CC BY 4.0 (2016 vintage only; 2018+ layers are CC BY-NC-SA)",
      attribution: "Sentinel-2 cloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)", crs: "EPSG:3857 tiles", zoom,
      note: "Fair use of the free endpoint: small, one-off downloads only.",
    });
  }
  if (stats.tianditu > 0) {
    record({
      id: `imagery-tianditu-${part}`, file: "geo/imagery/tiles/", source: "https://t{0-7}.tianditu.gov.cn/DataServer?T=img_w",
      versionOrDate: new Date().toISOString().slice(0, 10), license: "天地图服务条款（须署名；商用前核对当前条款）",
      attribution: "影像来源：天地图", crs: "EPSG:3857 tiles (CGCS2000, aligns with WGS-84 at tile precision)", zoom,
      note: stats.eox > 0
        ? `High-resolution China imagery; ${stats.tianditu} tiles this run, remainder EOX.`
        : `High-resolution China imagery; ${stats.tianditu} tiles this run.`,
    });
  }
}

/**
 * On-screen imagery credit depends on whether a tianditu tk was actually usable, so it cannot live in the
 * static example attribution. `text` feeds film end credits and is prepended on the map shot.
 */
async function writeImageryCredit(part, stats, { terrain = false } = {}) {
  const sep = ZH ? "：" : ": ";
  const joiner = ZH ? "；" : "; ";
  const parts = [];
  if (stats.tianditu > 0) parts.push(ZH ? "影像来源：天地图" : "Imagery: Tianditu");
  if (stats.eox > 0) {
    const label = ZH ? (stats.tianditu ? "部分影像" : "影像") : stats.tianditu ? "Additional imagery" : "Imagery";
    parts.push(`${label}${sep}Sentinel-2 cloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)`);
  }
  if (terrain) parts.push(ZH ? "地形：Mapterhorn" : "Terrain: Mapterhorn");
  const text = parts.join(joiner);
  await save(join(GEO, `${part}/credit.json`), { text, tianditu: stats.tianditu, eox: stats.eox });
}

/**
 * Download the OpenMapTiles vector tiles covering `areas` (shared cache in geo/basemap/tiles) and write
 * geo/basemap/<name>.style.json: one local vector source, no label/icon layers, optional extra layers.
 */
async function prepareBasemap({ name, styleUrl, attribution, areas, dropLayer = () => false, extraLayers = [] }) {
  console.log(`Vector basemap for ${name} (OpenFreeMap)`);
  const style = await getJson(styleUrl);
  const vecName = Object.keys(style.sources).find((k) => style.sources[k].type === "vector");
  const tilejson = await getJson(style.sources[vecName].url);
  const maxSourceZoom = tilejson.maxzoom ?? 14;
  const tiles = new Map();
  let z0 = Infinity, z1 = -Infinity;
  for (const a of areas) {
    for (const zRaw of a.zooms) {
      const z = Math.max(0, Math.min(maxSourceZoom, zRaw));
      z0 = Math.min(z0, z); z1 = Math.max(z1, z);
      for (const t of tilesForBBox(a.bbox, z)) tiles.set(`${t.z}/${t.x}/${t.y}`, t);
    }
  }
  await downloadTiles(`openmaptiles (${name})`, tilejson.tiles[0], [...tiles.values()], join(GEO, "basemap/tiles"), "pbf");

  const layers = style.layers.filter(
    (l) => l.type !== "symbol" && (l.source === undefined || l.source === vecName) && !dropLayer(l),
  );
  const needsSprite = layers.some((l) => l.paint?.["fill-pattern"] || l.paint?.["line-pattern"]);
  const local = {
    version: 8,
    name: `${style.name ?? "basemap"} (local, no labels)`,
    sources: { [vecName]: { type: "vector", tiles: ["__LOCAL__/{z}/{x}/{y}.pbf"], minzoom: z0, maxzoom: z1, attribution } },
    layers: [...layers, ...extraLayers],
  };
  if (needsSprite) {
    for (const suffix of [".json", ".png", "@2x.json", "@2x.png"]) {
      const out = join(GEO, `basemap/sprite${suffix}`);
      if (!(await restoreFromCache(out))) {
        const buf = await get(`${style.sprite}${suffix}`);
        if (buf) await saveCached(out, buf);
      }
    }
    local.sprite = "__SPRITE__";
  }
  await save(join(GEO, `basemap/${name}.style.json`), local);
  record({
    id: `basemap-${name}`, file: `geo/basemap/${name}.style.json + geo/basemap/tiles/`, source: `${styleUrl} → ${tilejson.tiles[0]}`,
    versionOrDate: tilejson.tiles[0].match(/\d{8}_\d{6}/)?.[0] ?? "see source", license: "OpenMapTiles schema (BSD/CC-BY); data ODbL",
    attribution, crs: "EPSG:3857 tiles", zoom: [z0, z1], tiles: tiles.size,
    note: "User-initiated small offline download within OpenFreeMap ToS; do not automate bulk downloads.",
  });
  return { vecName };
}

// ---------- MapLibre worker (no CDN at render time) ----------
await mkdir(join(PUB, "vendor"), { recursive: true });
await copyFile(join(ROOT, "node_modules/maplibre-gl/dist/maplibre-gl-worker.mjs"), join(PUB, "vendor/maplibre-gl-worker.mjs"));

// ---------- Natural Earth countries (choropleth + globe) ----------
if (want("choropleth") || want("globe") || want("bubble") || want("flow")) {
  // Processed with cfg.names — film-specific; keep in work geo/ only.
  const out = join(GEO, "vectors/ne_110m_admin_0_countries.geojson");
  if (!(await exists(out))) {
    console.log("Natural Earth 1:110m countries");
    const src = "https://cdn.jsdelivr.net/gh/nvkelso/natural-earth-vector@master/geojson/ne_110m_admin_0_countries.geojson";
    const fc = await getJson(src);
    const keep = ["NAME", "NAME_ZH", "NAME_EN", "ISO_A3", "ADM0_A3", "CONTINENT", "POP_EST", "POP_YEAR"];
    fc.features = fc.features.map((f) => ({
      type: "Feature",
      geometry: f.geometry,
      properties: {
        ...Object.fromEntries(keep.map((k) => [k, f.properties[k] ?? null])),
        NAME_ZH: zhName(f.properties.ADM0_A3, f.properties.NAME_ZH, cfg.names),
        area_km2: turf.area(f) / 1e6,
      },
    }));
    await save(out, fc);
    record({
      id: "ne-countries-110m", file: "geo/vectors/ne_110m_admin_0_countries.geojson", source: src,
      versionOrDate: "Natural Earth master (see POP_YEAR per feature)", license: "Public domain (naturalearthdata.com/about/terms-of-use)",
      attribution: "Natural Earth", crs: "EPSG:4326", resolution: "1:110m",
      processing: "NAME_ZH replaced by short/compliant names (scripts/lib/zh-names.mjs + config names)",
      note: "area_km2 computed with turf.area. Default-view boundaries: not a compliant base map for mainland-China publication (see cartography.md §10).",
    });
  }
}

// ---------- Choropleth from a World Bank indicator (value.wdi), latest value up to value.year ----------
if (want("choropleth") && cfg.choropleth.value.wdi) {
  const { wdi, year } = cfg.choropleth.value;
  if (!year) throw new Error("choropleth.value.year is required with value.wdi");
  console.log(`World Bank ${wdi} ≤ ${year} (choropleth)`);
  const url = `https://api.worldbank.org/v2/country/all/indicator/${wdi}?date=${year - 4}:${year}&format=json&per_page=20000`;
  const [meta, rows] = await getJson(url);
  if (!rows?.length) throw new Error(`World Bank returned no rows for ${wdi} (${JSON.stringify(meta)})`);
  const values = {};
  for (const r of rows) {
    if (r.value === null || !r.countryiso3code) continue;
    const y = Number(r.date);
    if (!values[r.countryiso3code] || values[r.countryiso3code].year < y) values[r.countryiso3code] = { value: r.value, year: y };
  }
  await save(join(GEO, "data/choropleth.json"), { indicator: wdi, indicatorName: rows[0].indicator.value, year, lastUpdated: meta.lastupdated, values });
  record({
    id: "worldbank-choropleth", file: "geo/data/choropleth.json", source: url, versionOrDate: `World Bank WDI, last updated ${meta.lastupdated}`,
    license: "CC BY 4.0 (World Bank Open Data)", attribution: "World Bank, World Development Indicators",
    note: `Latest non-null value per country in ${year - 4}–${year}; countries whose value is older than ${year} are listed in the legend note.`,
  });
}

// ---------- Country label points (bubble + flow): NE 1:50m keeps small economies (SGP, HKG, …) ----------
async function countryPoints() {
  const out = join(GEO, "vectors/country_points.json");
  const cached = await readJson(out, null);
  if (cached) return cached;
  console.log("Natural Earth 1:50m country label points");
  const src = "https://cdn.jsdelivr.net/gh/nvkelso/natural-earth-vector@master/geojson/ne_50m_admin_0_countries.geojson";
  const fc = await getJson(src);
  const points = {};
  for (const f of fc.features) {
    const p = f.properties;
    const iso = [p.ISO_A3_EH, p.ISO_A3, p.ADM0_A3].find((v) => v && v !== "-99");
    if (iso && !points[iso]) points[iso] = { name: p.NAME, name_zh: zhName(iso, p.NAME_ZH, cfg.names), continent: p.CONTINENT, coord: [p.LABEL_X, p.LABEL_Y] };
  }
  await save(out, points);
  record({
    id: "ne-country-points-50m", file: "geo/vectors/country_points.json", source: src,
    versionOrDate: "Natural Earth master", license: "Public domain", attribution: "Natural Earth", crs: "EPSG:4326",
    processing: "LABEL_X/LABEL_Y per country keyed by ISO 3166-1 alpha-3 (ISO_A3_EH → ISO_A3 → ADM0_A3)",
  });
  return points;
}

// ---------- Bubble timeline: one World Bank indicator per country per year ----------
if (want("bubble")) {
  const b = cfg.bubble;
  const points = await countryPoints();
  const [y0, y1] = b.years;
  console.log(`World Bank ${b.indicator} ${y0}–${y1}`);
  const url = `https://api.worldbank.org/v2/country/all/indicator/${b.indicator}?date=${y0}:${y1}&format=json&per_page=20000`;
  const [meta, rows] = await getJson(url);
  if (!rows?.length) throw new Error(`World Bank returned no rows for ${b.indicator} (${JSON.stringify(meta)})`);
  const series = {};
  for (const r of rows) {
    const iso = r.countryiso3code;
    // Aggregates (World, regions, income groups) have no country point and drop out here.
    if (!points[iso] || r.value === null) continue;
    (series[iso] ??= { ...points[iso], values: {} }).values[r.date] = r.value;
  }
  const n = Object.keys(series).length;
  if (n < 20) throw new Error(`Only ${n} countries with data for ${b.indicator}; check the indicator code and years.`);
  await save(join(GEO, "data/bubble.json"), {
    indicator: b.indicator, indicatorName: rows[0].indicator.value, years: [y0, y1], lastUpdated: meta.lastupdated, series,
  });
  console.log(`  ${n} countries`);
  record({
    id: "worldbank-bubble", file: "geo/data/bubble.json", source: url, versionOrDate: `World Bank WDI, last updated ${meta.lastupdated}`,
    license: "CC BY 4.0 (World Bank Open Data)", attribution: "World Bank, World Development Indicators",
    note: "Country aggregates removed by matching ISO3 to Natural Earth; missing years stay missing (no extrapolation).",
  });
}

// ---------- Flow map: inline flows from config; endpoints resolved to WGS-84 ----------
if (want("flow")) {
  const fl = cfg.flow;
  const points = await countryPoints();
  const at = (p) => {
    if (p.coord) return wgs(p.coord, p.crs ?? fl.crs);
    if (p.iso && points[p.iso]) return points[p.iso].coord;
    throw new Error(`flow: "${p.name}" needs "coord" or a valid "iso" (ISO 3166-1 alpha-3)`);
  };
  await save(join(GEO, "data/flow.json"), {
    hub: { ...fl.hub, coord: at(fl.hub) },
    flows: fl.flows.map((f) => ({ ...f, coord: at(f) })),
  });
}

// ---------- River basin: NE rivers (main stem + tributaries), HydroBASINS basin, lakes, borderless land ----------
async function neGeojson(name) {
  const file = join(GEO, `cache/${name}.geojson`);
  if (!(await restoreFromCache(file))) {
    console.log(`Natural Earth ${name}`);
    const buf = await get(`https://cdn.jsdelivr.net/gh/nvkelso/natural-earth-vector@master/geojson/${name}.geojson`);
    await saveCached(file, buf);
  }
  return JSON.parse(await readFile(file, "utf8"));
}

/** Clip polygons to a lon/lat box. bboxClip breaks rings of continent-sized polygons; intersect does not. */
function clipPolygons(fc, box) {
  const frame = turf.bboxPolygon(box);
  const out = [];
  for (const f of fc.features) {
    const b = turf.bbox(f);
    if (b[2] < box[0] || b[0] > box[2] || b[3] < box[1] || b[1] > box[3]) continue;
    const g = b[0] >= box[0] && b[2] <= box[2] && b[1] >= box[1] && b[3] <= box[3] ? f : turf.intersect(turf.featureCollection([f, frame]));
    if (g) out.push({ type: "Feature", properties: {}, geometry: g.geometry });
  }
  return turf.featureCollection(out);
}

/** Join named segments end to end, starting at the mouth; returns one LineString from source to mouth. */
function chainMainStem(features, mouth, names) {
  const segs = features
    .filter((f) => names.includes(f.properties.name))
    .flatMap((f) => (f.geometry.type === "LineString" ? [f.geometry.coordinates] : f.geometry.coordinates));
  if (!segs.length) {
    const near = features.filter((f) => turf.pointToLineDistance(mouth, turf.flatten(f).features[0], { units: "kilometers" }) < 300)
      .map((f) => f.properties.name).filter(Boolean);
    throw new Error(`river.mainStem: no Natural Earth river named ${names.join(" / ")}. Names within 300 km of the mouth: ${[...new Set(near)].join(", ")}`);
  }
  const d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const line = [];
  let tip = mouth;
  const gaps = [];
  while (segs.length) {
    let best = -1, rev = false, bd = Infinity;
    segs.forEach((s, i) => {
      const [a, b] = [d(s[0], tip), d(s[s.length - 1], tip)];
      if (a < bd) [bd, best, rev] = [a, i, false];
      if (b < bd) [bd, best, rev] = [b, i, true];
    });
    // Beyond 0.3° the nearest piece is a side branch or a different river: stop instead of zig-zagging.
    if (line.length && bd > 0.3) break;
    if (line.length && bd > 0.02) gaps.push(bd.toFixed(3));
    const s = segs.splice(best, 1)[0];
    const piece = rev ? [...s].reverse() : s;
    line.push(...(line.length ? piece.slice(1) : piece));
    tip = line[line.length - 1];
  }
  if (gaps.length) console.log(`  main stem: bridged ${gaps.length} small gaps (°): ${gaps.join(", ")}`);
  if (segs.length) console.log(`  main stem: ${segs.length} disconnected piece(s) ignored (braids/side channels)`);
  return turf.lineString(line.reverse());
}

if (want("river")) {
  const rv = cfg.river;
  const { unzipSync } = await import("fflate");
  const shapefile = await import("shapefile");
  const rivers = await neGeojson("ne_10m_rivers_lake_centerlines");
  const mouth = wgs(rv.mouth, rv.crs);
  let stem = chainMainStem(rivers.features, mouth, rv.mainStem);
  // Natural Earth 1:10m sometimes stops short of the sea (wide estuaries are drawn as water, not lines).
  // Complete the last reach from a coarser scale: any line passing the stem's end that reaches the mouth.
  const endOf = (l) => l.geometry.coordinates[l.geometry.coordinates.length - 1];
  const km = (a, b) => turf.distance(a, b, { units: "kilometers" });
  if (km(endOf(stem), mouth) > 15) {
    for (const scale of ["50m", "110m"]) {
      const coarse = (await neGeojson(`ne_${scale}_rivers_lake_centerlines`)).features.flatMap((f) => turf.flatten(f).features);
      const hit = coarse.find((l) => turf.pointToLineDistance(endOf(stem), l, { units: "kilometers" }) < 8 &&
        turf.pointToLineDistance(mouth, l, { units: "kilometers" }) < 15);
      if (!hit) continue;
      const tail = turf.lineSlice(turf.nearestPointOnLine(hit, endOf(stem)), turf.nearestPointOnLine(hit, mouth), hit).geometry.coordinates;
      // lineSlice keeps the source direction; orient the tail away from the stem's end.
      if (km(tail[0], endOf(stem)) > km(tail[tail.length - 1], endOf(stem))) tail.reverse();
      stem = turf.lineString([...stem.geometry.coordinates, ...tail.slice(1)]);
      console.log(`  main stem: last ${Math.round(turf.length(turf.lineString(tail)))} km completed from NE 1:${scale}`);
      break;
    }
    if (km(endOf(stem), mouth) > 15) console.warn(`  ! main stem ends ${Math.round(km(endOf(stem), mouth))} km from river.mouth; check river.mainStem and river.mouth.`);
  }
  const stemKm = turf.length(stem, { units: "kilometers" });
  console.log(`  main stem: ${stem.geometry.coordinates.length} vertices, ${Math.round(stemKm)} km at 1:10m`);

  const level = String(rv.basinLevel ?? 5).padStart(2, "0");
  const zipName = `hybas_${rv.hydroRegion}_lev${level}_v1c.zip`;
  const zipFile = join(GEO, `cache/${zipName}`);
  if (!(await restoreFromCache(zipFile))) {
    console.log(`HydroBASINS ${zipName}`);
    await saveCached(zipFile, await get(`https://data.hydrosheds.org/file/HydroBASINS/standard/${zipName}`));
  }
  const files = unzipSync(new Uint8Array(await readFile(zipFile)));
  const base = zipName.replace(".zip", "");
  const units = await shapefile.read(files[`${base}.shp`], files[`${base}.dbf`]);
  // The lower course crosses coastal units of other basins; the river's own unit has by far the largest
  // upstream area. Sample the last 20 % of the stem and keep the unit with the largest UP_AREA.
  let home = null;
  for (let t = 0.8; t <= 0.999; t += 0.01) {
    const probe = turf.along(stem, stemKm * t, { units: "kilometers" });
    const u = units.features.find((f) => turf.booleanPointInPolygon(probe, f));
    if (u && (!home || u.properties.UP_AREA > home.properties.UP_AREA)) home = u;
  }
  if (!home) throw new Error(`river: no HydroBASINS unit along the lower stem; wrong hydroRegion (af ar as au eu gr na sa si)?`);
  const members = units.features.filter((f) => f.properties.MAIN_BAS === home.properties.MAIN_BAS);
  const areaKm2 = members.reduce((a, f) => a + f.properties.SUB_AREA, 0);
  console.log(`  basin: ${members.length} level-${level} units, ${Math.round(areaKm2).toLocaleString()} km²`);
  // Basin delineations differ (endorheic areas, deltas); this sum is a check, not a figure to print.
  console.log("  (computed area is for checking only; put an official figure with its source in river.stat / river.facts)");
  const merged = members.length > 1 ? turf.union(turf.featureCollection(members)) : members[0];
  // Union leaves slivers and pin-holes along shared edges: keep substantial parts, outer rings only.
  const parts = turf.flatten(merged).features;
  const total = parts.reduce((a, f) => a + turf.area(f), 0);
  const outline = turf.multiPolygon(parts.filter((f) => turf.area(f) > total * 0.002).map((f) => [f.geometry.coordinates[0]]));
  const basin = turf.truncate(turf.simplify(outline, { tolerance: 0.01, highQuality: true }), { precision: 4 });
  basin.properties = { areaKm2 };

  const inBasin = (f) => {
    const len = turf.length(f, { units: "kilometers" });
    return len > 0 && turf.booleanPointInPolygon(turf.along(f, len / 2, { units: "kilometers" }), basin);
  };
  const [bw, bs, be, bn] = turf.bbox(basin);
  const near = (f) => {
    const [w, s, e, n] = turf.bbox(f);
    return w < be && e > bw && s < bn && n > bs;
  };
  const tributaries = rivers.features
    .filter((f) => !rv.mainStem.includes(f.properties.name) && f.properties.featurecla !== "Lake Centerline" && near(f))
    .flatMap((f) => turf.flatten(f).features.map((p) => ({ ...p, properties: { name: f.properties.name, scalerank: f.properties.scalerank } })))
    .filter(inBasin);
  const lakesAll = await neGeojson("ne_10m_lakes");
  const lakes = lakesAll.features
    .filter((f) => near(f) && turf.booleanPointInPolygon(turf.pointOnFeature(f), basin))
    .map((f) => turf.simplify(f, { tolerance: 0.005 }));
  // Generous: a portrait frame shows far more latitude than the basin spans.
  const view = growBBox([bw, bs, be, bn], 3.5);
  const landAll = await neGeojson("ne_50m_land");
  const land = clipPolygons(turf.featureCollection(landAll.features.filter(near)), view).features;

  // Position along the main stem (0 = source, 1 = mouth) where each feature joins, for staged reveals.
  const atStem = (pt) => turf.nearestPointOnLine(stem, pt, { units: "kilometers" }).properties.location / stemKm;
  for (const t of tributaries) {
    const c = t.geometry.coordinates;
    const [a0, a1] = [c[0], c[c.length - 1]];
    const near = turf.pointToLineDistance(a0, stem) < turf.pointToLineDistance(a1, stem) ? a0 : a1;
    t.properties.at = atStem(near);
  }
  for (const l of lakes) l.properties = { name: l.properties.name, at: atStem(turf.pointOnFeature(l)) };
  await save(join(GEO, "river/river.json"), {
    stem: turf.truncate(stem, { precision: 4 }),
    stemKm,
    basin,
    tributaries: turf.truncate(turf.featureCollection(tributaries), { precision: 4 }),
    lakes: turf.featureCollection(lakes),
    land: turf.truncate(turf.featureCollection(land), { precision: 3 }),
    labels: rv.labels.map((l) => {
      const coord = wgs(l.coord, l.crs ?? rv.crs);
      return { name: l.name, coord, at: atStem(coord) };
    }),
  });
  console.log(`  ${tributaries.length} tributary segments, ${lakes.length} lakes`);
  record({
    id: "river-basin", file: "geo/river/river.json",
    source: `Natural Earth ne_10m_rivers_lake_centerlines, ne_10m_lakes, ne_50m_land; HydroBASINS ${zipName}`,
    versionOrDate: "Natural Earth master; HydroBASINS v1c", crs: "EPSG:4326",
    license: "Natural Earth: public domain. HydroBASINS: free for scientific, educational and commercial use under the HydroSHEDS license (attribution required).",
    attribution: "Natural Earth; HydroBASINS (Lehner & Grill 2013, Hydrological Processes 27(15))",
    processing: `main stem chained from ${rv.mainStem.join("+")}; basin = HydroBASINS units sharing MAIN_BAS with the unit just upstream of the mouth, unioned, simplified 0.01°; area = Σ SUB_AREA`,
    note: "1:10m generalised river lines are shorter than official lengths; quote official length figures from an authority, not stemKm.",
  });
}

// ---------- Terrain flyover: smoothed camera path, DEM + Sentinel-2 imagery tiles, safe altitude profile ----------
const padKm = ([w, s, e, n], km) => {
  const dLat = km / 110.574;
  const dLng = km / (111.32 * Math.cos((((s + n) / 2) * Math.PI) / 180));
  return [w - dLng, s - dLat, e + dLng, n + dLat];
};
/**
 * Blender terrain plate must extend past what a pitched camera can see, or the mesh edge cuts into the sky
 * (a floating "tile" with black/grey void around it). Config `blender.marginKm` is a floor; raise from
 * height / pitch / look-ahead / HFOV (28mm on 36×20.25, matching scripts/blender/terrain.py).
 */
const blenderMarginKm = (fo, bl) => {
  const heightKm = (fo.heightAboveGround ?? 3500) / 1000;
  const pitch = fo.pitch ?? 77;
  const lookAheadKm = fo.lookAheadKm ?? 5;
  const hfov = 65.5;
  const dip = Math.max(4, 90 - pitch);
  const aimKm = Math.max(lookAheadKm, heightKm / Math.tan((dip * Math.PI) / 180));
  const ahead = aimKm * 1.5;
  const side = aimKm * Math.tan(((hfov / 2) * Math.PI) / 180) * 1.5;
  return Math.max(bl?.marginKm ?? 0, Math.ceil(Math.max(ahead, side)));
};
if (want("flyover")) {
  const fo = cfg.flyover;
  const { chaikin } = await import("./lib/plan.mjs");
  const { createDem } = await import("./lib/dem.mjs");
  const control = fo.controlPoints.map((p) => wgs(p, fo.crs));
  const smooth = turf.lineString(chaikin(control, fo.smoothing ?? 3));
  const lenKm = turf.length(smooth);
  const step = 0.05;
  const coords = [];
  for (let d = 0; d <= lenKm; d += step) coords.push(turf.along(smooth, d).geometry.coordinates);
  console.log(`Flyover path: ${lenKm.toFixed(1)} km, ${coords.length} samples`);
  // Before any download: a route too long for the shot can only look fast-forwarded.
  const { resolveScenes } = await import("./lib/film.mjs");
  const { assertFlyoverSpeed } = await import("./lib/flyover.mjs");
  const flySeconds = resolveScenes(JSON.parse(await readFile(join(ROOT, "src/scene-list.json"), "utf8")), cfg).find((x) => x.secondsFrom === "flyover").seconds;
  const pace = assertFlyoverSpeed({ lenKm, lookAheadKm: fo.lookAheadKm, seconds: flySeconds, heightAboveGround: fo.heightAboveGround, pitch: fo.pitch });
  console.log(`  ${flySeconds} s, ground at the frame's bottom crosses ${pace.toFixed(2)} frame heights a second at peak`);

  const box = bboxOf(coords);
  const demTop = 12;
  // Pad far enough for a Blender plate of this camera (tiles are reused by blender; short pads → mesh edge in frame).
  const blPad = blenderMarginKm(fo, cfg.blender);
  console.log(`  blender plate margin ≥ ${blPad} km (config floor ${cfg.blender?.marginKm ?? 0})`);
  const demTiles = [];
  // Near the path: full detail; the pitched camera sees tens of km ahead at lower zooms.
  for (const [z, km] of [[demTop, 8], [demTop - 1, 25], [demTop - 2, 60], [demTop - 3, 120], [demTop - 4, 200]]) {
    demTiles.push(...tilesForBBox(padKm(box, Math.max(km, blPad)), z));
  }
  await downloadTiles("mapterhorn (flyover)", "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp", demTiles, join(GEO, "dem/tiles"), "webp");
  const imgTiles = [];
  for (const [z, km] of [[13, 8], [12, 25], [11, 60], [10, 120], [9, 200]]) {
    imgTiles.push(...tilesForBBox(padKm(box, Math.max(km, blPad)), z));
  }
  const imgStats = await downloadImagery("imagery (flyover)", imgTiles, join(GEO, "imagery/tiles"));

  // Camera altitude: ground (max within ~400 m) + clearance, then a moving max and a moving average over
  // ±1 km so the camera neither clips a ridge nor bobs over every bump.
  const dem = createDem(join(GEO, "dem/tiles"), demTop);
  const ground = [];
  for (const c of coords) {
    let g = -Infinity;
    for (const [dx, dy] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]]) {
      const e = await dem.at([c[0] + (dx * 0.4) / (111.32 * Math.cos((c[1] * Math.PI) / 180)), c[1] + (dy * 0.4) / 110.574]);
      if (e !== null) g = Math.max(g, e);
    }
    if (!Number.isFinite(g)) throw new Error(`flyover: no DEM at ${c}`);
    ground.push(g * (fo.exaggeration ?? 1));
  }
  const win = Math.round(1 / step);
  const raw = ground.map((g) => g + fo.heightAboveGround);
  const mx = raw.map((_, i) => Math.max(...raw.slice(Math.max(0, i - win), i + win + 1)));
  const alt = mx.map((_, i) => {
    const part = mx.slice(Math.max(0, i - win), i + win + 1);
    return part.reduce((a, v) => a + v, 0) / part.length;
  });
  for (let i = 0; i < alt.length; i++) alt[i] = Math.max(alt[i], raw[i]);
  await save(join(GEO, "flyover/path.json"), {
    coords: coords.map((c) => c.map((v) => Math.round(v * 1e6) / 1e6)),
    stepKm: step,
    altitude: alt.map((a) => Math.round(a)),
    ground: ground.map((g) => Math.round(g)),
    labels: (fo.labels ?? []).map((l) => ({ name: l.name, note: l.note, coord: wgs(l.coord, l.crs ?? fo.crs) })),
  });
  await save(join(GEO, "dem/info-flyover.json"), { encoding: "terrarium", tileSize: 512, minzoom: demTop - 4, maxzoom: demTop });
  console.log(`  ground ${Math.round(Math.min(...ground))}–${Math.round(Math.max(...ground))} m, camera ${Math.round(Math.min(...alt))}–${Math.round(Math.max(...alt))} m`);
  recordImagery("flyover", [9, 13], imgStats);
  await writeImageryCredit("flyover", imgStats);
  record({
    id: "dem-mapterhorn-flyover", file: "geo/dem/tiles/", source: "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp",
    versionOrDate: new Date().toISOString().slice(0, 10), license: "Per upstream source; see mapterhorn.com/attribution",
    attribution: fo.attribution, crs: "EPSG:3857 tiles", encoding: "terrarium", zoom: [demTop - 4, demTop],
    verticalDatum: "per upstream DEM (mostly EGM2008 / Copernicus GLO-30)", exaggeration: fo.exaggeration ?? 1,
  });
}

// ---------- Landmark close-up: DEM + imagery around one place, camera lifted where the ground is too high ----------
if (want("landmark")) {
  const lm = cfg.landmark;
  const { createDem } = await import("./lib/dem.mjs");
  const { landmarkCamera, LANDMARK_SAMPLES } = await import("./lib/landmark.mjs");
  const target = wgs(lm.target, lm.crs);
  const d0 = Math.max(lm.startDistanceKm, lm.endDistanceKm);
  if (!(lm.endDistanceKm > 0) || !(lm.startDistanceKm > 0)) throw new Error("landmark: startDistanceKm and endDistanceKm must be > 0");
  if (!(lm.pitch >= 20 && lm.pitch <= 80)) throw new Error("landmark.pitch: between 20 and 80 degrees (0 = straight down)");
  const box = [target[0], target[1], target[0], target[1]];
  // Sharpest imagery and DEM where the camera looks; the pitched view reaches far beyond, at lower zooms.
  const demTop = 12;
  const demTiles = [];
  for (const [z, k] of [[demTop, 2], [demTop - 1, 4], [demTop - 2, 8], [demTop - 3, 16], [demTop - 4, 30]]) demTiles.push(...tilesForBBox(padKm(box, d0 * k), z));
  await downloadTiles("mapterhorn (landmark)", "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp", demTiles, join(GEO, "dem/tiles"), "webp");
  // Tianditu (when keyed and the target is in China) goes one zoom deeper where the camera is closest —
  // its city imagery is real sub-metre data where EOX z14 is the end of its native 10 m.
  const boost = TDTK && inChinaExtent(target) ? 1 : 0;
  const imgTiles = [];
  for (const [z, k] of [[14 + boost, 0.8], [13 + boost, 2], [12, 4], [11, 8], [10, 16], [9, 30]]) imgTiles.push(...tilesForBBox(padKm(box, d0 * k), z));
  const imgStats = await downloadImagery("imagery (landmark)", imgTiles, join(GEO, "imagery/tiles"));

  const dem = createDem(join(GEO, "dem/tiles"), demTop);
  const exag = lm.exaggeration ?? 1;
  const groundNear = async (c, km) => {
    let g = -Infinity;
    for (const [dx, dy] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]]) {
      const e = await dem.at([c[0] + (dx * km) / (111.32 * Math.cos((c[1] * Math.PI) / 180)), c[1] + (dy * km) / 110.574]);
      if (e !== null) g = Math.max(g, e);
    }
    if (!Number.isFinite(g)) throw new Error(`landmark: no DEM at ${c}`);
    return g * exag;
  };
  const ground0 = await dem.at(target);
  if (ground0 === null) throw new Error(`landmark: no DEM at the target ${target}`);
  const targetGround = ground0 * exag;
  // Lift = how much higher the camera must be than its geometric position to keep `clearance` metres over the
  // ground around it; then a moving max and a moving average so it never bobs.
  const raw = [];
  for (let i = 0; i <= LANDMARK_SAMPLES; i++) {
    const p = landmarkCamera(lm, target, i / LANDMARK_SAMPLES);
    raw.push(Math.max(0, (await groundNear(p.cam, 0.4)) + (lm.clearance ?? 300) - (targetGround + p.height)));
  }
  const win = 12;
  const mx = raw.map((_, i) => Math.max(...raw.slice(Math.max(0, i - win), i + win + 1)));
  const lift = mx.map((_, i) => {
    const part = mx.slice(Math.max(0, i - win), i + win + 1);
    return Math.max(raw[i], part.reduce((a, v) => a + v, 0) / part.length);
  });
  await save(join(GEO, "landmark/camera.json"), {
    target,
    imageryZoom: [9, 14 + boost],
    targetGround: Math.round(targetGround),
    lift: lift.map((v) => Math.round(v)),
    labels: (lm.labels ?? []).map((l) => ({ name: l.name, note: l.note, coord: wgs(l.coord, l.crs ?? lm.crs) })),
  });
  await save(join(GEO, "dem/info-landmark.json"), { encoding: "terrarium", tileSize: 512, minzoom: demTop - 4, maxzoom: demTop });
  console.log(`  target ground ${Math.round(targetGround / exag)} m, camera lifted up to ${Math.round(Math.max(...lift))} m for terrain`);
  recordImagery("landmark", [9, 14 + boost], imgStats);
  await writeImageryCredit("landmark", imgStats);
  record({
    id: "dem-mapterhorn-landmark", file: "geo/dem/tiles/", source: "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp",
    versionOrDate: new Date().toISOString().slice(0, 10), license: "Per upstream source; see mapterhorn.com/attribution",
    attribution: lm.attribution, crs: "EPSG:3857 tiles", encoding: "terrarium", zoom: [demTop - 4, demTop],
    verticalDatum: "per upstream DEM (mostly EGM2008 / Copernicus GLO-30)", exaggeration: exag,
  });
}

// ---------- Blender: heightmap + colour texture + camera path in local metres (reuses the flyover area) ----------
if (want("blender")) {
  const fo = cfg.flyover;
  const bl = cfg.blender;
  const sharp = (await import("sharp")).default;
  const path = await readJson(join(GEO, "flyover/path.json"), null);
  if (!path) throw new Error('blender: run "node scripts/fetch-data.mjs flyover" first (it downloads the tiles and the path)');
  const marginKm = blenderMarginKm(fo, bl);
  console.log(`Blender terrain margin ${marginKm} km (config floor ${bl.marginKm ?? 0})`);
  const box = padKm(bboxOf(path.coords), marginKm);
  const [w, s, e, n] = box;
  const lat0 = (s + n) / 2;
  const lng0 = (w + e) / 2;
  const mx = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const my = 110574;
  const sizeM = [(e - w) * mx, (n - s) * my];

  // Mosaic tiles at zoom z covering the box, cropped to it exactly. Pixels are copied raw: re-encoding a
  // terrarium tile (even through sharp's default toBuffer) corrupts the elevations stored in its RGB values.
  const mosaic = async (dir, ext, z, tileSize) => {
    const merc = ([lng, lat]) => {
      const k = Math.sin((lat * Math.PI) / 180);
      return [((lng + 180) / 360) * 2 ** z * tileSize, (0.5 - Math.log((1 + k) / (1 - k)) / (4 * Math.PI)) * 2 ** z * tileSize];
    };
    const [x0, y0] = merc([w, n]).map(Math.floor);
    const [x1, y1] = merc([e, s]).map(Math.ceil);
    const W = x1 - x0, H = y1 - y0;
    const out = Buffer.alloc(W * H * 3);
    for (const t of tilesForBBox(box, z)) {
      const file = join(dir, `${z}/${t.x}/${t.y}.${ext}`);
      if (!(await exists(file))) throw new Error(`blender: missing tile ${file}; re-run "npm run data -- flyover blender" so flyover pads cover the auto margin (${marginKm} km)`);
      const { data, info } = await sharp(file).removeAlpha().raw().toBuffer({ resolveWithObject: true });
      for (let row = 0; row < info.height; row++) {
        const oy = t.y * tileSize + row - y0;
        if (oy < 0 || oy >= H) continue;
        const ox0 = t.x * tileSize - x0;
        const from = Math.max(0, -ox0);
        const to = Math.min(info.width, W - ox0);
        if (to > from) data.copy(out, (oy * W + ox0 + from) * 3, (row * info.width + from) * 3, (row * info.width + to) * 3);
      }
    }
    return { data: out, info: { width: W, height: H } };
  };

  console.log("Blender heightmap + texture");
  const demZ = 12;
  const dem = await mosaic(join(GEO, "dem/tiles"), "webp", demZ, 512);
  const N = dem.info.width * dem.info.height;
  const heights = new Float32Array(N);
  let lo = Infinity, hi = -Infinity, holes = 0;
  for (let i = 0; i < N; i++) {
    const [r, g, b] = [dem.data[i * 3], dem.data[i * 3 + 1], dem.data[i * 3 + 2]];
    if (r === 0 && g === 0 && b === 0) {
      holes++;
      heights[i] = NaN;
      continue;
    }
    const h = r * 256 + g + b / 256 - 32768;
    heights[i] = h;
    lo = Math.min(lo, h);
    hi = Math.max(hi, h);
  }
  if (holes > N * 0.001) throw new Error(`blender: heightmap has ${holes} uncovered pixels; tiles missing for the area`);
  const h16 = new Uint16Array(N);
  for (let i = 0; i < N; i++) h16[i] = Number.isNaN(heights[i]) ? 0 : Math.round(((heights[i] - lo) / (hi - lo)) * 65535);
  await mkdir(join(GEO, "blender"), { recursive: true });
  const { png16 } = await import("./lib/dem.mjs");
  await save(join(GEO, "blender/height.png"), png16(dem.info.width, dem.info.height, h16));
  const img = await mosaic(join(GEO, "imagery/tiles"), "jpg", 13, 256);
  await sharp(img.data, { raw: { width: img.info.width, height: img.info.height, channels: 3 } }).jpeg({ quality: 92 }).toFile(join(GEO, "blender/color.jpg"));

  const local = ([lng, lat]) => [(lng - lng0) * mx, (lat - lat0) * my];
  await save(join(GEO, "blender/scene.json"), {
    sizeM, minElevation: lo, maxElevation: hi, exaggeration: fo.exaggeration ?? 1,
    camera: path.coords.map((c, i) => [...local(c), path.altitude[i]]),
    lookAheadSamples: Math.round(fo.lookAheadKm / path.stepKm),
    sun: bl.sun, samples: bl.samples, subdivisions: bl.subdivisions,
  });
  console.log(`  ${dem.info.width}×${dem.info.height} heightmap (${Math.round(lo)}–${Math.round(hi)} m), ${img.info.width}×${img.info.height} texture, ${(sizeM[0] / 1000).toFixed(1)}×${(sizeM[1] / 1000).toFixed(1)} km`);
}

// ---------- China locator: DataV GeoAtlas provinces + one province's prefectures ----------
/** DataV GeoAtlas boundaries for one adcode (its children), converted GCJ-02 → WGS-84. */
async function datav(code) {
  const out = join(GEO, `china/${code}.json`);
  if (await restoreFromCache(out)) return readJson(out);
  // DataV boundaries come from AMap and are GCJ-02; convert so they align with every other (WGS-84) layer.
  const walk = (c) => (typeof c[0] === "number" ? toWgs84(c, "gcj02").map((v) => Math.round(v * 1e5) / 1e5) : c.map(walk));
  console.log(`DataV GeoAtlas ${code}`);
  const src = `https://geo.datav.aliyun.com/areas_v3/bound/${code}_full.json`;
  const fc = await getJson(src);
  for (const f of fc.features) {
    f.geometry.coordinates = walk(f.geometry.coordinates);
    for (const k of ["center", "centroid"]) if (f.properties[k]) f.properties[k] = toWgs84(f.properties[k], "gcj02");
  }
  await saveCached(out, fc);
  record({
    id: `datav-${code}`, file: `geo/china/${code}.json`, source: src, versionOrDate: "areas_v3",
    license: "阿里云 DataV.GeoAtlas（数据来源：高德开放平台），按其服务条款使用", attribution: "阿里云 DataV.GeoAtlas",
    crs: "converted GCJ-02 → WGS-84", processing: "gcj02ToWgs84 on every vertex, rounded to 1e-5°",
    note: "NOT a standard map (no 审图号). Drafts/internal only; publication in mainland China needs the 标准地图服务 base or a map review (cartography.md §10).",
  });
  return fc;
}

if (want("china")) {
  for (const code of ["100000", cfg.china.province]) await datav(code);
}

// ---------- China data map: values per province (or per prefecture of one province) ----------
if (want("chinadata")) {
  const cd = cfg.chinaData;
  const region = String(cd.region);
  if (region !== "100000") await datav("100000");
  const fc = await datav(region);
  const { shortName } = await import("./lib/china-names.mjs");
  let entries = Object.entries(cd.values ?? {});
  if (cd.valuesFile) {
    // CSV with a header row; first column = name or adcode, second = value.
    const rows = (await readFile(join(ROOT, cd.valuesFile), "utf8")).trim().split(/\r?\n/).slice(1);
    entries = rows.map((r) => r.split(",").map((v) => v.trim().replace(/^"|"$/g, ""))).map(([k, v]) => [k, Number(v)]);
  }
  const units = fc.features.filter((f) => !String(f.properties.adcode).endsWith("_JD"));
  const byKey = new Map();
  for (const f of units) {
    for (const k of [String(f.properties.adcode), f.properties.name, shortName(f.properties.name)]) byKey.set(k, f);
  }
  const values = {};
  const unmatched = [];
  for (const [k, v] of entries) {
    const f = byKey.get(String(k).trim());
    if (!f) { unmatched.push(k); continue; }
    if (!Number.isFinite(v)) throw new Error(`chinaData: value for "${k}" is not a number (${v})`);
    values[f.properties.adcode] = v;
  }
  if (unmatched.length) {
    throw new Error(`chinaData: no unit named ${unmatched.map((k) => `"${k}"`).join(", ")} in ${region}. ` +
      `Use one of: ${units.map((f) => shortName(f.properties.name)).join(" ")} (full names and adcodes also work).`);
  }
  const missing = units.filter((f) => values[f.properties.adcode] === undefined).map((f) => shortName(f.properties.name));
  if (Object.keys(values).length < 3) throw new Error("chinaData: fewer than 3 values matched");
  await save(join(GEO, "china/data.json"), { region, values, missing });
  console.log(`  chinaData: ${Object.keys(values).length} values; no data for ${missing.join("、") || "none"}`);

  // Pitched plate for ChinaExtrude: whole frame of the region, flat-fitted then eased back for the pitch.
  const ex = cd.extrude;
  const bbox = region === "100000" ? [73.5, 17.5, 135.1, 53.6] : bboxOf(units.flatMap((f) => turf.coordAll(f)));
  const center = [(bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2];
  for (const f of cfg.formats) {
    // Map area = frame minus title, source note and the legend panel (right in landscape, below in portrait).
    const u = Math.min(f.width, f.height) / 1080;
    const portrait = f.height > f.width;
    const area = portrait
      ? { x0: 72 * u, x1: f.width - 72 * u, y0: 260 * u, y1: f.height * 0.62 }
      : { x0: 72 * u, x1: f.width - 500 * u, y0: 200 * u, y1: f.height - 140 * u };
    const zoom = fitZoom(bbox, area.x1 - area.x0, area.y1 - area.y0, 0) - (ex.pitch / 90) * 0.3;
    const plan = { ...planTerrain({ width: f.width, height: f.height, center, zoom, pitch: ex.pitch, bearing: ex.bearing, pushZoom: ex.pushZoom }), kind: "chinaextrude" };
    plan.offset = { x: (area.x0 + area.x1) / 2 - f.width / 2, y: (area.y0 + area.y1) / 2 - f.height / 2 };
    await save(join(GEO, `plans/chinaextrude-${f.width}x${f.height}.json`), plan);
  }
}

// ---------- Route: 有高德 Web 服务 Key 用高德路径，否则 OSRM；底图仍为本地矢量 ----------
if (want("route")) {
  const r = cfg.route;
  const routeFile = join(GEO, "routes/route.geojson");
  let route = await readJson(routeFile, null);
  const profile = normalizeRouteProfile(r.profile);
  const pts = [r.from, ...(r.via || []), r.to];
  const crsTags = pts.map((p) => p.crs ?? r.crs ?? "wgs84");
  for (const p of pts) p.coord = wgs(p.coord, p.crs ?? r.crs);
  const amapKey = await loadAmapWebServiceKey(ROOT);
  const provider = amapKey ? "amap" : "osrm";
  // key 含 crs 标签 + 转换后 WGS 坐标 + 规范化 profile，避免只改 crs 命中错误缓存
  const key = JSON.stringify([
    provider,
    profile,
    crsTags,
    r.from.coord,
    ...(r.via || []).map((v) => v.coord),
    r.to.coord,
  ]);
  if (!route || route.properties?.key !== key) {
    if (amapKey) {
      console.log("Amap Web Service route", profile);
      const meta = await amapRoute(
        {
          from: r.from.coord,
          via: (r.via || []).map((v) => v.coord),
          to: r.to.coord,
          profile,
        },
        amapKey,
      );
      const line = turf.lineString(meta.coords);
      const simple = turf.simplify(line, { tolerance: 0.0004, highQuality: true });
      route = {
        ...simple,
        properties: { key, distance_m: meta.distance_m, duration_s: meta.duration_s, provider: "amap", profile },
      };
      await save(routeFile, route);
      record({
        id: "route-main",
        file: "geo/routes/route.geojson",
        source: "Amap Web Service direction API",
        versionOrDate: new Date().toISOString().slice(0, 10),
        license: "Amap platform terms",
        attribution: "© 高德",
        crs: "EPSG:4326",
        processing: "GCJ-02→WGS-84; turf.simplify tolerance 0.0004°",
        note: "Key from credentials.json amapWebServiceKey (fetch only; render stays offline).",
      });
    } else {
      console.log("OSRM route", profile);
      const coords = [r.from.coord, ...(r.via || []).map((v) => v.coord), r.to.coord].map((c) => c.join(",")).join(";");
      const url = `https://router.project-osrm.org/route/v1/${profile}/${coords}?overview=full&geometries=geojson`;
      const res = await getJson(url);
      if (res.code !== "Ok") throw new Error(`OSRM: ${res.code} ${res.message ?? ""}`);
      const line = turf.lineString(res.routes[0].geometry.coordinates);
      const simple = turf.simplify(line, { tolerance: 0.0004, highQuality: true });
      route = {
        ...simple,
        properties: {
          key,
          distance_m: res.routes[0].distance,
          duration_s: res.routes[0].duration,
          provider: "osrm",
          profile,
        },
      };
      await save(routeFile, route);
      record({
        id: "route-main",
        file: "geo/routes/route.geojson",
        source: "OSRM demo server (router.project-osrm.org), OSM data",
        versionOrDate: new Date().toISOString().slice(0, 10),
        license: "ODbL (OpenStreetMap)",
        attribution: "© OpenStreetMap contributors",
        crs: "EPSG:4326",
        processing: "turf.simplify tolerance 0.0004°",
        note: "No amapWebServiceKey → OSRM. Add Web Service Key in credentials.json for China routing.",
      });
    }
  }

  // Endpoints use the routed (road-snapped) geometry so the line always ends exactly on its dot.
  const rc = route.geometry.coordinates;
  const places = [
    { name: r.from.name, coord: rc[0] },
    { name: r.to.name, coord: rc[rc.length - 1] },
    ...(r.labels || []).map((p) => ({ name: p.name, coord: wgs(p.coord, p.crs ?? r.crs) })),
  ];
  await save(join(GEO, "routes/places.json"), places);

  const basemapAttr = r.attribution || "© OpenFreeMap © OpenMapTiles · 数据 © OpenStreetMap 贡献者";
  const screenAttribution =
    route.properties?.provider === "amap"
      ? /高德|Amap/i.test(basemapAttr)
        ? basemapAttr
        : `${basemapAttr}；路径 © 高德`
      : basemapAttr;
  await save(join(GEO, "routes/credit.json"), {
    provider: route.properties?.provider || provider,
    profile: route.properties?.profile || profile,
    attribution: screenAttribution,
  });

  const plans = cfg.formats.map((f) =>
    planRoute({ width: f.width, height: f.height, routeCoords: route.geometry.coordinates, focus: r.to.coord, endZoom: r.endZoom }),
  );
  for (const p of plans) await save(join(GEO, `plans/route-${p.width}x${p.height}.json`), p);

  await prepareBasemap({
    name: "route",
    styleUrl: r.styleUrl ?? BASEMAP_STYLE,
    attribution: basemapAttr,
    areas: plans.map((p) => ({ bbox: growBBox(p.bbox, 1.15), zooms: [Math.floor(p.plateZoom), Math.ceil(p.plateZoom)] })),
  });
}

// ---------- City: pitched plate + building footprints/heights from the vector tiles ----------
if (want("city")) {
  const c = { ...cfg.city, center: wgs(cfg.city.center, cfg.city.crs) };
  const plans = cfg.formats.map((f) => ({ ...planTerrain({ width: f.width, height: f.height, ...c }), kind: "city" }));
  for (const p of plans) await save(join(GEO, `plans/city-${p.width}x${p.height}.json`), p);
  const top = Math.floor(c.zoom);
  await prepareBasemap({
    name: "city",
    styleUrl: c.styleUrl ?? BASEMAP_STYLE,
    attribution: c.attribution,
    dropLayer: (l) => /building/.test(l.id),
    // A pitched camera sees much further than the plate footprint, at progressively lower zooms.
    areas: plans.flatMap((p) => [
      { bbox: growBBox(p.bbox, 2.5), zooms: [top, top - 1] },
      { bbox: growBBox(p.bbox, 6), zooms: [top - 2, top - 3] },
    ]),
  });

  // Snap each landmark to its building so labels can sit on the roof: the tallest footprint within 80 m,
  // or, when the label gives "height", the footprint within 300 m whose OSM height is closest to it.
  // OSM heights of landmark towers are sometimes far too low; "height" then re-extrudes that footprint.
  const z = 14;
  const labels = [];
  const overrides = [];
  for (const l of c.labels) {
    const coord = wgs(l.coord, l.crs ?? c.crs);
    const near = [];
    for (const t of tilesForBBox(growBBox([...coord, ...coord], 1).map((v, i) => v + (i < 2 ? -0.004 : 0.004)), z)) {
      let buf;
      try { buf = await readFile(join(GEO, `basemap/tiles/${z}/${t.x}/${t.y}.pbf`)); } catch { continue; }
      if (buf[0] === 0x1f) buf = gunzipSync(buf);
      const layer = new VectorTile(new PbfReader(buf)).layers.building;
      for (let i = 0; layer && i < layer.length; i++) {
        const whole = layer.feature(i).toGeoJSON(t.x, t.y, z);
        const height = whole.properties.render_height ?? 0;
        // OpenMapTiles merges same-height buildings into one MultiPolygon: judge each footprint separately.
        for (const f of turf.flatten(whole).features) {
          const d = turf.booleanPointInPolygon(coord, f) ? 0 : turf.distance(coord, turf.centroid(f), { units: "meters" });
          if (d <= 300) near.push({ height, coord: turf.centroid(f).geometry.coordinates, d, f });
        }
      }
    }
    const tallestWithin80 = near.filter((b) => b.d <= 80).sort((a, b) => b.height - a.height || a.d - b.d)[0];
    let best = tallestWithin80;
    if (l.height) {
      const err = (b) => Math.abs(b.height - l.height) / l.height;
      // A tower is many footprints of different heights: closest height wins, distance breaks near-ties.
      const match = near.filter((b) => err(b) <= 0.3).sort((a, b) => err(a) + a.d / 1000 - (err(b) + b.d / 1000))[0];
      if (match) best = match;
      else console.warn(`  ! ${l.name}: no OSM building near ${l.height} m within 300 m; using the tallest within 80 m. Check coord/crs.`);
    }
    if (!best) {
      throw new Error(`city label "${l.name}": no building within 80 m of ${coord}. Wrong coordinate or crs? ` +
        `AMap/Tencent/Google-China give gcj02, Baidu gives bd09; set "crs" on the label.`);
    }
    const extrude = l.height && best.height < l.height * 0.9;
    console.log(`  label ${l.name}: building ${Math.round(best.height)} m in OSM, ${Math.round(best.d)} m from given point` +
      (extrude ? ` → extruded to ${l.height} m` : ""));
    if (best.d > 80) console.warn(`  ! ${l.name}: snapped ${Math.round(best.d)} m away by height; the given coordinate is probably off.`);
    if (extrude) {
      const footprint = turf.transformScale(best.f, 1.02);
      footprint.properties = { name: l.name, render_height: l.height, render_min_height: 0 };
      overrides.push(footprint);
    }
    labels.push({ ...l, coord: best.coord, height: l.height ?? best.height });
  }
  await save(join(GEO, "city-labels.json"), labels);
  await save(join(GEO, "city-landmarks.geojson"), turf.featureCollection(overrides));
}

// ---------- Terrain: plans + local Mapterhorn DEM tiles ----------
if (want("terrain")) {
  const t = cfg.terrain;
  const plans = cfg.formats.map((f) => planTerrain({ width: f.width, height: f.height, ...t }));
  for (const p of plans) await save(join(GEO, `plans/terrain-${p.width}x${p.height}.json`), p);
  console.log("Terrain DEM (Mapterhorn)");
  const top = Math.min(12, Math.floor(t.zoom));
  const tiles = [];
  for (let z = Math.max(0, top - 5); z <= top; z++) {
    // A pitched camera sees far beyond the plate footprint at lower zooms.
    const k = z >= top - 1 ? 2.5 : 6;
    tiles.push(...tilesForBBox(unionBBox(plans.map((p) => growBBox(p.bbox, k))), z));
  }
  await downloadTiles("mapterhorn", "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp", tiles, join(GEO, "dem/tiles"), "webp");
  await save(join(GEO, "dem/info-terrain.json"), { encoding: "terrarium", tileSize: 512, minzoom: Math.max(0, top - 5), maxzoom: top });
  record({
    id: "dem-mapterhorn", file: "geo/dem/tiles/", source: "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp",
    versionOrDate: new Date().toISOString().slice(0, 10), license: "Per upstream source; see mapterhorn.com/attribution",
    attribution: t.attribution, crs: "EPSG:3857 tiles", encoding: "terrarium", zoom: [Math.max(0, top - 5), top],
    verticalDatum: "per upstream DEM (mostly EGM2008 / Copernicus GLO-30)", exaggeration: t.exaggeration,
  });
}

// ---------- Satellite compare: cloud-free true colour per date on one shared grid ----------
if (want("satellite")) {
  const sc = cfg.satellite;
  const { prepareSatellite } = await import("./lib/satellite.mjs");
  console.log("Satellite scenes (Sentinel-2 via Earth Search / Landsat via Planetary Computer)");
  const center = wgs(sc.center, sc.crs);
  await mkdir(join(GEO, "sat"), { recursive: true });
  const meta = await prepareSatellite({ ...sc, center }, join(GEO, "sat"));
  const labels = (sc.labels ?? []).map((l) => ({ ...l, coord: wgs(l.coord, l.crs ?? sc.crs) }));
  for (const l of labels) {
    const [w, s2, e, n] = meta.bbox;
    if (l.coord[0] < w || l.coord[0] > e || l.coord[1] < s2 || l.coord[1] > n) {
      console.warn(`  ! label ${l.name} ${l.coord} is outside the ${sc.sizeKm} km square; it will not be shown.`);
    }
  }
  await save(join(GEO, "sat/meta.json"), { ...meta, labels });
  const kinds = new Set(meta.frames.map((f) => f.kind));
  const years = meta.frames.map((f) => f.date.slice(0, 4));
  const s2Years = [...new Set(meta.frames.filter((f) => f.kind === "s2").map((f) => f.date.slice(0, 4)))];
  const credit = [
    kinds.has("s2") && (ZH ? `含 Copernicus Sentinel 数据修改（${s2Years.join("、")}）` : `Contains modified Copernicus Sentinel data (${s2Years.join(", ")})`),
    kinds.has("landsat") && (ZH ? "Landsat 影像：USGS" : "Landsat imagery: USGS"),
  ].filter(Boolean).join(ZH ? "；" : "; ");
  await save(join(GEO, "sat/credit.json"), { text: credit });
  record({
    id: "satellite", file: "geo/sat/*.jpg + meta.json", source: "Element84 Earth Search (sentinel-2-c1-l2a / sentinel-2-l2a, TCI) · Microsoft Planetary Computer (landsat-c2-l2 SR B/G/R)",
    versionOrDate: years.join(", "), license: "Copernicus Sentinel data: free, attribution required · Landsat: USGS, public domain",
    attribution: credit, crs: "EPSG:3857 square grid", bbox: meta.bbox,
    resolution: [...new Set(meta.frames.map((f) => `${f.resolutionM} m`))].join(" / "), items: meta.frames.flatMap((f) => f.items),
    processing: "same-day tiles mosaicked (one tile alone when it covers the area); Landsat 7 SLC-off gaps filled from the nearest clear Landsat 7 pass, matched per band; bilinear reprojection UTM → Web Mercator; per-channel dark-point subtraction (0.5th percentile) + one shared range per image, gamma " + (sc.gamma ?? 0.9),
  });
}

// ---------- Point density: points (GeoNames towns / USGS earthquakes / your CSV) + a light basemap ----------
if (want("density")) {
  const d = cfg.density;
  let points = [];
  let note = "";
  if (d.source === "geonames") {
    const g = d.geonames;
    const set = g.dataset ?? "cities5000";
    const zip = join(GEO, `cache/${set}.zip`);
    if (!(await restoreFromCache(zip))) {
      console.log(`GeoNames ${set}`);
      await saveCached(zip, await get(`https://download.geonames.org/export/dump/${set}.zip`));
    }
    const { unzipSync } = await import("fflate");
    const txt = new TextDecoder().decode(Object.values(unzipSync(await readFile(zip)))[0]);
    const countries = new Set(g.countries ?? []);
    for (const line of txt.split("\n")) {
      const c = line.split("\t");
      if (c.length < 15) continue;
      const pop = Number(c[14]);
      if (countries.size && !countries.has(c[8])) continue;
      if (pop < (g.minPopulation ?? 0)) continue;
      points.push([Number(c[5]), Number(c[4]), pop, null]);
    }
    note = `GeoNames ${set}${countries.size ? ` (${[...countries].join(",")})` : ""}, population ≥ ${g.minPopulation ?? 0}`;
    record({
      id: "density-points", file: "geo/density/points.json", source: `https://download.geonames.org/export/dump/${set}.zip`,
      versionOrDate: new Date().toISOString().slice(0, 10), license: "CC BY 4.0 (GeoNames)", attribution: "GeoNames",
      crs: "EPSG:4326", processing: note, note: "Population figures come from mixed census years; treat as indicative.",
    });
  } else if (d.source === "usgs") {
    const u = d.usgs;
    const bb = d.bbox ? `&minlongitude=${d.bbox[0]}&minlatitude=${d.bbox[1]}&maxlongitude=${d.bbox[2]}&maxlatitude=${d.bbox[3]}` : "";
    const url = `https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime=${u.start}&endtime=${u.end}&minmagnitude=${u.minMagnitude}&orderby=time-asc&limit=20000${bb}`;
    console.log("USGS earthquake catalogue");
    const fc = await getJson(url);
    points = fc.features.map((f) => [f.geometry.coordinates[0], f.geometry.coordinates[1], f.properties.mag, f.properties.time]);
    note = `USGS ComCat ${u.start}–${u.end}, M ≥ ${u.minMagnitude}`;
    record({
      id: "density-points", file: "geo/density/points.json", source: url, versionOrDate: new Date().toISOString().slice(0, 10),
      license: "Public domain (USGS)", attribution: "USGS Earthquake Hazards Program", crs: "EPSG:4326", processing: note,
    });
  } else if (d.source === "file") {
    // CSV header: lng,lat[,weight][,time]; time as ISO date or epoch ms.
    const [head, ...rows] = (await readFile(join(ROOT, d.file), "utf8")).trim().split(/\r?\n/);
    const cols = head.split(",").map((v) => v.trim().toLowerCase());
    const ix = (names) => cols.findIndex((c) => names.includes(c));
    const [iLng, iLat, iW, iT] = [ix(["lng", "lon", "longitude", "经度"]), ix(["lat", "latitude", "纬度"]), ix(["weight", "value", "w", "权重", "数值"]), ix(["time", "date", "时间", "日期"])];
    if (iLng < 0 || iLat < 0) throw new Error(`density.file: header needs lng and lat columns (got: ${head})`);
    for (const r of rows) {
      const c = r.split(",").map((v) => v.trim());
      const [lng, lat] = wgs([Number(c[iLng]), Number(c[iLat])], d.crs);
      const t = iT >= 0 ? (/^\d+$/.test(c[iT]) ? Number(c[iT]) : Date.parse(c[iT])) : null;
      points.push([lng, lat, iW >= 0 ? Number(c[iW]) : 1, t]);
    }
    note = `${d.file}`;
    record({ id: "density-points", file: "geo/density/points.json", source: d.file, license: "see your data", attribution: d.attribution, crs: d.crs ?? "wgs84" });
  } else {
    throw new Error(`density.source must be "geonames", "usgs" or "file" (got "${d.source}")`);
  }
  points = points.filter((p) => Number.isFinite(p[0]) && Number.isFinite(p[1]) && Number.isFinite(p[2]));
  if (d.bbox) {
    const [w, s2, e, n] = d.bbox;
    points = points.filter(([x, y]) => x >= w && x <= e && y >= s2 && y <= n);
  }
  if (points.length < 10) throw new Error(`density: only ${points.length} points after filtering; check source / bbox / countries.`);
  const round = (v) => Math.round(v * 1e4) / 1e4;
  await save(join(GEO, "density/points.json"), { note, points: points.map(([x, y, w, t]) => [round(x), round(y), w, t]) });
  console.log(`  density: ${points.length} points (${note})`);

  if (d.basemap === "china") {
    await datav("100000");
  } else {
    const bbox = d.bbox ?? [-180, -85, 180, 85];
    const pad = [Math.max(2, (bbox[2] - bbox[0]) * 0.1), Math.max(2, (bbox[3] - bbox[1]) * 0.1)];
    const clip = [bbox[0] - pad[0], Math.max(-89, bbox[1] - pad[1]), bbox[2] + pad[0], Math.min(89, bbox[3] + pad[1])];
    const res = bbox[2] - bbox[0] > 90 ? "110m" : "50m";
    const land = clipPolygons(await neGeojson(`ne_${res}_land`), clip).features;
    const borders = (await neGeojson(`ne_${res}_admin_0_boundary_lines_land`)).features.map((f) => turf.bboxClip(f, clip)).filter((f) => turf.coordAll(f).length);
    await save(join(GEO, "density/basemap.json"), { land: turf.featureCollection(land), borders: turf.featureCollection(borders) });
  }
}

// ---------- Earth for card.visual "globe": one whole-globe Blue Marble image ----------
if (want("earth")) {
  const out = join(GEO, "earth/bluemarble.jpg");
  if (!(await restoreFromCache(out))) {
    const img = await get("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=BlueMarble_NextGeneration&STYLES=&CRS=EPSG:4326&BBOX=-90,-180,90,180&WIDTH=4096&HEIGHT=2048&FORMAT=image/jpeg");
    if (!img) throw new Error("earth: NASA GIBS returned no Blue Marble image");
    await saveCached(out, img);
  }
  console.log("Earth texture for globe cards: geo/earth/bluemarble.jpg");
  record({
    id: "imagery-earth-card", file: "geo/earth/bluemarble.jpg", source: "NASA GIBS BlueMarble_NextGeneration (EPSG:4326 WMS, 4096×2048)",
    versionOrDate: "Blue Marble Next Generation (2004 composite)", license: "Public domain (NASA); credit requested", attribution: "NASA Earth Observatory Blue Marble",
    crs: "EPSG:4326", bbox: [-180, -90, 180, 90], resolution: "0.088° per pixel", processing: "Oceans tinted deep blue when the card draws it",
  });
}

// ---------- Space zoom: globe → street; imagery tiles for every frame of the camera path ----------
if (want("space")) {
  const sp = { ...cfg.space, target: wgs(cfg.space.target, cfg.space.crs) };
  const { spaceCamera, tilesForCamera } = await import("./lib/space.mjs");
  const { resolveScenes } = await import("./lib/film.mjs");
  const sceneList = resolveScenes(JSON.parse(await readFile(join(ROOT, "src/scene-list.json"), "utf8")), cfg);
  const seconds = sceneList.find((x) => x.id === "SpaceZoom")?.seconds ?? 14;
  const frames = Math.round(seconds * 30);
  const viewport = Math.max(...cfg.formats.map((f) => Math.max(f.width, f.height)));
  // z13 is the Sentinel-2 cloudless mosaic's native resolution; EOX serves z14+ upsampled from it.
  const maxZoom = sp.imageryMaxZoom ?? 13;
  // Blue Marble (NASA, public domain) for the globe, Sentinel-2 cloudless from tile zoom 6; the scene cross-fades.
  const tiles = new Map();
  const bm = new Map();
  for (let i = 0; i < frames; i++) {
    const cam = spaceCamera(sp, i / (frames - 1));
    const add = (list) => list.forEach((t) => (t.z >= 6 ? tiles : bm).set(`${t.z}/${t.x}/${t.y}`, t));
    add(tilesForCamera(cam, viewport, maxZoom));
    // A pitched camera draws the far half at lower zooms.
    if (cam.pitch > 10) add(tilesForCamera({ ...cam, zoom: cam.zoom - 1.5 }, viewport, maxZoom));
  }
  for (const t of tiles.values()) if (t.z <= 8) bm.set(`${t.z}/${t.x}/${t.y}`, t);
  console.log(`Space zoom: ${frames} frames, ${bm.size} Blue Marble + ${tiles.size} Sentinel-2 tiles`);
  await downloadTiles("nasa blue marble (space)", "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg", [...bm.values()], join(GEO, "imagery/bm"), "jpg");
  record({
    id: "imagery-nasa-bluemarble", file: "geo/imagery/bm/", source: "NASA GIBS BlueMarble_NextGeneration (EPSG:3857, level 8)",
    versionOrDate: "Blue Marble Next Generation (2004 composite)", license: "Public domain (NASA); credit requested", attribution: "NASA Earth Observatory Blue Marble",
    crs: "EPSG:3857 tiles", zoom: [0, 8],
  });
  const imgStats = await downloadImagery("imagery (space)", [...tiles.values()], join(GEO, "imagery/tiles"), 8000);
  recordImagery("space", [0, maxZoom], imgStats);
  await writeImageryCredit("space", imgStats);
  let outline = null;
  if (sp.outline) {
    const code = String(sp.outline);
    const parent = code.endsWith("0000") ? "100000" : `${code.slice(0, 2)}0000`;
    const fc = await datav(parent);
    outline = fc.features.find((f) => String(f.properties.adcode) === code) ?? null;
    if (!outline) throw new Error(`space.outline: adcode ${code} not found under ${parent}`);
  }
  await save(join(GEO, "space/meta.json"), {
    target: sp.target,
    labels: (sp.labels ?? []).map((l) => ({ ...l, coord: wgs(l.coord, l.crs ?? sp.crs) })),
    outline, maxZoom,
  });
}

// ---------- Tracks: typhoon best tracks (IBTrACS) or any id/lng/lat/time CSV (migration, ships…) ----------
if (want("track")) {
  const tk = cfg.track;
  const storms = [];
  if (tk.source === "ibtracs") {
    const base = "https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv";
    const recent = new Date().getUTCFullYear() - 2;
    const files = new Set(tk.storms.map((st) => (st.season >= recent ? "last3years" : st.basin ?? "WP")));
    const rows = [];
    for (const f of files) {
      const out = join(GEO, `cache/ibtracs.${f}.csv`);
      if (!(await restoreFromCache(out))) {
        console.log(`IBTrACS ${f} (one-off download)`);
        await saveCached(out, await get(`${base}/ibtracs.${f}.list.v04r01.csv`, { timeoutMs: 20 * 60_000 }));
      }
      const lines = (await readFile(out, "utf8")).split(/\r?\n/);
      const head = lines[0].split(",");
      const ix = Object.fromEntries(head.map((h, i) => [h.trim(), i]));
      for (const l of lines.slice(2)) {
        if (!l) continue;
        const c = l.split(",");
        rows.push({ c, ix });
      }
    }
    for (const st of tk.storms) {
      const pts = [];
      for (const { c, ix } of rows) {
        if (c[ix.NAME].trim() !== st.name.toUpperCase() || Number(c[ix.SEASON]) !== st.season) continue;
        if (c[ix.TRACK_TYPE].trim() !== "main") continue;
        const num = (k) => { const v = Number((c[ix[k]] ?? "").trim()); return (c[ix[k]] ?? "").trim() === "" || !Number.isFinite(v) ? null : v; };
        // CMA (2-min) first: China's grades are defined on it; then WMO, then the US agencies (NHC / JTWC, 1-min).
        const kt = num("CMA_WIND") ?? num("WMO_WIND") ?? num("USA_WIND");
        const agency = num("CMA_WIND") !== null ? "CMA" : num("WMO_WIND") !== null ? "WMO" : "USA";
        pts.push({
          t: Date.parse(c[ix.ISO_TIME].trim().replace(" ", "T") + "Z"), lng: num("LON"), lat: num("LAT"),
          wind: kt === null ? null : Math.round(kt * 0.5144 * 10) / 10, pres: num("CMA_PRES") ?? num("WMO_PRES") ?? num("USA_PRES"),
          // DIST2LAND is the distance now; LANDFALL looks ahead and turns 0 one fix before the coast.
          landfall: num("DIST2LAND") === 0, agency,
        });
      }
      if (pts.length < 3) {
        const names = [...new Set(rows.filter(({ c, ix }) => Number(c[ix.SEASON]) === st.season).map(({ c, ix }) => c[ix.NAME].trim()))];
        throw new Error(`track: no IBTrACS storm "${st.name}" in ${st.season}. Names that season: ${names.slice(0, 80).join(" ")}`);
      }
      pts.sort((a, b) => a.t - b.t);
      storms.push({ id: `${st.name}-${st.season}`, label: st.label ?? st.name, points: pts });
      const peak = Math.max(...pts.map((p) => p.wind ?? 0));
      console.log(`  ${st.label ?? st.name} ${st.season}: ${pts.length} fixes, peak ${peak} m/s (${pts.find((p) => p.wind === peak)?.agency})`);
    }
    record({
      id: "tracks-ibtracs", file: "geo/track/tracks.json", source: `${base}/ibtracs.<basin|last3years>.list.v04r01.csv`, versionOrDate: "IBTrACS v04r01",
      license: "Public domain (NOAA NCEI); cite Knapp et al. 2010", attribution: "NOAA IBTrACS v04r01",
      crs: "EPSG:4326", resolution: "3-hourly fixes plus landfall fixes",
      processing: "TRACK_TYPE main; wind = CMA_WIND → WMO_WIND → USA_WIND (kt × 0.5144 → m/s); landfall = first fix with DIST2LAND 0; positions LAT/LON (IBTrACS combined)",
    });
  } else if (tk.source === "file") {
    // CSV header: id,lng,lat,time[,value]; one row per fix.
    const [head, ...rows] = (await readFile(join(ROOT, tk.file), "utf8")).trim().split(/\r?\n/);
    const cols = head.split(",").map((v) => v.trim().toLowerCase());
    const at = (n) => cols.findIndex((c) => n.includes(c));
    const [iId, iLng, iLat, iT, iV] = [at(["id", "name", "名称"]), at(["lng", "lon", "longitude", "经度"]), at(["lat", "latitude", "纬度"]), at(["time", "date", "时间", "日期"]), at(["value", "wind", "数值"])];
    if (iLng < 0 || iLat < 0 || iT < 0) throw new Error(`track.file: header needs lng, lat and time (got: ${head})`);
    const by = new Map();
    for (const r of rows) {
      const c = r.split(",").map((v) => v.trim());
      const [lng, lat] = wgs([Number(c[iLng]), Number(c[iLat])], tk.crs);
      const id = iId >= 0 ? c[iId] : "track";
      if (!by.has(id)) by.set(id, []);
      by.get(id).push({ t: /^\d+$/.test(c[iT]) ? Number(c[iT]) : Date.parse(c[iT]), lng, lat, wind: iV >= 0 ? Number(c[iV]) : null, pres: null, landfall: false });
    }
    for (const [id, pts] of by) storms.push({ id, label: id, points: pts.sort((a, b) => a.t - b.t) });
    record({ id: "tracks-file", file: "geo/track/tracks.json", source: tk.file, license: "see your data", attribution: tk.attribution });
  } else {
    throw new Error(`track.source must be "ibtracs" or "file" (got "${tk.source}")`);
  }
  const all = storms.flatMap((st) => st.points.map((p) => [p.lng, p.lat]));
  let bbox = tk.bbox ?? bboxOf(all);
  if (!tk.bbox) {
    // Track plus 4° all round (room for the symbol and labels), at least 12° each way.
    const [w, s2, e, n] = bbox;
    const cx = (w + e) / 2, cy = (s2 + n) / 2;
    const hw = Math.max(6, (e - w) / 2 + 4), hh = Math.max(6, (n - s2) / 2 + 4);
    bbox = [cx - hw, Math.max(-80, cy - hh), cx + hw, Math.min(80, cy + hh)];
  }
  const clip = [bbox[0] - 25, Math.max(-85, bbox[1] - 25), bbox[2] + 25, Math.min(85, bbox[3] + 25)];
  const land = clipPolygons(await neGeojson("ne_50m_land"), clip).features;
  record({ id: "ne-50m-land", file: "geo/cache/ne_50m_land.geojson", source: "Natural Earth", license: "Public domain", attribution: "Natural Earth", crs: "EPSG:4326", resolution: "1:50m" });
  const china = tk.chinaProvinces ? (await datav("100000")).features : [];
  await save(join(GEO, "track/tracks.json"), {
    bbox, storms, land: turf.featureCollection(land), china: turf.featureCollection(china),
    cities: (tk.cities ?? []).map((ci) => ({ ...ci, coord: wgs(ci.coord, ci.crs ?? tk.crs) })),
  });
}

// ---------- City plan: districts (DataV) + metro network (OSM via Overpass) ----------
async function overpass(query) {
  // Public Overpass servers are often busy (502/504/429); a few rounds with backoff usually get through.
  const mirrors = ["https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"];
  let last;
  for (let round = 0; round < 4; round++) {
    for (const url of mirrors) {
      try {
        const r = await fetch(url, {
          method: "POST", headers: { "User-Agent": UA, Accept: "application/json", "Content-Type": "application/x-www-form-urlencoded" },
          body: `data=${encodeURIComponent(query)}`, signal: AbortSignal.timeout(200_000),
        });
        if (!r.ok) throw new Error(`${r.status} ${(await r.text()).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").slice(0, 120)}`);
        return await r.json();
      } catch (e) {
        last = e;
        console.log(`  retrying another Overpass server (${new URL(url).host}: ${e.message})`);
      }
    }
    await new Promise((res) => setTimeout(res, 15_000 * (round + 1)));
  }
  throw new Error(`Overpass failed after retries: ${last?.message}. Try again later.`);
}

if (want("cityplan")) {
  const cp = cfg.cityPlan;
  const code = String(cp.city);
  const districts = await datav(code);
  const units = districts.features.filter((f) => !String(f.properties.adcode).endsWith("_JD"));
  const bbox = bboxOf(units.flatMap((f) => turf.coordAll(f)));
  const { shortName } = await import("./lib/china-names.mjs");
  const known = new Set(units.flatMap((f) => [f.properties.name, shortName(f.properties.name)]));
  const bad = (cp.highlight ?? []).filter((n) => !known.has(n));
  if (bad.length) throw new Error(`cityPlan.highlight: no district ${bad.join("、")} in ${code}. Use: ${units.map((f) => f.properties.name).join(" ")}`);

  let lines = [];
  let interchanges = [];
  if (cp.metro?.enabled !== false) {
    const out = join(GEO, `cache/metro-${code}.json`);
    await restoreFromCache(out);
    let osm = await readJson(out, null);
    const routes = (cp.metro?.routes ?? ["subway", "light_rail"]).join("|");
    const key = JSON.stringify([bbox, routes]);
    if (!osm || osm.key !== key) {
      console.log("OSM metro network (Overpass)");
      const b = `${bbox[1]},${bbox[0]},${bbox[3]},${bbox[2]}`;
      osm = await overpass(`[out:json][timeout:200];rel["route"~"^(${routes})$"](${b})->.r;.r out geom;node(r.r)->.n;.n out;`);
      osm.key = key;
      await saveCached(out, osm);
    }
    const nodes = new Map(osm.elements.filter((e) => e.type === "node").map((n) => [n.id, n]));
    let rels = osm.elements.filter((e) => e.type === "relation");
    if (cp.metro?.network) {
      const re = new RegExp(cp.metro.network);
      rels = rels.filter((r) => re.test(r.tags.network ?? "") || re.test(r.tags.operator ?? ""));
    }
    if (!rels.length) {
      const nets = [...new Set(osm.elements.filter((e) => e.type === "relation").map((r) => r.tags.network))].join(" / ");
      throw new Error(`cityPlan.metro: no routes${cp.metro?.network ? ` matching network "${cp.metro.network}"` : ""}. Networks here: ${nets}`);
    }
    const labelOf = (t) => {
      const ref = (t.ref ?? "").trim();
      if (/^\d+$/.test(ref)) return ZH ? `${ref}号线` : `Line ${ref}`;
      const nm = (t[NAME_TAG] ?? t.name ?? ref).split(/[:：]/)[0].replace(t.network ?? "", "").replace(/^地铁/, "").trim();
      return nm || ref;
    };
    const groups = new Map();
    for (const r of rels) {
      const k = `${r.tags.network ?? ""}|${(r.tags.ref ?? "").trim() || labelOf(r.tags)}`;
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(r);
    }
    const palette = ["#e6194b", "#3cb44b", "#ffe119", "#4363d8", "#f58231", "#911eb4", "#46f0f0", "#f032e6", "#bcf60c", "#fabebe", "#008080", "#e6beff"];
    let pi = 0;
    for (const [k, rs] of groups) {
      // One direction (the relation with the most track ways), ways chained in member order.
      const ways = (r) => r.members.filter((m) => m.type === "way" && m.geometry && !/platform/.test(m.role));
      const r = rs.sort((a, b) => ways(b).length - ways(a).length)[0];
      const parts = [];
      let cur = null;
      const d = (a, b) => turf.distance(a, b, { units: "meters" });
      for (const m of ways(r)) {
        let g = m.geometry.map((p) => [p.lon, p.lat]);
        if (cur) {
          const end = cur[cur.length - 1];
          const [ds, de] = [d(end, g[0]), d(end, g[g.length - 1])];
          if (de < ds) g = g.reverse();
          if (Math.min(ds, de) > 300) {
            // First way may be backwards: try flipping the current chain once.
            if (cur.length && parts.length === 0 && Math.min(d(cur[0], g[0]), d(cur[0], g[g.length - 1])) <= 300) {
              cur.reverse();
              if (d(cur[cur.length - 1], g[g.length - 1]) < d(cur[cur.length - 1], g[0])) g = g.reverse();
            } else {
              parts.push(cur);
              cur = g;
              continue;
            }
          }
          cur.push(...g.slice(1));
        } else cur = g;
      }
      if (cur) parts.push(cur);
      if (!parts.length) continue;
      const stops = [];
      for (const m of r.members) {
        if (m.type !== "node" || !/^stop/.test(m.role)) continue;
        const n = nodes.get(m.ref);
        const name = n?.tags?.[NAME_TAG] ?? n?.tags?.name;
        if (n && name && !stops.some((x) => x.name === name)) stops.push({ name: name.replace(/站$/, ""), coord: [n.lon, n.lat] });
      }
      const lengthKm = parts.reduce((a, p) => a + (p.length > 1 ? turf.length(turf.lineString(p)) : 0), 0);
      lines.push({
        key: k, label: labelOf(r.tags), ref: (r.tags.ref ?? "").trim(), color: r.tags.colour ?? palette[pi++ % palette.length],
        coords: parts.map((p) => p.map(([x, y]) => [Math.round(x * 1e5) / 1e5, Math.round(y * 1e5) / 1e5])), lengthKm: Math.round(lengthKm * 10) / 10, stations: stops,
      });
    }
    const num = (l) => (/^\d+$/.test(l.ref) ? Number(l.ref) : 1000);
    lines.sort((a, b) => num(a) - num(b) || a.label.localeCompare(b.label, LOCALE));
    // Through-running services (e.g. "2&8号线") repeat whole lines; OSM often keeps both. A line lying ≥ 90 % on one
    // longer line is a duplicate of part of it and is dropped (the longer one is usually the up-to-date service).
    lines = lines.filter((l) => {
      const samples = l.coords.flat().filter((_, i) => i % 4 === 0);
      for (const o of lines) {
        if (o === l || o.lengthKm <= l.lengthKm) continue;
        const near = samples.filter((pt) => o.coords.some((part) => part.length > 1 && turf.pointToLineDistance(pt, turf.lineString(part), { units: "meters" }) < 60)).length;
        if (near / samples.length >= 0.9) {
          console.log(`  ${l.label} lies on ${o.label} (${Math.round((near / samples.length) * 100)} %), dropped as a duplicate`);
          return false;
        }
      }
      return true;
    });
    if (cp.metro?.only?.length) lines = lines.filter((l) => cp.metro.only.includes(l.label) || cp.metro.only.includes(l.ref));
    // Interchanges: same station name on two or more lines (or within 300 m).
    const byName = new Map();
    for (const l of lines) for (const st of l.stations) {
      const hit = [...byName.values()].find((x) => x.name === st.name || turf.distance(x.coord, st.coord, { units: "meters" }) < 300);
      if (hit) { if (!hit.lines.includes(l.key)) hit.lines.push(l.key); } else byName.set(`${st.name}@${l.key}`, { name: st.name, coord: st.coord, lines: [l.key] });
    }
    interchanges = [...byName.values()].filter((x) => x.lines.length > 1);
    console.log(`  metro: ${lines.length} lines, ${Math.round(lines.reduce((a, l) => a + l.lengthKm, 0))} km (one direction), ${interchanges.length} interchanges`);
    record({
      id: "metro-osm", file: "geo/cityplan/data.json", source: "OpenStreetMap via Overpass API (route=subway|light_rail relations)",
      versionOrDate: new Date().toISOString().slice(0, 10), license: "ODbL (OpenStreetMap)", attribution: "© OpenStreetMap contributors",
      crs: "EPSG:4326", processing: "one direction per line, member ways chained; colour from the colour tag; interchanges = same name or < 300 m",
      note: "OSM may lag behind openings; check the line list against the operator before publishing.",
    });
  }
  await save(join(GEO, "cityplan/data.json"), { code, lines, interchanges, labels: (cp.labels ?? []).map((l) => ({ ...l, coord: wgs(l.coord, l.crs ?? cp.crs) })) });
}

// ---------- Location rings: distance rings around one city, lines to the cities around it ----------
if (want("rings")) {
  const rg = cfg.rings;
  const center = wgs(rg.center.coord, rg.center.crs ?? rg.crs);
  const maxKm = Math.max(...rg.rings.map((r) => r.km));
  const bbox = turf.bbox(turf.circle(center, maxKm * 1.3, { units: "kilometers", steps: 128 }));
  const clip = [bbox[0] - 1, Math.max(-85, bbox[1] - 1), bbox[2] + 1, Math.min(85, bbox[3] + 1)];
  const res = maxKm > 1500 ? "110m" : maxKm > 400 ? "50m" : "10m";
  const land = clipPolygons(await neGeojson(`ne_${res}_land`), clip).features;
  record({ id: `ne-${res}-land`, file: `geo/cache/ne_${res}_land.geojson`, source: "Natural Earth", license: "Public domain", attribution: "Natural Earth", crs: "EPSG:4326" });
  // China: the prefecture-level units of every province the frame touches give the "city cluster" texture.
  let units = [];
  if (rg.basemap === "china") {
    const provinces = (await datav("100000")).features.filter((f) => !String(f.properties.adcode).endsWith("_JD"));
    const frame = turf.bboxPolygon(clip);
    for (const p of provinces) {
      if (!turf.booleanIntersects(p, frame)) continue;
      const code = String(p.properties.adcode);
      let children = null;
      try { children = (await datav(code)).features.filter((f) => !String(f.properties.adcode).endsWith("_JD")); } catch { /* no finer level published */ }
      units.push(...(children?.length ? children : [p]).filter((f) => turf.booleanIntersects(f, frame)).map((f) => ({ ...f, properties: { adcode: f.properties.adcode, name: f.properties.name, parent: code } })));
    }
  }
  let highlight = null;
  if (rg.highlight) {
    const code = String(rg.highlight);
    const parent = code.endsWith("0000") ? "100000" : `${code.slice(0, 2)}0000`;
    highlight = (await datav(parent)).features.find((f) => String(f.properties.adcode) === code) ?? null;
    if (!highlight) throw new Error(`rings.highlight: adcode ${code} not found under ${parent}`);
  }
  const targets = rg.targets.map((t) => {
    const coord = wgs(t.coord, t.crs ?? rg.crs);
    const km = turf.distance(center, coord, { units: "kilometers" });
    if (km > maxKm * 1.25) console.warn(`  ! rings target ${t.name} is ${Math.round(km)} km away, outside the outer ring; it will sit at the frame edge.`);
    return { ...t, coord, km: Math.round(km) };
  });
  await save(join(GEO, "rings/data.json"), { center, maxKm, bbox: clip, land: turf.featureCollection(land), units: turf.featureCollection(units), highlight, targets });
  console.log(`  rings: ${targets.length} targets, ${units.length} boundary units`);
}

// ---------- Globe network: a dot-matrix Earth and a hub linked to offices worldwide ----------
if (want("network")) {
  const nw = cfg.network;
  const step = nw.dotDegrees ?? 1.2;
  const land = (await neGeojson("ne_110m_land")).features.map((f) => ({ f, b: turf.bbox(f) }));
  record({ id: "ne-110m-land", file: "geo/cache/ne_110m_land.geojson", source: "Natural Earth", license: "Public domain", attribution: "Natural Earth", crs: "EPSG:4326" });
  const dots = [];
  for (let lat = -58; lat <= 82; lat += step) {
    // Equal spacing on the sphere: fewer dots per row towards the poles.
    const dLng = step / Math.max(0.2, Math.cos((lat * Math.PI) / 180));
    for (let lng = -180; lng < 180; lng += dLng) {
      const hit = land.some(({ f, b }) => lng >= b[0] && lng <= b[2] && lat >= b[1] && lat <= b[3] && turf.booleanPointInPolygon([lng, lat], f));
      if (hit) dots.push([Math.round(lng * 100) / 100, Math.round(lat * 100) / 100]);
    }
  }
  const at = (p) => ({ ...p, coord: wgs(p.coord, p.crs ?? nw.crs) });
  await save(join(GEO, "network/data.json"), { dots, hub: at(nw.hub), nodes: nw.nodes.map(at) });
  console.log(`  network: ${dots.length} land dots, ${nw.nodes.length} nodes`);
}

// ---------- Dashboard: a region map with fly lines, framed by KPI panels ----------
if (want("dashboard")) {
  const db = cfg.dashboard;
  const region = String(db.region);
  if (region !== "100000") await datav("100000");
  const fc = await datav(region);
  const units = fc.features.filter((f) => !String(f.properties.adcode).endsWith("_JD"));
  const box = bboxOf(units.flatMap((f) => turf.coordAll(f)));
  const at = (p) => {
    const coord = wgs(p.coord, p.crs ?? db.crs);
    if (coord[0] < box[0] || coord[0] > box[2] || coord[1] < box[1] || coord[1] > box[3]) console.warn(`  ! dashboard: ${p.name} ${coord} is outside region ${region}.`);
    return { ...p, coord };
  };
  await save(join(GEO, "dashboard/data.json"), { region, hub: db.hub ? at(db.hub) : null, targets: (db.targets ?? []).map(at) });
  console.log(`  dashboard: ${db.targets?.length ?? 0} fly lines on ${region}`);
}

// ---------- Map layers: lines / points / areas from OSM or a file, on a chosen basemap, revealed over time ----------
/** Minimal CSV: header row, comma separated, double quotes for fields containing commas. */
function parseCsv(text) {
  const rows = [];
  for (const line of text.replace(/^\uFEFF/, "").split(/\r?\n/)) {
    if (!line.trim()) continue;
    const cells = [];
    let cur = "", q = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (q) {
        if (ch === '"' && line[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch;
      } else if (ch === '"') q = true;
      else if (ch === ",") { cells.push(cur.trim()); cur = ""; } else cur += ch;
    }
    cells.push(cur.trim());
    rows.push(cells);
  }
  const [head, ...body] = rows;
  return body.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""])));
}
/** 2014, "2014", "2014-06", "2014-06-18" → fractional year (2014.46…), so lines open in date order within a year. */
function toYear(v) {
  if (typeof v === "number" && Number.isFinite(v)) return v;
  const m = String(v ?? "").match(/^\s*(\d{4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?/);
  if (!m) return null;
  const [y, mo, d] = [Number(m[1]), Number(m[2] ?? 1), Number(m[3] ?? 1)];
  return y + ((mo - 1) * 30.44 + (d - 1)) / 365.25;
}

/**
 * Corridor length of each line feature (properties._km): sampled every 100 m, a sample within 60 m of one already
 * counted is skipped, so parallel tracks and repeated segments count once, credited to the earliest feature
 * (features are taken in order of properties._t).
 */
function corridorKm(feats) {
  const STEP = 0.1, R = 0.06, CELL = R / 111.32;
  const grid = new Map();
  const keyOf = (gx, gy) => `${gx},${gy}`;
  const counted = ([x, y]) => {
    const k = Math.cos((y * Math.PI) / 180);
    const [gx, gy] = [Math.floor((x * k) / CELL), Math.floor(y / CELL)];
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
      for (const [px, py] of grid.get(keyOf(gx + dx, gy + dy)) ?? []) if (Math.hypot((px - x) * k, py - y) * 111.32 < R) return true;
    }
    const cell = grid.get(keyOf(gx, gy)) ?? [];
    cell.push([x, y]);
    grid.set(keyOf(gx, gy), cell);
    return false;
  };
  for (const f of [...feats].sort((a, b) => (a.properties._t ?? 0) - (b.properties._t ?? 0))) {
    f.properties._km = 0;
    for (const part of f.geometry.coordinates) {
      let carry = 0;
      for (let i = 1; i < part.length; i++) {
        const [a, b] = [part[i - 1], part[i]];
        const seg = turf.distance(a, b);
        for (let d = carry; d < seg; d += STEP) {
          const p = [a[0] + ((b[0] - a[0]) * d) / seg, a[1] + ((b[1] - a[1]) * d) / seg];
          if (!counted(p)) f.properties._km += STEP;
        }
        carry = (carry - seg) % STEP;
        if (carry < 0) carry += STEP;
      }
    }
  }
}

if (want("layers")) {
  const ly = cfg.layers;
  const { createHash } = await import("node:crypto");
  const { layersCamera, viewBBox, LAYER_SAMPLES } = await import("./lib/layers.mjs");
  const { tilesForCamera } = await import("./lib/space.mjs");
  const { shortName } = await import("./lib/china-names.mjs");
  const BASEMAPS = ["imagery", "terrain", "map", "plain"];
  const KINDS = { line: ["LineString", "MultiLineString"], point: ["Point"], area: ["Polygon", "MultiPolygon"] };
  if (!BASEMAPS.includes(ly.basemap)) throw new Error(`layers.basemap: one of ${BASEMAPS.join(" ")}`);
  if (!Array.isArray(ly.layers) || !ly.layers.length) throw new Error("layers.layers: at least one layer");
  if (!Array.isArray(ly.camera) || !ly.camera.length) throw new Error("layers.camera: at least one keyframe ({fit} or {center, zoom})");
  const crsOf = (o) => o?.crs ?? ly.crs;
  const box = ly.bbox ? [...wgs(ly.bbox.slice(0, 2), ly.crs), ...wgs(ly.bbox.slice(2), ly.crs)] : null;

  // Outline: the provinces of China / the prefectures of one province (DataV), or the world's countries.
  const ol = typeof ly.outline === "string" ? { of: ly.outline } : ly.outline ?? null;
  let outline = null, outlineBox = null, outlineLabels = [];
  if (ol) {
    let feats;
    if (ol.of === "world") {
      const fc = await neGeojson("ne_50m_admin_0_countries");
      record({ id: "ne-50m-countries", file: "geo/cache/ne_50m_admin_0_countries.geojson", source: "Natural Earth", license: "Public domain", attribution: "Natural Earth", crs: "EPSG:4326" });
      feats = fc.features.map((f) => {
        const p = f.properties;
        const iso = [p.ISO_A3_EH, p.ISO_A3, p.ADM0_A3].find((v) => v && v !== "-99");
        const name = ZH ? zhName(iso, p.NAME_ZH, cfg.names) : p.NAME;
        return turf.feature(turf.simplify(f, { tolerance: 0.02 }).geometry, { name, short: name, label: [p.LABEL_X, p.LABEL_Y] });
      });
      outlineBox = [-180, -60, 180, 84];
    } else {
      const code = ol.of === "china" ? "100000" : String(ol.of);
      if (!/^\d{6}$/.test(code)) throw new Error(`layers.outline.of: "china", "world" or a 6-digit adcode (got ${ol.of})`);
      const fc = await datav(code);
      feats = fc.features.map((f) => {
        const dash = String(f.properties.adcode).endsWith("_JD");
        const name = dash ? "" : f.properties.name;
        return turf.feature(f.geometry, { name, short: shortName(name), dash, label: f.properties.centroid ?? f.properties.center ?? null });
      });
      // The whole of China includes the South China Sea islands.
      outlineBox = code === "100000" ? [73.5, 3.5, 135.1, 53.6] : bboxOf(feats.filter((f) => !f.properties.dash).flatMap((f) => turf.coordAll(f)));
    }
    const hl = new Set(ol.highlight ?? []);
    const named = new Set(feats.flatMap((f) => [f.properties.name, f.properties.short]));
    const bad = [...hl].filter((n) => !named.has(n));
    if (bad.length) throw new Error(`layers.outline.highlight: no unit ${bad.join("、")}. Use: ${feats.filter((f) => f.properties.name).map((f) => f.properties.short).join(" ")}`);
    for (const f of feats) f.properties.hl = hl.has(f.properties.name) || hl.has(f.properties.short);
    outline = turf.featureCollection(feats.map((f) => turf.feature(f.geometry, { hl: f.properties.hl, dash: !!f.properties.dash })));
    if (ol.labels) outlineLabels = feats.filter((f) => f.properties.name && f.properties.label).map((f) => ({ name: f.properties.short, coord: f.properties.label, hl: f.properties.hl }));
    await save(join(GEO, "layers/outline.geojson"), outline);
  }
  const highlight = outline?.features.filter((f) => f.properties.hl).map((f) => ({ f, b: turf.bbox(f) })) ?? [];
  if (!highlight.length && ly.counter?.within === "highlight") throw new Error('layers.counter.within: "highlight" needs layers.outline.highlight');
  const inside = (p) => highlight.some(({ f, b }) => p[0] >= b[0] && p[0] <= b[2] && p[1] >= b[1] && p[1] <= b[3] && turf.booleanPointInPolygon(p, f));

  // OSM: the box is queried in cells (cached one by one) so large areas neither time out nor start over.
  const osmFeatures = async (q, kind, where) => {
    if (!box) throw new Error(`${where}: an osm source needs "layers.bbox": [west, south, east, north]`);
    if (!/^(node|way|rel|relation|nwr|nw|nr|wr)\s*\[/.test(q)) throw new Error(`${where}.source.osm: one Overpass selector, e.g. way[railway=rail][highspeed=yes] (got ${q})`);
    const step = ly.osmCellDegrees ?? 4;
    const cells = [];
    for (let x = box[0]; x < box[2] - 1e-9; x += step) for (let y = box[1]; y < box[3] - 1e-9; y += step) cells.push([x, y, Math.min(x + step, box[2]), Math.min(y + step, box[3])]);
    const els = new Map();
    for (const [k, c] of cells.entries()) {
      const file = join(GEO, `cache/layers-osm/${createHash("sha1").update(JSON.stringify([q, c])).digest("hex").slice(0, 16)}.json`);
      await restoreFromCache(file);
      let res = await readJson(file, null);
      if (!res) {
        console.log(`  Overpass ${q} · cell ${k + 1}/${cells.length}`);
        const r = await overpass(`[out:json][timeout:200];${q}(${c[1]},${c[0]},${c[3]},${c[2]});out tags geom;`);
        const pts = (g) => g?.filter(Boolean).map((p) => [Math.round(p.lon * 1e6) / 1e6, Math.round(p.lat * 1e6) / 1e6]);
        res = r.elements.map((e) => ({
          type: e.type, id: e.id, tags: e.tags ?? {}, coord: e.type === "node" ? [e.lon, e.lat] : undefined,
          geometry: pts(e.geometry), parts: e.members?.filter((m) => m.geometry).map((m) => pts(m.geometry)),
        }));
        await saveCached(file, res);
      }
      for (const e of res) els.set(`${e.type}/${e.id}`, e);
    }
    const out = [];
    for (const e of els.values()) {
      const props = { ...e.tags, name: e.tags[NAME_TAG] ?? e.tags.name ?? "" };
      if (e.coord) out.push(turf.point(e.coord, props));
      else if (e.geometry?.length > 1) {
        const g = e.geometry;
        const closed = g.length > 3 && g[0][0] === g[g.length - 1][0] && g[0][1] === g[g.length - 1][1];
        out.push(closed && kind === "area" ? turf.polygon([g], props) : turf.lineString(g, props));
      } else if (e.parts?.length) out.push(turf.multiLineString(e.parts.filter((p) => p.length > 1), props));
    }
    record({
      id: `layers-osm-${createHash("sha1").update(q).digest("hex").slice(0, 8)}`, file: "geo/layers/", source: `OpenStreetMap via Overpass API: ${q} in ${box.join(",")}`,
      versionOrDate: new Date().toISOString().slice(0, 10), license: "ODbL (OpenStreetMap)", attribution: "© OpenStreetMap contributors", crs: "EPSG:4326",
      note: "OSM may lag behind openings and dates (start_date) can be missing; check against an official list before publishing.",
    });
    return out;
  };
  const fileFeatures = async (src, where) => {
    const p = join(ROOT, src.file);
    const text = await readFile(p, "utf8").catch(() => { throw new Error(`${where}.source.file: cannot read ${src.file} (path relative to the project)`); });
    const crs = src.crs ?? ly.crs;
    let feats;
    if (/\.(geo)?json$/i.test(src.file)) {
      const fc = JSON.parse(text);
      feats = (fc.type === "FeatureCollection" ? fc.features : [fc]).filter((f) => f.geometry);
      const walk = (c) => (typeof c[0] === "number" ? wgs(c, crs) : c.map(walk));
      for (const f of feats) f.geometry.coordinates = walk(f.geometry.coordinates);
    } else if (/\.csv$/i.test(src.file)) {
      const rows = parseCsv(text);
      const pick = (r, names) => names.find((n) => n in r);
      const lngKey = src.lng ?? pick(rows[0] ?? {}, ["lng", "lon", "longitude", "经度", "x"]);
      const latKey = src.lat ?? pick(rows[0] ?? {}, ["lat", "latitude", "纬度", "y"]);
      if (!lngKey || !latKey) throw new Error(`${where}.source.file: CSV needs lng/lat columns (or set source.lng / source.lat)`);
      feats = rows.map((r, i) => {
        const c = [Number(r[lngKey]), Number(r[latKey])];
        if (!c.every(Number.isFinite)) throw new Error(`${where}.source.file: row ${i + 2} has no valid ${lngKey}/${latKey}`);
        const props = Object.fromEntries(Object.entries(r).map(([k, v]) => [k, v !== "" && Number.isFinite(Number(v)) ? Number(v) : v]));
        return turf.point(wgs(c, crs), props);
      });
    } else throw new Error(`${where}.source.file: .geojson, .json or .csv`);
    record({
      id: `layers-file-${src.file}`, file: "geo/layers/", source: src.file, versionOrDate: src.date ?? "see source",
      license: src.license ?? "see source", attribution: src.attribution ?? "see source", crs: `${crs ?? "wgs84"} → WGS-84`,
    });
    return feats;
  };

  const layersOut = [];
  const allCoords = [];
  for (const [i, L] of ly.layers.entries()) {
    const where = `layers.layers[${i}]`;
    if (!KINDS[L.kind]) throw new Error(`${where}.kind: one of ${Object.keys(KINDS).join(" ")}`);
    const src = L.source ?? {};
    let feats = src.osm ? await osmFeatures(src.osm, L.kind, where) : src.file ? await fileFeatures(src, where) : null;
    if (!feats) throw new Error(`${where}.source: {"osm": "<Overpass selector>"} or {"file": "<path>.geojson|.csv"}`);
    if (L.kind === "point") feats = feats.map((f) => (f.geometry.type === "Point" ? f : turf.feature(turf.pointOnFeature(f).geometry, f.properties)));
    const other = feats.filter((f) => !KINDS[L.kind].includes(f.geometry.type)).length;
    feats = feats.filter((f) => KINDS[L.kind].includes(f.geometry.type));
    if (other) console.log(`  ${where}: ${other} features are not ${L.kind}s, skipped`);
    if (!feats.length) throw new Error(`${where}: no ${L.kind} features${src.osm ? " in the box (check the selector on overpass-turbo.eu)" : ""}`);
    const km = (f) => (L.kind === "line" ? turf.length(f) : 0);

    // Reveal clock per feature: a date/year field, the order of the data, or progress along the lines.
    const r = L.reveal ? { ...L.reveal } : null;
    if (r && !r.by) throw new Error(`${where}.reveal.by: a date/year field name, "order" or "along"`);
    if (r?.by === "order") {
      const key = (f) => { const v = f.properties[r.sortBy]; return typeof v === "number" ? v : toYear(v) ?? Number(v); };
      if (r.sortBy) feats.sort((a, b) => key(a) - key(b));
      feats.forEach((f, k) => (f.properties._t = k));
    } else if (r && r.by !== "along") {
      for (const f of feats) f.properties._t = toYear(f.properties[r.by]);
      if (r.fill) {
        // Features without a date take the most common date of features sharing the same `fill` value (e.g. the line name).
        const votes = new Map();
        for (const f of feats) {
          const k = f.properties[r.fill];
          if (f.properties._t === null || !k) continue;
          const m = votes.get(k) ?? new Map();
          m.set(f.properties._t, (m.get(f.properties._t) ?? 0) + km(f) + 1);
          votes.set(k, m);
        }
        for (const f of feats) {
          const m = votes.get(f.properties[r.fill]);
          if (f.properties._t === null && m) f.properties._t = [...m.entries()].sort((a, b) => b[1] - a[1])[0][0];
        }
      }
      const undated = feats.filter((f) => f.properties._t === null);
      if (undated.length) {
        const what = L.kind === "line" ? `${Math.round(undated.reduce((a, f) => a + km(f), 0))} km` : `${undated.length} features`;
        const missing = r.missing ?? "drop";
        if (!["drop", "start", "end"].includes(missing)) throw new Error(`${where}.reveal.missing: drop, start or end`);
        console.warn(`  ! ${where}: ${what} without "${r.by}"${r.fill ? ` (even after filling by "${r.fill}")` : ""} → ${missing}`);
        if (missing === "drop") feats = feats.filter((f) => f.properties._t !== null);
        if (!feats.length) throw new Error(`${where}: no feature has a usable "${r.by}"`);
      }
      const dated = feats.map((f) => f.properties._t).filter((t) => t !== null);
      const [lo, hi] = [Math.min(...dated), Math.max(...dated)];
      for (const f of feats) if (f.properties._t === null) f.properties._t = r.missing === "end" ? hi : lo;
    }
    if (r && r.by !== "along") {
      const ts = feats.map((f) => f.properties._t);
      r.from = r.from ?? Math.floor(Math.min(...ts));
      r.to = r.to ?? Math.max(...ts);
      if (!(r.to > r.from)) r.to = r.from + 1;
    }
    if (r?.by === "along") Object.assign(r, { from: 0, to: 1 });

    // Lines: segments of one name and one date merge into a feature, then get simplified to the scale of the box.
    const span = (() => { const b = turf.bbox(turf.featureCollection(feats)); return Math.max(b[2] - b[0], b[3] - b[1]); })();
    const tolerance = span / 4000;
    if (L.kind === "line") {
      // With a highlighted unit, lines are cut where they cross its boundary: parts outside can be dimmed or hidden.
      const outside = L.outside ?? "show";
      if (!["show", "dim", "hide"].includes(outside)) throw new Error(`${where}.outside: show, dim or hide`);
      if (highlight.length) {
        const runs = [];
        for (const f of feats) {
          for (const part of f.geometry.type === "LineString" ? [f.geometry.coordinates] : f.geometry.coordinates) {
            let run = [part[0]], state = inside(part[0]);
            for (let k = 1; k < part.length; k++) {
              const now = inside(part[k]);
              run.push(part[k]);
              if (now !== state) {
                runs.push(turf.lineString(run, { ...f.properties, _in: state }));
                [run, state] = [[part[k]], now];
              }
            }
            if (run.length > 1) runs.push(turf.lineString(run, { ...f.properties, _in: state }));
          }
        }
        feats = outside === "hide" ? runs.filter((f) => f.properties._in) : runs;
        if (!feats.length) throw new Error(`${where}: no line inside the highlight`);
      }
      const groups = new Map();
      for (const f of feats) {
        const k = `${f.properties.name ?? ""}|${f.properties._t ?? ""}|${f.properties._in ?? ""}`;
        const g = groups.get(k) ?? { props: f.properties, parts: [] };
        g.parts.push(...(f.geometry.type === "LineString" ? [f.geometry.coordinates] : f.geometry.coordinates));
        groups.set(k, g);
      }
      feats = [...groups.values()].map((g) => turf.multiLineString(g.parts, g.props));
      corridorKm(feats);
      feats = feats.map((f) => Object.assign(turf.simplify(f, { tolerance }), { properties: f.properties }));
    } else if (L.kind === "area") feats = feats.map((f) => turf.simplify(f, { tolerance }));

    const labelCfg = L.labels ? { field: "name", top: 10, ...L.labels } : null;
    const round = (c) => (typeof c[0] === "number" ? c.map((v) => Math.round(v * 1e5) / 1e5) : c.map(round));
    const out = feats.map((f) => turf.feature({ type: f.geometry.type, coordinates: round(f.geometry.coordinates) }, {
      ...(f.properties._t !== undefined ? { t: Math.round(f.properties._t * 1000) / 1000 } : {}),
      ...(L.kind === "line" ? { km: Math.round(f.properties._km * 10) / 10 } : {}),
      ...(f.properties._in !== undefined ? { in: f.properties._in } : {}),
    }));
    let labels = [];
    if (labelCfg) {
      const ranked = feats.map((f, k) => ({ f, k })).filter(({ f }) => f.properties[labelCfg.field]);
      if (labelCfg.sortBy) ranked.sort((a, b) => Number(b.f.properties[labelCfg.sortBy] ?? 0) - Number(a.f.properties[labelCfg.sortBy] ?? 0));
      const seen = new Set();
      for (const { f } of ranked) {
        const name = String(f.properties[labelCfg.field]);
        if (seen.has(name)) continue;
        seen.add(name);
        let coord;
        if (L.kind === "line") {
          // Middle of the longest part.
          const part = turf.lineString(f.geometry.coordinates.reduce((a, b) => (turf.length(turf.lineString(b)) > turf.length(turf.lineString(a)) ? b : a)));
          coord = turf.along(part, turf.length(part) / 2).geometry.coordinates;
        } else coord = f.geometry.type === "Point" ? f.geometry.coordinates : turf.pointOnFeature(f).geometry.coordinates;
        labels.push({ name, coord: round(coord), t: f.properties._t ?? null });
        if (labels.length >= labelCfg.top) break;
      }
    }
    await save(join(GEO, `layers/layer-${i}.geojson`), turf.featureCollection(out));
    allCoords.push(...out.flatMap((f) => turf.coordAll(f)));
    const sum = (k) => Math.round(out.reduce((a, f) => a + (f.properties[k] ?? 0), 0));
    const kmIn = Math.round(out.reduce((a, f) => a + (f.properties.in ? f.properties.km : 0), 0));
    const kmText = L.kind === "line" ? `, ${sum("km")} km of corridor${highlight.length ? ` (${kmIn} km inside the highlight)` : ""}` : "";
    console.log(`  ${where} ${L.name ?? ""}: ${out.length} ${L.kind} features${kmText}${r && r.by !== "along" ? `, ${r.by} ${Math.floor(r.from)}–${Math.floor(r.to)}` : ""}`);
    layersOut.push({
      file: `geo/layers/layer-${i}.geojson`, kind: L.kind, name: L.name ?? "", style: L.style ?? {}, outside: L.outside ?? "show",
      reveal: r ? { by: r.by, from: r.from, to: r.to, window: r.window } : null, labels, bbox: bboxOf(out.flatMap((f) => turf.coordAll(f))),
      steps: out.map((f) => [f.properties.t ?? 0, f.properties.km ?? 0, f.properties.in ? f.properties.km : 0]).sort((a, b) => a[0] - b[0]),
    });
  }
  const dataBox = bboxOf(allCoords);

  if (ly.counter) {
    const c = ly.counter;
    const L = layersOut[c.layer ?? 0];
    if (!L) throw new Error(`layers.counter.layer: no layer ${c.layer}`);
    if (!L.reveal || L.reveal.by === "along") throw new Error(`layers.counter: layer ${c.layer ?? 0} needs reveal.by a date field or "order"`);
    if (c.measure && !["length", "count"].includes(c.measure)) throw new Error("layers.counter.measure: length or count");
    if (c.measure === "length" && L.kind !== "line") throw new Error("layers.counter.measure: length needs a line layer");
    if (c.values !== undefined) {
      const bad = Object.entries(c.values).filter(([y, x]) => !/^\d{4}$/.test(y) || typeof x !== "number");
      if (bad.length || Object.keys(c.values).length < 2) throw new Error('layers.counter.values: at least two { "<year>": number } pairs, e.g. { "2010": 672, "2025": 2833 }');
    }
  }

  // Camera keyframes per format: {fit} frames a box below the title, or an explicit {center, zoom}.
  const fitBoxOf = (fit, where) => {
    if (fit === "all") return dataBox;
    if (fit === "bbox") { if (!box) throw new Error(`${where}: fit "bbox" needs layers.bbox`); return box; }
    if (fit === "outline") { if (!outlineBox) throw new Error(`${where}: fit "outline" needs layers.outline`); return outlineBox; }
    if (Number.isInteger(fit) && layersOut[fit]) return layersOut[fit].bbox;
    throw new Error(`${where}.fit: "all", "bbox", "outline" or a layer index`);
  };
  const cameras = {};
  for (const f of cfg.formats) {
    const keys = ly.camera.map((k, j) => {
      const where = `layers.camera[${j}]`;
      const pitch = k.pitch ?? 0;
      if (!(pitch >= 0 && pitch <= 70)) throw new Error(`${where}.pitch: 0–70`);
      if (k.at !== undefined && !(k.at >= 0 && k.at <= 1)) throw new Error(`${where}.at: 0–1 (share of the shot)`);
      if (k.fit === undefined) {
        if (!Array.isArray(k.center) || typeof k.zoom !== "number") throw new Error(`${where}: {"fit": …} or {"center": [lng, lat], "zoom": n}`);
        return { center: wgs(k.center, crsOf(k)), zoom: k.zoom, pitch, bearing: k.bearing ?? 0, at: k.at };
      }
      const b = fitBoxOf(k.fit, where);
      const u = Math.min(f.width, f.height) / 1080;
      // Below the title, above the source line; a pitched view needs a little more room for its far side.
      const top = 230 * u, bottom = 110 * u, pad = (k.padding ?? 40) * u;
      const zoom = fitZoom(b, f.width, f.height - top - bottom, pad) - pitch / 70 * 0.6;
      const mid = project([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2], zoom);
      const center = unproject({ x: mid.x, y: mid.y - (top - bottom) / 2 }, zoom);
      return { center, zoom: zoom + (k.zoomBy ?? 0), pitch, bearing: k.bearing ?? 0, at: k.at };
    });
    for (let j = 1; j < keys.length; j++) if (keys[j].at !== undefined && keys[j - 1].at !== undefined && keys[j].at <= keys[j - 1].at) throw new Error(`layers.camera[${j}].at: must increase`);
    cameras[f.id] = { keys, samples: Array.from({ length: LAYER_SAMPLES + 1 }, (_, s) => layersCamera(keys, s / LAYER_SAMPLES)), f };
  }

  // Basemap tiles for every frame of every format.
  const meta = { basemap: ly.basemap, cameras: {}, layers: layersOut, outline: !!outline, outlineLabels };
  const collect = (fn) => { const m = new Map(); for (const { samples, f } of Object.values(cameras)) for (const c of samples) for (const t of fn(c, f)) m.set(`${t.z}/${t.x}/${t.y}`, t); return [...m.values()]; };
  const zoomRange = (tiles) => [Math.min(...tiles.map((t) => t.z)), Math.max(...tiles.map((t) => t.z))];
  if (ly.basemap === "imagery" || ly.basemap === "terrain") {
    const tiles = collect((c, f) => tilesForCamera(c, Math.max(f.width, f.height), 14));
    const imgStats = await downloadImagery("imagery (layers)", tiles, join(GEO, "imagery/tiles"), 2 * MAX_TILES_PER_SOURCE);
    meta.imagery = zoomRange(tiles);
    recordImagery("layers", meta.imagery, imgStats);
    await writeImageryCredit("layers", imgStats, { terrain: ly.basemap === "terrain" });
  }
  if (!(ly.basemap === "imagery" || ly.basemap === "terrain")) {
    await save(join(GEO, "layers/credit.json"), { text: "" });
  }
  if (ly.basemap === "terrain") {
    const { createDem } = await import("./lib/dem.mjs");
    const zg = 9;
    const tiles = collect((c, f) => [
      ...tilesForCamera({ ...c, zoom: c.zoom - 1 }, Math.max(f.width, f.height), 12),
      ...tilesForBBox([c.center[0], c.center[1], c.center[0], c.center[1]], zg),
    ]);
    await downloadTiles("mapterhorn (layers)", "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp", tiles, join(GEO, "dem/tiles"), "webp", 2 * MAX_TILES_PER_SOURCE);
    meta.dem = zoomRange(tiles);
    meta.exaggeration = ly.exaggeration ?? 1;
    // Ground under the camera centre: the scene sets it explicitly instead of letting MapLibre clamp per frame.
    const dem = createDem(join(GEO, "dem/tiles"), zg);
    for (const cam of Object.values(cameras)) {
      const raw = [];
      for (const c of cam.samples) raw.push(((await dem.at(c.center)) ?? 0) * meta.exaggeration);
      cam.ground = raw.map((_, s) => { const part = raw.slice(Math.max(0, s - 4), s + 5); return Math.round(part.reduce((a, v) => a + v, 0) / part.length); });
    }
    record({
      id: "dem-mapterhorn-layers", file: "geo/dem/tiles/", source: "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp",
      versionOrDate: new Date().toISOString().slice(0, 10), license: "Per upstream source; see mapterhorn.com/attribution",
      attribution: "Mapterhorn", crs: "EPSG:3857 tiles", encoding: "terrarium", zoom: meta.dem, exaggeration: meta.exaggeration,
    });
  }
  if (ly.basemap === "map") {
    const areas = Object.values(cameras).flatMap(({ samples, f }) => samples.map((c) => ({ bbox: viewBBox(c, f.width, f.height), zooms: [Math.floor(c.zoom) - 1, Math.floor(c.zoom)] })));
    await prepareBasemap({ name: "layers", styleUrl: ly.styleUrl ?? BASEMAP_STYLE, attribution: "© OpenFreeMap © OpenMapTiles © OpenStreetMap contributors", areas });
  }
  for (const [id, cam] of Object.entries(cameras)) meta.cameras[id] = { keys: cam.keys, ...(cam.ground ? { ground: cam.ground } : {}) };
  meta.labels = (ly.labels ?? []).map((l) => ({ name: l.name, note: l.note, at: l.at, coord: wgs(l.coord, crsOf(l)) }));
  await save(join(GEO, "layers/meta.json"), meta);
}

await save(join(GEO, "manifest.json"), JSON.stringify(manifest, null, 2));
console.log("OK → public/geo/manifest.json");
if (cacheHits || cacheStores) console.log(`machine cache ${SHARED}: restored ${cacheHits}, newly stored ${cacheStores}`);
