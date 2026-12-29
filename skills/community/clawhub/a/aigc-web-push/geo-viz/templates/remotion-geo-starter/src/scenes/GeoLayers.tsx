import React, { useEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, useCurrentFrame, useVideoConfig } from "remotion";
import * as maplibregl from "maplibre-gl";
import type { ExpressionSpecification, LayerSpecification, Map, StyleSpecification } from "maplibre-gl";
import config from "../../scenes.config.json";
import { keyTimes, layersCamera, LAYER_SAMPLES, revealValue } from "../../scripts/lib/layers.mjs";
import { publicUrl, useFonts, useJson } from "../lib/assets";
import { useShot } from "../film/shot";
import { T } from "../lib/i18n";
import { MapLabel, OnImagery, ramp, SampleWatermark, sourceLine, SourceNote, Title, useInk } from "../lib/ui";
import { alpha, FONT, mix, theme, useScale } from "../theme";

type Key = { center: [number, number]; zoom: number; pitch: number; bearing: number; at?: number };
type Reveal = { by: string; from: number; to: number; window?: [number, number] };
type LayerMeta = {
  file: string;
  kind: "line" | "point" | "area";
  name: string;
  style: { color?: string; width?: number; glow?: boolean; radius?: number; opacity?: number };
  outside: "show" | "dim" | "hide";
  reveal: Reveal | null;
  labels: { name: string; coord: [number, number]; t: number | null }[];
  /** [time, corridor km, km inside the highlight] per feature, by time. */
  steps: [number, number, number][];
};
type Meta = {
  basemap: "imagery" | "terrain" | "map" | "plain";
  cameras: Record<string, { keys: Key[]; ground?: number[] }>;
  layers: LayerMeta[];
  outline: boolean;
  outlineLabels: { name: string; coord: [number, number]; hl: boolean }[];
  imagery?: [number, number];
  dem?: [number, number];
  exaggeration?: number;
  labels: { name: string; note?: string; at?: number; coord: [number, number] }[];
};
type CounterConfig = { layer?: number; measure?: "length" | "count"; within?: "highlight"; values?: Record<string, number>; label?: string; unit?: string };
type LayersConfig = {
  title: string;
  basemap: Meta["basemap"];
  subtitle?: string;
  counter?: CounterConfig;
  sample?: boolean;
  notice?: string;
  attribution: string;
};

const fmt = new Intl.NumberFormat(config.locale, { maximumFractionDigits: 0 });

/** Height the source note takes (it wraps at 70 % of the width): CJK characters ~1 em, others ~0.55 em. */
const noteTop = (text: string, s: ReturnType<typeof useScale>, width: number) => {
  const ems = [...text].reduce((a, ch) => a + (/[\u3000-\u9fff\uff00-\uffef]/.test(ch) ? 1 : 0.55), 0);
  return s.margin * 0.6 + Math.ceil((ems * s.note) / (width * 0.7)) * s.note * 1.4 + 24 * s.u;
};
const NONE = "rgba(0,0,0,0)";

/** "accent" / "accent2" / "highlight" / "#rrggbb"; unset → the palette's series colour for the layer. */
const colorOf = (c: string | undefined, i: number) =>
  c && c in theme && typeof (theme as Record<string, unknown>)[c] === "string" ? ((theme as Record<string, unknown>)[c] as string) : c ?? theme.series[i % theme.series.length];

/** 0 before a feature's time, 1 once the clock is `span` past it. */
const shown = (v: number, span: number): ExpressionSpecification => ["interpolate", ["linear"], ["-", v, ["get", "t"]], 0, 0, span, 1];

/**
 * Any lines, points and areas (OSM or a file) on satellite imagery, terrain, a vector map or a plain outline map,
 * revealed by date, by order or along their length while the camera moves between keyframes. Everything comes
 * from scenes.config.json → layers; fetch-data prepares the data, the tiles and the camera per format.
 */
