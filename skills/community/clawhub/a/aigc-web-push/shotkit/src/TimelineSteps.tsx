// Timeline / process nodes lighting up one after another along a growing spine. Vertical in portrait,
// horizontal in landscape. Each node activates on its own beat — use `interval` frames between nodes.
import React from "react";
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { textShadow, usePortrait, useScale } from "./shared";

export const TimelineSteps: React.FC<{
  steps: { title: string; note?: string }[];
  /** Frames between one node activating and the next (default 18). */
  interval?: number;
  from?: number;
  accentColor?: string;
  color?: string;
  style?: React.CSSProperties;
}> = ({ steps, interval = 18, from = 0, accentColor = "#4cc9f0", color = "#eaf0f6", style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scale = useScale();
  const portrait = usePortrait();
  const n = steps.length;
  if (n === 0) return null;
  const start = (i: number) => from + i * interval;
  const spineGrow = interpolate(frame - from, [0, Math.max(1, interval * (n - 1) + 10)], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.quad) });

  const nodeSize = 22 * scale;
  const items = steps.map((s, i) => {
    const enter = spring({ frame: frame - start(i), fps, config: { damping: 13, stiffness: 160 } });
    return (
      <div
        key={i}
        style={{
          display: "flex",
          flexDirection: portrait ? "row" : "column",
          alignItems: portrait ? "center" : "flex-start",
          gap: 12 * scale,
          flex: 1,
          opacity: enter,
          transform: `translateY(${(1 - enter) * 20 * scale}px)`,
        }}
      >
        <div
          style={{
            width: nodeSize,
            height: nodeSize,
            borderRadius: "50%",
            flexShrink: 0,
            background: enter > 0.5 ? accentColor : "rgba(255,255,255,0.25)",
            boxShadow: enter > 0.5 ? `0 0 ${16 * scale}px ${accentColor}` : "none",
            border: `${2 * scale}px solid rgba(255,255,255,0.65)`,
          }}
        />
        <div style={{ paddingTop: portrait ? 0 : 10 * scale }}>
          <div style={{ fontSize: 32 * scale, fontWeight: 700, color, textShadow, lineHeight: 1.25 }}>{s.title}</div>
          {s.note ? <div style={{ fontSize: 25 * scale, color, opacity: 0.78, marginTop: 5 * scale, textShadow, lineHeight: 1.35 }}>{s.note}</div> : null}
        </div>
      </div>
    );
  });

  return (
    <div style={{ position: "relative", width: "100%", ...style }}>
      {/* spine */}
      <div
        style={{
          position: "absolute",
          background: `linear-gradient(${portrait ? "180deg" : "90deg"}, ${accentColor}, ${accentColor}88)`,
          ...(portrait
            ? { left: nodeSize / 2 - 1.5 * scale, top: nodeSize / 2, width: 3 * scale, height: `calc(${(spineGrow * 100).toFixed(2)}% - ${nodeSize / 2}px)` }
            : { top: nodeSize / 2 - 1.5 * scale, left: nodeSize / 2, height: 3 * scale, width: `calc(${(spineGrow * 100).toFixed(2)}% - ${nodeSize}px)` }),
          opacity: 0.9,
        }}
      />
      <div style={{ position: "relative", display: "flex", flexDirection: portrait ? "column" : "row", gap: portrait ? 26 * scale : 8 * scale }}>{items}</div>
    </div>
  );
};
