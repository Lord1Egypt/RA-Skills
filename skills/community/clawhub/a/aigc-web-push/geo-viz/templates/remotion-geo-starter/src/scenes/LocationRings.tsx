import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { geoAzimuthalEquidistant, geoCircle, geoPath } from "d3-geo";
import type { Feature, FeatureCollection, MultiPolygon, Polygon } from "geojson";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { d3Winding } from "../lib/geo";
import { ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, alpha, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type Target = { name: string; note?: string; coord: [number, number]; km: number };
type RingsData = {
  center: [number, number];
  maxKm: number;
  land: FeatureCollection<Polygon | MultiPolygon>;
  units: FeatureCollection<Polygon | MultiPolygon, { adcode: number | string; name: string; parent: string }>;
  highlight: Feature<Polygon | MultiPolygon> | null;
  targets: Target[];
};

const KM_PER_DEG = 111.195;

/** Distance rings around one city (an azimuthal equidistant map, so every ring is an exact circle) and lines to its neighbours. */
export const LocationRings: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.rings;
  const portrait = height > width;
  const data = useJson<RingsData>("geo/rings/data.json");

  const model = useMemo(() => {
    if (!data) return null;
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6;
    // Portrait: the neighbour list sits under the map and stays clear of the bottom band (source line, subtitles).
    const listTop = height * 0.82 - Math.ceil(data.targets.length / 2) * s.labelSmall * 1.9;
    const area = portrait
      ? { x0: s.margin * 0.5, x1: width - s.margin * 0.5, y0: top, y1: listTop - 60 * s.u }
      : { x0: 560 * s.u, x1: width - s.margin * 0.5, y0: top * 0.7, y1: height - s.margin * 1.4 };
    const r = Math.min(area.x1 - area.x0, area.y1 - area.y0) / 2;
    const cx = (area.x0 + area.x1) / 2;
    const cy = (area.y0 + area.y1) / 2;
    const outer = geoCircle().center(data.center).radius((data.maxKm * 1.08) / KM_PER_DEG)();
    const projection = geoAzimuthalEquidistant().rotate([-data.center[0], -data.center[1]]).fitExtent([[cx - r, cy - r], [cx + r, cy + r]], outer as never);
    const path = geoPath(projection);
    const pxPerKm = (projection([data.center[0], data.center[1] + 100 / KM_PER_DEG])![1] - cy) / -100;
    const targets = [...data.targets].sort((a, b) => a.km - b.km).map((t) => {
      const [x, y] = projection(t.coord)!;
      return { ...t, x, y };
    });
    // Labels sit on the outer side of their dot; a label that would overlap one already placed tries above, then below.
    const placed: { x0: number; x1: number; y0: number; y1: number }[] = [{ x0: cx - 30 * s.u, x1: cx + 30 * s.u, y0: cy - 30 * s.u, y1: cy + 30 * s.u }];
    const labels = targets.map((t) => {
      const w = Math.max(t.name.length * s.labelSmall, 5 * s.labelSmall * 0.62) + 14 * s.u;
      const h = s.labelSmall * 2;
      const side = t.x >= cx ? 1 : -1;
      const gap = 14 * s.u;
      const tries = [
        [side * (gap + w / 2), 0],
        [0, -(gap + h / 2)],
        [0, gap + h / 2],
        [-side * (gap + w / 2), 0],
      ];
      for (const [dx, dy] of tries) {
        const b = { x0: t.x + dx - w / 2, x1: t.x + dx + w / 2, y0: t.y + dy - h / 2, y1: t.y + dy + h / 2 };
        if (!placed.some((o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0)) {
          placed.push(b);
          return { x: t.x + dx, y: t.y + dy };
        }
      }
      return { x: t.x + side * (gap + w / 2), y: t.y };
    });
    return {
      cx, cy, r, path, pxPerKm, targets, labels, listTop,
      land: data.land.features.map((f) => path(d3Winding(f)) ?? ""),
      units: data.units.features.map((f) => path(d3Winding(f)) ?? ""),
      highlight: data.highlight ? path(d3Winding(data.highlight)) ?? "" : null,
    };
  }, [data, s, width, height, portrait]);

  const ringLabel = (km: number, label?: string) => label ?? T.km(String(km));
  const noteOf = (t: Target) => t.note ?? T.km(String(t.km));
  const sourceText = sourceLine(c.attribution, c.notice);
  useFonts([c.title, c.subtitle, sourceText, c.center.name, ...c.rings.map((r) => ringLabel(r.km, r.label)), ...(model?.targets.flatMap((t) => [t.name, noteOf(t)]) ?? []), T.km("0123456789")]);
  if (!model || !data) return <AbsoluteFill style={{ background: theme.bg }} />;

  const baseIn = ramp(frame, 0, 30);
  // A slow pull-back over the whole shot: the rings open up while the camera settles.
  const zoom = 1.12 - 0.12 * ramp(frame, 0, durationInFrames * 0.7);
  const ringStart = (i: number) => 30 + i * 22;
  const ringIn = (i: number) => ramp(frame, ringStart(i), ringStart(i) + 36);
  const lineStart = ringStart(c.rings.length - 1) + 40;
  const targetIn = (i: number) => ramp(frame, lineStart + i * 12, lineStart + i * 12 + 26);
  const arriveIn = (i: number) => ramp(frame, lineStart + i * 12 + 20, lineStart + i * 12 + 34);
  const pulse = (frame % 45) / 45;
  const sweep = (frame * 2.4) % 360;
  const { cx, cy, r } = model;

  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at ${cx}px ${cy}px, ${theme.ocean0} 0%, ${theme.bg} 70%)` }}>
      <div style={{ position: "absolute", inset: 0, transform: `scale(${zoom})`, transformOrigin: `${cx}px ${cy}px` }}>
        <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
          <defs>
            <radialGradient id="rings-fade" cx={cx} cy={cy} r={r * 1.05} gradientUnits="userSpaceOnUse">
              <stop offset="75%" stopColor="#fff" stopOpacity={1} />
              <stop offset="100%" stopColor="#fff" stopOpacity={0} />
            </radialGradient>
            <mask id="rings-mask">
              <rect width={width} height={height} fill="url(#rings-fade)" />
            </mask>
          </defs>
          <g mask="url(#rings-mask)" opacity={baseIn}>
            {model.land.map((d, i) => (
              <path key={`l${i}`} d={d} fill={theme.landEdge} />
            ))}
            {model.units.map((d, i) => (
              <path key={`u${i}`} d={d} fill="none" stroke={theme.inkFaint} strokeOpacity={0.5} strokeWidth={0.8 * s.u} strokeLinejoin="round" />
            ))}
            {model.highlight ? (
              <path d={model.highlight} fill={theme.accent} fillOpacity={0.28 * ramp(frame, 20, 50)} stroke={theme.accent} strokeWidth={2 * s.u} strokeOpacity={ramp(frame, 20, 50)} />
            ) : null}
          </g>
          {c.rings.map((ring, i) => {
            const rr = ring.km * model.pxPerKm * ringIn(i);
            return (
              <g key={`r${i}`} opacity={Math.min(1, ringIn(i) * 1.6)}>
                <circle cx={cx} cy={cy} r={rr} fill="none" stroke={theme.accent2} strokeWidth={1.6 * s.u} strokeDasharray={`${8 * s.u} ${6 * s.u}`} strokeOpacity={0.85} />
              </g>
            );
          })}
          {model.targets.map((t, i) => {
            const p = targetIn(i);
            return (
              <line
                key={`t${i}`}
                x1={cx}
                y1={cy}
                x2={cx + (t.x - cx) * p}
                y2={cy + (t.y - cy) * p}
                stroke={theme.ink}
                strokeOpacity={0.75}
                strokeWidth={1.6 * s.u}
              />
            );
          })}
          {[0, 1].map((k) => {
            const q = (pulse + k / 2) % 1;
            return <circle key={`p${k}`} cx={cx} cy={cy} r={(8 + 46 * q) * s.u} fill="none" stroke={theme.accent} strokeWidth={2.5 * s.u} opacity={(1 - q) * baseIn} />;
          })}
          <circle cx={cx} cy={cy} r={9 * s.u} fill={theme.accent} stroke={theme.ink} strokeWidth={2.5 * s.u} opacity={baseIn} />
        </svg>
        <div
          style={{
            position: "absolute",
            left: cx - r,
            top: cy - r,
            width: r * 2,
            height: r * 2,
            borderRadius: "50%",
            background: `conic-gradient(from ${sweep}deg, ${alpha(theme.accent2, 0)} 0deg, ${alpha(theme.accent2, 0)} 325deg, ${alpha(theme.accent2, 0.16)} 359.5deg, ${alpha(theme.accent2, 0)} 360deg)`,
            WebkitMaskImage: "radial-gradient(circle, #000 55%, transparent 71%)",
            maskImage: "radial-gradient(circle, #000 55%, transparent 71%)",
            opacity: ramp(frame, ringStart(0), ringStart(c.rings.length - 1) + 36),
          }}
        />
        {c.rings.map((ring, i) => (
          <div
            key={`rl${i}`}
            style={{
              position: "absolute",
              left: cx,
              top: cy - ring.km * model.pxPerKm,
              transform: "translate(-50%, -50%)",
              fontFamily: FONT,
              fontSize: s.note,
              color: theme.accent2,
              background: theme.halo,
              padding: `${2 * s.u}px ${10 * s.u}px`,
              borderRadius: 4 * s.u,
              whiteSpace: "nowrap",
              opacity: ramp(frame, ringStart(i) + 24, ringStart(i) + 40),
            }}
          >
            {ringLabel(ring.km, ring.label)}
          </div>
        ))}
        {model.targets.map((t, i) => {
          const p = arriveIn(i);
          const l = model.labels[i];
          return (
            <React.Fragment key={`tl${i}`}>
              <div style={{ position: "absolute", left: t.x - 6 * s.u, top: t.y - 6 * s.u, width: 12 * s.u, height: 12 * s.u, borderRadius: "50%", background: theme.ink, boxShadow: `0 0 ${10 * s.u}px ${theme.accent2}`, opacity: p, transform: `scale(${0.4 + 0.6 * p})` }} />
              <div
                style={{
                  position: "absolute",
                  left: l.x,
                  top: l.y,
                  transform: "translate(-50%, -50%)",
                  textAlign: "center",
                  fontFamily: FONT,
                  color: theme.ink,
                  opacity: p,
                  whiteSpace: "nowrap",
                  textShadow: `0 0 ${s.labelSmall * 0.2}px ${theme.halo}, 0 0 ${s.labelSmall * 0.4}px ${theme.halo}`,
                  lineHeight: 1.1,
                }}
              >
                <div style={{ fontSize: s.labelSmall, fontWeight: 700 }}>{t.name}</div>
                <div style={{ fontSize: s.labelSmall * 0.68, color: theme.accent2 }}>{noteOf(t)}</div>
              </div>
            </React.Fragment>
          );
        })}
        <div
          style={{
            position: "absolute",
            left: cx,
            top: cy + 22 * s.u,
            transform: "translateX(-50%)",
            fontFamily: FONT,
            fontWeight: 700,
            fontSize: s.label,
            color: theme.ink,
            textShadow: `0 0 ${s.label * 0.2}px ${theme.halo}, 0 0 ${s.label * 0.4}px ${theme.halo}`,
            opacity: baseIn,
          }}
        >
          {c.center.name}
        </div>
      </div>

      {/* Neighbours by distance; each row appears when its city lights up on the map. */}
      <div
        style={{
          position: "absolute",
          left: s.margin,
          top: portrait ? model.listTop : s.margin * 0.8 + s.title * 1.3 + s.subtitle * 2.4,
          width: portrait ? width - s.margin * 2 : 420 * s.u,
          display: "grid",
          gridTemplateColumns: portrait ? "1fr 1fr" : "1fr",
          columnGap: 40 * s.u,
          fontFamily: FONT,
          color: theme.ink,
        }}
      >
        {model.targets.map((t, i) => (
          <div key={`row${i}`} style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: s.labelSmall, lineHeight: 1.9, borderBottom: `1px solid ${theme.landEdge}`, opacity: arriveIn(i) }}>
            <span>{t.name}</span>
            <span style={{ color: theme.accent2, fontSize: s.labelSmall * 0.85 }}>{noteOf(t)}</span>
          </div>
        ))}
      </div>

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={baseIn} text={sourceText} />
    </AbsoluteFill>
  );
};
