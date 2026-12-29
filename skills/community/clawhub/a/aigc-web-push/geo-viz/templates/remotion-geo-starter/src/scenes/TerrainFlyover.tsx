import React, { useEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, useCurrentFrame, useVideoConfig } from "remotion";
import * as maplibregl from "maplibre-gl";
import type { Map, StyleSpecification } from "maplibre-gl";
import config from "../../scenes.config.json";
import { publicUrl, useFonts, useJson } from "../lib/assets";
import { TERRAIN_IMAGERY_PAINT } from "../lib/imagery";
import { MapLabel, OnImagery, ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { theme, useScale } from "../theme";

const ink = theme.imagery;

type FlyPath = {
  coords: [number, number][];
  stepKm: number;
  altitude: number[];
  labels: { name: string; note?: string; coord: [number, number] }[];
};
type DemInfo = { minzoom: number; maxzoom: number; tileSize: number };

const MAX_ROLL_DEG = 7;
const ROLL_GAIN = 0.6;

const bearingDeg = (a: number[], b: number[]) => {
  const r = Math.PI / 180;
  const y = Math.sin((b[0] - a[0]) * r) * Math.cos(b[1] * r);
  const x = Math.cos(a[1] * r) * Math.sin(b[1] * r) - Math.sin(a[1] * r) * Math.cos(b[1] * r) * Math.cos((b[0] - a[0]) * r);
  return (Math.atan2(y, x) * 180) / Math.PI;
};

/**
 * Flight-camera shot over real terrain. The camera sits on a pre-smoothed path, eases in and out along it,
 * aims at a point lookAheadKm further along (not the next vertex) and banks into turns from the change in that
 * aim bearing. Altitude comes from fetch-data's profile, which never drops below ground + clearance.
 */
export const TerrainFlyover: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const fo = config.flyover;
  const path = useJson<FlyPath>("geo/flyover/path.json");
  const dem = useJson<DemInfo>("geo/dem/info-flyover.json");
  const credit = useJson<{ text?: string }>("geo/flyover/credit.json");
  const attribution = sourceLine(credit?.text, fo.attribution);
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<Map | null>(null);
  const [handle] = useState(() => delayRender("Loading flyover terrain"));
  const [labels, setLabels] = useState<{ frame: number; pts: ({ x: number; y: number } | null)[] } | null>(null);
  const frameHandle = useRef<number | null>(null);
  useFonts([fo.title, fo.subtitle, attribution, ...fo.labels.map((l) => l.name + (l.note ?? ""))]);

  const camera = useMemo(() => {
    if (!path) return null;
    const n = path.coords.length;
    const lenKm = (n - 1) * path.stepKm;
    const at = <T,>(arr: T[], km: number, mix: (a: T, b: T, k: number) => T) => {
      const f = Math.max(0, Math.min(n - 1, km / path.stepKm));
      const i = Math.min(n - 2, Math.floor(f));
      return mix(arr[i], arr[i + 1], f - i);
    };
    const pt = (km: number) => at(path.coords, km, (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k] as [number, number]);
    const alt = (km: number) => at(path.altitude, km, (a, b, k) => a + (b - a) * k);
    return { lenKm, pt, alt };
  }, [path]);

  const pose = (t: number) => {
    const travel = Math.max(0, camera!.lenKm - fo.lookAheadKm * 2);
    const km = travel * t;
    const cam = camera!.pt(km);
    const aim = camera!.pt(km + fo.lookAheadKm);
    const aim2 = camera!.pt(km + fo.lookAheadKm * 2);
    const heading = bearingDeg(cam, aim);
    let turn = bearingDeg(aim, aim2) - heading;
    while (turn > 180) turn -= 360;
    while (turn < -180) turn += 360;
    const roll = Math.max(-MAX_ROLL_DEG, Math.min(MAX_ROLL_DEG, turn * ROLL_GAIN));
    return { cam, alt: camera!.alt(km), heading, roll };
  };

  useEffect(() => {
    if (!path || !dem || !camera || !container.current) return;
    maplibregl.setWorkerUrl(publicUrl("vendor/maplibre-gl-worker.mjs"));
    const style: StyleSpecification = {
      version: 8,
      sources: {
        imagery: { type: "raster", tiles: [`${publicUrl("geo/imagery/tiles")}/{z}/{x}/{y}.jpg`], tileSize: 256, minzoom: 9, maxzoom: 13 },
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
        { id: "relief", type: "hillshade", source: "dem", paint: { "hillshade-exaggeration": 0.25, "hillshade-shadow-color": "#0b1520", "hillshade-highlight-color": "#ffffff" } },
      ],
      terrain: { source: "dem", exaggeration: fo.exaggeration },
      sky: { "sky-color": "#6f93c0", "horizon-color": "#d8e2ec", "fog-color": "#c9d6e3", "sky-horizon-blend": 0.6, "horizon-fog-blend": 0.6, "fog-ground-blend": 0.4, "atmosphere-blend": 0.8 },
    };
    const p0 = pose(0);
    const m = new maplibregl.Map({
      container: container.current,
      style,
      center: p0.cam,
      zoom: 12,
      maxPitch: 85,
      // Keep the center elevation each jumpTo sets: re-clamping it to the terrain feeds back into the next
      // frame's camera solve and makes the camera alternate between two heights.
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
      m.jumpTo(m.calculateCameraOptionsFromCameraLngLatAltRotation(p0.cam, p0.alt, p0.heading, fo.pitch, p0.roll));
      m.once("idle", () => {
        setMap(m);
        continueRender(handle);
      });
    });
    // Rendered once per composition; no map.remove() (breaks Remotion's render lifecycle).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, dem, camera, handle]);

  const t = ramp(frame, 0, durationInFrames - 1, Easing.inOut(Easing.sin));

  useEffect(() => {
    if (!map || !path) return;
    const h = delayRender(`Flyover frame ${frame}`);
    frameHandle.current = h;
    const p = pose(t);
    map.jumpTo(map.calculateCameraOptionsFromCameraLngLatAltRotation(p.cam, p.alt, p.heading, fo.pitch, p.roll));
    const settled = () => {
      // Labels are projected after the frame settles, against the terrain actually drawn.
      const pts = path.labels.map((l) => {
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
  const labelIn = ramp(frame, durationInFrames * 0.35, durationInFrames * 0.45);

  return (
    <OnImagery>
      <AbsoluteFill style={{ background: "#1b2430" }}>
        <div ref={container} style={{ position: "absolute", width, height, opacity: fadeIn }} />
        <AbsoluteFill style={{ background: `linear-gradient(180deg, ${ink.halo} 0%, transparent 28%, transparent 80%, ${ink.halo} 100%)` }} />
        {labels && path
          ? path.labels.map((l, i) => {
              const q = labels.pts[i];
              return q ? (
                <MapLabel key={l.name} x={q.x} y={q.y} text={l.name} note={l.note} size={s.label} opacity={labelIn} anchor="top" stem={60 * s.u} />
              ) : null;
            })
          : null}
        <Title title={fo.title} subtitle={fo.subtitle} frame={frame} s={s} />
        <SourceNote s={s} opacity={fadeIn} text={attribution} />
      </AbsoluteFill>
    </OnImagery>
  );
};
