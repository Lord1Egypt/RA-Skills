import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import type { Map, StyleSpecification } from "maplibre-gl";
import { publicUrl } from "./assets";

export type Plan = {
  kind: "route" | "terrain";
  width: number;
  height: number;
  plateWidth: number;
  plateHeight: number;
  plateZoom: number;
  plateCenter: [number, number];
  pitch: number;
  bearing: number;
  keyframes: { x: number; y: number; scale: number }[];
};

let workerSet = false;
const useLocalWorker = () => {
  if (workerSet) return;
  // Copied by `npm run data`; never load the worker from a CDN during a render.
  maplibregl.setWorkerUrl(publicUrl("vendor/maplibre-gl-worker.mjs"));
  workerSet = true;
};

/**
 * Render the map once on an oversized plate and resolve when it is fully drawn.
 * The camera is never moved afterwards; scenes move the plate with CSS (see platePose).
 */
export const createPlateMap = (container: HTMLDivElement, style: StyleSpecification, plan: Plan): Promise<Map> => {
  useLocalWorker();
  return new Promise((resolve, reject) => {
    const map = new maplibregl.Map({
      container,
      style,
      center: plan.plateCenter,
      zoom: plan.plateZoom,
      pitch: plan.pitch,
      bearing: plan.bearing,
      maxPitch: 85,
      interactive: false,
      attributionControl: false,
      fadeDuration: 0,
      pixelRatio: 1,
      canvasContextAttributes: { preserveDrawingBuffer: true, antialias: true },
    });
    map.on("error", (e) => {
      const msg = String(e.error?.message ?? e.error ?? e);
      // Absent tiles are acceptable (empty ocean etc.); anything else should stop the render.
      if (!/404|Not Found|AJAXError/.test(msg)) reject(new Error(`MapLibre: ${msg}`));
    });
    map.on("load", () => {
      map.jumpTo({ center: plan.plateCenter, zoom: plan.plateZoom, pitch: plan.pitch, bearing: plan.bearing });
      map.once("idle", () => resolve(map));
    });
  });
};

/** Interpolate the plate pose; zoom is interpolated in log space so the push feels even. */
export const platePose = (plan: Plan, t: number) => {
  const [a, b] = [plan.keyframes[0], plan.keyframes[plan.keyframes.length - 1]];
  const x = a.x + (b.x - a.x) * t;
  const y = a.y + (b.y - a.y) * t;
  const scale = 2 ** (Math.log2(a.scale) + (Math.log2(b.scale) - Math.log2(a.scale)) * t);
  const tx = plan.width / 2 - x * scale;
  const ty = plan.height / 2 - y * scale;
  return {
    scale,
    transform: `translate(${tx}px, ${ty}px) scale(${scale})`,
    /** Plate pixel → screen pixel, for labels that must keep a constant size. */
    toScreen: (p: { x: number; y: number }) => ({ x: p.x * scale + tx, y: p.y * scale + ty }),
  };
};

/**
 * Plate pixel of a point `meters` above the ground (roof of a tower, summit marker).
 * map.project() only knows the ground; under pitch, height shows as an upward offset whose size is the
 * local screen-horizontal ground scale × sin(pitch).
 */
export const projectAbove = (map: Map, lngLat: [number, number], meters: number) => {
  const p = map.project(lngLat);
  if (!meters) return { x: p.x, y: p.y };
  const az = ((map.getBearing() + 90) * Math.PI) / 180;
  const d = 50;
  const q = map.project([
    lngLat[0] + (d * Math.sin(az)) / (111320 * Math.cos((lngLat[1] * Math.PI) / 180)),
    lngLat[1] + (d * Math.cos(az)) / 110540,
  ]);
  const pxPerMeter = Math.hypot(q.x - p.x, q.y - p.y) / d;
  return { x: p.x, y: p.y - meters * pxPerMeter * Math.sin((map.getPitch() * Math.PI) / 180) };
};
