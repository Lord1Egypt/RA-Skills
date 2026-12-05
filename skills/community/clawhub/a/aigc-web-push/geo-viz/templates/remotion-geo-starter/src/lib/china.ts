import { geoConicEqualArea, geoPath, type GeoProjection } from "d3-geo";
import type { Feature, FeatureCollection, MultiPolygon, Polygon } from "geojson";
import { d3Winding } from "./geo";

export type ChinaProps = { adcode: number | string; name: string; centroid?: [number, number]; center?: [number, number] };
export type ChinaFC = FeatureCollection<Polygon | MultiPolygon, ChinaProps>;
export type ChinaFeature = Feature<Polygon | MultiPolygon, ChinaProps>;

/** Albers for China: standard parallels 25°N / 47°N, central meridian 105°E. */
export const chinaAlbers = () => geoConicEqualArea().rotate([-105, 0]).parallels([25, 47]);

/** Points along a lon/lat box, for fitting a projection to a geographic frame rather than to features. */
export const frameGeo = (w: number, s: number, e: number, n: number) => {
  const pts: [number, number][] = [];
  for (let i = 0; i <= 20; i++) pts.push([w + ((e - w) * i) / 20, n], [w + ((e - w) * i) / 20, s]);
  for (let i = 0; i <= 20; i++) pts.push([w, s + ((n - s) * i) / 20], [e, s + ((n - s) * i) / 20]);
  return { type: "MultiPoint", coordinates: pts } as never;
};

/** Main map frame: mainland + Hainan + Taiwan. South of 17.5°N only the South China Sea inset shows the islands. */
export const MAIN_FRAME: [number, number, number, number] = [73.5, 17.5, 135.1, 53.6];
/** South China Sea inset frame (Nansha down to Zengmu Ansha at ~4°N). */
export const SCS_FRAME: [number, number, number, number] = [106.5, 3, 123.5, 24.5];

/** SVG path of the main frame, for a clipPath that hides the islands (and the dashes) south of it. */
export const mainFrameClip = (projection: GeoProjection) => {
  const [w, s, e, n] = MAIN_FRAME;
  const ring: [number, number][] = [];
  for (let i = 0; i <= 40; i++) ring.push([w + ((e - w) * i) / 40, n]);
  for (let i = 0; i <= 40; i++) ring.push([e - ((e - w) * i) / 40, s]);
  ring.push(ring[0]);
  return geoPath(projection)(d3Winding({ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [ring] } } as Feature<Polygon>)) ?? "";
};

/** Inset projection: the same Albers refitted to the South China Sea inside `box` (a caption strip is left at the bottom). */
export const scsInset = (box: { x: number; y: number; w: number; h: number }, pad: number, caption: number) =>
  chinaAlbers()
    .fitExtent([[box.x + pad, box.y + pad], [box.x + box.w - pad, box.y + box.h - caption]], frameGeo(...SCS_FRAME))
    .clipExtent([[box.x, box.y], [box.x + box.w, box.y + box.h]]);

/** DataV's national file carries the nine-dash line as a separate feature (adcode "100000_JD"). */
export const isDashLine = (f: ChinaFeature) => String(f.properties.adcode).endsWith("_JD");

export { shortName } from "../../scripts/lib/china-names.mjs";

export const labelPoint = (f: ChinaFeature): [number, number] => f.properties.centroid ?? f.properties.center!;
