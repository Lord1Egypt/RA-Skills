// Camera for the landmark close-up: circles a real place while closing in, always looking at it. Shared by
// fetch-data (which lifts the camera where the ground under it is too high) and the Landmark scene.

const easeInOutSine = (t) => -(Math.cos(Math.PI * t) - 1) / 2;
const R = 6371.0088;

/** The point `km` from `from` along compass bearing `deg`. */
const destination = ([lng, lat], km, deg) => {
  const r = Math.PI / 180, d = km / R, b = deg * r, p = lat * r;
  const q = Math.asin(Math.sin(p) * Math.cos(d) + Math.cos(p) * Math.sin(d) * Math.cos(b));
  const l = lng * r + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(p), Math.cos(d) - Math.sin(p) * Math.sin(q));
  return [l / r, q / r];
};

/**
 * @param {{startDistanceKm:number, endDistanceKm:number, heading:number, orbitDegrees:number, pitch:number}} c
 * @param {[number, number]} target WGS-84
 * @param {number} t 0..1 over the shot
 * @returns {{cam:[number, number], heading:number, distKm:number, height:number}} heading = where the camera
 *   looks; height = metres above the target's (exaggerated) ground before any lift for terrain.
 */
export function landmarkCamera(c, target, t) {
  const u = easeInOutSine(Math.min(1, Math.max(0, t)));
  // Distance shrinks geometrically, so the approach feels even rather than rushing at the end.
  const distKm = c.startDistanceKm * (c.endDistanceKm / c.startDistanceKm) ** u;
  const heading = c.heading + c.orbitDegrees * u;
  const cam = destination(target, distKm, heading + 180);
  return { cam, heading, distKm, height: (distKm * 1000) / Math.tan((c.pitch * Math.PI) / 180) };
}

/** Frames at which fetch-data samples the camera; the scene interpolates between them. */
export const LANDMARK_SAMPLES = 240;
