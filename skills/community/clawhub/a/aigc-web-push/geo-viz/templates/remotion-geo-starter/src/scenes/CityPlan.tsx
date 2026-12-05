import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { geoMercator, geoPath } from "d3-geo";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { isDashLine, labelPoint, shortName, type ChinaFC } from "../lib/china";
import { d3Winding } from "../lib/geo";
import { MapLabel, ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, alpha, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type Line = { key: string; label: string; ref: string; color: string; coords: [number, number][][]; lengthKm: number; stations: { name: string; coord: [number, number] }[] };
type PlanData = { code: string; lines: Line[]; interchanges: { name: string; coord: [number, number]; lines: string[] }[]; labels: { name: string; coord: [number, number] }[] };

const fmt = new Intl.NumberFormat(config.locale, { maximumFractionDigits: 0 });

export const CityPlan: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.cityPlan;
  const portrait = height > width;
  const districts = useJson<ChinaFC>(`geo/china/${c.city}.json`);
  const data = useJson<PlanData>("geo/cityplan/data.json");

  const model = useMemo(() => {
    if (!districts || !data) return null;
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6 + 10 * s.u;
    const panelW = portrait ? 0 : 440 * s.u;
    const pCols = portrait ? 4 : 3;
    const rows = Math.ceil(data.lines.length / pCols);
    const panelH = portrait ? 140 * s.u + rows * 36 * s.u + 50 * s.u : 0;
    const floor = height - (portrait ? s.margin * 2.6 : s.margin * 1.9);
    const units = districts.features.filter((f) => !isDashLine(f)).map((f) => d3Winding(f));
    const fc = { type: "FeatureCollection", features: units } as never;
    const projection = geoMercator().fitExtent([[s.margin, top], [width - s.margin - panelW, floor - panelH]], fc);
    const path = geoPath(projection);
    const [[, y0], [, y1]] = path.bounds(fc);
    if (portrait) {
      const shift = Math.max(0, (floor - top - (y1 - y0) - panelH - 30 * s.u) / 2);
      const [tx, ty] = projection.translate();
      projection.translate([tx, ty + top + shift - y0]);
    }
    const mapBottom = path.bounds(fc)[1][1];
    const hl = new Set(c.highlight);
    const items = units.map((f) => ({ f, name: shortName(f.properties.name), hi: hl.has(f.properties.name) || hl.has(shortName(f.properties.name)) }));
    const lines = data.lines.map((l) => ({ ...l, d: path({ type: "MultiLineString", coordinates: l.coords }) ?? "" }));
    const total = data.lines.reduce((a, l) => a + l.lengthKm, 0);
    return { projection, path, items, lines, total, mapBottom, panelW };
  }, [districts, data, s, width, height, portrait, c.highlight]);

  const sourceText = sourceLine(c.attribution, c.notice);
  useFonts([c.title, c.subtitle, sourceText, c.highlightNote ?? "", T.lines, T.kmUnit, T.interchanges, T.osmLength, ...(model?.items.map((i) => i.name) ?? []), ...(data?.lines.map((l) => l.label) ?? [])]);
  if (!model || !data) return <AbsoluteFill style={{ background: theme.bg }} />;

  const baseIn = ramp(frame, 0, 24);
  const hiIn = ramp(frame, 20, 45);
  const n = model.lines.length;
  // Lines draw one after another; together they take the middle ~55 % of the shot.
  const start = 50, span = Math.max(90, durationInFrames * 0.55);
  const per = span / Math.max(1, n);
  const lineIn = (i: number) => ramp(frame, start + i * per * 0.8, start + i * per * 0.8 + per * 1.6);
  const xIn = ramp(frame, start + span, start + span + 25);
  const statIn = ramp(frame, start + span * 0.3, start + span * 0.3 + 25);

  const P = portrait
    ? { x: s.margin, y: model.mapBottom + 24 * s.u, w: width - s.margin * 2, cols: 4 }
    : { x: width - s.margin - model.panelW + 40 * s.u, y: s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6 + 30 * s.u, w: model.panelW - 40 * s.u, cols: 2 };

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 45% 50%, ${theme.bgGlow} 0%, ${theme.bg} 75%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        <g opacity={baseIn}>
          {model.items.map((it) => (
            <path key={String(it.f.properties.adcode)} d={model.path(it.f) ?? ""} fill={theme.land} stroke={theme.landEdge} strokeWidth={1.4 * s.u} />
          ))}
        </g>
        {model.items.filter((it) => it.hi).map((it) => (
          <path key={`h${it.f.properties.adcode}`} d={model.path(it.f) ?? ""} fill={theme.accent} fillOpacity={0.16 * hiIn} stroke={theme.accent} strokeWidth={2.4 * s.u} strokeOpacity={hiIn} />
        ))}
        {/* Dark casing first, so crossing lines stay legible. */}
        {model.lines.map((l, i) => (
          <path key={`k${l.key}`} d={l.d} fill="none" stroke={theme.bg} strokeWidth={7.5 * s.u} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - lineIn(i)} />
        ))}
        {model.lines.map((l, i) => (
          <path key={l.key} d={l.d} fill="none" stroke={l.color} strokeWidth={4.5 * s.u} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - lineIn(i)} />
        ))}
        {data.interchanges.map((x) => {
          const [px, py] = model.projection(x.coord) ?? [0, 0];
          return <circle key={x.name} cx={px} cy={py} r={5 * s.u} fill={theme.glint} stroke={theme.bg} strokeWidth={2 * s.u} opacity={xIn} />;
        })}
      </svg>

      {model.items.map((it) => {
        const [x, y] = model.projection(labelPoint(it.f)) ?? [0, 0];
        return (
          <div key={`l${it.f.properties.adcode}`} style={{ position: "absolute", left: x, top: y, transform: "translate(-50%,-50%)", fontFamily: FONT, fontSize: s.note * (it.hi ? 1.15 : 1), fontWeight: it.hi ? 700 : 400, color: it.hi ? theme.ink : theme.inkSoft, opacity: it.hi ? Math.max(baseIn * 0.7, hiIn) * (1 - 0.6 * xIn) : baseIn * (1 - 0.6 * xIn), textShadow: `0 0 ${6 * s.u}px ${theme.halo}`, whiteSpace: "nowrap" }}>
            {it.name}
          </div>
        );
      })}
      {data.labels.map((l) => {
        const [x, y] = model.projection(l.coord) ?? [0, 0];
        return <MapLabel key={l.name} x={x} y={y} text={l.name} size={s.labelSmall} opacity={xIn} frameWidth={width} color={theme.ink} />;
      })}

      <div style={{ position: "absolute", left: P.x, top: P.y, width: P.w, fontFamily: FONT, color: theme.ink }}>
        <div style={{ display: "flex", gap: 28 * s.u, opacity: statIn, alignItems: "baseline", flexWrap: "wrap" }}>
          <div><span style={{ fontSize: s.title * 0.8, fontWeight: 700 }}>{n}</span><span style={{ fontSize: s.labelSmall, color: theme.inkSoft }}> {T.lines}</span></div>
          <div><span style={{ fontSize: s.title * 0.8, fontWeight: 700 }}>{fmt.format(model.total)}</span><span style={{ fontSize: s.labelSmall, color: theme.inkSoft }}> {T.kmUnit}</span></div>
          <div><span style={{ fontSize: s.title * 0.8, fontWeight: 700 }}>{data.interchanges.length}</span><span style={{ fontSize: s.labelSmall, color: theme.inkSoft }}> {T.interchanges}</span></div>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: `repeat(${P.cols}, 1fr)`, gap: `${10 * s.u}px ${18 * s.u}px`, marginTop: 22 * s.u }}>
          {model.lines.map((l, i) => (
            <div key={l.key} style={{ display: "flex", alignItems: "center", gap: 10 * s.u, opacity: ramp(lineIn(i), 0, 0.15, (x) => x), fontSize: s.labelSmall * 0.92 }}>
              <div style={{ width: 30 * s.u, height: 9 * s.u, borderRadius: 5 * s.u, background: l.color, flex: "none" }} />
              <span style={{ whiteSpace: "nowrap" }}>{l.label}</span>
            </div>
          ))}
        </div>
        {c.highlight.length ? (
          <div style={{ marginTop: 22 * s.u, display: "flex", alignItems: "center", gap: 10 * s.u, fontSize: s.note, color: theme.inkSoft, opacity: hiIn }}>
            <div style={{ width: 22 * s.u, height: 16 * s.u, border: `${2 * s.u}px solid ${theme.accent}`, background: alpha(theme.accent, 0.16) }} />
            {c.highlightNote ?? c.highlight.join("、")}
          </div>
        ) : null}
      </div>

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={baseIn} text={sourceLine(sourceText, T.osmLength)} />
    </AbsoluteFill>
  );
};
