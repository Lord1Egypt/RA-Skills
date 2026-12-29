// Before/after or two-item comparison: a divider sweeps across revealing the "after" layer over the
// "before" layer (wipe), or two labelled panels side by side. Frame-driven, no interactive chrome.
import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { textShadow, useScale } from "./shared";

export const CompareSplit: React.FC<{
  before: React.ReactNode;
  after: React.ReactNode;
  beforeLabel?: string;
  afterLabel?: string;
  /** "wipe" slides a divider over one canvas; "panels" shows two side-by-side (or stacked in portrait). */
  mode?: "wipe" | "panels";
  durationInFrames?: number;
  from?: number;
  accentColor?: string;
  style?: React.CSSProperties;
}> = ({ before, after, beforeLabel = "之前", afterLabel = "之后", mode = "wipe", durationInFrames = 40, from = 0, accentColor = "#ffd166", style }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const scale = useScale();
  const portrait = height > width;
  const t = interpolate(frame - from, [0, durationInFrames], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });

  const label = (text: string, pos: React.CSSProperties) => (
    <div style={{ position: "absolute", fontSize: 28 * scale, fontWeight: 700, color: "#fff", textShadow, letterSpacing: "0.06em", ...pos }}>{text}</div>
  );

  if (mode === "panels") {
    return (
      <div style={{ display: "flex", flexDirection: portrait ? "column" : "row", width: "100%", height: "100%", gap: 6 * scale, ...style }}>
        {[
          [before, beforeLabel],
          [after, afterLabel],
        ].map(([node, lab], i) => {
          const enter = interpolate(frame - from, [i * 8, i * 8 + 16], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return (
            <div key={i} style={{ position: "relative", flex: 1, overflow: "hidden", opacity: enter, transform: `translateY(${(1 - enter) * 30 * scale}px)` }}>
              {node as React.ReactNode}
              {label(lab as string, { top: 16 * scale, left: 18 * scale, color: i === 1 ? accentColor : "#fff" })}
            </div>
          );
        })}
      </div>
    );
  }

  const pct = t * 100;
  return (
    <div style={{ position: "relative", width: "100%", height: "100%", overflow: "hidden", ...style }}>
      <div style={{ position: "absolute", inset: 0 }}>{before}</div>
      {label(beforeLabel, { top: 16 * scale, right: 18 * scale, left: "auto" })}
      <div style={{ position: "absolute", inset: 0, clipPath: `inset(0 ${(100 - pct).toFixed(3)}% 0 0)` }}>
        {after}
        {label(afterLabel, { top: 16 * scale, left: 18 * scale, color: accentColor })}
      </div>
      {t > 0.01 && t < 0.99 ? (
        <div style={{ position: "absolute", top: 0, bottom: 0, left: `calc(${pct.toFixed(3)}% - ${2 * scale}px)`, width: 4 * scale, background: accentColor, boxShadow: `0 0 ${14 * scale}px ${accentColor}` }} />
      ) : null}
    </div>
  );
};
