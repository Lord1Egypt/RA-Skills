import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { FONT, theme, useScale } from "../theme";
import { useFonts, useJson } from "../lib/assets";
import { ramp, SourceNote } from "../lib/ui";
import { T } from "../lib/i18n";

export type CardProps = { title: string; subtitle?: string; note?: string; center?: [number, number] };
type Credits = { lines: string[]; files: string[] };

const TEXTURE = "geo/earth/bluemarble.jpg";
const RAD = Math.PI / 180;
/** Degrees the globe turns per second; the surface moves west to east (left to right), as the real Earth's does. */
const SPIN = 4;
/** Sunlight from the upper left, slightly in front. */
const SUN = (() => {
  const v = [-0.45, 0.5, 0.74];
  const n = Math.hypot(...v);
  return v.map((x) => x / n);
})();
const HAZE = [110, 175, 255];
const OCEAN = [10, 46, 104];

type Texture = { width: number; height: number; data: Uint8ClampedArray };
let texture: Promise<Texture> | null = null;

/** Blue Marble oceans are nearly black: lift the dark water towards deep blue, coasts keep their gradient. */
const tintOceans = (d: Uint8ClampedArray) => {
  for (let i = 0; i < d.length; i += 4) {
    const r = d[i], g = d[i + 1], b = d[i + 2];
    const m = Math.max(r, g, b);
    if (b < r || m >= 70) continue;
    const k = 0.85 * (1 - m / 70);
    d[i] = r + (OCEAN[0] - r) * k;
    d[i + 1] = g + (OCEAN[1] - g) * k;
    d[i + 2] = b + (OCEAN[2] - b) * k;
  }
};

const loadTexture = () =>
  (texture ??= new Promise<Texture>((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = img.width;
      c.height = img.height;
      const ctx = c.getContext("2d")!;
      ctx.drawImage(img, 0, 0);
      const { data } = ctx.getImageData(0, 0, c.width, c.height);
      tintOceans(data);
      resolve({ width: c.width, height: c.height, data });
    };
    img.onerror = () => reject(new Error(`${TEXTURE} is missing. Run "npm run data -- film" (or "npm run data -- earth") first.`));
    img.src = staticFile(TEXTURE);
  }));

