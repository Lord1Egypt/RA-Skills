import React, { useMemo } from "react";
import { AbsoluteFill, Easing, useCurrentFrame, useVideoConfig } from "remotion";
import { geoConicEqualArea, geoPath } from "d3-geo";
import * as turf from "@turf/turf";
import type { Feature, FeatureCollection, LineString, MultiPolygon, Polygon } from "geojson";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { d3Winding } from "../lib/geo";
import { MapLabel, ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, alpha, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type At = { at: number };
type RiverData = {
  stem: Feature<LineString>;
  basin: Feature<Polygon | MultiPolygon, { areaKm2: number }>;
  tributaries: FeatureCollection<LineString, At & { name: string | null; scalerank: number }>;
  lakes: FeatureCollection<Polygon | MultiPolygon, At & { name: string | null }>;
  land: FeatureCollection<Polygon | MultiPolygon>;
  labels: (At & { name: string; coord: [number, number] })[];
};
type Pt = { x: number; y: number };

const WATER = theme.water;

export const RiverBasin: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const rv = config.river;
  const portrait = height > width;
  const data = useJson<RiverData>("geo/river/river.json");
  useFonts([rv.title, rv.subtitle, rv.facts, rv.attribution, rv.sourceLabel, rv.stat, T.basinIndicative, ...rv.labels.map((l) => l.name)]);

  const model = useMemo(() => {
    if (!data) return null;
    const [w, so, e, n] = turf.bbox(data.basin);
    // Conic equal-area with standard parallels at 1/6 and 5/6 of the basin's latitude span.
    const projection = geoConicEqualArea()
      .rotate([-(w + e) / 2, 0])
      .parallels([so + (n - so) / 6, n - (n - so) / 6]);
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6 + 30 * s.u;
    const bottom = height - s.margin * (portrait ? 3.2 : 2.2);
    projection.fitExtent([[s.margin, top], [width - s.margin, bottom]], d3Winding(data.basin));
    const path = geoPath(projection);
    const P = (c: number[]): Pt => {
      const [x, y] = projection(c as [number, number])!;
      return { x, y };
    };
    const stem = data.stem.geometry.coordinates.map(P);
    const cum = [0];
    for (let i = 1; i < stem.length; i++) cum.push(cum[i - 1] + Math.hypot(stem[i].x - stem[i - 1].x, stem[i].y - stem[i - 1].y));
    // Ground position along the stem → pixel position, so geographic `at` values line up with the drawing.
    const geoCum = [0];
    const sc = data.stem.geometry.coordinates;
    for (let i = 1; i < sc.length; i++) geoCum.push(geoCum[i - 1] + turf.distance(sc[i - 1], sc[i]));
    const total = geoCum[geoCum.length - 1];
    const pxAt = (at: number) => {
      const target = at * total;
      let i = 1;
      while (i < geoCum.length - 1 && geoCum[i] < target) i++;
      const k = (target - geoCum[i - 1]) / Math.max(geoCum[i] - geoCum[i - 1], 1e-9);
      return cum[i - 1] + (cum[i] - cum[i - 1]) * Math.min(1, Math.max(0, k));
    };
    const labels = data.labels.map((l) => {
      const p = P(l.coord);
      // Side away from the river: above it where the stem runs sideways, beside it where it runs up/down.
      let j = 0;
      let best = Infinity;
      stem.forEach((q, i) => {
        const d = Math.hypot(q.x - p.x, q.y - p.y);
        if (d < best) [best, j] = [d, i];
      });
      const a = stem[Math.max(0, j - 6)];
      const b = stem[Math.min(stem.length - 1, j + 6)];
      const horizontal = Math.abs(b.x - a.x) > Math.abs(b.y - a.y);
      const above = p.y <= stem[j].y;
      const anchor: "top" | "bottom" | "right" = horizontal ? (above ? "top" : "bottom") : "right";
      return { ...l, p, anchor };
    });
    return { path, stem, cum, pxAt, labels, P };
  }, [data, height, portrait, s, width]);

  if (!model || !data) return <AbsoluteFill style={{ background: theme.bg }} />;

  const landIn = ramp(frame, 0, 25);
  const basinIn = ramp(frame, 15, 55);
  const growStart = 50;
  const growEnd = durationInFrames - 90;
  const grow = ramp(frame, growStart, growEnd, Easing.inOut(Easing.sin));
  const statIn = ramp(frame, growEnd - 10, growEnd + 20);
  // Features near the mouth must finish appearing before the head arrives, not after the video ends.
  const shown = (at: number, lead = 0.015) => {
    const a = Math.min(at, 1 - lead * 2);
    return ramp(grow, a - lead, a + lead * 2, (x) => x);
  };

  // Visible part of the stem in pixels, plus the head position.
  const target = model.pxAt(grow);
  let i = 1;
  while (i < model.stem.length && model.cum[i] < target) i++;
  const k = i < model.stem.length ? (target - model.cum[i - 1]) / Math.max(model.cum[i] - model.cum[i - 1], 1e-9) : 1;
  const head =
    i < model.stem.length
      ? { x: model.stem[i - 1].x + (model.stem[i].x - model.stem[i - 1].x) * k, y: model.stem[i - 1].y + (model.stem[i].y - model.stem[i - 1].y) * k }
      : model.stem[model.stem.length - 1];
  const visible = [...model.stem.slice(0, i), head];
  const d = `M${visible.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join("L")}`;
  const tribWidth = (rank: number) => Math.max(1, 3.2 - (rank - 5) * 0.55) * s.u;
  const start = model.stem[0];

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 45%, ${theme.bgGlow} 0%, ${theme.bg} 75%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        <defs>
          <filter id="riverGlow" x="-10%" y="-10%" width="120%" height="120%">
            <feGaussianBlur stdDeviation={6 * s.u} />
          </filter>
        </defs>
        <g opacity={landIn}>
          {data.land.features.map((f, j) => (
            <path key={j} d={model.path(d3Winding(f)) ?? ""} fill={theme.land} />
          ))}
        </g>
        <path
          d={model.path(d3Winding(data.basin)) ?? ""}
          fill={alpha(WATER, 0.1)}
          stroke={alpha(WATER, 0.55)}
          strokeWidth={1.6 * s.u}
          strokeDasharray={`${6 * s.u} ${5 * s.u}`}
          opacity={basinIn}
        />
        {data.tributaries.features.map((f, j) => (
          <path
            key={j}
            d={model.path(f) ?? ""}
            fill="none"
            stroke={WATER}
            strokeOpacity={0.55}
            strokeWidth={tribWidth(f.properties.scalerank)}
            strokeLinecap="round"
            opacity={shown(f.properties.at)}
          />
        ))}
        {data.lakes.features.map((f, j) => (
          <path key={j} d={model.path(d3Winding(f)) ?? ""} fill={WATER} fillOpacity={0.75} opacity={shown(f.properties.at)} />
        ))}
        {grow > 0 ? (
          <>
            <path d={d} fill="none" stroke={WATER} strokeWidth={12 * s.u} opacity={0.35} filter="url(#riverGlow)" strokeLinejoin="round" />
            <path d={d} fill="none" stroke={WATER} strokeWidth={4.5 * s.u} strokeLinecap="round" strokeLinejoin="round" />
          </>
        ) : null}
        {grow > 0 && grow < 1 ? <circle cx={head.x} cy={head.y} r={7 * s.u} fill={theme.ink} /> : null}
      </svg>

      {rv.sourceLabel ? (
        <MapLabel x={start.x} y={start.y} text={rv.sourceLabel} size={s.labelSmall} opacity={ramp(frame, growStart - 15, growStart + 5)} color={WATER} anchor="top" />
      ) : null}
      {model.labels.map((l) => (
        <MapLabel
          key={l.name}
          x={l.p.x}
          y={l.p.y}
          text={l.name}
          size={s.labelSmall}
          opacity={shown(l.at, 0.01)}
          color={theme.ink}
          anchor={l.anchor}
          frameWidth={width}
        />
      ))}

      <div
        style={{
          position: "absolute",
          left: s.margin,
          bottom: s.margin * (portrait ? 1.9 : 1.3),
          fontFamily: FONT,
          color: theme.ink,
          opacity: statIn,
          textShadow: `0 2px 10px ${theme.halo}`,
        }}
      >
        {rv.stat ? <div style={{ fontSize: s.label, fontWeight: 700 }}>{rv.stat}</div> : null}
        {rv.facts ? <div style={{ fontSize: s.labelSmall, color: theme.inkSoft, marginTop: 6 * s.u }}>{rv.facts}</div> : null}
      </div>

      <Title title={rv.title} subtitle={rv.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={landIn} text={sourceLine(rv.attribution, T.basinIndicative)} />
    </AbsoluteFill>
  );
};
