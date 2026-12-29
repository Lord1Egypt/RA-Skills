import React, { useEffect, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, useCurrentFrame, useVideoConfig } from "remotion";
import * as maplibregl from "maplibre-gl";
import type { Map, StyleSpecification } from "maplibre-gl";
import config from "../../scenes.config.json";
import { landmarkCamera, LANDMARK_SAMPLES } from "../../scripts/lib/landmark.mjs";
import { publicUrl, useFonts, useJson } from "../lib/assets";
import { TERRAIN_IMAGERY_PAINT } from "../lib/imagery";
import { MapLabel, OnImagery, ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { theme, useScale } from "../theme";

const ink = theme.imagery;

type LandmarkData = {
  target: [number, number];
  /** Raster zoom range actually downloaded. */
  imageryZoom?: [number, number];
  targetGround: number;
  lift: number[];
  labels: { name: string; note?: string; coord: [number, number] }[];
};
type DemInfo = { minzoom: number; maxzoom: number; tileSize: number };

/**
 * Close-up of one real place (a dam, bridge, peak, gorge): satellite imagery draped on real terrain, the camera
 * circling it while closing in and always looking at it. The path is in scripts/lib/landmark.mjs; fetch-data
 * lifts it wherever the ground around the camera would come too close.
 */
export const Landmark: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const lm = config.landmark;
  const data = useJson<LandmarkData>("geo/landmark/camera.json");
  const dem = useJson<DemInfo>("geo/dem/info-landmark.json");
  const credit = useJson<{ text?: string }>("geo/landmark/credit.json");
  const attribution = sourceLine(credit?.text, lm.attribution);
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<Map | null>(null);
  const [handle] = useState(() => delayRender("Loading landmark terrain"));
  const [labels, setLabels] = useState<{ frame: number; pts: ({ x: number; y: number } | null)[] } | null>(null);
  const frameHandle = useRef<number | null>(null);
  useFonts([lm.title, lm.subtitle, attribution, ...lm.labels.map((l) => l.name + (l.note ?? ""))]);

  const pose = (d: LandmarkData, t: number) => {
    const p = landmarkCamera(lm, d.target, t);
    const f = Math.min(LANDMARK_SAMPLES - 1e-9, t * LANDMARK_SAMPLES);
    const i = Math.floor(f);
    const lift = d.lift[i] + (d.lift[i + 1] - d.lift[i]) * (f - i);
    return { cam: new maplibregl.LngLat(p.cam[0], p.cam[1]), alt: d.targetGround + p.height + lift };
  };
  const look = (m: Map, d: LandmarkData, t: number) => {
    const p = pose(d, t);
    m.jumpTo(m.calculateCameraOptionsFromTo(p.cam, p.alt, new maplibregl.LngLat(d.target[0], d.target[1]), d.targetGround));
  };

  useEffect(() => {
    if (!data || !dem || !container.current) return;
    maplibregl.setWorkerUrl(publicUrl("vendor/maplibre-gl-worker.mjs"));
    const style: StyleSpecification = {
      version: 8,
      sources: {
        imagery: { type: "raster", tiles: [`${publicUrl("geo/imagery/tiles")}/{z}/{x}/{y}.jpg`], tileSize: 256, minzoom: data.imageryZoom?.[0] ?? 9, maxzoom: data.imageryZoom?.[1] ?? 14 },
        dem: {
          type: "raster-dem",
          tiles: [`${publicUrl("geo/dem/tiles")}/{z}/{x}/{y}.webp`],
          encoding: "terrarium",
          tileSize: dem.tileSize,
          minzoom: dem.minzoom,
          maxzoom: dem.maxzoom,
        },
      },
      layers: [
        { id: "bg", type: "background", paint: { "background-color": "#1b2430" } },
        { id: "imagery", type: "raster", source: "imagery", paint: { ...TERRAIN_IMAGERY_PAINT } },
        { id: "relief", type: "hillshade", source: "dem", paint: { "hillshade-exaggeration": 0.2, "hillshade-shadow-color": "#0b1520", "hillshade-highlight-color": "#ffffff" } },
      ],
      terrain: { source: "dem", exaggeration: lm.exaggeration },
      sky: { "sky-color": "#6f93c0", "horizon-color": "#d8e2ec", "fog-color": "#c9d6e3", "sky-horizon-blend": 0.6, "horizon-fog-blend": 0.6, "fog-ground-blend": 0.45, "atmosphere-blend": 0.8 },
    };
    const m = new maplibregl.Map({
      container: container.current,
      style,
      center: data.target,
      zoom: 13,
      maxPitch: 85,
      // The camera solve sets the center elevation; re-clamping it to the terrain would move the camera.
      centerClampedToGround: false,
      interactive: false,
      attributionControl: false,
      fadeDuration: 0,
      pixelRatio: 1,
      canvasContextAttributes: { preserveDrawingBuffer: true, antialias: true },
    });
    m.on("error", (e) => {
      const msg = String(e.error?.message ?? e.error ?? e);
      if (!/404|Not Found|AJAXError/.test(msg)) cancelRender(new Error(`MapLibre: ${msg}`));
    });
    m.on("load", () => {
      look(m, data, 0);
      m.once("idle", () => {
        setMap(m);
        continueRender(handle);
      });
    });
    // Rendered once per composition; no map.remove() (breaks Remotion's render lifecycle).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data, dem, handle]);

  useEffect(() => {
    if (!map || !data) return;
    const h = delayRender(`Landmark frame ${frame}`);
    frameHandle.current = h;
    look(map, data, frame / (durationInFrames - 1));
    const settled = () => {
      // Labels are projected after the frame settles, against the terrain actually drawn.
      const pts = data.labels.map((l) => {
        const q = map.project(l.coord);
        const inside = q.x > -50 && q.x < width + 50 && q.y > -50 && q.y < height + 50;
        return inside ? { x: q.x, y: q.y } : null;
      });
      setLabels({ frame, pts });
    };
    map.once("idle", settled);
    map.triggerRepaint();
    // In the Studio the frame can change before the map settles: release this frame's hold.
    return () => {
      map.off("idle", settled);
      if (frameHandle.current === h) {
        continueRender(h);
        frameHandle.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, frame]);

  useEffect(() => {
    if (labels && labels.frame === frame && frameHandle.current !== null) {
      continueRender(frameHandle.current);
      frameHandle.current = null;
    }
  }, [labels, frame]);

  const fadeIn = ramp(frame, 0, 20);
  return (
    <OnImagery>
      <AbsoluteFill style={{ background: "#1b2430" }}>
        <div ref={container} style={{ position: "absolute", width, height, opacity: fadeIn }} />
        <AbsoluteFill style={{ background: `linear-gradient(180deg, ${ink.halo} 0%, transparent 28%, transparent 80%, ${ink.halo} 100%)` }} />
        {labels
          ? data?.labels.map((l, i) => {
              const q = labels.pts[i];
              // Names come in one after another once the camera has settled on the place.
              const at = durationInFrames * (0.25 + 0.08 * i);
              return q ? (
                <MapLabel key={l.name} x={q.x} y={q.y} text={l.name} note={l.note} size={i === 0 ? s.label * 1.15 : s.label} opacity={ramp(frame, at, at + 18)} anchor="top" stem={(i === 0 ? 70 : 45) * s.u} />
              ) : null;
            })
          : null}
        <Title title={lm.title} subtitle={lm.subtitle} frame={frame} s={s} />
        <SourceNote s={s} opacity={fadeIn} text={attribution} />
      </AbsoluteFill>
    </OnImagery>
  );
};