export const GeoLayers: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const ly = config.layers as unknown as LayersConfig;
  const meta = useJson<Meta>("geo/layers/meta.json");
  const credit = useJson<{ text?: string }>("geo/layers/credit.json");
  // The path must be known on the first render (useJson reads it once), so it comes from the config, not meta.
  const baseStyle = useJson<StyleSpecification>(ly.basemap === "map" ? "geo/basemap/layers.style.json" : null);
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<Map | null>(null);
  const [handle] = useState(() => delayRender("Loading map layers"));
  const [shot, setShot] = useState<{ frame: number; pts: ({ x: number; y: number } | null)[] } | null>(null);
  const frameHandle = useRef<number | null>(null);
  const format = config.formats.find((f) => f.width === width && f.height === height)?.id ?? (height > width ? "Portrait" : "Landscape");
  const cam = meta?.cameras[format];
  const t = frame / (durationInFrames - 1);
  const pose = cam ? layersCamera(cam.keys, t) : null;
  const onImagery = meta?.basemap === "imagery" || meta?.basemap === "terrain";
  const counter = ly.counter && meta ? { ...ly.counter, layer: meta.layers[ly.counter.layer ?? 0] } : null;
  const attribution = sourceLine(credit?.text, ly.attribution);
  const sourceText = sourceLine(attribution, counter?.measure === "length" && !counter.values ? T.osmLength : null, ly.notice);
  const credits = useShot()?.credits;

  // Every label the frame may show, in one list so they are projected together after the map settles.
  const labels = useMemo(() => {
    if (!meta || !cam) return [];
    const reached = keyTimes(cam.keys).at(-1) ?? 0.5;
    const out: { kind: "outline" | "layer" | "callout"; name: string; note?: string; coord: [number, number]; hl?: boolean; at?: number; t?: number | null; layer?: number }[] = [];
    meta.layers.forEach((l, i) => l.labels.forEach((x) => out.push({ kind: "layer", ...x, layer: i })));
    meta.labels.forEach((l, i) => out.push({ kind: "callout", ...l, at: l.at ?? Math.min(0.9, reached * 0.85 + 0.05 * i) }));
    // A unit named by a data label or a callout does not repeat its name.
    const named = new Set(out.map((l) => l.name));
    for (const o of meta.outlineLabels) if (!named.has(o.name)) out.unshift({ kind: "outline", ...o });
    return out;
  }, [meta, cam]);
  useFonts([ly.title, ly.subtitle ?? "", sourceText, ly.counter?.label ?? "", ...(meta?.layers.map((l) => l.name) ?? []), ...labels.map((l) => l.name + (l.note ?? "")), "0123456789", T.kmUnit]);

  useEffect(() => {
    if (!meta || !cam || !container.current || (meta.basemap === "map" && !baseStyle)) return;
    maplibregl.setWorkerUrl(publicUrl("vendor/maplibre-gl-worker.mjs"));
    const sources: StyleSpecification["sources"] = {};
    const layers: LayerSpecification[] = [];
    let base: Partial<StyleSpecification> = {};
    if (meta.basemap === "map" && baseStyle) {
      base = JSON.parse(
        JSON.stringify(baseStyle)
          .replaceAll("__LOCAL__/{z}/{x}/{y}.pbf", `${publicUrl("geo/basemap/tiles")}/{z}/{x}/{y}.pbf`)
          .replaceAll("__SPRITE__", publicUrl("geo/basemap/sprite")),
      );
      Object.assign(sources, base.sources);
      layers.push(...(base.layers ?? []));
    } else {
      layers.push({ id: "bg", type: "background", paint: { "background-color": meta.basemap === "plain" ? theme.ocean1 : "#0b1520" } });
    }
    if (onImagery && meta.imagery) {
      sources.imagery = { type: "raster", tiles: [`${publicUrl("geo/imagery/tiles")}/{z}/{x}/{y}.jpg`], tileSize: 256, minzoom: meta.imagery[0], maxzoom: meta.imagery[1] };
      // Darkened and desaturated: the data is the subject, and mosaic seams in the imagery recede.
      layers.push({ id: "imagery", type: "raster", source: "imagery", paint: { "raster-fade-duration": 0, "raster-resampling": "linear", "raster-brightness-max": 0.68, "raster-saturation": -0.3 } });
    }
    if (meta.basemap === "terrain" && meta.dem) {
      sources.dem = { type: "raster-dem", tiles: [`${publicUrl("geo/dem/tiles")}/{z}/{x}/{y}.webp`], encoding: "terrarium", tileSize: 512, minzoom: meta.dem[0], maxzoom: meta.dem[1] };
      layers.push({ id: "relief", type: "hillshade", source: "dem", paint: { "hillshade-exaggeration": 0.15, "hillshade-shadow-color": "#0b1520", "hillshade-highlight-color": "#ffffff" } });
    }
    if (meta.outline) {
      sources.outline = { type: "geojson", data: publicUrl("geo/layers/outline.geojson") };
      const land = meta.basemap === "plain" ? theme.land : NONE;
      const edge = onImagery ? "rgba(255,255,255,0.55)" : theme.landEdge;
      layers.push(
        { id: "outline-fill", type: "fill", source: "outline", filter: ["!", ["get", "dash"]], paint: { "fill-color": ["case", ["get", "hl"], alpha(theme.accent, onImagery ? 0.22 : 0.35), land], "fill-antialias": false } },
        { id: "outline-line", type: "line", source: "outline", paint: { "line-color": edge, "line-width": ["case", ["get", "dash"], 1.6, 1] } },
        { id: "outline-hl", type: "line", source: "outline", filter: ["get", "hl"], paint: { "line-color": mix(theme.accent, "#ffffff", 0.35), "line-width": 2.4 } },
      );
    }
    meta.layers.forEach((l, i) => {
      const id = `l${i}`;
      const color = colorOf(l.style.color, i);
      const w = l.style.width ?? (l.kind === "line" ? 3 : 1.5);
      sources[id] = { type: "geojson", data: publicUrl(l.file), ...(l.reveal?.by === "along" ? { lineMetrics: true } : {}) };
      if (l.kind === "line") {
        const lay = { "line-cap": "round", "line-join": "round" } as const;
        if (l.style.glow !== false) layers.push({ id: `${id}-glow`, type: "line", source: id, layout: lay, paint: { "line-color": color, "line-width": w * 4, "line-blur": w * 3, "line-opacity": 0 } });
        layers.push({ id, type: "line", source: id, layout: lay, paint: { "line-color": color, "line-width": w, "line-opacity": 0 } });
      } else if (l.kind === "point") {
        layers.push({ id, type: "circle", source: id, paint: { "circle-color": color, "circle-radius": l.style.radius ?? 5, "circle-stroke-color": onImagery ? "#ffffff" : theme.ink, "circle-stroke-width": w, "circle-opacity": 0, "circle-stroke-opacity": 0 } });
      } else {
        layers.push(
          { id, type: "fill", source: id, paint: { "fill-color": color, "fill-opacity": 0 } },
          { id: `${id}-edge`, type: "line", source: id, paint: { "line-color": color, "line-width": w, "line-opacity": 0 } },
        );
      }
    });
    const style: StyleSpecification = {
      ...(base as StyleSpecification),
      version: 8,
      sources,
      layers,
      ...(meta.basemap === "terrain" ? {
        terrain: { source: "dem", exaggeration: meta.exaggeration ?? 1 },
        sky: { "sky-color": "#6f93c0", "horizon-color": "#d8e2ec", "fog-color": "#c9d6e3", "sky-horizon-blend": 0.6, "horizon-fog-blend": 0.6, "fog-ground-blend": 0.5, "atmosphere-blend": 0.8 },
      } : {}),
    };
    const c0 = layersCamera(cam.keys, 0);
    const m = new maplibregl.Map({
      container: container.current,
      style,
      center: c0.center as [number, number],
      zoom: c0.zoom,
      pitch: c0.pitch,
      bearing: c0.bearing,
      maxPitch: 85,
      // The scene sets the ground height under the centre itself; re-clamping it per frame would move the camera.
      centerClampedToGround: meta.basemap !== "terrain",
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
    // Rendered once per composition; no map.remove() (breaks Remotion's render lifecycle).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [meta, cam, baseStyle, handle]);

  useEffect(() => {
    if (!map || !meta || !cam || !pose) return;
    const h = delayRender(`Layers frame ${frame}`);
    frameHandle.current = h;
    let elevation: number | undefined;
    if (cam.ground) {
      const f = Math.min(LAYER_SAMPLES - 1e-9, t * LAYER_SAMPLES);
      const i = Math.floor(f);
      elevation = cam.ground[i] + (cam.ground[i + 1] - cam.ground[i]) * (f - i);
    }
    map.jumpTo({ center: pose.center as [number, number], zoom: pose.zoom, pitch: pose.pitch, bearing: pose.bearing, ...(elevation !== undefined ? { elevation } : {}) });
    const fadeIn = ramp(frame, 0, 20);
    // Strokes thin out in wide views, where a province is only a few hundred pixels across.
    const k = Math.min(1, Math.max(0.5, (pose.zoom - 2) / 4));
    meta.layers.forEach((l, i) => {
      const id = `l${i}`;
      const color = colorOf(l.style.color, i);
      const w = (l.style.width ?? (l.kind === "line" ? 3 : 1.5)) * k;
      const glow = map.getLayer(`${id}-glow`);
      type P = Parameters<Map["setPaintProperty"]>;
      const set = (layer: string, prop: P[1], value: P[2]) => map.setPaintProperty(layer, prop, value);
      if (l.kind === "line") {
        set(id, "line-width", w);
        if (glow) { set(`${id}-glow`, "line-width", w * 4); set(`${id}-glow`, "line-blur", w * 3); }
      }
      if (l.reveal?.by === "along") {
        const p = Math.max(1e-4, revealValue(l.reveal, t));
        set(id, "line-opacity", fadeIn);
        set(id, "line-gradient", ["step", ["line-progress"], color, p, NONE]);
        if (glow) {
          set(`${id}-glow`, "line-opacity", 0.55 * fadeIn);
          set(`${id}-glow`, "line-gradient", ["step", ["line-progress"], color, p, NONE]);
        }
        return;
      }
      if (!l.reveal) {
        const o = fadeIn * (l.style.opacity ?? 1);
        const lo: ExpressionSpecification = ["*", o, l.outside === "dim" ? ["case", ["==", ["get", "in"], false], 0.35, 1] : 1];
        if (l.kind === "line") { set(id, "line-opacity", lo); if (glow) set(`${id}-glow`, "line-opacity", ["*", 0.55, lo]); }
        else if (l.kind === "point") { set(id, "circle-opacity", o); set(id, "circle-stroke-opacity", o); }
        else { set(id, "fill-opacity", 0.45 * o); set(`${id}-edge`, "line-opacity", o); }
        return;
      }
      // A feature fades in when the clock passes its time, lights up brighter and wider, then settles to its colour.
      const v = revealValue(l.reveal, t);
      const span = (l.reveal.to - l.reveal.from) * 0.015 + 1e-3;
      const settle = span * 8;
      const fresh: ExpressionSpecification = ["-", v, ["get", "t"]];
      const op: ExpressionSpecification = l.outside === "dim" ? ["*", ["case", ["==", ["get", "in"], false], 0.35, 1], shown(v, span)] : shown(v, span);
      if (l.kind === "line") {
        set(id, "line-opacity", op);
        set(id, "line-width", ["interpolate", ["linear"], fresh, 0, w * 1.7, settle, w]);
        set(id, "line-color", ["interpolate", ["linear"], fresh, 0, mix(color, "#ffffff", 0.75), settle, color]);
        if (glow) {
          set(`${id}-glow`, "line-opacity", ["*", 0.55, op]);
          set(`${id}-glow`, "line-width", ["interpolate", ["linear"], fresh, 0, w * 5.5, settle, w * 4]);
        }
      } else if (l.kind === "point") {
        set(id, "circle-opacity", op);
        set(id, "circle-stroke-opacity", op);
        set(id, "circle-radius", ["interpolate", ["linear"], fresh, 0, (l.style.radius ?? 5) * 1.7 * k, settle, (l.style.radius ?? 5) * k]);
      } else {
        set(id, "fill-opacity", ["*", 0.45, op]);
        set(`${id}-edge`, "line-opacity", op);
      }
    });
    const settled = () => {
      const pts = labels.map((l) => {
        const q = map.project(l.coord);
        return q.x > 0 && q.x < width && q.y > 0 && q.y < height ? { x: q.x, y: q.y } : null;
      });
      setShot({ frame, pts });
    };
    map.once("idle", settled);
    map.triggerRepaint();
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
    if (shot && shot.frame === frame && frameHandle.current !== null) {
      continueRender(frameHandle.current);
      frameHandle.current = null;
    }
  }, [shot, frame]);

  const fadeIn = ramp(frame, 0, 20);
  const minZoom = cam ? Math.min(...cam.keys.map((k) => k.zoom)) : 0;
  const z = pose?.zoom ?? 0;
  const body = (
    <AbsoluteFill style={{ background: meta?.basemap === "plain" ? theme.ocean1 : "#0b1520" }}>
      <div ref={container} style={{ position: "absolute", width, height, opacity: fadeIn }} />
      {onImagery ? <AbsoluteFill style={{ background: `linear-gradient(180deg, ${theme.imagery.halo} 0%, transparent 26%, transparent 76%, ${theme.imagery.halo} 100%)` }} /> : null}
      {shot && meta
        ? labels.map((l, i) => {
            const q = shot.pts[i];
            if (!q) return null;
            if (l.kind === "outline") {
              // Unit names belong to the wide view; they give way to the place names as the camera closes in.
              const o = Math.min(1, Math.max(0, (minZoom + (l.hl ? 2.2 : 1.6) - z) / 0.6));
              return o > 0 ? <MapLabel key={i} x={q.x} y={q.y} text={l.name} size={s.labelSmall * (l.hl ? 1.1 : 0.78)} opacity={o * fadeIn} dot={false} anchor="bottom" /> : null;
            }
            if (l.kind === "layer") {
              const rv = meta.layers[l.layer!].reveal;
              const o = rv && rv.by !== "along" && l.t !== null && l.t !== undefined ? Math.min(1, Math.max(0, (revealValue(rv, t) - l.t) / ((rv.to - rv.from) * 0.03 + 1e-3))) : ramp(frame, durationInFrames * 0.35, durationInFrames * 0.35 + 18);
              return o > 0 ? <MapLabel key={i} x={q.x} y={q.y} text={l.name} size={s.labelSmall} opacity={o} dot={meta.layers[l.layer!].kind === "point"} color={colorOf(meta.layers[l.layer!].style.color, l.layer!)} frameWidth={width} /> : null;
            }
            const at = (l.at ?? 0.5) * durationInFrames;
            return <MapLabel key={i} x={q.x} y={q.y} text={l.name} note={l.note} size={s.label} opacity={ramp(frame, at, at + 18)} frameWidth={width} />;
          })
        : null}
      {counter?.layer?.reveal ? <Counter s={s} t={t} bottom={noteTop(credits === "end" ? "" : sourceText, s, width)} c={counter as Required<typeof counter>} /> : null}
      {meta ? <Legend s={s} layers={meta.layers} opacity={fadeIn} bottom={noteTop(credits === "end" ? "" : sourceText, s, width)} /> : null}
      <Title title={ly.title} subtitle={ly.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={fadeIn} text={sourceText} />
      {ly.sample ? <SampleWatermark s={s} width={width} height={height} /> : null}
    </AbsoluteFill>
  );
  return onImagery ? <OnImagery>{body}</OnImagery> : body;
};

/** The reveal clock as a big year (date reveals) with the running total of the layer underneath. */
const Counter: React.FC<{ s: ReturnType<typeof useScale>; t: number; bottom: number; c: Omit<CounterConfig, "layer"> & { layer: LayerMeta } }> = ({ s, t, bottom, c }) => {
  const ink = useInk();
  const rv = c.layer.reveal!;
  const v = revealValue(rv, t);
  let total = 0;
  if (c.values) {
    // Official figures by year, counted smoothly from one year's value to the next.
    const pts = Object.entries(c.values).map(([y, x]) => [Number(y), x]).sort((a, b) => a[0] - b[0]);
    const i = pts.findIndex(([y]) => y > v);
    if (i === -1) total = pts[pts.length - 1][1];
    else if (i > 0) total = pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * (v - pts[i - 1][0]) / (pts[i][0] - pts[i - 1][0]);
  } else for (const [ft, km, kmIn] of c.layer.steps) if (ft <= v) total += c.measure === "length" ? (c.within === "highlight" ? kmIn : km) : 1;
  const value = c.measure === "length" ? `${fmt.format(total)} ${c.unit ?? T.kmUnit}` : `${fmt.format(total)}${c.unit ? ` ${c.unit}` : ""}`;
  const shadow = `0 2px 14px ${ink.halo}`;
  return (
    <div style={{ position: "absolute", left: s.margin, bottom, fontFamily: FONT, color: ink.ink, textShadow: shadow }}>
      {rv.by !== "order" ? <div style={{ fontSize: s.title * 1.7, fontWeight: 700, lineHeight: 1, fontVariantNumeric: "tabular-nums" }}>{Math.floor(Math.min(v, rv.to))}</div> : null}
      <div style={{ fontSize: s.subtitle, color: ink.inkSoft, marginTop: s.u * 10 }}>
        {c.label ? `${c.label} ` : ""}
        <span style={{ color: ink.ink, fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>{value}</span>
      </div>
    </div>
  );
};

/** One row per named layer: its colour and kind as a small swatch. */
const Legend: React.FC<{ s: ReturnType<typeof useScale>; layers: LayerMeta[]; opacity: number; bottom: number }> = ({ s, layers, opacity, bottom }) => {
  const ink = useInk();
  const rows = layers.map((l, i) => ({ l, i })).filter(({ l }) => l.name);
  if (!rows.length) return null;
  const sw = 34 * s.u;
  return (
    <div style={{ position: "absolute", right: s.margin, bottom, fontFamily: FONT, color: ink.ink, opacity, textShadow: `0 1px 8px ${ink.halo}` }}>
      {rows.map(({ l, i }) => {
        const color = colorOf(l.style.color, i);
        return (
          <div key={i} style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", height: sw * 1.3, fontSize: s.labelSmall }}>
            <div style={{ marginRight: 14 * s.u }}>{l.name}</div>
            {l.kind === "line" ? <div style={{ width: sw, height: 5 * s.u, borderRadius: 3 * s.u, background: color, boxShadow: `0 0 ${8 * s.u}px ${color}` }} />
              : l.kind === "point" ? <div style={{ width: sw * 0.45, height: sw * 0.45, margin: `0 ${sw * 0.275}px`, borderRadius: "50%", background: color, boxShadow: `0 0 0 ${2 * s.u}px ${ink.ink}` }} />
                : <div style={{ width: sw, height: sw * 0.6, background: alpha(color, 0.55), border: `${2 * s.u}px solid ${color}` }} />}
          </div>
        );
      })}
    </div>
  );
};