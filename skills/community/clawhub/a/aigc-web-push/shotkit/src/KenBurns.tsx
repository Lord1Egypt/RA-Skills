// Cinematic slow push/pull on a still image (licensed real photo or vetted AI image per design-video
// §3.2), with lightweight frameless micro-labels pinned to points of the picture. Movement stays small
// and continuous; labels fade in on their own beats with thin leader lines — no cards, no capsules.
import React from "react";
import { Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { textShadow, useScale } from "./shared";

type MicroLabel = {
  text: string;
  /** Anchor point on the image, fractions 0–1. */
  x: number;
  y: number;
  /** Frame the label appears at. */
  at: number;
  /** Short note under the main text. */
  note?: string;
  /** Leader line direction (default up-left). */
  lineTo?: "up" | "down" | "left" | "right";
};

export const KenBurns: React.FC<{
  /** Image path inside the project's public/ (passed through staticFile) or a full URL. */
  src: string;
  /** Push in or pull out; magnitude 1 = subtle (default), keep under ~1.6 to avoid seasickness. */
  direction?: "in" | "out" | "left" | "right";
  strength?: number;
  /** Total frames the shot lasts; motion is distributed across all of it. */
  durationInFrames: number;
  labels?: MicroLabel[];
  /** Darken the frame edges slightly for cinematic focus (default true). */
  vignette?: boolean;
}> = ({ src, direction = "in", strength = 1, durationInFrames, labels = [], vignette = true }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const scale = useScale();
  const t = interpolate(frame, [0, durationInFrames], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const zoomAmp = 0.1 * strength;
  const panAmp = 3.2 * strength; // percent of frame width
  let zoom: number;
  let panX = 0; // percent of frame width
  if (direction === "in") zoom = 1.04 + t * zoomAmp;
  else if (direction === "out") zoom = 1.04 + (1 - t) * zoomAmp;
  else if (direction === "left") { zoom = 1.1; panX = panAmp / 2 - t * panAmp; }
  else { zoom = 1.1; panX = -panAmp / 2 + t * panAmp; }
  const transform = `translateX(${panX}%) scale(${zoom})`;
  // Labels are pinned to points of the picture: the image transform is centered, so a frame-fraction
  // anchor (x, y) lands at center + (anchor - center) * zoom, plus the pan offset.
  const pinX = (x: number) => width / 2 + (x * width - width / 2) * zoom + (panX / 100) * width;
  const pinY = (y: number) => height / 2 + (y * height - height / 2) * zoom;

  const url = src.startsWith("http") ? src : staticFile(src);

  return (
    <div style={{ position: "absolute", inset: 0, overflow: "hidden", background: "#000" }}>
      <Img src={url} style={{ width: "100%", height: "100%", objectFit: "cover", transform }} />
      {vignette ? (
        <div style={{ position: "absolute", inset: 0, background: "radial-gradient(circle at 50% 46%, transparent 55%, rgba(0,0,0,0.42) 100%)" }} />
      ) : null}
      {labels.map((l, i) => {
        const a = interpolate(frame - l.at, [0, 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        if (a <= 0) return null;
        const px = pinX(l.x);
        const py = pinY(l.y);
        const len = 34 * scale;
        const dx = l.lineTo === "left" ? -len : l.lineTo === "right" ? len : 0;
        const dy = l.lineTo === "down" ? len : l.lineTo === "left" || l.lineTo === "right" ? 0 : -len;
        return (
          <div key={i} style={{ position: "absolute", left: px, top: py, opacity: a }}>
            <svg width={Math.abs(dx) || 4} height={Math.abs(dy) || 4} style={{ position: "absolute", overflow: "visible" }}>
              <line x1={0} y1={0} x2={dx} y2={dy} stroke="#fff" strokeOpacity={0.85} strokeWidth={1.6 * scale} />
              <circle cx={0} cy={0} r={4 * scale} fill="#fff" />
            </svg>
            <div
              style={{
                position: "absolute",
                left: dx + (l.lineTo === "right" ? 8 * scale : -8 * scale),
                top: dy - 8 * scale,
                transform: `translate(${l.lineTo === "left" ? "-100%" : "0"}, ${l.lineTo === "down" ? "10%" : "-60%"})`,
                fontSize: 30 * scale,
                fontWeight: 700,
                color: "#fff",
                textShadow,
                whiteSpace: "nowrap",
                lineHeight: 1.3,
              }}
            >
              {l.text}
              {l.note ? <div style={{ fontSize: 24 * scale, fontWeight: 500, opacity: 0.85 }}>{l.note}</div> : null}
            </div>
          </div>
        );
      })}
    </div>
  );
};
