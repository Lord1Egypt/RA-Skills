import React, { useMemo } from "react";
import { AbsoluteFill, Easing, useCurrentFrame, useVideoConfig } from "remotion";
import * as Astro from "astronomy-engine";
import config from "../../scenes.config.json";
import { useFonts } from "../lib/assets";
import { T } from "../lib/i18n";
import { MapLabel, OnImagery, ramp, SourceNote, sourceLine, Title } from "../lib/ui";
import { FONT, theme, useScale } from "../theme";

const ink = theme.imagery;

/** Colours from the bodies' true appearance (lit side, terminator side); disc radii are for legibility only. */
const LOOK: Record<string, { r: number; lit: string; dark: string }> = {
  Mercury: { r: 7, lit: "#cfc8bc", dark: "#5e574e" },
  Venus: { r: 11, lit: "#f4e2b8", dark: "#9a7440" },
  Earth: { r: 12, lit: "#8fc0ff", dark: "#1d4f9c" },
  Mars: { r: 9, lit: "#f2936a", dark: "#86331a" },
  Jupiter: { r: 24, lit: "#f2d7b0", dark: "#94683f" },
  Saturn: { r: 20, lit: "#f4e3b4", dark: "#9c7f48" },
  Uranus: { r: 15, lit: "#cdf3f5", dark: "#4a929d" },
  Neptune: { r: 15, lit: "#9ab8ff", dark: "#2a4caa" },
};
const ORBIT_SAMPLES = 240;
const DAY_MS = 86_400_000;

/** Seeded, so every render has the same sky. */
const stars = (n: number, w: number, h: number) => {
  let seed = 11;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
  return Array.from({ length: n }, () => ({ x: rnd() * w, y: rnd() * h, r: 0.4 + rnd() * 1.1, o: 0.12 + rnd() * 0.45 }));
};

/** Heliocentric position in AU on the J2000 ecliptic. */
const ecliptic = (body: string, date: Date) => {
  const v = Astro.RotateVector(Astro.Rotation_EQJ_ECL(), Astro.HelioVector(Astro.Body[body as keyof typeof Astro.Body], Astro.MakeTime(date)));
  return [v.x, v.y, v.z] as const;
};

/**
 * The planets where they really are: positions for every frame's date from the VSOP87 ephemeris, orbits traced
 * over one revolution. The view tilts from above the ecliptic towards its edge while time runs from `start` to
 * `end`. Distances are square-root compressed by default so inner and outer planets fit one frame.
 */
