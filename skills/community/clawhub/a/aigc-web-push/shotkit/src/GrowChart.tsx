// Bars or line growing over time. Data-driven: bars rise / the line draws itself left-to-right with
// soft easing, values land on top. Light axes only — the data is the subject, not the chrome.
import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { textShadow, useScale } from "./shared";

type Props = {
  data: { label: string; value: number }[];
  type?: "bars" | "line";
  unit?: string;
  color?: string;
  accentColor?: string;
  durationInFrames?: number;
  from?: number;
  /** Pixel box the chart lives in (before scale); defaults adapt to frame. */
  width?: number;
  height?: number;
  style?: React.CSSProperties;
};

export const GrowChart: React.FC<Props> = ({ data, type = "bars", unit = "", color = "#dfe7ef", accentColor = "#4cc9f0", durationInFrames = 50, from = 0, width = 880, height = 520, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scale = useScale();
  const w = width * scale;
  const h = height * scale;
  if (data.length === 0) return null;

  const values = data.map((d) => Number(d.value) || 0);
  const dataMin = Math.min(...values);
  const dataMax = Math.max(...values);
  const lo = Math.min(0, dataMin);
  const hi = Math.max(0, dataMax);
  const pad = Math.max(1e-6, (hi - lo) * 0.12);
  const minV = dataMin < 0 ? lo - pad : 0;
  const maxV = hi + pad;
  const range = Math.max(1e-6, maxV - minV);

  const t = (i: number) =>
    interpolate(frame - from, [i * (fps * 0.12), i * (fps * 0.12) + Math.max(1, durationInFrames * 0.6)], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });

  const padX = (type === "line" ? 64 : 20) * scale;
  const padB = 52 * scale;
  const padT = 44 * scale;
  const innerW = w - padX * 2;
  const innerH = h - padB - padT;
  const yOf = (value: number) => padT + innerH * (1 - (value - minV) / range);
  const zeroY = yOf(0);
  const xOf = (i: number) =>
    data.length === 1 ? padX + innerW / 2 : padX + (innerW * i) / (data.length - 1);

  if (type === "line") {
    const pts = data.map((d, i) => [xOf(i), yOf(Number(d.value) || 0)] as const);
    const grow = interpolate(frame - from, [0, durationInFrames], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
    const upto = grow * Math.max(0, pts.length - 1);
    const segs: string[] = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const local = Math.min(1, Math.max(0, upto - i));
      if (local <= 0) break;
      const [x1, y1] = pts[i];
      const [x2, y2] = pts[i + 1];
      segs.push(`${i === 0 ? `M ${x1} ${y1}` : ""} L ${x1 + (x2 - x1) * local} ${y1 + (y2 - y1) * local}`);
    }
    const headIdx = Math.min(pts.length - 1, Math.floor(upto));
    const frac = upto - headIdx;
    const [hx1, hy1] = pts[headIdx];
    const [hx2, hy2] = pts[Math.min(pts.length - 1, headIdx + 1)];
    const head: readonly [number, number] = [hx1 + (hx2 - hx1) * Math.min(1, frac), hy1 + (hy2 - hy1) * Math.min(1, frac)];
    return (
      <svg width={w} height={h} style={style} viewBox={`0 0 ${w} ${h}`}>
        <line x1={padX} y1={zeroY} x2={w - padX} y2={zeroY} stroke={color} strokeOpacity={0.3} strokeWidth={2 * scale} />
        {segs.length ? <path d={segs.join(" ")} fill="none" stroke={accentColor} strokeWidth={5 * scale} strokeLinecap="round" /> : null}
        {grow > 0.02 ? <circle cx={head[0]} cy={head[1]} r={7 * scale} fill={accentColor} style={{ filter: `drop-shadow(0 0 ${6 * scale}px ${accentColor})` }} /> : null}
        {pts.map(([x, y], i) => {
          const a = pts.length === 1
            ? interpolate(grow, [0.02, 0.2], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
            : interpolate(upto, [i, i + 0.4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          const valueY = values[i] >= 0 ? y - 14 * scale : y + 28 * scale;
          return (
            <g key={i} opacity={a}>
              <text x={x} y={valueY} fontSize={26 * scale} fill={color} textAnchor="middle" fontWeight={700} style={{ textShadow }}>
                {data[i].value.toLocaleString()}
                {unit}
              </text>
              <text x={x} y={padT + innerH + 34 * scale} fontSize={24 * scale} fill={color} fillOpacity={0.75} textAnchor="middle">
                {data[i].label}
              </text>
            </g>
          );
        })}
      </svg>
    );
  }

  const bw = (innerW / data.length) * 0.52;
  return (
    <svg width={w} height={h} style={style} viewBox={`0 0 ${w} ${h}`}>
      <line x1={padX} y1={zeroY} x2={w - padX} y2={zeroY} stroke={color} strokeOpacity={0.3} strokeWidth={2 * scale} />
      {data.map((d, i) => {
        const k = t(i);
        const value = Number(d.value) || 0;
        const bh = innerH * (Math.abs(value) / range) * k;
        const x = padX + (innerW * (i + 0.5)) / data.length - bw / 2;
        const y = value >= 0 ? zeroY - bh : zeroY;
        const labelY = value >= 0 ? y - 12 * scale : y + bh + 28 * scale;
        return (
          <g key={i}>
            <rect x={x} y={y} width={bw} height={Math.max(0, bh)} rx={6 * scale} fill={accentColor} opacity={0.92} />
            <text x={x + bw / 2} y={labelY} fontSize={26 * scale} fill={color} textAnchor="middle" fontWeight={700} opacity={k > 0.6 ? 1 : 0} style={{ textShadow }}>
              {d.value.toLocaleString()}
              {unit}
            </text>
            <text x={x + bw / 2} y={padT + innerH + 34 * scale} fontSize={24 * scale} fill={color} fillOpacity={0.75} textAnchor="middle">
              {d.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
};
