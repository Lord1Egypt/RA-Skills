// Animated number roll: counts from 0 (or `start`) to `value` with a soft ease-out, optional unit,
// label and decimals. The workhorse for KPI beats — pair with a real subject, never as the whole shot.
import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import { fitFontSize, textShadow, useScale } from "./shared";

export const CountUp: React.FC<{
  value: number;
  start?: number;
  unit?: string;
  label?: string;
  decimals?: number;
  /** Frames the count runs over (default 45). */
  durationInFrames?: number;
  from?: number;
  accentColor?: string;
  color?: string;
  style?: React.CSSProperties;
}> = ({ value, start = 0, unit = "", label, decimals = 0, durationInFrames = 45, from = 0, accentColor = "#ffd166", color = "#fff", style }) => {
  const frame = useCurrentFrame();
  const scale = useScale();
  const t = interpolate(frame - from, [0, durationInFrames], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const shown = start + (value - start) * t;
  const text = shown.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  const appear = interpolate(frame - from, [0, 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <div style={{ opacity: appear, textShadow, ...style }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: 10 * scale }}>
        <span style={{ fontSize: fitFontSize(text, 96, 7) * scale, fontWeight: 800, color: accentColor, fontVariantNumeric: "tabular-nums" }}>{text}</span>
        {unit ? <span style={{ fontSize: 36 * scale, fontWeight: 600, color }}>{unit}</span> : null}
      </div>
      {label ? <div style={{ fontSize: 30 * scale, color, opacity: 0.85, marginTop: 8 * scale, fontWeight: 500 }}>{label}</div> : null}
    </div>
  );
};
