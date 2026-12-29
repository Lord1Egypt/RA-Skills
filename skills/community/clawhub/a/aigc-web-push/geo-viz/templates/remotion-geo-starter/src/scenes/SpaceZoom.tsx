import React, { useEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, useCurrentFrame, useVideoConfig } from "remotion";
import * as maplibregl from "maplibre-gl";
import type { Map, StyleSpecification } from "maplibre-gl";
import type { Feature } from "geojson";
import config from "../../scenes.config.json";
import { spaceCamera } from "../../scripts/lib/space.mjs";
import { publicUrl, useFonts, useJson } from "../lib/assets";
import { MapLabel, OnImagery, ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, mix, theme, useScale } from "../theme";

const ink = theme.imagery;

type SpaceMeta = {
  target: [number, number];
  labels: { name: string; note?: string; coord: [number, number]; minZoom?: number }[];
  outline: Feature | null;
  maxZoom: number;
};

/** Deterministic star field (no randomness between renders). */
const STARS = Array.from({ length: 260 }, (_, i) => {
  const h = (k: number) => ((Math.sin((i + 1) * k) * 43758.5453) % 1 + 1) % 1;
  return { x: h(12.9898), y: h(78.233), r: 0.4 + h(39.425) * 1.3, a: 0.25 + h(93.989) * 0.75 };
});

const windowIn = (z: number, from: number, to: number, fade = 0.5) =>
  Math.min(1, Math.max(0, (z - from) / fade)) * Math.min(1, Math.max(0, (to - z) / fade));

/**
 * One continuous camera from the whole globe down to street level over Sentinel-2 cloudless imagery.
 * Every frame sets the camera and waits for MapLibre to finish drawing; tiles are local (npm run data -- space).
 */
