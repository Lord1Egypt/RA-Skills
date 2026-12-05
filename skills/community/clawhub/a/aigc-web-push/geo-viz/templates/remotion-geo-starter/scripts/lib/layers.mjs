// Camera and reveal clock for the GeoLayers shot. Shared by fetch-data (which tiles every frame needs) and by
// the scene, so the download and the render can never disagree.

/** Camera samples fetch-data takes over the shot to collect tiles. */
export const LAYER_SAMPLES = 120;
/** Default share of the shot the camera holds still at each end, before the first and after the last keyframe. */
const HOLD = 0.08;
/** Slow push-in over the whole shot so no stretch of it is a frozen picture. */
const DRIFT_ZOOM = 0.25;

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
const merc = ([lng, lat]) => [(lng + 180) / 360, (1 - Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) / Math.PI) / 2];
const unmerc = ([x, y]) => [x * 360 - 180, (Math.atan(Math.sinh(Math.PI * (1 - 2 * y))) * 180) / Math.PI];

/** Keyframe times (0..1): each key's `at`, or spread evenly between the holds. */
export const keyTimes = (keys) =>
  keys.map((k, i) => k.at ?? (keys.length === 1 ? 0 : HOLD + ((1 - 2 * HOLD) * i) / (keys.length - 1)));

/**
 * @param {{center:[number,number], zoom:number, pitch?:number, bearing?:number, at?:number}[]} keys resolved keyframes
 * @param {number} t 0..1 over the whole shot
 * @returns {{center:[number,number], zoom:number, pitch:number, bearing:number}}
 */
export function layersCamera(keys, t) {
  const at = keyTimes(keys);
  let i = 0;
  while (i < keys.length - 2 && t > at[i + 1]) i++;
  const a = keys[i];
  const b = keys[Math.min(i + 1, keys.length - 1)];
  const u = a === b ? 0 : ease(clamp01((t - at[i]) / Math.max(1e-6, at[i + 1] - at[i])));
  const zoom = a.zoom + (b.zoom - a.zoom) * u;
  // The centre moves at the pace the view scales, so whatever the camera zooms into holds still on screen.
  const w = Math.abs(b.zoom - a.zoom) < 0.05 ? u : (2 ** -a.zoom - 2 ** -zoom) / (2 ** -a.zoom - 2 ** -b.zoom);
  const [p, q] = [merc(a.center), merc(b.center)];
  let db = (b.bearing ?? 0) - (a.bearing ?? 0);
  if (db > 180) db -= 360;
  if (db < -180) db += 360;
  return {
    center: unmerc([p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w]),
    zoom: zoom + DRIFT_ZOOM * t,
    pitch: (a.pitch ?? 0) + ((b.pitch ?? 0) - (a.pitch ?? 0)) * u,
    bearing: (a.bearing ?? 0) + db * u,
  };
}

/** Default share of the shot over which a reveal runs from its first to its last value. */
export const REVEAL_WINDOW = [0.12, 0.85];

/** The reveal clock at t: a year (or a rank, or 0..1 along the lines), running evenly through the window. */
export const revealValue = (r, t) => {
  const [a, b] = r.window ?? REVEAL_WINDOW;
  return r.from + (r.to - r.from) * clamp01((t - a) / (b - a));
};

/** Lng/lat box a frame can show, padded for pitch and bearing (both sides use the long edge). */
export function viewBBox(cam, width, height) {
  const worldPx = 512 * 2 ** cam.zoom;
  const half = (Math.max(width, height) / 2) * (1.12 + cam.pitch / 45) / worldPx;
  const [x, y] = merc(cam.center);
  const [w, n] = unmerc([x - half, Math.max(0, y - half * (cam.pitch > 20 ? 1.5 : 1))]);
  const [e, s] = unmerc([x + half, Math.min(1, y + half)]);
  return [Math.max(-180, w), Math.max(-85, s), Math.min(180, e), Math.min(85, n)];
}
