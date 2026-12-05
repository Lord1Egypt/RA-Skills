import React, { useLayoutEffect, useMemo, useRef } from "react";
import { AbsoluteFill, Easing, useCurrentFrame, useVideoConfig } from "remotion";
import { geoDistance, geoInterpolate, geoRotation } from "d3-geo";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { ramp, SampleWatermark, SourceNote, Title } from "../lib/ui";
import { FONT, mix, theme, useScale } from "../theme";

type Place = { name: string; coord: [number, number] };
type NetworkData = { dots: [number, number][]; hub: Place; nodes: Place[] };

const RAD = Math.PI / 180;
const fmt = new Intl.NumberFormat(config.locale);

/** Rotated unit vector of a lon/lat for a globe whose centre is `rotate`: x right, y up, z towards the viewer. */
const vec = (rot: (p: [number, number]) => [number, number], p: [number, number]) => {
  const [lon, lat] = rot(p);
  const cl = Math.cos(lat * RAD);
  return [cl * Math.sin(lon * RAD), Math.sin(lat * RAD), cl * Math.cos(lon * RAD)] as const;
};

/** A dot-matrix Earth that turns slowly while arcs fly from the hub to every node. */
export const GlobeNetwork: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.network;
  const portrait = height > width;
  const data = useJson<NetworkData>("geo/network/data.json");
  const canvas = useRef<HTMLCanvasElement>(null);

  const layout = useMemo(() => {
    const R = portrait ? width * 0.4 : height * 0.36;
    return { R, cx: portrait ? width / 2 : width * 0.6, cy: portrait ? height * 0.47 : height * 0.54 };
  }, [width, height, portrait]);

  const nodes = useMemo(() => {
    if (!data) return [];
    // Nearest first, so the network grows outwards from the hub.
    return [...data.nodes].map((n) => ({ ...n, d: geoDistance(data.hub.coord, n.coord) })).sort((a, b) => a.d - b.d);
  }, [data]);

  // The globe turns 80° west over the shot, starting with the hub right of centre; the slight tilt shows the north.
  const turn = Easing.inOut(Easing.cubic)(Math.min(1, frame / (durationInFrames - 1)));
  const hubLng = data?.hub.coord[0] ?? 0;
  const rotation: [number, number] = [-(hubLng + 25 - 80 * turn), -22];
  const rot = useMemo(() => geoRotation(rotation) as unknown as (p: [number, number]) => [number, number], [rotation[0], rotation[1]]);
  const intro = ramp(frame, 0, 40);
  const R = layout.R * (0.86 + 0.14 * intro);
  const { cx, cy } = layout;
  const screen = (v: readonly [number, number, number], lift = 0) => ({ x: cx + R * v[0] * (1 + lift), y: cy - R * v[1] * (1 + lift) });

  useLayoutEffect(() => {
    const cv = canvas.current;
    if (!cv || !data) return;
    const ctx = cv.getContext("2d")!;
    ctx.clearRect(0, 0, width, height);
    for (const d of data.dots) {
      const v = vec(rot, d);
      const front = v[2] > 0;
      // Front dots brighten towards the centre; back dots stay faint so the globe reads as a glass sphere.
      ctx.globalAlpha = intro * (front ? 0.25 + 0.7 * v[2] : 0.07);
      ctx.fillStyle = front ? theme.accent2Tint : theme.accent2;
      const p = screen(v);
      ctx.beginPath();
      ctx.arc(p.x, p.y, (front ? 1.3 + 1.1 * v[2] : 1) * s.u, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  });

  const launch = (i: number) => 50 + i * Math.min(16, (durationInFrames * 0.5) / Math.max(1, nodes.length));
  const FLY = 40;
  const arcs = data
    ? nodes.map((n, i) => {
        const interp = geoInterpolate(data.hub.coord, n.coord);
        const H = 0.05 + 0.2 * (n.d / Math.PI);
        const p = ramp(frame, launch(i), launch(i) + FLY, Easing.inOut(Easing.quad));
        const steps = 64;
        const pts: { x: number; y: number; hidden: boolean }[] = [];
        for (let k = 0; k <= steps; k++) {
          const t = k / steps;
          const lift = H * Math.sin(Math.PI * t);
          const v = vec(rot, interp(t) as [number, number]);
          const q = screen(v, lift);
          // Behind the sphere only if on the far side and inside its silhouette.
          const hidden = v[2] < 0 && Math.hypot(v[0], v[1]) * (1 + lift) < 1;
          pts.push({ ...q, hidden });
        }
        const end = vec(rot, n.coord);
        return { n, p, pts, steps, end, endScreen: screen(end), arrived: frame - (launch(i) + FLY) };
      })
    : [];

  const segments = (pts: { x: number; y: number; hidden: boolean }[], upto: number) => {
    const out: string[] = [];
    let cur = "";
    for (let k = 0; k <= upto; k++) {
      const q = pts[k];
      if (q.hidden) {
        if (cur) out.push(cur);
        cur = "";
        continue;
      }
      cur += `${cur ? "L" : "M"}${q.x.toFixed(1)},${q.y.toFixed(1)}`;
    }
    if (cur) out.push(cur);
    return out;
  };

  const hubV = data ? vec(rot, data.hub.coord) : ([0, 0, 1] as const);
  const hubP = screen(hubV);
  const statsIn = (i: number) => ramp(frame, 60 + i * 20, 100 + i * 20);
  const sourceText = c.attribution;
  useFonts([c.title, c.subtitle, sourceText, data?.hub.name ?? "", ...nodes.map((n) => n.name), ...c.stats.map((x) => x.label), "0123456789"]);
  if (!data) return <AbsoluteFill style={{ background: theme.bg }} />;

  const panel = portrait
    ? { left: s.margin, top: height - s.margin * 2.2 - 150 * s.u, width: width - s.margin * 2, flexDirection: "row" as const }
    : { left: s.margin, top: height * 0.4, width: 460 * s.u, flexDirection: "column" as const };

  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at ${cx}px ${cy}px, ${theme.bgGlow} 0%, ${theme.bg} 70%)` }}>
      <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <radialGradient id="gn-atmo" cx={cx} cy={cy} r={R * 1.18} gradientUnits="userSpaceOnUse">
            <stop offset={1 / 1.18} stopColor={theme.accent2} stopOpacity={0.35} />
            <stop offset="100%" stopColor={theme.accent2} stopOpacity={0} />
          </radialGradient>
          <radialGradient id="gn-sphere" cx={cx - R * 0.3} cy={cy - R * 0.35} r={R * 1.4} gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor={mix(theme.ocean0, theme.accent2, 0.12)} />
            <stop offset="100%" stopColor={theme.ocean1} />
          </radialGradient>
        </defs>
        <circle cx={cx} cy={cy} r={R * 1.18} fill="url(#gn-atmo)" opacity={intro} />
        <circle cx={cx} cy={cy} r={R} fill="url(#gn-sphere)" opacity={intro} />
      </svg>
      <canvas ref={canvas} width={width} height={height} style={{ position: "absolute", inset: 0 }} />
      <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
        {arcs.map((a, i) => {
          if (a.p <= 0) return null;
          const upto = Math.round(a.p * a.steps);
          const head = a.pts[upto];
          return (
            <g key={`a${i}`}>
              {segments(a.pts, upto).map((d, k) => (
                <path key={k} d={d} fill="none" stroke={theme.accent} strokeWidth={2.2 * s.u} strokeLinecap="round" opacity={0.9} />
              ))}
              {a.p < 1 && !head.hidden ? <circle cx={head.x} cy={head.y} r={5 * s.u} fill={theme.glint} style={{ filter: `drop-shadow(0 0 ${6 * s.u}px ${theme.accent})` }} /> : null}
              {/* After arrival a light pulse keeps running along the arc. */}
              {a.p >= 1
                ? (() => {
                    const k = Math.round((((a.arrived + i * 13) % 50) / 50) * a.steps);
                    const q = a.pts[k];
                    return q.hidden ? null : <circle cx={q.x} cy={q.y} r={3 * s.u} fill={theme.accentTint} />;
                  })()
                : null}
              {a.p >= 1 && a.end[2] > 0
                ? [0, 1].map((m) => {
                    const q = (((a.arrived + m * 25) % 50) / 50) * Math.min(1, a.arrived / 20);
                    return <circle key={m} cx={a.endScreen.x} cy={a.endScreen.y} r={(4 + 18 * q) * s.u} fill="none" stroke={theme.accent} strokeWidth={2 * s.u} opacity={1 - q} />;
                  })
                : null}
            </g>
          );
        })}
        {hubV[2] > 0 ? <circle cx={hubP.x} cy={hubP.y} r={8 * s.u} fill={theme.accent} stroke={theme.glint} strokeWidth={2.5 * s.u} opacity={intro} /> : null}
      </svg>
      {arcs.map((a, i) => {
        const o = Math.min(1, Math.max(0, a.arrived / 15)) * Math.min(1, Math.max(0, (a.end[2] - 0.1) * 5));
        if (o <= 0) return null;
        return (
          <div
            key={`n${i}`}
            style={{
              position: "absolute",
              left: a.endScreen.x + 10 * s.u,
              top: a.endScreen.y,
              transform: "translateY(-50%)",
              fontFamily: FONT,
              fontSize: s.labelSmall * 0.9,
              fontWeight: 700,
              color: theme.ink,
              opacity: o,
              whiteSpace: "nowrap",
              textShadow: `0 0 ${s.labelSmall * 0.25}px ${theme.halo}, 0 0 ${s.labelSmall * 0.5}px ${theme.halo}`,
            }}
          >
            {a.n.name}
          </div>
        );
      })}
      {hubV[2] > 0.1 ? (
        <div
          style={{
            position: "absolute",
            left: hubP.x,
            top: hubP.y + 14 * s.u,
            transform: "translateX(-50%)",
            fontFamily: FONT,
            fontSize: s.label,
            fontWeight: 700,
            color: theme.ink,
            opacity: intro * Math.min(1, (hubV[2] - 0.1) * 5),
            textShadow: `0 0 ${s.label * 0.25}px ${theme.halo}, 0 0 ${s.label * 0.5}px ${theme.halo}`,
          }}
        >
          {data.hub.name}
        </div>
      ) : null}

      <div style={{ position: "absolute", display: "flex", gap: 40 * s.u, ...panel, fontFamily: FONT, color: theme.ink }}>
        {c.stats.map((st, i) => (
          <div key={i} style={{ opacity: statsIn(i), flex: portrait ? 1 : undefined }}>
            <div style={{ fontSize: 96 * s.u, fontWeight: 700, lineHeight: 1, color: theme.accent, fontVariantNumeric: "tabular-nums" }}>{fmt.format(Math.round(st.value * statsIn(i)))}</div>
            <div style={{ fontSize: s.subtitle, color: theme.inkSoft, marginTop: 10 * s.u }}>{st.label}</div>
          </div>
        ))}
      </div>

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={intro} text={sourceText} />
      {c.sample ? <SampleWatermark s={s} width={width} height={height} /> : null}
    </AbsoluteFill>
  );
};