const useTexture = () => {
  const [tex, setTex] = useState<Texture | null>(null);
  const [handle] = useState(() => delayRender("Loading the Earth texture"));
  useEffect(() => {
    loadTexture()
      .then((t) => {
        setTex(t);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [handle]);
  return tex;
};

/**
 * Per pixel of the globe's square: where it lands on the texture before the spin (orthographic inverse for a
 * globe tilted to `lat0`), its sunlight and its atmospheric haze. The spin then only shifts the longitude.
 */
const sphereMap = (R: number, lat0: number, tex: Texture) => {
  const size = Math.ceil(2 * R) + 2;
  const half = size / 2;
  const sin0 = Math.sin(lat0 * RAD), cos0 = Math.cos(lat0 * RAD);
  const pix: number[] = [], u: number[] = [], v: number[] = [], light: number[] = [], haze: number[] = [], alpha: number[] = [];
  for (let py = 0; py < size; py++) {
    for (let px = 0; px < size; px++) {
      let x = (px + 0.5 - half) / R;
      let y = (half - py - 0.5) / R;
      const d = Math.hypot(x, y);
      const a = Math.min(1, Math.max(0, (1 - d) * R + 0.5));
      if (a <= 0) continue;
      if (d > 0.9999) {
        x *= 0.9999 / d;
        y *= 0.9999 / d;
      }
      const z = Math.sqrt(Math.max(0, 1 - x * x - y * y));
      const lat = Math.asin(Math.min(1, Math.max(-1, z * sin0 + y * cos0))) / RAD;
      const lon = Math.atan2(x, z * cos0 - y * sin0) / RAD;
      pix.push(py * size + px);
      u.push((lon / 360) * tex.width);
      v.push(Math.min(tex.height - 1.001, Math.max(0, ((90 - lat) / 180) * tex.height - 0.5)));
      const sun = Math.max(0, x * SUN[0] + y * SUN[1] + z * SUN[2]);
      light.push(0.42 + 0.78 * sun ** 0.9);
      haze.push(0.65 * (1 - z) ** 2.2);
      alpha.push(a * 255);
    }
  }
  return {
    size,
    pix: Int32Array.from(pix),
    u: Float32Array.from(u),
    v: Float32Array.from(v),
    light: Float32Array.from(light),
    haze: Float32Array.from(haze),
    alpha: Uint8ClampedArray.from(alpha),
  };
};

/** Seeded, so every render of a card has the same sky. */
const stars = (n: number, w: number, h: number) => {
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
  return Array.from({ length: n }, () => ({ x: rnd() * w, y: rnd() * h, r: 0.5 + rnd() * 1.2, o: 0.15 + rnd() * 0.5 }));
};

const FileCredit: React.FC<{ path: string }> = ({ path }) => {
  const text = useJson<{ text: string }>(path)?.text ?? "";
  useFonts([text]);
  return text ? <span>{` · ${text}`}</span> : null;
};

/** The film's sources, small, along the bottom of the closing card. */
const CreditsBlock: React.FC<{ credits: Credits; s: ReturnType<typeof useScale>; left: number; right: number; opacity: number }> = ({ credits, s, left, right, opacity }) => {
  useFonts([T.credits, ...credits.lines]);
  return (
    <div style={{ position: "absolute", left, right, bottom: s.margin * 0.6, fontFamily: FONT, fontSize: s.note, lineHeight: 1.5, color: theme.inkSoft, textShadow: `0 0 ${s.note * 0.5}px ${theme.halo}`, opacity }}>
      <div style={{ color: theme.ink, marginBottom: s.note * 0.3 }}>{T.credits}</div>
      {credits.lines.join(" · ")}
      {credits.files.map((f) => <FileCredit key={f} path={f} />)}
    </div>
  );
};

/** Opening, chapter and closing card: the whole Earth turning slowly in space beside staggered type. */
export const TitleCard: React.FC<CardProps & { credits?: Credits | null }> = ({ title, subtitle, note, center = [110, 22], credits }) => {
  const frame = useCurrentFrame();
  const { width, height, fps, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const portrait = height > width;
  useFonts([title, subtitle ?? "", note ?? "", T.earthImagery]);
  const tex = useTexture();
  const canvas = useRef<HTMLCanvasElement>(null);

  const R = Math.round(portrait ? width * 0.38 : height * 0.4);
  const cx = portrait ? width / 2 : width - R - s.margin * 1.4;
  const cy = portrait ? height * 0.68 : height / 2;
  const map = useMemo(() => (tex ? sphereMap(R, center[1], tex) : null), [tex, R, center[1]]);
  const sky = useMemo(() => stars(Math.round((width * height) / 14000), width, height).filter((p) => Math.hypot(p.x - cx, p.y - cy) > R * 1.2), [width, height, cx, cy, R]);

  // The requested longitude faces the viewer at the middle of the card.
  const lon0 = center[0] + SPIN * (durationInFrames / 2 - frame) / fps;
  const globeIn = ramp(frame, 0, 40);

  useLayoutEffect(() => {
    const cv = canvas.current;
    if (!cv || !map || !tex) return;
    const ctx = cv.getContext("2d")!;
    const img = ctx.createImageData(map.size, map.size);
    const out = img.data, src = tex.data, W = tex.width;
    const shift = ((((lon0 + 180) / 360) * W) % W + W) % W;
    for (let i = 0; i < map.pix.length; i++) {
      let uu = map.u[i] + shift;
      uu -= Math.floor(uu / W) * W;
      const x0 = Math.floor(uu), fx = uu - x0, x1 = x0 + 1 === W ? 0 : x0 + 1;
      const vv = map.v[i], y0 = Math.floor(vv), fy = vv - y0;
      const a = (y0 * W + x0) * 4, b = (y0 * W + x1) * 4, c = a + W * 4, d = b + W * 4;
      const l = map.light[i], h = map.haze[i], o = map.pix[i] * 4;
      for (let k = 0; k < 3; k++) {
        const top = src[a + k] + (src[b + k] - src[a + k]) * fx;
        const bottom = src[c + k] + (src[d + k] - src[c + k]) * fx;
        out[o + k] = (top + (bottom - top) * fy) * l * (1 - h) + HAZE[k] * h;
      }
      out[o + 3] = map.alpha[i];
    }
    ctx.putImageData(img, 0, 0);
  });

  const chars = [...title];
  const left = portrait ? s.margin : s.margin * 1.6;
  const textRight = portrait ? width - s.margin : cx - R * 1.15 - s.margin * 0.4;
  // A CJK character is about one em wide: the title fills the text column at most.
  const titleSize = Math.min(132 * s.u, (textRight - left) / Math.max(4, chars.length));
  const bar = ramp(frame, 14 + chars.length * 2, 40 + chars.length * 2);
  const top = portrait ? height * 0.2 : height * 0.36;
  const scale = 0.94 + 0.06 * globeIn;

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at ${(cx / width) * 100}% ${(cy / height) * 100}%, ${theme.ocean0} 0%, ${theme.bg} 45%, ${theme.bgDeep} 100%)` }}>
      <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <radialGradient id="card-atmo" cx={cx} cy={cy} r={R * 1.14} gradientUnits="userSpaceOnUse">
            <stop offset={1 / 1.14} stopColor="#7cc8ff" stopOpacity={0.55} />
            <stop offset={1.04 / 1.14} stopColor="#3f8fe0" stopOpacity={0.2} />
            <stop offset="100%" stopColor="#3f8fe0" stopOpacity={0} />
          </radialGradient>
        </defs>
        {theme.light
          ? null
          : sky.map((p, i) => <circle key={i} cx={p.x} cy={p.y} r={p.r * s.u} fill="#fff" opacity={p.o * globeIn} />)}
        <circle cx={cx} cy={cy} r={R * 1.14 * scale} fill="url(#card-atmo)" opacity={globeIn} />
      </svg>
      <canvas
        ref={canvas}
        width={map?.size ?? 1}
        height={map?.size ?? 1}
        style={{
          position: "absolute",
          left: cx - (map?.size ?? 0) / 2,
          top: cy - (map?.size ?? 0) / 2,
          opacity: globeIn,
          transform: `scale(${scale})`,
        }}
      />
      <div style={{ position: "absolute", left, width: textRight - left, top, fontFamily: FONT, color: theme.ink, textAlign: portrait ? "center" : "left" }}>
        {note ? (
          <div style={{ fontSize: s.subtitle * 0.8, letterSpacing: "0.3em", color: theme.accent, opacity: ramp(frame, 4, 22), marginBottom: s.subtitle * 0.6 }}>{note}</div>
        ) : null}
        <div style={{ fontSize: titleSize, fontWeight: 700, lineHeight: 1.15, whiteSpace: "nowrap", textShadow: `0 4px 24px ${theme.halo}` }}>
          {chars.map((ch, i) => {
            const p = ramp(frame, 8 + i * 2, 26 + i * 2);
            return (
              <span key={i} style={{ display: "inline-block", opacity: p, transform: `translateY(${(1 - p) * 0.35 * titleSize}px)` }}>
                {ch === " " ? "\u00a0" : ch}
              </span>
            );
          })}
        </div>
        <div
          style={{
            height: 6 * s.u,
            width: 160 * s.u * bar,
            background: theme.accent,
            margin: portrait ? `${s.subtitle * 0.7}px auto` : `${s.subtitle * 0.7}px 0`,
          }}
        />
        {subtitle ? (
          <div style={{ fontSize: s.subtitle * 1.15, color: theme.inkSoft, opacity: ramp(frame, 26 + chars.length * 2, 46 + chars.length * 2) }}>{subtitle}</div>
        ) : null}
      </div>
      <SourceNote s={s} opacity={globeIn * 0.8} text={T.earthImagery} />
      {credits ? (
        <>
          {portrait ? <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: height * 0.3, background: `linear-gradient(to bottom, transparent, ${theme.bgDeep} 55%)` }} /> : null}
          <CreditsBlock credits={credits} s={s} left={left} right={width - textRight} opacity={ramp(frame, 30, 50)} />
        </>
      ) : null}
    </AbsoluteFill>
  );
};
