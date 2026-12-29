// Spotlight a region of an image or UI and magnify it in a circular callout: the backdrop dims, the
// region stays lit, and a scaled-up inset springs in with a connector. The standard move for product
// demos and tutorials. Wrap your scene content as children and give the focus point in fractions.
import React, { useId } from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { textShadow, useScale } from "./shared";

export const SpotlightZoom: React.FC<{
  children: React.ReactNode;
  /** Focus point as fractions of the frame, 0–1. */
  x: number;
  y: number;
  /** Spotlight radius as a fraction of the short side (default 0.16). */
  radius?: number;
  /** Magnification inside the callout (default 2). */
  zoom?: number;
  /** Where the magnified callout sits, fractions of the frame. */
  calloutX?: number;
  calloutY?: number;
  from?: number;
  label?: string;
  accentColor?: string;
}> = ({ children, x, y, radius = 0.16, zoom = 2, calloutX = 0.72, calloutY = 0.3, from = 0, label, accentColor = "#ffd166" }) => {
  const frame = useCurrentFrame();
  const maskId = useId();
  const { width, height, fps } = useVideoConfig();
  const scale = useScale();
  const short = Math.min(width, height);
  const r = radius * short;
  const cr = r * 1.35; // callout radius
  const enter = spring({ frame: frame - from, fps, config: { damping: 14, stiffness: 110, mass: 0.9 } });
  if (enter <= 0) return <>{children}</>;

  const cx = x * width;
  const cy = y * height;
  const kx = calloutX * width;
  const ky = calloutY * height;

  return (
    <div style={{ position: "relative", width, height }}>
      {children}
      {/* dim everything except the focus circle */}
      <svg width={width} height={height} style={{ position: "absolute", inset: 0, opacity: enter }}>
        <defs>
          <mask id={maskId}>
            <rect width={width} height={height} fill="white" />
            <circle cx={cx} cy={cy} r={r} fill="black" />
          </mask>
        </defs>
        <rect width={width} height={height} fill="rgba(6,10,16,0.62)" mask={`url(#${maskId})`} />
        <circle cx={cx} cy={cy} r={r} fill="none" stroke={accentColor} strokeWidth={2.5 * scale} strokeDasharray={`${8 * scale} ${6 * scale}`} />
        <line x1={cx} y1={cy} x2={kx} y2={ky} stroke={accentColor} strokeWidth={2 * scale} strokeOpacity={0.7} />
      </svg>
      {/* magnified callout: the same content re-rendered, scaled around the focus point, clipped to a circle */}
      <div
        style={{
          position: "absolute",
          left: kx - cr,
          top: ky - cr,
          width: cr * 2,
          height: cr * 2,
          borderRadius: "50%",
          overflow: "hidden",
          border: `${3 * scale}px solid ${accentColor}`,
          boxShadow: `0 8px 40px rgba(0,0,0,0.5), 0 0 ${18 * scale}px ${accentColor}44`,
          opacity: enter,
          transform: `scale(${0.7 + enter * 0.3})`,
          transformOrigin: "center",
          background: "#000",
        }}
      >
        <div
          style={{
            position: "absolute",
            width,
            height,
            left: cr - cx * zoom,
            top: cr - cy * zoom,
            transform: `scale(${zoom})`,
            transformOrigin: "0 0",
          }}
        >
          {children}
        </div>
      </div>
      {label ? (
        <div
          style={{
            position: "absolute",
            left: kx - cr,
            top: ky + cr + 12 * scale,
            width: cr * 2,
            textAlign: "center",
            fontSize: 28 * scale,
            fontWeight: 700,
            color: "#fff",
            textShadow,
            opacity: enter,
          }}
        >
          {label}
        </div>
      ) : null}
    </div>
  );
};
