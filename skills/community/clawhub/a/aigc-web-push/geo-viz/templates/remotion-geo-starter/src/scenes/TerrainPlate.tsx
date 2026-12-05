import React, { useEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, useCurrentFrame, useVideoConfig } from "remotion";
import type { StyleSpecification } from "maplibre-gl";
import config from "../../scenes.config.json";
import { publicUrl, useFonts, useJson } from "../lib/assets";
import { createPlateMap, platePose, type Plan } from "../lib/maplibre";
import { MapLabel, ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { mix, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type DemInfo = { encoding: "terrarium" | "mapbox"; tileSize: number; minzoom: number; maxzoom: number };

/** Hypsometric tint: green valleys → rock → snow. Adjust stops to the region's elevation range. */
const RELIEF = ["interpolate", ["linear"], ["elevation"],
  0, "#2a4232", 1500, "#3a5a3f", 2800, "#5f6f48", 3800, "#6b6a4e", 4600, "#76705f", 5200, "#aaa59b", 5700, "#e6e4df", 6300, "#ffffff"];

export const TerrainPlate: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const t = config.terrain;
  const plan = useJson<Plan>(`geo/plans/terrain-${width}x${height}.json`);
  const dem = useJson<DemInfo>("geo/dem/info-terrain.json");
  const container = useRef<HTMLDivElement>(null);
  const [handle] = useState(() => delayRender("Rendering terrain plate"));
  const [labels, setLabels] = useState<{ x: number; y: number }[] | null>(null);
  useFonts([t.title, t.subtitle, ...t.labels.map((l) => l.name + (l.note ?? "")), T.exaggeration(t.exaggeration)]);

  const style = useMemo<StyleSpecification | null>(() => {
    if (!dem) return null;
    const source = {
      type: "raster-dem" as const,
      tiles: [`${publicUrl("geo/dem/tiles")}/{z}/{x}/{y}.webp`],
      tileSize: dem.tileSize,
      encoding: dem.encoding,
      minzoom: dem.minzoom,
      maxzoom: dem.maxzoom,
    };
    return {
      version: 8,
      sources: { dem: source, demShade: source },
      layers: [
        { id: "bg", type: "background", paint: { "background-color": theme.bg } },
        { id: "relief", type: "color-relief", source: "dem", paint: { "color-relief-color": RELIEF as never } },
        {
          id: "shade",
          type: "hillshade",
          source: "demShade",
          paint: {
            "hillshade-method": "igor",
            "hillshade-exaggeration": 0.8,
            "hillshade-shadow-color": "#0e1824",
            "hillshade-highlight-color": "#f6f1e7",
          },
        },
      ],
      terrain: { source: "dem", exaggeration: t.exaggeration },
      sky: {
        "sky-color": theme.bg,
        "horizon-color": mix(theme.bg, "#9cc3ff", 0.45),
        "fog-color": mix(theme.bg, theme.land, 0.5),
        "sky-horizon-blend": 0.7,
        "horizon-fog-blend": 0.7,
        "fog-ground-blend": 0.35,
        "atmosphere-blend": 0,
      },
    } as StyleSpecification;
  }, [dem, t.exaggeration]);

  useEffect(() => {
    if (!plan || !style || !container.current) return;
    createPlateMap(container.current, style, plan)
      .then((map) => {
        setLabels(t.labels.map((l) => map.project(l.coord as [number, number])));
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [plan, style, handle, t.labels]);

  const fadeIn = ramp(frame, 0, 25);
  const push = ramp(frame, 0, durationInFrames - 1, Easing.inOut(Easing.sin));
  const pose = plan ? platePose(plan, push) : null;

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
      {labels && pose
        ? t.labels.map((l, i) => {
            const q = pose.toScreen(labels[i]);
            return <MapLabel key={l.name} x={q.x} y={q.y} text={l.name} note={l.note} size={s.label} opacity={ramp(frame, 50, 80)} anchor="top" />;
          })
        : null}
      <Title title={t.title} subtitle={t.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={fadeIn} text={sourceLine(t.attribution, T.exaggeration(t.exaggeration))} />
    </AbsoluteFill>
  );
};