export const SolarSystem: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const so = config.solar;
  const unknown = [...so.bodies, ...(so.highlight ? [so.highlight] : [])].filter((b) => !(b in LOOK));
  if (unknown.length) throw new Error(`scenes.config.json solar: unknown body ${unknown.join(", ")}. Use ${Object.keys(LOOK).join(" ")}`);
  const bodies = so.bodies;
  const sqrt = so.distance !== "linear";
  const names = bodies.map((b) => T.planets[b] ?? b);
  const note = sourceLine(so.attribution, T.ephemeris, T.notToScale(sqrt));
  useFonts([so.title, so.subtitle, note, ...names, T.planets.Sun ?? "Sun", T.day(new Date(so.start)), T.day(new Date(so.end))]);

  const start = new Date(so.start).getTime();
  const end = new Date(so.end).getTime();
  const orbits = useMemo(
    () =>
      bodies.map((b) => {
        const period = Astro.PlanetOrbitalPeriod(Astro.Body[b as keyof typeof Astro.Body]) * DAY_MS;
        return Array.from({ length: ORBIT_SAMPLES + 1 }, (_, i) => ecliptic(b, new Date(start + (period * i) / ORBIT_SAMPLES)));
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [so.bodies.join(","), start],
  );
  const sky = useMemo(() => stars(Math.round((width * height) / 9000), width, height), [width, height]);

  // Time runs at a steady rate except for a gentle start and stop, so relative speeds stay true.
  const t = ramp(frame, 0, durationInFrames - 1, Easing.inOut(Easing.quad));
  const date = new Date(start + (end - start) * t);
  const tilt = ((so.tilt[0] + (so.tilt[1] - so.tilt[0]) * t) * Math.PI) / 180;
  const turn = ((so.rotate[0] + (so.rotate[1] - so.rotate[0]) * t) * Math.PI) / 180;

  const rOf = (au: number) => (sqrt ? Math.sqrt(au) : au);
  const outer = Math.max(...orbits.flat().map(([x, y, z]) => Math.hypot(x, y, z)));
  const cx = width / 2;
  const cy = height * 0.55;
  const minTilt = (Math.min(so.tilt[0], so.tilt[1]) * Math.PI) / 180;
  const k = Math.min((width / 2 - s.margin) / rOf(outer), (height * 0.42) / (rOf(outer) * Math.cos(minTilt)));
  /** Screen position and depth (positive = further away) of an ecliptic point. */
  const project = ([x, y, z]: readonly number[]) => {
    const r = Math.hypot(x, y, z) || 1;
    const f = (k * rOf(r)) / r;
    const [X, Y, Z] = [x * f, y * f, z * f];
    const xr = X * Math.cos(turn) - Y * Math.sin(turn);
    const yr = X * Math.sin(turn) + Y * Math.cos(turn);
    return { x: cx + xr, y: cy - (yr * Math.cos(tilt) - Z * Math.sin(tilt)), depth: yr * Math.sin(tilt) + Z * Math.cos(tilt) };
  };

  const fadeIn = ramp(frame, 0, 20);
  const orbitIn = ramp(frame, 8, durationInFrames * 0.18);
  const labelsIn = ramp(frame, durationInFrames * 0.15, durationInFrames * 0.25);
  const sunR = 26 * s.u;
  const planets = bodies.map((b, i) => ({ b, i, ...project(ecliptic(b, date)), r: LOOK[b].r * s.u * 1.15 }));
  const highlight = so.highlight;
  const trail =
    highlight && bodies.includes(highlight)
      ? Array.from({ length: 121 }, (_, j) => project(ecliptic(highlight, new Date(start + ((date.getTime() - start) * j) / 120))))
      : [];
  const order = [...planets.map((p) => ({ kind: "planet" as const, p, depth: p.depth })), { kind: "sun" as const, depth: 0 }].sort((a, b) => b.depth - a.depth);

  const disc = (p: (typeof planets)[number]) => {
    const look = LOOK[p.b];
    // Lit from the Sun: the highlight sits on the side facing it.
    const dx = cx - p.x, dy = cy - p.y, d = Math.hypot(dx, dy) || 1;
    const id = `pl-${p.b}`;
    const ring = p.b === "Saturn";
    const ringRy = p.r * 2.2 * Math.max(0.18, Math.cos(tilt) * 0.55);
    return (
      <g key={p.b}>
        <defs>
          <radialGradient id={id} cx={0.5 + (0.32 * dx) / d} cy={0.5 + (0.32 * dy) / d} r={0.75}>
            <stop offset="0" stopColor={look.lit} />
            <stop offset="0.55" stopColor={look.dark} />
            <stop offset="1" stopColor="#05070c" />
          </radialGradient>
        </defs>
        {ring ? <path d={`M ${p.x - p.r * 2.2} ${p.y} A ${p.r * 2.2} ${ringRy} 0 0 1 ${p.x + p.r * 2.2} ${p.y}`} fill="none" stroke={look.lit} strokeOpacity={0.55} strokeWidth={p.r * 0.35} /> : null}
        <circle cx={p.x} cy={p.y} r={p.r} fill={`url(#${id})`} />
        {ring ? <path d={`M ${p.x - p.r * 2.2} ${p.y} A ${p.r * 2.2} ${ringRy} 0 0 0 ${p.x + p.r * 2.2} ${p.y}`} fill="none" stroke={look.lit} strokeOpacity={0.75} strokeWidth={p.r * 0.35} /> : null}
      </g>
    );
  };

  return (
    <OnImagery>
      <AbsoluteFill style={{ background: "#02040a" }}>
        <svg width={width} height={height} style={{ position: "absolute", opacity: fadeIn }}>
          <defs>
            <radialGradient id="sun-glow">
              <stop offset="0" stopColor="#fff4d6" stopOpacity={0.9} />
              <stop offset="0.25" stopColor="#ffc46b" stopOpacity={0.45} />
              <stop offset="1" stopColor="#ff9a3c" stopOpacity={0} />
            </radialGradient>
            <radialGradient id="sun-disc">
              <stop offset="0" stopColor="#fffdf2" />
              <stop offset="0.7" stopColor="#ffe08a" />
              <stop offset="1" stopColor="#ffb347" />
            </radialGradient>
          </defs>
          {sky.map((p, i) => (
            <circle key={i} cx={p.x} cy={p.y} r={p.r * s.u} fill="#ffffff" opacity={p.o} />
          ))}
          {orbits.map((pts, i) => (
            <polyline
              key={bodies[i]}
              points={pts.map((q) => { const v = project(q); return `${v.x.toFixed(1)},${v.y.toFixed(1)}`; }).join(" ")}
              fill="none"
              stroke={bodies[i] === highlight ? theme.accent : "#ffffff"}
              strokeOpacity={bodies[i] === highlight ? 0.55 : 0.22}
              strokeWidth={(bodies[i] === highlight ? 2.2 : 1.4) * s.u}
              pathLength={1}
              strokeDasharray={`${orbitIn} 1`}
            />
          ))}
          {trail.length > 1 ? (
            <polyline points={trail.map((v) => `${v.x.toFixed(1)},${v.y.toFixed(1)}`).join(" ")} fill="none" stroke={theme.accent} strokeWidth={4 * s.u} strokeLinecap="round" opacity={0.9} />
          ) : null}
          {order.map((o) =>
            o.kind === "sun" ? (
              <g key="sun">
                <circle cx={cx} cy={cy} r={sunR * 4} fill="url(#sun-glow)" />
                <circle cx={cx} cy={cy} r={sunR} fill="url(#sun-disc)" />
              </g>
            ) : (
              disc(o.p)
            ),
          )}
        </svg>
        {planets.map((p) => (
          <MapLabel key={p.b} x={p.x} y={p.y - p.r} text={names[p.i]} size={p.b === highlight ? s.label : s.labelSmall} opacity={labelsIn} dot={false} anchor="top" stem={10 * s.u} />
        ))}
        <div
          style={{
            position: "absolute",
            right: s.margin,
            top: s.margin * 0.9,
            fontFamily: FONT,
            fontSize: s.subtitle * 1.1,
            fontWeight: 600,
            color: ink.ink,
            fontVariantNumeric: "tabular-nums",
            textShadow: `0 0 ${12 * s.u}px ${ink.halo}`,
            opacity: fadeIn,
          }}
        >
          {T.day(date)}
        </div>
        <Title title={so.title} subtitle={so.subtitle} frame={frame} s={s} />
        <SourceNote s={s} opacity={fadeIn} text={note} />
      </AbsoluteFill>
    </OnImagery>
  );
};
