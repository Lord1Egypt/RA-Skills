import React from "react";
import { AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { OnImagery, ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { theme, useScale } from "../theme";
import { T } from "../lib/i18n";

const ink = theme.imagery;

/**
 * Overlay for the Blender terrain plate (scripts/blender-render.mjs → public/geo/blender/flyover.mp4).
 * The plate is rendered offline; this scene only adds typography, grading bars and attribution.
 */
export const BlenderFlyover: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const s = useScale(width, height);
  const fo = config.flyover;
  const credit = useJson<{ text?: string }>("geo/flyover/credit.json");
  const attribution = sourceLine(credit?.text, fo.attribution);
  useFonts([fo.title, fo.subtitle, attribution, T.blender]);
  const fadeIn = ramp(frame, 0, 20);
  return (
    <OnImagery>
      <AbsoluteFill style={{ background: "#000" }}>
        <OffthreadVideo src={staticFile("geo/blender/flyover.mp4")} style={{ width, height, objectFit: "cover", opacity: fadeIn }} muted />
        <AbsoluteFill style={{ background: `linear-gradient(180deg, ${ink.halo} 0%, transparent 26%, transparent 82%, ${ink.halo} 100%)` }} />
        <Title title={fo.title} subtitle={fo.subtitle} frame={frame} s={s} />
        <SourceNote s={s} opacity={fadeIn} text={sourceLine(attribution, T.blender)} />
      </AbsoluteFill>
    </OnImagery>
  );
};
