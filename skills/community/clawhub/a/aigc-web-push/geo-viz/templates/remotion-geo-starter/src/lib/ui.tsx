import React, { createContext, useContext } from "react";
import { Easing, interpolate } from "remotion";
import { ON_SHOT_ATTRIBUTION } from "../../scripts/lib/film.mjs";
import { FONT, alpha, theme } from "../theme";
import { useShot } from "../film/shot";
import { useFonts } from "./assets";
import { T } from "./i18n";

type Ink = { ink: string; inkSoft: string; inkFaint: string; halo: string };
const InkContext = createContext<Ink>(theme);
/** Text colours for the shared overlays: the film palette, or light-on-dark inside <OnImagery>. */
export const useInk = () => useContext(InkContext);
/** Wrap shots drawn over photos, satellite imagery or renders, whose brightness the palette does not control. */
export const OnImagery: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <InkContext.Provider value={theme.imagery}>{children}</InkContext.Provider>
);

/** 0→1 progress between two frames with ease-in-out; all motion derives from the frame number. */
export const ramp = (frame: number, from: number, to: number, easing = Easing.inOut(Easing.cubic)) =>
  interpolate(frame, [from, to], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

export const Title: React.FC<{
  title: string;
  subtitle?: string;
  frame: number;
  s: { title: number; subtitle: number; margin: number };
  align?: "left" | "center";
}> = ({ title: sceneTitle, subtitle: sceneSubtitle, frame, s, align = "left" }) => {
  const shot = useShot();
  const ink = useInk();
  const title = shot?.title ?? sceneTitle;
  const subtitle = shot?.subtitle ?? sceneSubtitle;
  useFonts([title, subtitle ?? ""]);
  const d = shot?.enter ?? 0;
  const a = ramp(frame, d, d + 18);
  const b = ramp(frame, d + 8, d + 28);
  if (shot?.titles === false) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: s.margin,
        right: s.margin,
        top: s.margin * 0.8,
        textAlign: align,
        fontFamily: FONT,
        color: ink.ink,
        textShadow: `0 2px 12px ${ink.halo}`,
      }}
    >
      <div style={{ fontSize: s.title, fontWeight: 700, opacity: a, transform: `translateY(${(1 - a) * 12}px)` }}>{title}</div>
      {subtitle ? (
        <div style={{ fontSize: s.subtitle, color: ink.inkSoft, marginTop: s.subtitle * 0.3, opacity: b }}>{subtitle}</div>
      ) : null}
    </div>
  );
};

/** The source line: non-empty parts joined with the locale separator. */
export const sourceLine = (...parts: (string | number | null | undefined | false)[]) => parts.filter((p) => typeof p === "string" && p).join(T.sep);

export const SourceNote: React.FC<{ text: string; s: { note: number; margin: number }; opacity?: number }> = ({
  text,
  s,
  opacity = 1,
}) => {
  const ink = useInk();
  // End-card credits hide publisher attribution; keep on-shot caveats (same list as film.mjs ON_SHOT_ATTRIBUTION).
  // 示例数据 / 仅演示版式 stay off this line — SampleWatermark already marks sample shots.
  let shown = text;
  if (useShot()?.credits === "end") {
    const keep = text
      .split(/[；;]/)
      .map((t) => t.trim())
      .filter((t) => ON_SHOT_ATTRIBUTION.test(t) && !/示例数据|仅演示版式/i.test(t));
    shown = keep.join(T.sep);
    if (!shown) return null;
  }
  return (
  <div
    style={{
      position: "absolute",
      left: s.margin,
      bottom: s.margin * 0.6,
      fontFamily: FONT,
      fontSize: s.note,
      color: ink.inkSoft,
      textShadow: `0 0 ${s.note * 0.4}px ${ink.halo}, 0 0 ${s.note * 0.8}px ${ink.halo}`,
      opacity,
      maxWidth: "70%",
    }}
  >
    {shown}
  </div>
  );
};

