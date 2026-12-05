import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { geoMercator, geoPath } from "d3-geo";
import type { FeatureCollection } from "geojson";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { frameGeo } from "../lib/china";
import { d3Winding } from "../lib/geo";
import { MapLabel, ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, alpha, theme, useScale } from "../theme";
import { T as L } from "../lib/i18n";

type Fix = { t: number; lng: number; lat: number; wind: number | null; pres: number | null; landfall: boolean };
type Tracks = {
  bbox: [number, number, number, number];
  storms: { id: string; label: string; points: Fix[] }[];
  land: FeatureCollection;
  china: FeatureCollection;
  cities: { name: string; coord: [number, number]; anchor?: Anchor }[];
};

/** China's tropical cyclone grades (GB/T 19201-2006, 2-min mean wind, m/s) and Saffir–Simpson (1-min). */
const SCALES: Record<string, { name: string; min: number; color: string }[]> = {
  china: [
    { min: 0, color: "#7fc8f8" },
    { min: 17.2, color: "#5ad17a" },
    { min: 24.5, color: "#f2e05c" },
    { min: 32.7, color: "#f9a03f" },
    { min: 41.5, color: "#f2542d" },
    { min: 51.0, color: "#d61f69" },
  ].map((g, i) => ({ ...g, name: L.storm.china[i] })),
  sshs: [
    { min: 0, color: "#7fc8f8" },
    { min: 17.5, color: "#5ad17a" },
    { min: 32.9, color: "#f2e05c" },
    { min: 42.7, color: "#f9c23f" },
    { min: 49.4, color: "#f9873f" },
    { min: 58.1, color: "#f2542d" },
    { min: 70.5, color: "#d61f69" },
  ].map((g, i) => ({ ...g, name: L.storm.sshs[i] })),
};
/** Beaufort force for a wind speed in m/s (China extends the scale to force 17). */
const BEAUFORT = [0.3, 1.6, 3.4, 5.5, 8.0, 10.8, 13.9, 17.2, 20.8, 24.5, 28.5, 32.7, 37.0, 41.5, 46.2, 51.0, 56.1, 61.3];
const beaufort = (v: number) => {
  const f = BEAUFORT.findIndex((b) => v < b);
  return f === -1 ? L.storm.forceMax : L.storm.force(f);
};

type Anchor = "left" | "right" | "top" | "bottom";

