// Narration caption line with built-in safe area and small-screen readability floors (design-video
// §3.4): no solid backing box, soft shadow, sized 44–54 px at the 1080-short-side reference, kept clear
// of platform UI at the bottom. Feed it the current sentence from your alignment timeline.
import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { clamp, textShadow, useSafeArea, useScale } from "./shared";

export const Caption: React.FC<{
  text: string;
  /** Frame this line appears and disappears at (from your word-level alignment). */
  from: number;
  to: number;
  /** Vertical position as a fraction of frame height (default 0.86, inside safe area). */
  y?: number;
  color?: string;
  /** Emphasized substring rendered in the accent color. */
  accent?: string;
  accentColor?: string;
}> = ({ text, from, to, y = 0.86, color = "#fff", accent, accentColor = "#ffd166" }) => {
  const frame = useCurrentFrame();
  const scale = useScale();
  const safe = useSafeArea();
  const span = to - from;
  if (span <= 0) return null;
  const fadeIn = Math.min(5, span / 3);
  const fadeOut = Math.min(4, span / 3);
  const opacity = interpolate(frame, [from, from + fadeIn, to - fadeOut, to], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  if (opacity <= 0) return null;

  // 44–54 px reference, shortened lines may go bigger, long lines shrink but never below 40 px.
  const len = [...text].length;
  const px = clamp(len <= 14 ? 54 : len <= 22 ? 48 : 44, 40, 54) * scale;

  const body = accent && text.includes(accent) ? (
    <>
      {text.split(accent)[0]}
      <span style={{ color: accentColor }}>{accent}</span>
      {text.slice(text.indexOf(accent) + accent.length)}
    </>
  ) : (
    text
  );

  return (
    <div
      style={{
        position: "absolute",
        left: safe.x,
        right: safe.x,
        top: `${y * 100}%`,
        transform: "translateY(-50%)",
        textAlign: "center",
        fontSize: px,
        fontWeight: 700,
        lineHeight: 1.35,
        color,
        textShadow,
        opacity,
        letterSpacing: "0.01em",
      }}
    >
      {body}
    </div>
  );
};