export const SpaceZoom: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const sp = config.space as typeof config.space & { startCenter: [number, number] | null };
  const meta = useJson<SpaceMeta>("geo/space/meta.json");
  const credit = useJson<{ text?: string }>("geo/space/credit.json");
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<Map | null>(null);
  const [handle] = useState(() => delayRender("Loading globe"));
  const [shot, setShot] = useState<{ frame: number; pts: ({ x: number; y: number } | null)[] } | null>(null);
  const frameHandle = useRef<number | null>(null);
  const attribution = sourceLine(credit?.text, sp.attribution);
  const sourceText = sourceLine(attribution, sp.outline && sp.notice);
  useFonts([sp.title, sp.subtitle, sourceText, ...sp.stages.map((x) => x.text), ...sp.labels.map((l) => l.name)]);

  const camCfg = useMemo(
    () => (meta ? { ...sp, target: meta.target, startCenter: sp.startCenter ?? undefined } : null),
    [meta, sp],
  );
  const cam = camCfg ? spaceCamera(camCfg, frame / (durationInFrames - 1)) : null;

  useEffect(() => {
    if (!meta || !camCfg || !container.current) return;
    maplibregl.setWorkerUrl(publicUrl("vendor/maplibre-gl-worker.mjs"));
    const style: StyleSpecification = {
      version: 8,
      projection: { type: "globe" },
      sources: {
        bluemarble: { type: "raster", tiles: [`${publicUrl("geo/imagery/bm")}/{z}/{x}/{y}.jpg`], tileSize: 256, minzoom: 0, maxzoom: 8 },
        imagery: { type: "raster", tiles: [`${publicUrl("geo/imagery/tiles")}/{z}/{x}/{y}.jpg`], tileSize: 256, minzoom: 6, maxzoom: meta.maxZoom },
        ...(meta.outline ? { outline: { type: "geojson", data: meta.outline } } : {}),
      },
      layers: [
        { id: "bluemarble", type: "raster", source: "bluemarble", paint: { "raster-fade-duration": 0, "raster-resampling": "linear" } },
        {
          id: "imagery", type: "raster", source: "imagery", minzoom: 5.5,
          paint: { "raster-fade-duration": 0, "raster-resampling": "linear", "raster-contrast": 0.06, "raster-saturation": 0.05, "raster-opacity": ["interpolate", ["linear"], ["zoom"], 5.5, 0, 7, 1] },
        },
        ...(meta.outline
          ? ([
              { id: "outline-glow", type: "line", source: "outline", paint: { "line-color": theme.accent, "line-width": 10, "line-blur": 8, "line-opacity": 0 } },
              { id: "outline", type: "line", source: "outline", paint: { "line-color": mix(theme.accent, "#ffffff", 0.6), "line-width": 2.2, "line-opacity": 0 } },
            ] as StyleSpecification["layers"])
          : []),
      ],
      sky: {
        "atmosphere-blend": ["interpolate", ["linear"], ["zoom"], 0, 1, 5, 1, 8, 0],
        "sky-color": "#0a1830",
        "horizon-color": "#9cc3ff",
        "fog-color": "#9cc3ff",
        "sky-horizon-blend": 0.5,
        "horizon-fog-blend": 0.6,
        "fog-ground-blend": 0.9,
      },
    };
    const c0 = spaceCamera(camCfg, 0);
    const m = new maplibregl.Map({
      container: container.current,
      style,
      center: c0.center as [number, number],
      zoom: c0.zoom,
      pitch: c0.pitch,
      bearing: c0.bearing,
      maxPitch: 85,
      interactive: false,
      attributionControl: false,
      fadeDuration: 0,
      pixelRatio: 1,
      renderWorldCopies: false,
      canvasContextAttributes: { preserveDrawingBuffer: true, antialias: true },
    });
    m.on("error", (e) => {
      const msg = String(e.error?.message ?? e.error ?? e);
      if (!/404|Not Found|AJAXError/.test(msg)) cancelRender(new Error(`MapLibre: ${msg}`));
    });
    m.on("load", () => {
      m.once("idle", () => {
        setMap(m);
        continueRender(handle);
      });
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [meta, camCfg, handle]);

  useEffect(() => {
    if (!map || !meta || !cam) return;
    const h = delayRender(`Space frame ${frame}`);
    frameHandle.current = h;
    map.jumpTo({ center: cam.center as [number, number], zoom: cam.zoom, pitch: cam.pitch, bearing: cam.bearing });
    if (meta.outline) {
      const o = windowIn(cam.zoom, 7, 11.5, 0.8);
      map.setPaintProperty("outline-glow", "line-opacity", 0.55 * o);
      map.setPaintProperty("outline", "line-opacity", o);
    }
    map.once("idle", () => {
      const pts = meta.labels.map((l) => {
        const q = map.project(l.coord);
        return q.x > 0 && q.x < width && q.y > 0 && q.y < height ? { x: q.x, y: q.y } : null;
      });
      setShot({ frame, pts });
    });
    map.triggerRepaint();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, frame]);

  useEffect(() => {
    if (shot && shot.frame === frame && frameHandle.current !== null) {
      continueRender(frameHandle.current);
      frameHandle.current = null;
    }
  }, [shot, frame]);

  const fadeIn = ramp(frame, 0, 20);
  const z = cam?.zoom ?? 0;
  const starFade = 1 - Math.min(1, Math.max(0, (z - 2.5) / 2));

  return (
    <OnImagery>
      <AbsoluteFill style={{ background: "#02060d" }}>
        <svg width={width} height={height} style={{ position: "absolute", opacity: starFade }}>
          {STARS.map((st, i) => (
            <circle key={i} cx={st.x * width} cy={st.y * height} r={st.r * s.u * 1.4} fill="#ffffff" opacity={st.a} />
          ))}
        </svg>
        <div ref={container} style={{ position: "absolute", width, height, opacity: fadeIn }} />
        <AbsoluteFill style={{ background: `linear-gradient(180deg, ${ink.halo} 0%, transparent 26%, transparent 78%, ${ink.halo} 100%)` }} />

        {sp.stages.map((st) => {
          const o = windowIn(z, st.fromZoom, st.toZoom, 0.45);
          return o > 0 ? (
            <div
              key={st.text}
              style={{
                position: "absolute", left: 0, right: 0, top: height * 0.5 - s.title, textAlign: "center",
                fontFamily: FONT, fontWeight: 700, fontSize: s.title * 1.25, letterSpacing: s.title * 0.25, color: ink.ink,
                textShadow: `0 0 ${s.title * 0.4}px ${ink.halo}, 0 0 ${s.title * 0.8}px ${ink.halo}`,
                opacity: o, transform: `scale(${0.94 + 0.06 * o})`,
              }}
            >
              {st.text}
            </div>
          ) : null;
        })}

        {shot && meta
          ? meta.labels.map((l, i) => {
              const q = shot.pts[i];
              const o = Math.min(1, Math.max(0, (z - (l.minZoom ?? sp.endZoom - 1)) / 0.4));
              return q && o > 0 ? <MapLabel key={l.name} x={q.x} y={q.y} text={l.name} note={l.note} size={s.label} opacity={o} frameWidth={width} /> : null;
            })
          : null}

        <Title title={sp.title} subtitle={sp.subtitle} frame={frame} s={s} />
        <SourceNote s={s} opacity={fadeIn} text={sourceText} />
      </AbsoluteFill>
    </OnImagery>
  );
};