export const TrackMap: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.track;
  const portrait = height > width;
  const data = useJson<Tracks>("geo/track/tracks.json");
  const scale = SCALES[c.scale] ?? SCALES.china;
  const gradeOf = (w: number | null) => (w === null ? null : [...scale].reverse().find((g) => w >= g.min)!);

  const model = useMemo(() => {
    if (!data) return null;
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6;
    const bottom = portrait ? height * 0.74 : height - s.margin * 1.4;
    const right = portrait ? width - s.margin : width - s.margin - 380 * s.u;
    const projection = geoMercator().fitExtent([[s.margin, top], [right, bottom]], frameGeo(...data.bbox));
    const path = geoPath(projection);
    const cityPts = data.cities.map((ci) => projection(ci.coord)!);
    const near = (x: number, y: number) => cityPts.filter(([cx, cy]) => Math.hypot(cx - x, cy - y) < 45 * s.u);
    const storms = data.storms.map((st) => {
      const pts = st.points.map((p) => ({ ...p, xy: projection([p.lng, p.lat])! }));
      // First fix over land after being at sea = landfall. Its label goes across the track, away from cities.
      const landfalls = pts.flatMap((p, i) => {
        if (i === 0 || !p.landfall || pts[i - 1].landfall) return [];
        const [x, y] = p.xy;
        const dx = x - pts[i - 1].xy[0], dy = y - pts[i - 1].xy[1];
        const anchor: Anchor = Math.abs(dx) > Math.abs(dy)
          ? (near(x, y).some(([, cy]) => cy >= y - 4 * s.u) ? "top" : "bottom")
          : (near(x, y).some(([cx]) => cx <= x + 4 * s.u) ? "right" : "left");
        return [{ ...p, anchor }];
      });
      return { ...st, pts, landfalls };
    });
    const t0 = Math.min(...storms.map((st) => st.pts[0].t));
    const t1 = Math.max(...storms.map((st) => st.pts[st.pts.length - 1].t));
    return { projection, path, storms, t0, t1, land: data.land.features.map((f) => d3Winding(f)), china: data.china.features.map((f) => d3Winding(f)) };
  }, [data, s, width, height, portrait]);

  const fmtShort = (t: number) => {
    const d = new Date(t + c.utcOffset * 3600_000);
    return L.storm.short(d, String(d.getUTCHours()).padStart(2, "0"), String(d.getUTCMinutes()).padStart(2, "0"));
  };
  const fmtTime = (t: number) => {
    const d = new Date(t + c.utcOffset * 3600_000);
    return L.storm.long(d, String(d.getUTCHours()).padStart(2, "0"));
  };
  const zoneLabel = c.timeZoneLabel ?? (c.utcOffset === 8 ? L.storm.beijing : `UTC${c.utcOffset < 0 ? "−" : "+"}${Math.abs(c.utcOffset)}`);
  useFonts([c.title, c.subtitle, c.attribution, c.notice, zoneLabel, ...scale.map((g) => g.name), ...c.cities.map((ci) => ci.name),
    ...Object.values(L.storm).filter((v): v is string => typeof v === "string"), L.storm.long(new Date(0), "00"), L.storm.forceMax, L.storm.kmh(0), L.storm.ms(0), L.storm.msParen(0), "0123456789:/", ...(data?.storms.map((st) => st.label) ?? [])]);
  if (!model || !data) return <AbsoluteFill style={{ background: theme.bg }} />;

  const baseIn = ramp(frame, 0, 24);
  const T = model.t0 + (model.t1 - model.t0) * ramp(frame, 35, durationInFrames - 60, (x) => x);

  const heads = model.storms.map((st) => {
    const pts = st.pts;
    if (T < pts[0].t) return null;
    let i = pts.findIndex((p) => p.t > T) - 1;
    if (i < 0) i = pts.length - 2;
    const a = pts[i], b = pts[i + 1];
    const k = Math.min(1, Math.max(0, (T - a.t) / (b.t - a.t || 1)));
    const lerp = (x: number | null, y: number | null) => (x === null || y === null ? x ?? y : x + (y - x) * k);
    return {
      st, i, k,
      x: a.xy[0] + (b.xy[0] - a.xy[0]) * k,
      y: a.xy[1] + (b.xy[1] - a.xy[1]) * k,
      wind: lerp(a.wind, b.wind),
      pres: lerp(a.pres, b.pres),
      gone: T >= pts[pts.length - 1].t,
    };
  });
  const lead = heads[0];
  const leadGrade = lead ? gradeOf(lead.wind) : null;
  const cardIn = ramp(frame, 30, 50);

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 60% 50%, ${theme.ocean0} 0%, ${theme.ocean1} 85%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        <g opacity={baseIn}>
          {model.land.map((f, i) => (
            <path key={i} d={model.path(f) ?? ""} fill={theme.land} stroke={theme.landEdge} strokeWidth={1 * s.u} />
          ))}
          {model.china.map((f, i) => (
            <path key={`c${i}`} d={model.path(f) ?? ""} fill="none" stroke={theme.landEdge} strokeWidth={0.8 * s.u} />
          ))}
        </g>

        {model.storms.map((st, si) => {
          const h = heads[si];
          if (!h) return null;
          return (
            <g key={st.id}>
              {st.pts.slice(0, h.i + 2).map((p, j) => {
                if (j === 0) return null;
                const q = st.pts[j - 1];
                const end = j === h.i + 1 ? [q.xy[0] + (p.xy[0] - q.xy[0]) * h.k, q.xy[1] + (p.xy[1] - q.xy[1]) * h.k] : p.xy;
                const g = gradeOf(q.wind);
                return <line key={j} x1={q.xy[0]} y1={q.xy[1]} x2={end[0]} y2={end[1]} stroke={g?.color ?? theme.inkSoft} strokeWidth={5 * s.u} strokeLinecap="round" />;
              })}
              {st.pts.slice(0, h.i + 1).filter((p) => new Date(p.t).getUTCHours() % 6 === 0).map((p) => (
                <circle key={p.t} cx={p.xy[0]} cy={p.xy[1]} r={4.5 * s.u} fill={gradeOf(p.wind)?.color ?? theme.inkSoft} stroke={theme.bg} strokeWidth={1.2 * s.u} />
              ))}
              {st.landfalls.filter((p) => p.t <= T).map((p) => (
                <g key={`lf${p.t}`}>
                  <circle cx={p.xy[0]} cy={p.xy[1]} r={11 * s.u} fill="none" stroke={theme.ink} strokeWidth={2.5 * s.u} />
                </g>
              ))}
            </g>
          );
        })}

        {heads.map((h) => {
          if (!h || h.gone) return null;
          const g = gradeOf(h.wind);
          const r = (12 + (h.wind ?? 15) * 0.3) * s.u;
          const rot = (frame * 9) % 360;
          // Typhoon symbol: a disc with two curved arms, spinning anticlockwise (northern hemisphere).
          const south = h.st.pts[h.i].lat < 0;
          return (
            <g key={h.st.id} transform={`translate(${h.x},${h.y}) rotate(${south ? rot : -rot})`}>
              <circle r={r * 1.6} fill={g?.color ?? theme.ink} opacity={0.18} />
              <path
                d={`M 0 ${-r * 0.45} A ${r * 0.45} ${r * 0.45} 0 1 1 0 ${r * 0.45} A ${r * 0.45} ${r * 0.45} 0 1 1 0 ${-r * 0.45} Z
                    M ${r * 0.45} 0 C ${r * 0.6} ${-r * 0.9}, ${-r * 0.2} ${-r * 1.25}, ${-r * 0.9} ${-r * 1.05}
                    C ${-r * 0.35} ${-r * 0.8}, ${r * 0.1} ${-r * 0.5}, ${r * 0.1} 0 Z
                    M ${-r * 0.45} 0 C ${-r * 0.6} ${r * 0.9}, ${r * 0.2} ${r * 1.25}, ${r * 0.9} ${r * 1.05}
                    C ${r * 0.35} ${r * 0.8}, ${-r * 0.1} ${r * 0.5}, ${-r * 0.1} 0 Z`}
                fill={g?.color ?? theme.ink}
                stroke={theme.bg}
                strokeWidth={1.5 * s.u}
              />
              <circle r={r * 0.18} fill={theme.bg} />
            </g>
          );
        })}
      </svg>

      {data.cities.map((ci) => {
        const [x, y] = model.projection(ci.coord) ?? [0, 0];
        return <MapLabel key={ci.name} x={x} y={y} text={ci.name} size={s.labelSmall} opacity={baseIn} frameWidth={width} color={theme.ink} anchor={ci.anchor} />;
      })}
      {model.storms.flatMap((st) =>
        st.landfalls.filter((p) => p.t <= T).map((p) => {
          const gap = 8 * s.u;
          const x = p.xy[0] + (p.anchor === "left" ? -gap : p.anchor === "right" ? gap : 0);
          const y = p.xy[1] + (p.anchor === "top" ? -gap : p.anchor === "bottom" ? gap : 0);
          return <MapLabel key={`lfl${p.t}`} x={x} y={y} text={L.storm.landfall} note={fmtShort(p.t)} size={s.labelSmall * 0.9} dot={false} opacity={ramp(T, p.t, p.t + 6 * 3600_000, (v) => v)} anchor={p.anchor} />;
        }),
      )}
      {model.storms.length > 1
        ? heads.map((h) =>
            h && !h.gone ? <MapLabel key={`n${h.st.id}`} x={h.x} y={h.y - 30 * s.u} text={h.st.label} size={s.labelSmall} dot={false} opacity={1} anchor="top" /> : null,
          )
        : null}

      {/* Info card for the first storm. */}
      {lead ? (
        <div
          style={{
            position: "absolute", fontFamily: FONT, color: theme.ink, opacity: cardIn,
            ...(portrait ? { left: s.margin, right: s.margin, top: height * 0.76 } : { right: s.margin, top: s.margin * 0.9, width: 400 * s.u, boxSizing: "border-box" }),
            background: alpha(theme.bg, 0.78), borderRadius: 10 * s.u, padding: `${18 * s.u}px ${22 * s.u}px`,
          }}
        >
          <div style={{ fontSize: s.note, color: theme.inkSoft }}>{zoneLabel}</div>
          <div style={{ fontSize: s.labelSmall, fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>{fmtTime(T)}</div>
          <div style={{ marginTop: 14 * s.u, fontSize: s.label * 1.1, fontWeight: 700, color: leadGrade?.color ?? theme.ink }}>
            {lead.gone ? L.storm.gone : leadGrade?.name ?? "—"}
          </div>
          {lead.wind !== null && !lead.gone ? (
            <div style={{ marginTop: 8 * s.u, fontSize: s.labelSmall, lineHeight: 1.45 }}>
              {c.scale === "sshs" ? (
                <div>
                  {L.storm.sustained} <b>{L.storm.ms(Math.round(lead.wind))}</b>
                  <span style={{ color: theme.inkSoft }}>{L.storm.kmh(Math.round(lead.wind * 3.6))}</span>
                </div>
              ) : (
                <div>
                  {L.storm.nearCentre} <b>{beaufort(lead.wind)}</b>
                  <span style={{ color: theme.inkSoft }}>{L.storm.msParen(Math.round(lead.wind))}</span>
                </div>
              )}
              {lead.pres !== null ? <div>{L.storm.pressure} <b>{Math.round(lead.pres)}</b> {L.storm.hpa}</div> : null}
            </div>
          ) : null}
        </div>
      ) : null}

      {/* Grade legend. */}
      <div style={{ position: "absolute", ...(portrait ? { left: s.margin, bottom: s.margin * 0.6 + s.note * 3.4, maxWidth: width - s.margin * 2, flexWrap: "wrap" } : { right: s.margin, top: s.margin * 0.9 + 320 * s.u, width: 400 * s.u, flexDirection: "column" }), display: "flex", gap: `${6 * s.u}px ${16 * s.u}px`, fontFamily: FONT, fontSize: s.note, color: theme.ink, opacity: baseIn }}>
        {scale.map((g) => (
          <div key={g.name} style={{ display: "flex", alignItems: "center", gap: 6 * s.u }}>
            <div style={{ width: 22 * s.u, height: 6 * s.u, borderRadius: 3 * s.u, background: g.color }} />
            {g.name}
          </div>
        ))}
      </div>

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={baseIn} text={sourceLine(c.attribution, c.notice)} />
    </AbsoluteFill>
  );
};
