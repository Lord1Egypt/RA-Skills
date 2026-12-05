// How fast a flight looks on screen. The camera sweeps the route in the shot's length with an ease in and out, so
// its peak ground speed is π/2 × the average; what the eye reads as speed (and what makes tiles and terrain swap
// level every frame) is how fast the nearest visible ground, at the bottom of the frame, crosses the picture.

const FOV = (36.87 * Math.PI) / 180; // MapLibre's vertical field of view
/** At most half the frame height per second at the bottom edge: brisk, but still a flight, not fast-forward. */
export const MAX_FRAMES_PER_SECOND = 0.5;

/** Share of the frame height the bottom-edge ground crosses per second, at peak speed. */
const rate = (travelKm, seconds, heightM, pitchDeg) => {
  const v = ((travelKm * 1000) / seconds) * (Math.PI / 2);
  const down = (pitchDeg * Math.PI) / 180 - FOV / 2; // angle from straight down to the bottom edge
  const radiansPerSecond = (v * Math.cos(down) ** 2) / heightM; // ground at h·tan(down) ahead
  // Screen y = f·tan(angle off the axis); at the edge one radian spans sec²(FOV/2) / (2·tan(FOV/2)) frame heights.
  return (radiansPerSecond / Math.cos(FOV / 2) ** 2) / (2 * Math.tan(FOV / 2));
};

/**
 * Throws when the flight would look fast-forwarded, with the three ways out worked out for this route.
 * @param {{lenKm: number, lookAheadKm: number, seconds: number, heightAboveGround: number, pitch: number}} f
 */
export function assertFlyoverSpeed(f) {
  const travel = f.lenKm - f.lookAheadKm * 2;
  if (travel <= 0) throw new Error(`flyover: the route (${f.lenKm.toFixed(1)} km) must be longer than twice "flyover.lookAheadKm" (${f.lookAheadKm} km), or the camera never moves. Lengthen the route or lower lookAheadKm.`);
  const r = rate(travel, f.seconds, f.heightAboveGround, f.pitch);
  if (r <= MAX_FRAMES_PER_SECOND) return r;
  const k = r / MAX_FRAMES_PER_SECOND;
  const seconds = Math.ceil(f.seconds * k);
  const height = Math.ceil((f.heightAboveGround * k) / 100) * 100;
  const keepKm = (travel / k + f.lookAheadKm * 2).toFixed(0);
  const ways = [`Fly only the key stretch (≤ ${keepKm} km of route)`];
  if (seconds <= 60) ways.push(`set "flyover.seconds": ${seconds}`);
  if (height <= 8000) ways.push(`set "flyover.heightAboveGround": ${height}`);
  throw new Error(
    `flyover: ${f.lenKm.toFixed(0)} km in ${f.seconds} s would look fast-forwarded (the ground crosses ${r.toFixed(2)} frame heights a second; at most ${MAX_FRAMES_PER_SECOND}). ` +
      `${ways.join(", or ")}. Show the rest of a long river or road with RiverBasin, RouteMap or ChinaLocator.`,
  );
}
