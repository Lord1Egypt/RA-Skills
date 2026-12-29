// Opening hook / big-type elastic entrance. Springs in within the first second so the opening never
// starts static; optional kicker line above and one accent-colored keyword inside the title.
import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { fitFontSize, textShadow, useScale } from "./shared";

export const ElasticTitle: React.FC<{
  title: string;
  /** Optional small line above the title (context, location, question). */
  kicker?: string;
  /** Substring of `title` rendered in the accent color (first occurrence). */
  accent?: string;
  accentColor?: string;
  color?: string;
  /** Frame the entrance starts at (default 0). */
  from?: number;
  align?: "left" | "center";
  style?: React.CSSProperties;
}> = ({ title, kicker, accent, accentColor = "#ffd166", color = "#fff", from = 0, align = "left", style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scale = useScale();
  const enter = spring({ frame: frame - from, fps, config: { damping: 12, stiffness: 120, mass: 0.8 } });
  const kickerEnter = spring({ frame: frame - from - Math.round(fps * 0.15), fps, config: { damping: 14, stiffness: 140 } });
  const size = fitFontSize(title, 88, 8) * scale;

  const body = accent && title.includes(accent) ? (
    <>
      {title.split(accent)[0]}
      <span style={{ color: accentColor }}>{accent}</span>
      {title.slice(title.indexOf(accent) + accent.length)}
    </>
  ) : (
    title
  );

  return (
    <div style={{ textAlign: align, opacity: enter > 0 ? 1 : 0, ...style }}>
      {kicker ? (
        <div
          style={{
            fontSize: 34 * scale,
            color: accentColor,
            letterSpacing: "0.12em",
            fontWeight: 600,
            marginBottom: 14 * scale,
            opacity: kickerEnter,
            transform: `translateY(${(1 - kickerEnter) * 24 * scale}px)`,
            textShadow,
          }}
        >
          {kicker}
        </div>
      ) : null}
      <div
        style={{
          fontSize: size,
          lineHeight: 1.16,
          fontWeight: 800,
          color,
          textShadow,
          opacity: enter,
          transform: `translateY(${(1 - enter) * 60 * scale}px) scale(${0.82 + enter * 0.18})`,
          transformOrigin: align === "center" ? "center bottom" : "left bottom",
        }}
      >
        {body}
      </div>
    </div>
  );
};
