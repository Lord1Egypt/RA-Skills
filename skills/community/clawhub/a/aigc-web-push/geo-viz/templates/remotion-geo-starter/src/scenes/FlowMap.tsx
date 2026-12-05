import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { geoEqualEarth, geoPath } from "d3-geo";
import type { FeatureCollection, Geometry } from "geojson";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { d3Winding, fitMap } from "../lib/geo";
import { MapLabel, ramp, SampleWatermark, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type Place = { name: string; coord: [number, number] };
type FlowData = { hub: Place; flows: (Place & { value: number })[] };
type Pt = { x: number; y: number };

const bez = (a: Pt, c: Pt, b: Pt, t: number): Pt => ({
  x: (1 - t) ** 2 * a.x + 2 * (1 - t) * t * c.x + t ** 2 * b.x,
  y: (1 - t) ** 2 * a.y + 2 * (1 - t) * t * c.y + t ** 2 * b.y,
});


export const FlowMap: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.flow;
  const portrait = height > width;
  const data = useJson<FlowData>("geo/data/flow.json");
  const land = useJson<FeatureCollection<Geometry>>("geo/vectors/ne_110m_admin_0_countries.geojson");
  const fmt = useMemo(() => new Intl.NumberFormat(config.locale, { maximumFractionDigits: 0 }), []);
  useFonts([c.title, c.subtitle, c.unit, c.attribution, T.sample, T.sampleBadge, T.share, T.lineWidth, "%0123456789,.", ...c.flows.map((f) => f.name), c.hub.name]);

  const layout = useMemo(() => {
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6 + (portrait && c.sample ? 70 * s.u : 0);
    const side = portrait ? 0 : width * 0.24;
    const mapBottom = height - s.margin * 1.4;
    return {
      map: [[s.margin * 0.5, top], [width - side - s.margin * 0.5, mapBottom]] as [[number, number], [number, number]],
      panel: { x: portrait ? s.margin : width - side + s.margin * 0.1, y: top + 40 * s.u },
    };
  }, [height, portrait, s, width, c.sample]);

  const model = useMemo(() => {
    if (!data || !land) return null;
    const features = land.features.map(d3Winding).filter((f) => (f.properties as { CONTINENT?: string })?.CONTINENT !== "Antarctica");
    // Centre the projection on the hub so every flow takes its short way round.
    const projection = geoEqualEarth().rotate([-data.hub.coord[0], 0]);
    const panelH = portrait ? (100 + 48 * data.flows.length) * s.u : 0;
    const { bottom: mapBottom } = fitMap(projection, layout.map, { type: "FeatureCollection", features } as FeatureCollection, panelH);
    const path = geoPath(projection);
    const P = (c: [number, number]): Pt => {
      const [x, y] = projection(c)!;
      return { x, y };
    };
    const hub = P(data.hub.coord);
    const vmax = Math.max(...data.flows.map((f) => f.value));
    const total = data.flows.reduce((a, f) => a + f.value, 0);
    const flows = [...data.flows]
      .sort((a, b) => b.value - a.value)
      .map((f, i) => {
        const end = P(f.coord);
        const dx = end.x - hub.x;
        const dy = end.y - hub.y;
        const len = Math.hypot(dx, dy);
        // Bend every arc upward (toward smaller y) by a quarter of its length.
        let nx = -dy / len;
        let ny = dx / len;
        if (ny > 0) [nx, ny] = [-nx, -ny];
        const ctrl = { x: (hub.x + end.x) / 2 + nx * len * 0.25, y: (hub.y + end.y) / 2 + ny * len * 0.25 };
        return { ...f, i, end, ctrl, len, share: f.value / total, w: (2 + 14 * (f.value / vmax)) * s.u };
      });
    return { features, path, hub, flows, vmax, mapBottom };
  }, [data, land, layout.map, s.u, portrait]);

  if (!model || !data) return <AbsoluteFill style={{ background: theme.bg }} />;

  const mapIn = ramp(frame, 0, 25);
  const hubIn = ramp(frame, 15, 35);
  const startOf = (i: number) => 40 + i * 14;
  const drawFrames = 40;
  const listIn = ramp(frame, durationInFrames * 0.55, durationInFrames * 0.65);

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 45% 45%, ${theme.bgGlow} 0%, ${theme.bg} 70%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        <defs>
          <filter id="flowGlow" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation={5 * s.u} />
          </filter>
        </defs>
        <g opacity={mapIn}>
          {model.features.map((f, i) => (
            <path key={i} d={model.path(f) ?? ""} fill={theme.land} stroke={theme.land} strokeWidth={0.6 * s.u} />
          ))}
        </g>
        {model.flows.map((f) => {
          const t = ramp(frame, startOf(f.i), startOf(f.i) + drawFrames);
          if (t <= 0) return null;
          const d = `M${model.hub.x},${model.hub.y} Q${f.ctrl.x},${f.ctrl.y} ${f.end.x},${f.end.y}`;
          // Particles: count ∝ value, constant speed in pixels, positions derived only from the frame.
          const n = Math.max(2, Math.round(8 * (f.value / model.vmax)));
          const speed = (3.2 * s.u) / f.len;
          const live = ramp(frame, startOf(f.i) + drawFrames, startOf(f.i) + drawFrames + 15);
          return (
            <g key={f.name}>
              <path d={d} fill="none" stroke={theme.accent} strokeWidth={f.w * 1.8} opacity={0.25} filter="url(#flowGlow)" pathLength={1} strokeDasharray={`${t} 1`} />
              <path d={d} fill="none" stroke={theme.accent} strokeWidth={f.w} strokeLinecap="round" opacity={0.85} pathLength={1} strokeDasharray={`${t} 1`} />
              {live > 0
                ? Array.from({ length: n }, (_, k) => {
                    const u = (frame * speed + k / n) % 1;
                    const p = bez(model.hub, f.ctrl, f.end, u);
                    return <circle key={k} cx={p.x} cy={p.y} r={Math.max(2.5 * s.u, f.w * 0.45)} fill={theme.ink} opacity={live * 0.9} />;
                  })
                : null}
              <circle cx={f.end.x} cy={f.end.y} r={(6 + 10 * (f.value / model.vmax)) * s.u * ramp(frame, startOf(f.i) + drawFrames - 8, startOf(f.i) + drawFrames + 8)} fill={theme.accent} stroke={theme.ink} strokeWidth={2 * s.u} />
            </g>
          );
        })}
        <circle cx={model.hub.x} cy={model.hub.y} r={14 * s.u * hubIn} fill={theme.ink} stroke={theme.accent} strokeWidth={4 * s.u} />
      </svg>

      {model.flows.map((f) => {
        const o = ramp(frame, startOf(f.i) + drawFrames - 5, startOf(f.i) + drawFrames + 12);
        const right = f.end.x >= model.hub.x;
        return (
          <MapLabel
            key={f.name}
            x={f.end.x}
            y={f.end.y}
            dot={false}
            text={f.name}
            note={`${fmt.format(f.value)} ${c.unit}`}
            size={s.labelSmall}
            opacity={o}
            anchor={right ? "right" : "left"}
            frameWidth={width}
          />
        );
      })}
      <MapLabel x={model.hub.x} y={model.hub.y} dot={false} text={data.hub.name} size={s.label} opacity={hubIn} anchor="top" />

      <div style={{ position: "absolute", left: layout.panel.x, top: portrait ? model.mapBottom + 60 * s.u : layout.panel.y, fontFamily: FONT, color: theme.ink, opacity: listIn }}>
        <div style={{ fontSize: s.labelSmall, color: theme.inkSoft, marginBottom: 14 * s.u }}>{T.share}</div>
        {model.flows.map((f) => (
          <div key={f.name} style={{ display: "flex", alignItems: "center", height: 48 * s.u, fontSize: s.labelSmall }}>
            <div style={{ width: 150 * s.u, fontWeight: 700 }}>{f.name}</div>
            <div style={{ width: 160 * s.u * (f.share / model.flows[0].share), height: 10 * s.u, background: theme.accent, borderRadius: 5 * s.u, marginRight: 14 * s.u }} />
            <div style={{ color: theme.inkSoft, fontVariantNumeric: "tabular-nums" }}>{(f.share * 100).toFixed(1)}%</div>
          </div>
        ))}
      </div>

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={mapIn} text={sourceLine(c.attribution, T.lineWidth)} />
      {c.sample ? <SampleWatermark s={s} width={width} height={height} /> : null}
    </AbsoluteFill>
  );
};
