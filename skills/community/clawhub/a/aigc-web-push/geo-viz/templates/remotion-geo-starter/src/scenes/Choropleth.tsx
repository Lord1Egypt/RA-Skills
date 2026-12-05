import React, { useMemo } from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { geoEqualEarth, geoPath } from "d3-geo";
import { scaleThreshold } from "d3-scale";
import { interpolateRgb } from "d3-interpolate";
import * as turf from "@turf/turf";
import type { Feature, FeatureCollection, Geometry } from "geojson";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { breaksFor, classColors, rangeText as legendText } from "../lib/classify";
import { d3Winding } from "../lib/geo";
import { ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type Props = { NAME: string; NAME_ZH: string | null; POP_EST: number; POP_YEAR: number; area_km2: number; [k: string]: unknown };
type F = Feature<Geometry, Props>;
type Wdi = { indicatorName: string; year: number; lastUpdated: string; values: Record<string, { value: number; year: number }> };
/** `value` is either numerator/denominator properties of the countries file or a World Bank indicator. */
type ValueCfg = { numerator?: string; denominator?: string; wdi?: string; year?: number; unit: string };

const fmt = new Intl.NumberFormat(config.locale, { maximumFractionDigits: 0 });

const isoOf = (f: F) => {
  const a = String(f.properties.ISO_A3 ?? "");
  return a && a !== "-99" ? a : String(f.properties.ADM0_A3);
};

export const Choropleth: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.choropleth;
  const vc = c.value as ValueCfg;
  const data = useJson<FeatureCollection<Geometry, Props>>("geo/vectors/ne_110m_admin_0_countries.geojson");
  const wdi = useJson<Wdi>(vc.wdi ? "geo/data/choropleth.json" : null);
  const portrait = height > width;

  const model = useMemo(() => {
    if (!data || (vc.wdi && !wdi)) return null;
    const all = data.features.map(d3Winding).filter((f) => f.properties.CONTINENT !== "Antarctica");
    const inRegion = (f: F) => String(f.properties[c.region.field]) === c.region.equals;
    const valueOf = (f: F): number | null => {
      if (vc.wdi) return wdi!.values[isoOf(f)]?.value ?? null;
      const num = Number(f.properties[vc.numerator!]);
      const den = Number(f.properties[vc.denominator!]);
      return num > 0 && den > 0 ? num / den : null;
    };
    const region = all.filter(inRegion);
    const values = region.map(valueOf).filter((v): v is number => v !== null);
    const breaks = breaksFor(values, c.classes, c.method, c.breaks);
    const colors = classColors(c.palette, c.classes);
    const cls = scaleThreshold<number, number>().domain(breaks).range(colors.map((_, i) => i));
    const items = region.map((f) => {
      const v = valueOf(f);
      return { f, v, k: v === null ? -1 : cls(v) };
    });
    const top = [...items].filter((i) => i.v !== null).sort((a, b) => b.v! - a.v!).slice(0, c.highlightTop);
    // Countries whose latest World Bank value predates value.year are named in the source note.
    const older = vc.wdi ? region.filter((f) => { const r = wdi!.values[isoOf(f)]; return r && r.year < vc.year!; }) : [];
    const badges = top.map((it) => {
      const parts = turf.flatten(it.f as never).features;
      const main = parts.reduce((a, b) => (turf.area(b) > turf.area(a) ? b : a));
      return turf.pointOnFeature(main).geometry.coordinates as [number, number];
    });
    return { all, region, items, breaks, colors, top, older, badges };
  }, [data, wdi, c, vc]);

  const layout = useMemo(() => {
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6;
    const bottom = height * (portrait ? 0.4 : 0.14);
    const legendW = portrait ? 0 : 360 * s.u;
    return {
      map: [[s.margin, top], [width - s.margin - legendW, height - bottom]] as [[number, number], [number, number]],
      legend: portrait ? { x: s.margin, y: height - bottom + 40 * s.u } : { x: width - s.margin - legendW + 30 * s.u, y: top + 40 * s.u },
    };
  }, [height, portrait, s, width]);

  const geo = useMemo(() => {
    if (!model) return null;
    const regionFc = { type: "FeatureCollection", features: model.region } as FeatureCollection;
    const [w, , e] = turf.bbox(regionFc as never);
    const projection = geoEqualEarth().rotate([-(w + e) / 2, 0]).fitExtent(layout.map, regionFc);
    const path = geoPath(projection);
    return { projection, path };
  }, [layout.map, model]);

  const name = (f: F) => (config.locale.startsWith("zh") && f.properties.NAME_ZH) || f.properties.NAME;
  const olderNote = model?.older.length
    ? T.olderYears(model.older.map(name).join(T.list), [...new Set(model.older.map((f) => wdi!.values[isoOf(f)].year))].join("/"))
    : "";
  const sourceText = sourceLine(c.attribution, olderNote, T.classed(T.method[c.method] ?? c.method));
  useFonts([c.title, c.subtitle, vc.unit, c.rankTitle, sourceText, T.noData, "0123456789–,.<≥", ...(model?.top.map((t) => name(t.f)) ?? [])]);

  if (!model || !geo) return <AbsoluteFill style={{ background: theme.bg }} />;

  const k = c.classes;
  const clsStart = (i: number) => 30 + i * 20;
  const classIn = (i: number) => ramp(frame, clsStart(i), clsStart(i) + 24);
  const baseIn = ramp(frame, 0, 24);
  const hiStart = clsStart(k - 1) + 40;
  const hi = ramp(frame, hiStart, hiStart + 30);
  const mix = (a: string, b: string, t: number) => interpolateRgb(a, b)(t);

  const rangeText = (i: number) => legendText(i, model.breaks, config.locale);
  const sw = 34 * s.u;
  const hasNoData = model.items.some((i) => i.k === -1);
  // Landscape: ranking under the legend. Portrait: legend and ranking side by side under the map.
  const rankY = portrait ? layout.legend.y : layout.legend.y + (k + (hasNoData ? 1 : 0)) * sw * 1.35 + 70 * s.u;
  const rankX = portrait ? width / 2 + s.margin * 0.2 : layout.legend.x;

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 40% 40%, ${theme.bgGlow} 0%, ${theme.bg} 70%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        <g opacity={baseIn}>
          {model.all.map((f, i) => (
            <path key={i} d={geo.path(f) ?? ""} fill={theme.land} stroke={theme.land} strokeWidth={0.8 * s.u} />
          ))}
        </g>
        {model.items.map((it, i) => {
          const t = it.k === -1 ? classIn(0) : classIn(it.k);
          const target = it.k === -1 ? theme.noData : model.colors[it.k];
          return (
            <path
              key={i}
              d={geo.path(it.f) ?? ""}
              fill={mix(theme.landEdge, target, t)}
              stroke={theme.bg}
              strokeWidth={1 * s.u}
              opacity={baseIn}
            />
          );
        })}
        {model.top.map((it, i) => (
          <path
            key={`hi${i}`}
            d={geo.path(it.f) ?? ""}
            fill="none"
            stroke={theme.ink}
            strokeWidth={3 * s.u}
            opacity={ramp(frame, hiStart + i * 8, hiStart + i * 8 + 16)}
          />
        ))}
        {model.top.map((_, i) => {
          const [cx, cy] = geo.projection(model.badges[i])!;
          const p = ramp(frame, hiStart + i * 8, hiStart + i * 8 + 16);
          return <Badge key={`bd${i}`} n={i + 1} x={cx} y={cy} r={15 * s.u} opacity={p} scale={0.6 + 0.4 * p} />;
        })}
      </svg>

      <div style={{ position: "absolute", left: layout.legend.x, top: layout.legend.y, fontFamily: FONT, color: theme.ink }}>
        <div style={{ fontSize: s.labelSmall, color: theme.inkSoft, marginBottom: 12 * s.u, opacity: classIn(0) }}>{c.value.unit}</div>
        {model.colors
          .map((col, i) => ({ col, i }))
          .reverse()
          .map(({ col, i }) => (
            <div key={i} style={{ display: "flex", alignItems: "center", height: sw * 1.35, opacity: classIn(i) }}>
              <div style={{ width: sw * 1.4, height: sw, background: col, borderRadius: 4 * s.u, marginRight: 16 * s.u }} />
              <div style={{ fontSize: s.labelSmall }}>{rangeText(i)}</div>
            </div>
          ))}
        {hasNoData ? (
          <div style={{ display: "flex", alignItems: "center", height: sw * 1.35, opacity: classIn(0) }}>
            <div style={{ width: sw * 1.4, height: sw, background: theme.noData, borderRadius: 4 * s.u, marginRight: 16 * s.u }} />
            <div style={{ fontSize: s.labelSmall, color: theme.inkSoft }}>{T.noData}</div>
          </div>
        ) : null}
      </div>

      <div style={{ position: "absolute", left: rankX, top: rankY, fontFamily: FONT, color: theme.ink }}>
        <div style={{ fontSize: s.labelSmall, color: theme.inkSoft, opacity: hi }}>{c.rankTitle}</div>
        {model.top.map((it, i) => {
          const p = ramp(frame, hiStart + i * 8, hiStart + i * 8 + 22);
          const shown = interpolate(p, [0, 1], [0, it.v!]);
          return (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 12 * s.u, fontSize: s.label * 0.9, fontWeight: 700, height: 62 * s.u, opacity: p, whiteSpace: "nowrap" }}>
              <svg width={30 * s.u} height={30 * s.u}><Badge n={i + 1} x={15 * s.u} y={15 * s.u} r={15 * s.u} opacity={1} scale={1} /></svg>
              {name(it.f)} <span style={{ fontWeight: 400, color: theme.inkSoft, fontSize: s.labelSmall }}>{fmt.format(shown)}</span>
            </div>
          );
        })}
      </div>

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote
        s={s}
        opacity={baseIn}
        text={sourceText}
      />
    </AbsoluteFill>
  );
};

/** Rank number on the country itself: no leader lines, so nothing crosses however the top countries are spread. */
const Badge: React.FC<{ n: number; x: number; y: number; r: number; opacity: number; scale: number }> = ({ n, x, y, r, opacity, scale }) => (
  <g opacity={opacity} transform={`translate(${x},${y}) scale(${scale})`}>
    <circle r={r} fill={theme.ink} stroke={theme.bg} strokeWidth={r * 0.18} />
    <text textAnchor="middle" dominantBaseline="central" fontFamily={FONT} fontWeight={700} fontSize={r * 1.1} fill={theme.bg}>
      {n}
    </text>
  </g>
);
