import React from "react";
import {
  AbsoluteFill,
  Audio,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import type { Grade, WrapConfig } from "./wrapTypes";

const cardStyle: React.CSSProperties = {
  justifyContent: "center",
  alignItems: "center",
  background: "linear-gradient(160deg, #0b1220 0%, #15233a 100%)",
  color: "#fff",
  // 缺系统中文字体时用 Noto CJK，避免片头字幕豆腐块
  fontFamily:
    '"Noto Sans CJK SC", "WenQuanYi Micro Hei", "Noto Sans SC", "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif',
};

const TitleCard: React.FC<{ text: string; subtitle?: string }> = ({
  text,
  subtitle,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const op = interpolate(frame, [0, 8, Math.max(9, fps * 2.5)], [0, 1, 1], {
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill style={{ ...cardStyle, opacity: op }}>
      <div style={{ fontSize: 64, fontWeight: 700, letterSpacing: "0.04em" }}>
        {text}
      </div>
      {subtitle ? (
        <div style={{ marginTop: 18, fontSize: 28, opacity: 0.85 }}>{subtitle}</div>
      ) : null}
    </AbsoluteFill>
  );
};

const EndCard: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const op = interpolate(frame, [0, 10], [0, 1], { extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ ...cardStyle, opacity: op }}>
      <div style={{ fontSize: 52, fontWeight: 650 }}>{text}</div>
    </AbsoluteFill>
  );
};

const CaptionsLayer: React.FC<{
  captions: NonNullable<WrapConfig["captions"]>;
  fps: number;
}> = ({ captions, fps }) => {
  const frame = useCurrentFrame();
  const t = frame / fps;
  const cur = captions.find((c) => t >= c.startSec && t < c.endSec);
  if (!cur) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: "50%",
        bottom: 72,
        transform: "translateX(-50%)",
        maxWidth: "78%",
        padding: "12px 22px",
        borderRadius: 10,
        background: "rgba(0,0,0,0.55)",
        color: "#fff",
        fontSize: 34,
        fontWeight: 600,
        textAlign: "center",
        lineHeight: 1.35,
        fontFamily:
          '"Noto Sans CJK SC", "WenQuanYi Micro Hei", "Noto Sans SC", "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif',
      }}
    >
      {cur.text}
    </div>
  );
};

const MarkersLayer: React.FC<{
  markers: NonNullable<WrapConfig["markers"]>;
  fps: number;
}> = ({ markers, fps }) => {
  const frame = useCurrentFrame();
  const { fps: vfps } = useVideoConfig();
  const t = frame / fps;
  const cur = markers.find((m) => {
    const hold = m.holdSec ?? 2.5;
    return t >= m.atSec && t < m.atSec + hold;
  });
  if (!cur) return null;
  const local = frame - Math.round(cur.atSec * fps);
  const pop = spring({
    frame: local,
    fps: vfps,
    config: { damping: 16, stiffness: 120 },
  });
  return (
    <div
      style={{
        position: "absolute",
        left: 48,
        top: 48,
        transform: `scale(${0.92 + pop * 0.08})`,
        opacity: Math.min(1, pop),
        padding: "14px 20px",
        borderRadius: 12,
        background: "rgba(12, 28, 48, 0.82)",
        border: "1px solid rgba(124, 255, 178, 0.45)",
        color: "#eafff4",
        fontSize: 30,
        fontWeight: 650,
        fontFamily:
          '"Noto Sans CJK SC", "WenQuanYi Micro Hei", "Noto Sans SC", "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif',
        boxShadow: "0 8px 28px rgba(0,0,0,0.35)",
      }}
    >
      {cur.text}
    </div>
  );
};

function mediaExt(p: string, fallback: string): string {
  const m = /\.[a-z0-9]+$/i.exec(p);
  return m ? m[0].toLowerCase() : fallback;
}

