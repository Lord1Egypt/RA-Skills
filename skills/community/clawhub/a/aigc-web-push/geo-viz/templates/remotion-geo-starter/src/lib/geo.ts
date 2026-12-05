import { geoArea, geoPath, type GeoProjection } from "d3-geo";
import * as turf from "@turf/turf";
import type { Feature, FeatureCollection } from "geojson";

/** d3-geo expects clockwise exterior rings (opposite of RFC 7946); otherwise a country fills the whole globe. */
export const d3Winding = <F extends Feature>(f: F): F => (geoArea(f) > 2 * Math.PI ? (turf.rewind(f as never, { reverse: true }) as F) : f);

/**
 * Fit `fc` into `extent` leaving `below` px for a panel under the map, then centre map + panel as one block.
 * A world map is width-limited in portrait; plain fitExtent leaves dead bands above and below it.
 * Returns the map's real top and bottom so the panel can sit right under it.
 */
export const fitMap = (
  projection: GeoProjection,
  extent: [[number, number], [number, number]],
  fc: FeatureCollection,
  below = 0,
) => {
  const [[x0, y0], [x1, y1]] = extent;
  projection.fitExtent([[x0, y0], [x1, y1 - below]], fc);
  const [[, top], [, bottom]] = geoPath(projection).bounds(fc);
  const blockTop = y0 + Math.max(0, (y1 - y0 - (bottom - top) - below) / 2);
  const [tx, ty] = projection.translate();
  projection.translate([tx, ty + blockTop - top]);
  return { top: blockTop, bottom: blockTop + bottom - top };
};
