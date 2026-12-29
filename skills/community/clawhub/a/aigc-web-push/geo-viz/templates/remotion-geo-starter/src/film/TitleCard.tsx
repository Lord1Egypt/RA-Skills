import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, Img, cancelRender, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { FONT, theme, useScale } from "../theme";
import { useFonts } from "../lib/assets";
import { ramp, SourceNote } from "../lib/ui";
import { T } from "../lib/i18n";

export type CardVisual = "clean" | "image" | "globe";
export type CardProps = {
  title: string;
  subtitle?: string;
  note?: string;
  /** Backdrop: clean type (default), a local public/ image, or a turning Earth. */
  visual?: CardVisual;
  /** Path under public/ when visual is "image". */
  image?: string;
  /** Longitude/latitude the globe faces at mid-card when visual is "globe". */
  center?: [number, number];
};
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

/** Loads Blue Marble only when a globe card needs it; otherwise skips delayRender. */
const useTexture = (enabled: boolean) => {
  const [tex, setTex] = useState<Texture | null>(null);
  const [handle] = useState(() => (enabled ? delayRender("Loading the Earth texture") : null));
  useEffect(() => {
    if (!enabled || handle === null) return;
    loadTexture()
      .then((t) => {
        setTex(t);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [enabled, handle]);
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

const useCreditTexts = (paths: string[]) => {
  const key = paths.join("\u0000");
  const [texts, setTexts] = useState<string[] | null>(null);
  const [handle] = useState(() => (paths.length ? delayRender("Loading fetch credits") : null));
  useEffect(() => {
    if (handle === null) return;
    let cancelled = false;
    Promise.all(
      paths.map(async (path) => {
        const r = await fetch(staticFile(path));
        if (!r.ok) throw new Error(`${path}: HTTP ${r.status}. Run "npm run data" first.`);
        const j = await r.json();
        return typeof j?.text === "string" ? j.text.trim() : "";
      }),
    )
      .then((items) => {
        if (cancelled) return;
        setTexts([...new Set(items.filter(Boolean))]);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
    return () => {
      cancelled = true;
    };
  }, [handle, key]);
  return texts;
};

const FileCredits: React.FC<{ paths: string[] }> = ({ paths }) => {
  const texts = useCreditTexts(paths);
  useFonts(texts ?? []);
  return <>{texts?.map((text) => <div key={text}>{text}</div>)}</>;
};

/**
 * Film sources in a fixed bottom band. Anchored from the top of the band (not from the bottom),
 * so extra lines are clipped instead of climbing into the title / subtitle.
 */
const CreditsBlock: React.FC<{
  credits: Credits;
  s: ReturnType<typeof useScale>;
  left: number;
  right: number;
  top: number;
  bottom: number;
  opacity: number;
}> = ({ credits, s, left, right, top, bottom, opacity }) => {
  useFonts([T.credits, ...credits.lines]);
  return (
    <div
      style={{
        position: "absolute",
        left,
        right,
        top,
        bottom,
        fontFamily: FONT,
        fontSize: s.note * 0.92,
        lineHeight: 1.4,
        color: theme.inkSoft,
        textShadow: `0 0 ${s.note * 0.5}px ${theme.halo}`,
        opacity,
        overflow: "hidden",
      }}
    >
      <div style={{ color: theme.ink, marginBottom: s.note * 0.2 }}>{T.credits}</div>
      {credits.lines.map((line, i) => (
        <div key={i}>{line}</div>
      ))}
      <FileCredits paths={credits.files} />
    </div>
  );
};

/** Soft editorial backdrop with a light latitude/longitude grid. */
const CleanBackdrop: React.FC<{ width: number; height: number; opacity: number }> = ({ width, height, opacity }) => {
  const cols = 12;
  const rows = 8;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 28% 40%, ${theme.ocean0} 0%, ${theme.bg} 42%, ${theme.bgDeep} 100%)` }}>
      <svg width={width} height={height} style={{ position: "absolute", inset: 0, opacity: opacity * 0.22 }}>
        {Array.from({ length: cols + 1 }, (_, i) => (
          <line key={`v${i}`} x1={(i / cols) * width} y1={0} x2={(i / cols) * width} y2={height} stroke={theme.ink} strokeWidth={1} />
        ))}
        {Array.from({ length: rows + 1 }, (_, i) => (
          <line key={`h${i}`} x1={0} y1={(i / rows) * height} x2={width} y2={(i / rows) * height} stroke={theme.ink} strokeWidth={1} />
        ))}
      </svg>
    </AbsoluteFill>
  );
};

/** Full-bleed local image with a dark vignette so type stays readable. */
const ImageBackdrop: React.FC<{ src: string; opacity: number }> = ({ src, opacity }) => (
  <AbsoluteFill style={{ background: theme.bgDeep }}>
    <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", opacity }} />
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 42%, transparent 0%, ${theme.bgDeep}99 48%, ${theme.bgDeep}f2 100%)` }} />
  </AbsoluteFill>
);

/** Turning NASA Blue Marble beside the type column (visual "globe"). */
const GlobeBackdrop: React.FC<{
  width: number;
  height: number;
  fps: number;
  durationInFrames: number;
  frame: number;
  center: [number, number];
  s: ReturnType<typeof useScale>;
  cx: number;
  cy: number;
  R: number;
  globeIn: number;
}> = ({ width, height, fps, durationInFrames, frame, center, s, cx, cy, R, globeIn }) => {
  const tex = useTexture(true);
  const canvas = useRef<HTMLCanvasElement>(null);
  const map = useMemo(() => (tex ? sphereMap(R, center[1], tex) : null), [tex, R, center[1]]);
  const sky = useMemo(() => stars(Math.round((width * height) / 14000), width, height).filter((p) => Math.hypot(p.x - cx, p.y - cy) > R * 1.2), [width, height, cx, cy, R]);
  const lon0 = center[0] + (SPIN * (durationInFrames / 2 - frame)) / fps;
  const scale = 0.94 + 0.06 * globeIn;

  useLayoutEffect(() => {
    const cv = canvas.current;
    if (!cv || !map || !tex) return;
    const ctx = cv.getContext("2d")!;
    const img = ctx.createImageData(map.size, map.size);
    const out = img.data,
      src = tex.data,
      W = tex.width;
    const shift = ((((lon0 + 180) / 360) * W) % W + W) % W;
    for (let i = 0; i < map.pix.length; i++) {
      let uu = map.u[i] + shift;
      uu -= Math.floor(uu / W) * W;
      const x0 = Math.floor(uu),
        fx = uu - x0,
        x1 = x0 + 1 === W ? 0 : x0 + 1;
      const vv = map.v[i],
        y0 = Math.floor(vv),
        fy = vv - y0;
      const a = (y0 * W + x0) * 4,
        b = (y0 * W + x1) * 4,
        c = a + W * 4,
        d = b + W * 4;
      const l = map.light[i],
        h = map.haze[i],
        o = map.pix[i] * 4;
      for (let k = 0; k < 3; k++) {
        const top = src[a + k] + (src[b + k] - src[a + k]) * fx;
        const bottom = src[c + k] + (src[d + k] - src[c + k]) * fx;
        out[o + k] = (top + (bottom - top) * fy) * l * (1 - h) + HAZE[k] * h;
      }
      out[o + 3] = map.alpha[i];
    }
    ctx.putImageData(img, 0, 0);
  });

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
    </AbsoluteFill>
  );
};

/** Opening, chapter and closing card: clean editorial type by default; optional image or turning Earth. */
export const TitleCard: React.FC<CardProps & { credits?: Credits | null }> = ({
  title,
  subtitle,
  note,
  visual = "clean",
  image,
  center = [110, 22],
  credits,
}) => {
  const frame = useCurrentFrame();
  const { width, height, fps, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const portrait = height > width;
  const showGlobe = visual === "globe";
  const showImage = visual === "image" && !!image;
  useFonts([title, subtitle ?? "", note ?? "", ...(!credits && showGlobe ? [T.earthImagery] : [])]);

  const globeR = showGlobe ? Math.round(portrait ? width * 0.38 : height * 0.4) : 0;
  const globeCx = showGlobe ? (portrait ? width / 2 : width - globeR - s.margin * 1.4) : 0;
  const globeCy = showGlobe ? (portrait ? height * 0.68 : height / 2) : 0;
  const globeIn = showGlobe ? ramp(frame, 0, 40) : 0;

  const chars = [...title];
  const left = portrait ? s.margin : s.margin * 1.6;
  const textRight = showGlobe && !portrait ? globeCx - globeR * 1.15 - s.margin * 0.4 : width - s.margin;
  const titleSize = Math.min(132 * s.u, (textRight - left) / Math.max(4, chars.length));
  const bar = ramp(frame, 14 + chars.length * 2, 40 + chars.length * 2);
  const top = portrait ? height * 0.2 : showGlobe ? height * 0.36 : height * 0.32;
  const fadeIn = ramp(frame, 0, 28);
  const align = portrait || !showGlobe ? "center" : "left";
  const textWidth = align === "center" ? width - left * 2 : textRight - left;

  return (
    <AbsoluteFill>
      {showGlobe ? (
        <GlobeBackdrop
          width={width}
          height={height}
          fps={fps}
          durationInFrames={durationInFrames}
          frame={frame}
          center={center}
          s={s}
          cx={globeCx}
          cy={globeCy}
          R={globeR}
          globeIn={globeIn}
        />
      ) : showImage ? (
        <ImageBackdrop src={image!} opacity={fadeIn} />
      ) : (
        <CleanBackdrop width={width} height={height} opacity={fadeIn} />
      )}
      <div
        style={{
          position: "absolute",
          left,
          width: textWidth,
          top,
          fontFamily: FONT,
          color: theme.ink,
          textAlign: align,
        }}
      >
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
            margin: align === "center" ? `${s.subtitle * 0.7}px auto` : `${s.subtitle * 0.7}px 0`,
          }}
        />
        {subtitle ? (
          <div style={{ fontSize: s.subtitle * 1.15, color: theme.inkSoft, opacity: ramp(frame, 26 + chars.length * 2, 46 + chars.length * 2) }}>{subtitle}</div>
        ) : null}
      </div>
      {credits || !showGlobe ? null : <SourceNote s={s} opacity={globeIn * 0.8} text={T.earthImagery} />}
      {credits ? (
        <>
          {portrait ? <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: height * 0.32, background: `linear-gradient(to bottom, transparent, ${theme.bgDeep} 50%)` }} /> : null}
          <CreditsBlock
            credits={credits}
            s={s}
            left={left}
            right={width - s.margin}
            top={portrait ? height * 0.78 : height * 0.76}
            bottom={s.margin * 0.5}
            opacity={ramp(frame, 30, 50)}
          />
        </>
      ) : null}
    </AbsoluteFill>
  );
};