function skinAt(timeline: WrapConfig["skinTimeline"], tSec: number): string | undefined {
  if (!timeline?.length) return undefined;
  if (tSec <= timeline[0].t) return timeline[0].skin;
  const last = timeline[timeline.length - 1];
  if (tSec >= last.t) return last.skin;
  let i = 0;
  while (i < timeline.length - 1 && timeline[i + 1].t <= tSec) i++;
  const a = timeline[i];
  const b = timeline[Math.min(i + 1, timeline.length - 1)];
  const span = Math.max(1e-6, b.t - a.t);
  const u = Math.max(0, Math.min(1, (tSec - a.t) / span));
  return (u < 0.5 ? a.skin : b.skin || a.skin) || undefined;
}

function gradeAt(config: WrapConfig, tSec: number): Grade | undefined {
  const grade = config.grade;
  if (!grade) return undefined;
  if (Array.isArray(grade)) {
    return grade.find((g) => tSec >= g.startSec && tSec < g.endSec);
  }
  if (grade.applyToSkins?.length) {
    const skin = skinAt(config.skinTimeline, tSec);
    return skin && (grade.applyToSkins as string[]).includes(skin) ? grade : undefined;
  }
  return grade;
}

function gradeFilter(grade?: Grade): string | undefined {
  if (!grade) return undefined;
  const parts: string[] = [];
  if (grade.saturate != null) parts.push(`saturate(${grade.saturate})`);
  if (grade.brightness != null) parts.push(`brightness(${grade.brightness})`);
  if (grade.contrast != null) parts.push(`contrast(${grade.contrast})`);
  if (grade.hueRotateDeg != null) parts.push(`hue-rotate(${grade.hueRotateDeg}deg)`);
  return parts.length ? parts.join(" ") : undefined;
}

const MapSegment: React.FC<{ config: WrapConfig }> = ({ config }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const grade = gradeAt(config, frame / fps);
  const tint = grade?.tintColor && grade?.tintOpacity != null && grade.tintOpacity > 0;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill style={{ filter: gradeFilter(grade) }}>
        <OffthreadVideo src={staticFile("map-live.mp4")} style={{ width: "100%", height: "100%" }} />
      </AbsoluteFill>
      {tint ? (
        <AbsoluteFill
          style={{
            background: grade?.tintColor,
            opacity: grade?.tintOpacity,
            mixBlendMode: grade?.tintBlendMode ?? "normal",
          }}
        />
      ) : null}
      <CaptionsLayer captions={config.captions || []} fps={fps} />
      <MarkersLayer markers={config.markers || []} fps={fps} />
      {config.narration ? (
        <Audio src={staticFile("narration" + mediaExt(config.narration, ".mp3"))} />
      ) : null}
      {config.music ? (
        <Audio
          src={staticFile("music" + mediaExt(config.music, ".mp3"))}
          volume={config.musicVolume ?? 0.18}
        />
      ) : null}
    </AbsoluteFill>
  );
};

export const Wrap: React.FC<{ config: WrapConfig }> = ({ config }) => {
  const { fps } = useVideoConfig();
  const titleSec = config.title?.seconds ?? 0;
  const endSec = config.endCard?.seconds ?? 0;
  const titleFrames = Math.round(titleSec * fps);
  const mapFrames = Math.round(config.videoDurationSec * fps);
  const endFrames = Math.round(endSec * fps);

  return (
    <AbsoluteFill>
      {titleFrames > 0 && config.title ? (
        <Sequence durationInFrames={titleFrames} name="title">
          <TitleCard text={config.title.text} subtitle={config.title.subtitle} />
        </Sequence>
      ) : null}
      <Sequence from={titleFrames} durationInFrames={mapFrames} name="map">
        <MapSegment config={config} />
      </Sequence>
      {endFrames > 0 && config.endCard ? (
        <Sequence from={titleFrames + mapFrames} durationInFrames={endFrames} name="end">
          <EndCard text={config.endCard.text} />
        </Sequence>
      ) : null}
    </AbsoluteFill>
  );
};
