import React, { useMemo } from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { geoDistance, geoGraticule10, geoInterpolate, geoOrthographic, geoPath } from "d3-geo";
import type { FeatureCollection, Geometry } from "geojson";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { d3Winding } from "../lib/geo";
import { MapLabel, ramp, SourceNote, Title } from "../lib/ui";
import { alpha, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type LngLat = [number, number];
const EARTH_KM = 6371.0088;
const fmt = new Intl.NumberFormat(config.locale, { maximumFractionDigits: 0 });

export const GlobeRoute: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const g = config.globe;
  const from = g.from.coord as LngLat;
  const to = g.to.coord as LngLat;
  const data = useJson<FeatureCollection<Geometry>>("geo/vectors/ne_110m_admin_0_countries.geojson");
  useFonts([g.title, g.attribution, g.from.name, g.to.name, T.greatCircle("0123456789,")]);

  const land = useMemo(() => (data ? data.features.map(d3Winding) : []), [data]);
  const along = useMemo(() => geoInterpolate(from, to), [from, to]);
  const angle = geoDistance(from, to);
  const km = angle * EARTH_KM;

  // Timeline: globe settles → arc grows along the great circle → hold on the result.
  const settle = ramp(frame, 0, 60);
  const growEnd = Math.min(durationInFrames - 60, 225);
  const grow = ramp(frame, 45, growEnd);

  // Keep both ends visible when possible; for very long routes follow the moving head.
  // Looking slightly off the arc's midpoint shows the great circle as a curve instead of a straight chord.
  const mid = along(0.5) as LngLat;
  const tilt = Math.max(0, Math.min(18, 80 - (angle * 180) / Math.PI / 2));
  const focus: LngLat = angle < (2 * Math.PI) / 3 ? [mid[0], mid[1] - tilt] : (along(Math.max(0.05, grow)) as LngLat);
  const startView: LngLat = [from[0] + 50, from[1] * 0.5];
  const view: LngLat = [
    interpolate(settle, [0, 1], [startView[0], focus[0]]),
    interpolate(settle, [0, 1], [startView[1], focus[1]]),
  ];

  const portrait = height > width;
  const radius = Math.min(width, height) * (portrait ? 0.42 : 0.4) * interpolate(settle, [0, 1], [0.92, 1]);
  const cx = width / 2;
  const cy = height * (portrait ? 0.5 : 0.54);
  const projection = geoOrthographic().rotate([-view[0], -view[1]]).translate([cx, cy]).scale(radius).clipAngle(90);
  const path = geoPath(projection);

  const head = along(grow) as LngLat;
  const arc = { type: "LineString", coordinates: Array.from({ length: 65 }, (_, i) => along((grow * i) / 64)) } as const;
  const visible = (p: LngLat) => geoDistance(p, view) < Math.PI / 2 - 0.05;
  const scr = (p: LngLat) => projection(p) ?? [0, 0];
  const glow = radius * 0.06;

  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 55%, ${theme.bgGlow} 0%, ${theme.bg} 60%, ${theme.bgDeep} 100%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        <defs>
          <radialGradient id="ocean" cx="40%" cy="35%" r="75%">
            <stop offset="0%" stopColor={theme.ocean0} />
            <stop offset="100%" stopColor={theme.ocean1} />
          </radialGradient>
          <radialGradient id="atmo" cx="50%" cy="50%" r="50%">
            <stop offset={`${(radius / (radius + glow * 3)) * 100}%`} stopColor={theme.accent2Tint} stopOpacity={0.35} />
            <stop offset="100%" stopColor={theme.accent2Tint} stopOpacity={0} />
          </radialGradient>
          <filter id="soft" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation={4 * s.u} />
          </filter>
        </defs>
        <circle cx={cx} cy={cy} r={radius + glow * 3} fill="url(#atmo)" opacity={settle} />
        <path d={path({ type: "Sphere" }) ?? ""} fill="url(#ocean)" />
        <path d={path(geoGraticule10()) ?? ""} fill="none" stroke={alpha(theme.ink, 0.08)} strokeWidth={1 * s.u} />
        {land.map((f, i) => (
          <path key={i} d={path(f) ?? ""} fill={theme.land} stroke={theme.land} strokeWidth={0.6 * s.u} />
        ))}
        <path d={path({ type: "Sphere" }) ?? ""} fill="none" stroke={alpha(theme.accent2Tint, 0.35)} strokeWidth={1.5 * s.u} />
        {grow > 0 ? (
          <>
            <path d={path(arc) ?? ""} fill="none" stroke={theme.accent} strokeWidth={10 * s.u} opacity={0.35} filter="url(#soft)" />
            <path d={path(arc) ?? ""} fill="none" stroke={theme.accent} strokeWidth={4.5 * s.u} strokeLinecap="round" />
          </>
        ) : null}
        {grow > 0 && grow < 1 && visible(head) ? (
          <circle cx={scr(head)[0]} cy={scr(head)[1]} r={9 * s.u} fill={theme.ink} />
        ) : null}
      </svg>

      {visible(from) ? (
        <MapLabel x={scr(from)[0]} y={scr(from)[1]} text={g.from.name} size={s.label} opacity={ramp(frame, 30, 50)} anchor="right" />
      ) : null}
      {visible(to) ? (
        <MapLabel
          x={scr(to)[0]}
          y={scr(to)[1]}
          text={g.to.name}
          size={s.label}
          opacity={ramp(frame, growEnd - 20, growEnd + 5)}
          anchor="left"
        />
      ) : null}

      <Title
        title={g.title}
        subtitle={T.greatCircle(fmt.format(km * grow))}
        frame={frame}
        s={s}
        align={portrait ? "center" : "left"}
      />
      <SourceNote s={s} opacity={settle} text={g.attribution} />
    </AbsoluteFill>
  );
};