/** Screen-space label: constant size regardless of map zoom, halo for any background. */
export const MapLabel: React.FC<{
  x: number;
  y: number;
  text: string;
  note?: string;
  size: number;
  opacity: number;
  dot?: boolean;
  color?: string;
  anchor?: "right" | "left" | "top" | "bottom";
  /** Vertical leader in px: lifts the text above tall objects (towers, peaks) drawn at ground level. */
  stem?: number;
  /** Frame width: a left/right label that would leave the frame flips to the other side. */
  frameWidth?: number;
}> = ({ x, y, text, note, size, opacity, dot = true, color = theme.accent, anchor: wanted = "right", stem = 0, frameWidth }) => {
  const ink = useInk();
  const off = size * 0.55 + stem;
  const textW = Math.max(text.length * size, (note?.length ?? 0) * size * 0.62) + off;
  const margin = size;
  const anchor =
    frameWidth === undefined || wanted === "top" || wanted === "bottom"
      ? wanted
      : wanted === "left" && x - textW < margin
        ? "right"
        : wanted === "right" && x + textW > frameWidth - margin
          ? "left"
          : wanted;
  const pos: React.CSSProperties =
    anchor === "right"
      ? { left: x + off, top: y, transform: "translateY(-50%)" }
      : anchor === "left"
        ? { right: `calc(100% - ${x - off}px)`, top: y, transform: "translateY(-50%)", textAlign: "right" }
        : anchor === "top"
          ? { left: x, top: y - off, transform: "translate(-50%, -100%)", textAlign: "center" }
          : { left: x, top: y + size * 0.45, transform: "translateX(-50%)", textAlign: "center" };
  return (
    <>
      {stem > 0 ? (
        <div
          style={{
            position: "absolute",
            left: x - 1,
            top: y - stem * opacity,
            width: 2,
            height: stem * opacity,
            background: `linear-gradient(0deg, ${color}, ${ink.ink})`,
            opacity,
          }}
        />
      ) : null}
      {dot ? (
        <div
          style={{
            position: "absolute",
            left: x - size * 0.22,
            top: y - size * 0.22,
            width: size * 0.44,
            height: size * 0.44,
            borderRadius: "50%",
            background: color,
            boxShadow: `0 0 0 ${size * 0.09}px ${ink.ink}`,
            opacity,
            transform: `scale(${0.6 + 0.4 * opacity})`,
          }}
        />
      ) : null}
      <div
        style={{
          position: "absolute",
          ...pos,
          fontFamily: FONT,
          fontWeight: 700,
          fontSize: size,
          color: ink.ink,
          whiteSpace: "nowrap",
          opacity,
          textShadow: `0 0 ${size * 0.18}px ${ink.halo}, 0 0 ${size * 0.35}px ${ink.halo}`,
          lineHeight: 1.15,
        }}
      >
        {text}
        {note ? <div style={{ fontSize: size * 0.62, fontWeight: 400, color: ink.inkSoft }}>{note}</div> : null}
      </div>
    </>
  );
};

/** A visible, non-removable marker whenever the numbers are not real. */
export const SampleWatermark: React.FC<{ s: { u: number; margin: number; title: number; subtitle: number; labelSmall: number }; width: number; height: number }> = ({ s, width, height }) => {
  // Landscape: top-right corner. Portrait: under the subtitle (the title spans the width).
  const portrait = height > width;
  const badge: React.CSSProperties = portrait
    ? { left: s.margin, top: s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.7 }
    : { right: s.margin, top: s.margin * 0.9 };
  return (
  <>
    <div
      style={{
        position: "absolute",
        left: width / 2,
        top: height / 2,
        transform: "translate(-50%, -50%) rotate(-18deg)",
        fontFamily: FONT,
        fontWeight: 700,
        fontSize: 220 * s.u,
        color: alpha(theme.ink, 0.06),
        whiteSpace: "nowrap",
        pointerEvents: "none",
      }}
    >
      {T.sample}
    </div>
    <div
      style={{
        position: "absolute",
        ...badge,
        fontFamily: FONT,
        fontWeight: 700,
        fontSize: s.labelSmall,
        color: theme.light ? theme.ink : theme.bg,
        background: theme.highlight,
        padding: `${6 * s.u}px ${16 * s.u}px`,
        borderRadius: 6 * s.u,
      }}
    >
      {T.sampleBadge}
    </div>
  </>
  );
};
