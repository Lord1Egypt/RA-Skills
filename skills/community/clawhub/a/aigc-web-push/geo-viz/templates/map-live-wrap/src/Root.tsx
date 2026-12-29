import React from "react";
import { Composition } from "remotion";
import { Wrap } from "./Wrap";
import type { WrapConfig } from "./wrapTypes";
import runtime from "./wrap.runtime.json";

const cfg = runtime as WrapConfig;

function compositionFrames(c: WrapConfig): number {
  const title = c.title?.seconds ?? 0;
  const end = c.endCard?.seconds ?? 0;
  return Math.max(1, Math.round((title + c.videoDurationSec + end) * (c.fps || 30)));
}

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Wrap"
      component={Wrap}
      durationInFrames={compositionFrames(cfg)}
      fps={cfg.fps || 30}
      width={cfg.width || 1920}
      height={cfg.height || 1080}
      defaultProps={{ config: cfg }}
    />
  );
};
