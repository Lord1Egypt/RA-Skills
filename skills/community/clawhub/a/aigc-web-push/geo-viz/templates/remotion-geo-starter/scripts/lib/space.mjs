// Camera for the space-to-street shot. Shared by fetch-data (to know which tiles every frame needs)
// and by the SpaceZoom scene, so the download and the render can never disagree.

const smooth = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const easeInOutSine = (t) => -(Math.cos(Math.PI * t) - 1) / 2;

/**
 * @param {{target:[number,number], startCenter?:[number,number], startZoom:number, endZoom:number,
 *   endPitch:number, endBearing:number, spin?:number}} c
 * @param {number} t 0..1 over the whole shot
 * @returns {{center:[number,number], zoom:number, pitch:number, bearing:number}}
 */
export function spaceCamera(c, t) {
  const start = c.startCenter ?? [c.target[0] - 35, Math.max(-60, Math.min(60, c.target[1] * 0.4))];
  // Hold on the turning globe, descend, then a short settle at street level.
  const hold = 0.12, settle = 0.12;
  const u = Math.min(1, Math.max(0, (t - hold) / (1 - hold - settle)));
  const zoom = c.startZoom + (c.endZoom - c.startZoom) * easeInOutSine(u);
  // The globe keeps turning a little during the hold.
  const spin = (c.spin ?? 12) * (1 - Math.min(1, t / hold));
  // Remaining offset shrinks faster than the view does (2^-1.6 per zoom level vs 2^-1), so on screen the
  // target glides steadily to the centre instead of sliding in sideways at the end.
  const v = Math.max(1 - 2 ** (-1.6 * (zoom - c.startZoom)), smooth(0.85, 1, u));
  let dl = c.target[0] - start[0];
  if (dl > 180) dl -= 360;
  if (dl < -180) dl += 360;
  const center = [start[0] - spin + (dl + spin) * v, start[1] + (c.target[1] - start[1]) * v];
  const tilt = smooth(c.endZoom - 4, c.endZoom, zoom);
  return { center, zoom, pitch: c.endPitch * tilt, bearing: c.endBearing * tilt };
}

/**
 * Raster tiles (256 px) a frame can show, padded for pitch and the globe's curvature. MapLibre may pick
 * either neighbouring tile zoom (it rounds, and the globe shifts it with latitude), so both are returned.
 */
export function tilesForCamera(cam, viewport, maxZoom) {
  const tz = Math.max(0, Math.min(maxZoom, Math.ceil(cam.zoom + 1)));
  return [...tilesAt(cam, viewport, tz), ...(tz > 0 ? tilesAt(cam, viewport, tz - 1) : [])];
}

function tilesAt(cam, viewport, tz) {
  const n = 2 ** tz;
  const out = [];
  if (tz <= 4) {
    for (let x = 0; x < n; x++) for (let y = 0; y < n; y++) out.push({ z: tz, x, y });
    return out;
  }
  const worldPx = 512 * 2 ** cam.zoom;
  const k = 1.12 + cam.pitch / 45;
  const [cx, cy] = [((cam.center[0] + 180) / 360) * n, ((1 - Math.log(Math.tan(Math.PI / 4 + (cam.center[1] * Math.PI) / 360)) / Math.PI) / 2) * n];
  // The globe keeps ground scale constant with latitude, so a frame covers 1/cos(lat) more Mercator tiles.
  const half = ((viewport / 2) * k * n) / worldPx / Math.cos((cam.center[1] * Math.PI) / 180);
  for (let x = Math.floor(cx - half); x <= Math.floor(cx + half); x++) {
    for (let y = Math.max(0, Math.floor(cy - half * (cam.pitch > 20 ? 1.5 : 1))); y <= Math.min(n - 1, Math.floor(cy + half)); y++) {
      out.push({ z: tz, x: ((x % n) + n) % n, y });
    }
  }
  return out;
}
