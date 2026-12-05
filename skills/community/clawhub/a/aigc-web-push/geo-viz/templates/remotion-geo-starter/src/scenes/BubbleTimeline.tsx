import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { geoEqualEarth, geoPath } from "d3-geo";
import { scaleSqrt } from "d3-scale";
import type { FeatureCollection, Geometry } from "geojson";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { d3Winding, fitMap } from "../lib/geo";
import { ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type Series = { name: string; name_zh: string | null; continent: string; coord: [number, number]; values: Record<string, number> };
type Data = { indicator: string; indicatorName: string; years: [number, number]; lastUpdated: string; series: Record<string, Series> };

const CONTINENT_COLOR: Record<string, string> = Object.fromEntries(
  ["Asia", "Europe", "North America", "South America", "Africa", "Oceania"].map((c, i) => [c, theme.series[i % theme.series.length]]),
);

/**
 * Value at a fractional year: linear between neighbouring observed years; null outside the observed range
 * (a country that has no data yet is not drawn, never extrapolated).
 */
const valueAt = (v: Record<string, number>, year: number) => {
  const a = Math.floor(year);
  const k = year - a;
  const va = v[a];
  const vb = v[a + 1];
  if (va === undefined) return null;
  if (k === 0 || vb === undefined) return k === 0 ? va : null;
  return va + (vb - va) * k;
};

export const BubbleTimeline: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const b = config.bubble;
  const portrait = height > width;
  const data = useJson<Data>("geo/data/bubble.json");
  const land = useJson<FeatureCollection<Geometry>>("geo/vectors/ne_110m_admin_0_countries.geojson");
  const zh = config.locale.startsWith("zh");
  const fmt = useMemo(() => new Intl.NumberFormat(config.locale, { maximumFractionDigits: 0 }), []);

  const [y0, y1] = b.years;
  // Timeline: map in → years play at constant speed → hold on the last year.
  const playStart = 40;
  const playEnd = durationInFrames - 75;
  const year = y0 + (y1 - y0) * ramp(frame, playStart, playEnd, (x) => x);

  const layout = useMemo(() => {
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6 + 20 * s.u;
    const side = portrait ? 0 : width * 0.3;
    const mapBottom = height - s.margin * 1.6;
    return {
      map: [[s.margin, top], [width - side - s.margin * 0.5, mapBottom]] as [[number, number], [number, number]],
      panel: portrait
        ? { x: s.margin, y: mapBottom + 30 * s.u, w: width - 2 * s.margin }
        : { x: width - side + s.margin * 0.2, y: top, w: side - s.margin * 1.2 },
    };
  }, [height, portrait, s, width]);

  const model = useMemo(() => {
    if (!data || !land) return null;
    const features = land.features.map(d3Winding).filter((f) => (f.properties as { CONTINENT?: string })?.CONTINENT !== "Antarctica");
    const projection = geoEqualEarth();
    const panelH = portrait ? (190 + 54 * b.rankTop + 70) * s.u : 0;
    const { bottom: mapBottom } = fitMap(projection, layout.map, { type: "FeatureCollection", features } as FeatureCollection, panelH);
    const path = geoPath(projection);
    const list = Object.entries(data.series).map(([iso, d]) => {
      const [x, y] = projection(d.coord)!;
      return { iso, ...d, x, y, label: (zh && d.name_zh) || d.name };
    });
    // One radius scale for the whole timeline, so bubble growth between years is truthful.
    const max = Math.max(...list.flatMap((d) => Object.values(d.values)));
    const r = scaleSqrt().domain([0, max]).range([0, Math.min(width, height) * 0.085]);
    // Rank per observed year; ranking rows interpolate between neighbouring years so swaps glide.
    const ranks: Record<number, Record<string, number>> = {};
    for (let y = y0; y <= y1; y++) {
      const order = list.filter((d) => d.values[y] !== undefined).sort((p, q) => q.values[y] - p.values[y]);
      ranks[y] = Object.fromEntries(order.map((d, i) => [d.iso, i]));
    }
    // Labels: largest economies at the final year, greedily dropping any whose text would overlap.
    const final = list.filter((d) => d.values[y1] !== undefined).sort((p, q) => q.values[y1] - p.values[y1]);
    const boxes: { x0: number; x1: number; y0: number; y1: number }[] = [];
    const labelled = new Set<string>();
    for (const d of final.slice(0, b.labelTop * 2)) {
      if (labelled.size >= b.labelTop) break;
      const w = d.label.length * s.labelSmall * 0.95;
      const box = { x0: d.x - w / 2, x1: d.x + w / 2, y0: d.y - s.labelSmall * 0.7, y1: d.y + s.labelSmall * 0.7 };
      if (boxes.some((o) => box.x0 < o.x1 && box.x1 > o.x0 && box.y0 < o.y1 && box.y1 > o.y0)) continue;
      boxes.push(box);
      labelled.add(d.iso);
    }
    const everTop = new Set(Object.values(ranks).flatMap((m) => Object.entries(m).filter(([, i]) => i < b.rankTop).map(([k]) => k)));
    return { features, path, list, r, ranks, labelled, everTop, mapBottom };
  }, [data, land, layout.map, width, height, y0, y1, b.labelTop, b.rankTop, zh, s.labelSmall, s.u, portrait]);

  useFonts([
    b.title, b.subtitle, b.unit, b.attribution, "0123456789,.", ...Object.keys(CONTINENT_COLOR).map((k) => T.continents[k] ?? k),
    ...(model ? model.list.filter((d) => model.everTop.has(d.iso) || model.labelled.has(d.iso)).map((d) => d.label) : []),
  ]);

  if (!model || !data) return <AbsoluteFill style={{ background: theme.bg }} />;

  const mapIn = ramp(frame, 0, 30);
  const now = model.list
    .map((d) => ({ d, v: valueAt(d.values, year) }))
    .filter((e): e is { d: (typeof model.list)[number]; v: number } => e.v !== null && e.v > 0)
    .sort((p, q) => q.v - p.v);
  const ya = Math.min(Math.floor(year), y1 - 1);
  const k = year - ya;
  const rankPos = (iso: string) => {
    const a = model.ranks[ya]?.[iso] ?? 99;
    const c = model.ranks[ya + 1]?.[iso] ?? 99;
    return a + (c - a) * k;
  };
  const rows = now.filter((e) => rankPos(e.d.iso) < b.rankTop);
  const rowH = (portrait ? 54 : 58) * s.u;
  const barMax = now[0]?.v ?? 1;
  const yearSize = (portrait ? 120 : 150) * s.u;

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 35% 45%, ${theme.bgGlow} 0%, ${theme.bg} 70%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        <g opacity={mapIn}>
          {model.features.map((f, i) => (
            <path key={i} d={model.path(f) ?? ""} fill={theme.land} stroke={theme.land} strokeWidth={0.6 * s.u} />
          ))}
        </g>
        {/* Large bubbles first so small ones stay visible on top. */}
        {now.map(({ d, v }) => (
          <circle
            key={d.iso}
            cx={d.x}
            cy={d.y}
            r={model.r(v)}
            fill={CONTINENT_COLOR[d.continent] ?? theme.inkSoft}
            fillOpacity={0.55}
            stroke={CONTINENT_COLOR[d.continent] ?? theme.inkSoft}
            strokeWidth={1.5 * s.u}
            opacity={mapIn}
          />
        ))}
        {/* Size legend: nested circles sharing a baseline, values in display units. */}
        {(() => {
          const rs = b.legendValues.map((v) => model.r(v * b.divisor));
          const big = Math.max(...rs);
          const cx = layout.map[0][0] + big;
          const base = model.mapBottom - (portrait ? -2 * big - 50 * s.u : 70 * s.u);
          return (
            <g opacity={mapIn}>
              <text x={layout.map[0][0]} y={base - 2 * big - 16 * s.u} fill={theme.inkSoft} fontSize={s.note} fontFamily={FONT}>
                {b.unit}
              </text>
              {b.legendValues.map((v, i) => (
                <g key={v}>
                  <circle cx={cx} cy={base - rs[i]} r={rs[i]} fill="none" stroke={theme.inkSoft} strokeWidth={1.2 * s.u} />
                  <line x1={cx} x2={cx + big + 14 * s.u} y1={base - 2 * rs[i]} y2={base - 2 * rs[i]} stroke={theme.inkFaint} strokeWidth={1 * s.u} />
                  <text x={cx + big + 20 * s.u} y={base - 2 * rs[i] + s.note * 0.35} fill={theme.inkSoft} fontSize={s.note} fontFamily={FONT}>
                    {fmt.format(v)}
                  </text>
                </g>
              ))}
            </g>
          );
        })()}
      </svg>

      {now
        .filter((e) => model.labelled.has(e.d.iso))
        .map(({ d, v }) => (
          <div
            key={d.iso}
            style={{
              position: "absolute",
              left: d.x,
              top: d.y,
              transform: "translate(-50%, -50%)",
              fontFamily: FONT,
              fontWeight: 700,
              fontSize: s.labelSmall,
              color: theme.ink,
              whiteSpace: "nowrap",
              textShadow: `0 0 ${s.labelSmall * 0.3}px ${theme.halo}, 0 0 ${s.labelSmall * 0.6}px ${theme.halo}`,
              opacity: ramp(model.r(v), s.labelSmall * 0.6, s.labelSmall * 1.1, (x) => x),
            }}
          >
            {d.label}
          </div>
        ))}

      <div
        style={{
          position: "absolute",
          left: portrait ? layout.panel.x + 2 * model.r(Math.max(...b.legendValues) * b.divisor) + 150 * s.u : layout.panel.x,
          top: portrait ? model.mapBottom + 40 * s.u : layout.panel.y,
          width: portrait ? width - s.margin - (layout.panel.x + 2 * model.r(Math.max(...b.legendValues) * b.divisor) + 150 * s.u) : layout.panel.w,
          fontFamily: FONT,
          color: theme.ink,
        }}
      >
        <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", opacity: mapIn }}>
          <div style={{ fontSize: yearSize, fontWeight: 700, lineHeight: 1, fontVariantNumeric: "tabular-nums" }}>{Math.floor(year)}</div>
          <div style={{ fontSize: s.labelSmall, color: theme.inkSoft }}>{b.unit}</div>
        </div>
        <div style={{ position: "relative", height: rowH * b.rankTop, marginTop: 24 * s.u, opacity: mapIn }}>
          {rows.map(({ d, v }) => {
            const pos = rankPos(d.iso);
            // Rows entering or leaving the last slot fade instead of spilling below the list.
            const fade = Math.max(0, Math.min(1, b.rankTop - pos));
            return (
              <div key={d.iso} style={{ position: "absolute", left: 0, right: 0, top: pos * rowH, height: rowH, opacity: fade }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: s.labelSmall, lineHeight: 1.2 }}>
                  <span style={{ fontWeight: 700 }}>{d.label}</span>
                  <span style={{ color: theme.inkSoft, fontVariantNumeric: "tabular-nums" }}>{fmt.format(v / b.divisor)}</span>
                </div>
                <div
                  style={{
                    height: 8 * s.u,
                    marginTop: 6 * s.u,
                    width: `${(v / barMax) * 100}%`,
                    background: CONTINENT_COLOR[d.continent] ?? theme.inkSoft,
                    borderRadius: 4 * s.u,
                  }}
                />
              </div>
            );
          })}
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: `${8 * s.u}px ${20 * s.u}px`, marginTop: 28 * s.u, fontSize: s.note, color: theme.inkSoft, opacity: mapIn }}>
          {Object.entries(CONTINENT_COLOR).map(([c, col]) => (
            <span key={c} style={{ display: "inline-flex", alignItems: "center" }}>
              <span style={{ width: 14 * s.u, height: 14 * s.u, borderRadius: "50%", background: col, marginRight: 8 * s.u }} />
              {T.continents[c] ?? c}
            </span>
          ))}
        </div>
      </div>

      <Title title={b.title} subtitle={b.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={mapIn} text={sourceLine(`${b.attribution}${T.updated(data.lastUpdated)}`, T.bubbleArea)} />
    </AbsoluteFill>
  );
};
