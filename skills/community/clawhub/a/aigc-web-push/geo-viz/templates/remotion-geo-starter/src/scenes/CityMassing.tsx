import React, { useEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, useCurrentFrame, useVideoConfig } from "remotion";
import type { ExpressionSpecification, Map, StyleSpecification } from "maplibre-gl";
import type { FeatureCollection } from "geojson";
import config from "../../scenes.config.json";
import { publicUrl, useFonts, useJson } from "../lib/assets";
import { createPlateMap, platePose, projectAbove, type Plan } from "../lib/maplibre";
import { MapLabel, ramp, SourceNote, Title } from "../lib/ui";
import { mix, theme, useScale } from "../theme";

/** Height ramp: low blocks recede into the night, towers glow warm. */
const COLOR: ExpressionSpecification = ["interpolate", ["linear"], ["get", "render_height"],
  0, theme.land, 40, mix(theme.land, theme.accent2, 0.15), 120, mix(mix(theme.land, theme.ink, 0.4), theme.accent2, 0.15),
  ...(theme.light
    ? [250, mix(theme.ink, theme.accent, 0.25), 450, theme.accent]
    : [250, mix(theme.ink, theme.highlight, 0.25), 450, mix(mix(theme.accent, theme.highlight, 0.45), "#ffffff", 0.2)])];

/**
 * Skyline rising: every building grows at the same speed up to its own height, so low blocks finish
 * first and towers keep climbing. Only paint changes per frame; the camera never moves (no shimmer).
 */
const heightAt = (cap: number): ExpressionSpecification => ["min", ["get", "render_height"], cap];
const baseAt = (cap: number): ExpressionSpecification => ["min", ["get", "render_min_height"], cap];

export const CityMassing: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.city;
  const plan = useJson<Plan>(`geo/plans/city-${width}x${height}.json`);
  const baseStyle = useJson<StyleSpecification>("geo/basemap/city.style.json");
  /** Landmarks snapped to their building (WGS-84 centroid + height) by fetch-data. */
  const landmarks = useJson<{ name: string; note?: string; coord: [number, number]; height: number }[]>("geo/city-labels.json");
  /** Footprints of landmarks whose label sets "height" (OSM often has landmark towers far too low). */
  const overrides = useJson<FeatureCollection>("geo/city-landmarks.geojson");
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<Map | null>(null);
  const [labels, setLabels] = useState<{ ground: { x: number; y: number }; roof: { x: number; y: number } }[] | null>(null);
  const [handle] = useState(() => delayRender("Rendering city plate"));
  const lastCap = useRef<number | null>(null);
  useFonts([c.title, c.subtitle, ...c.labels.map((l) => l.name + (l.note ?? ""))]);

  const growth = ramp(frame, 15, Math.round(durationInFrames * 0.55), Easing.out(Easing.cubic));
  const tallest = Math.max(c.maxHeight, ...(landmarks ?? []).map((l) => l.height));
  const cap = Math.max(0.01, growth * tallest);

  const style = useMemo<StyleSpecification | null>(() => {
    if (!baseStyle || !overrides) return null;
    const json = JSON.stringify(baseStyle)
      .replaceAll("__LOCAL__/{z}/{x}/{y}.pbf", `${publicUrl("geo/basemap/tiles")}/{z}/{x}/{y}.pbf`)
      .replaceAll("__SPRITE__", publicUrl("geo/basemap/sprite"));
    const st = JSON.parse(json) as StyleSpecification;
    const src = Object.keys(st.sources)[0];
    st.layers.push({
      id: "city-massing",
      type: "fill-extrusion",
      source: src,
      "source-layer": "building",
      filter: ["!", ["has", "hide_3d"]],
      paint: {
        "fill-extrusion-color": COLOR,
        "fill-extrusion-height": heightAt(cap),
        "fill-extrusion-base": baseAt(cap),
        "fill-extrusion-opacity": 0.95,
        "fill-extrusion-vertical-gradient": true,
      },
    });
    st.sources.landmarks = { type: "geojson", data: overrides };
    st.layers.push({
      id: "city-landmarks",
      type: "fill-extrusion",
      source: "landmarks",
      paint: {
        "fill-extrusion-color": COLOR,
        "fill-extrusion-height": heightAt(cap),
        "fill-extrusion-base": 0,
        "fill-extrusion-opacity": 0.95,
        "fill-extrusion-vertical-gradient": true,
      },
    });
    st.light = { anchor: "viewport", color: "#ffffff", intensity: 0.35, position: [1.3, 210, 35] };
    return st;
    // The initial style is built once; later frames only update paint.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [baseStyle, overrides]);

  useEffect(() => {
    if (!plan || !style || !landmarks || !container.current) return;
    createPlateMap(container.current, style, plan)
      .then((m) => {
        setLabels(landmarks.map((l) => ({ ground: m.project(l.coord), roof: projectAbove(m, l.coord, l.height) })));
        setMap(m);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [plan, style, handle, landmarks]);

  // Per frame: set the growth cap and wait until the plate has been redrawn.
  useEffect(() => {
    if (!map || lastCap.current === cap) return;
    lastCap.current = cap;
    const h = delayRender(`City growth frame ${frame}`);
    map.setPaintProperty("city-massing", "fill-extrusion-height", heightAt(cap));
    map.setPaintProperty("city-massing", "fill-extrusion-base", baseAt(cap));
    map.setPaintProperty("city-landmarks", "fill-extrusion-height", heightAt(cap));
    map.once("idle", () => continueRender(h));
    map.triggerRepaint();
  }, [map, cap, frame]);

  const fadeIn = ramp(frame, 0, 20);
  const push = ramp(frame, 0, durationInFrames - 1, Easing.inOut(Easing.sin));
  const pose = plan ? platePose(plan, push) : null;
  const labelIn = ramp(frame, Math.round(durationInFrames * 0.5), Math.round(durationInFrames * 0.6));

  return (
    <AbsoluteFill style={{ background: theme.bg, overflow: "hidden" }}>
      {plan ? (
        <div
          ref={container}
          style={{
            position: "absolute",
            width: plan.plateWidth,
            height: plan.plateHeight,
            transformOrigin: "0 0",
            transform: pose?.transform,
            opacity: fadeIn,
          }}
        />
      ) : null}
      <AbsoluteFill
        style={{ background: `linear-gradient(180deg, ${theme.halo} 0%, transparent 30%, transparent 82%, ${theme.halo} 100%)` }}
      />
      {labels && landmarks && pose
        ? landmarks.map((l, i) => {
            // The label rides the roof as the tower grows, then keeps a short leader above it.
            const g = labels[i].ground;
            const r = labels[i].roof;
            const k = Math.min(1, cap / Math.max(l.height, 1));
            const q = pose.toScreen({ x: g.x + (r.x - g.x) * k, y: g.y + (r.y - g.y) * k });
            return (
              <MapLabel key={l.name} x={q.x} y={q.y} text={l.name} note={l.note} size={s.labelSmall} opacity={labelIn} anchor="top" stem={40 * s.u} />
            );
          })
        : null}
      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={fadeIn} text={c.attribution} />
    </AbsoluteFill>
  );
};
