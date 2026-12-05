// Chinese web maps (AMap/Gaode, Tencent, Google China) publish GCJ-02; Baidu publishes BD-09.
// OpenStreetMap, OpenFreeMap, Natural Earth and Mapterhorn are WGS-84; DataV GeoAtlas is GCJ-02
// (fetch-data converts it). Mixing them shifts points by ~300–700 m inside China, enough to put a
// label on the wrong building.
const A = 6378245.0;
const EE = 0.00669342162296594323;

const outOfChina = (lng, lat) => lng < 72.004 || lng > 137.8347 || lat < 0.8293 || lat > 55.8271;

const tLat = (x, y) => {
  let r = -100 + 2 * x + 3 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * Math.sqrt(Math.abs(x));
  r += ((20 * Math.sin(6 * x * Math.PI) + 20 * Math.sin(2 * x * Math.PI)) * 2) / 3;
  r += ((20 * Math.sin(y * Math.PI) + 40 * Math.sin((y / 3) * Math.PI)) * 2) / 3;
  r += ((160 * Math.sin((y / 12) * Math.PI) + 320 * Math.sin((y * Math.PI) / 30)) * 2) / 3;
  return r;
};
const tLng = (x, y) => {
  let r = 300 + x + 2 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * Math.sqrt(Math.abs(x));
  r += ((20 * Math.sin(6 * x * Math.PI) + 20 * Math.sin(2 * x * Math.PI)) * 2) / 3;
  r += ((20 * Math.sin(x * Math.PI) + 40 * Math.sin((x / 3) * Math.PI)) * 2) / 3;
  r += ((150 * Math.sin((x / 12) * Math.PI) + 300 * Math.sin((x / 30) * Math.PI)) * 2) / 3;
  return r;
};

export const wgs84ToGcj02 = ([lng, lat]) => {
  if (outOfChina(lng, lat)) return [lng, lat];
  const rad = (lat / 180) * Math.PI;
  const magic = 1 - EE * Math.sin(rad) ** 2;
  const sq = Math.sqrt(magic);
  const dLat = (tLat(lng - 105, lat - 35) * 180) / (((A * (1 - EE)) / (magic * sq)) * Math.PI);
  const dLng = (tLng(lng - 105, lat - 35) * 180) / ((A / sq) * Math.cos(rad) * Math.PI);
  return [lng + dLng, lat + dLat];
};

/** Iterative inverse; error < 1 cm after a few rounds. */
export const gcj02ToWgs84 = ([lng, lat]) => {
  let w = [lng, lat];
  for (let i = 0; i < 6; i++) {
    const g = wgs84ToGcj02(w);
    w = [w[0] - (g[0] - lng), w[1] - (g[1] - lat)];
  }
  return w;
};

export const bd09ToGcj02 = ([lng, lat]) => {
  const x = lng - 0.0065;
  const y = lat - 0.006;
  const z = Math.sqrt(x * x + y * y) - 0.00002 * Math.sin((y * Math.PI * 3000) / 180);
  const t = Math.atan2(y, x) - 0.000003 * Math.cos((x * Math.PI * 3000) / 180);
  return [z * Math.cos(t), z * Math.sin(t)];
};

/** Normalise a coordinate tagged with its source system to WGS-84. */
export const toWgs84 = (coord, crs = "wgs84") => {
  if (crs === "wgs84") return coord;
  if (crs === "gcj02") return gcj02ToWgs84(coord);
  if (crs === "bd09") return gcj02ToWgs84(bd09ToGcj02(coord));
  throw new Error(`Unknown crs "${crs}" (use wgs84 | gcj02 | bd09)`);
};

// CLI: node scripts/lib/china-coords.mjs gcj02 121.5055 31.2335
if (import.meta.url === `file://${process.argv[1]}`) {
  const [crs, lng, lat] = process.argv.slice(2);
  const [x, y] = toWgs84([Number(lng), Number(lat)], crs);
  console.log(`${x.toFixed(6)}, ${y.toFixed(6)}`);
}
