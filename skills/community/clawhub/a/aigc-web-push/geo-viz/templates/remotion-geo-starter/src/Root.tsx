import React from "react";
import { Composition } from "remotion";
import config from "../scenes.config.json";
import { FPS } from "../scripts/lib/film.mjs";
import { SCENES } from "./scenes/registry";
import { FILM, Film, FilmShot } from "./film/Film";

/** Used by the render scripts to find out once whether this machine's GPU renderer gives WebGL2. */
const GlProbe: React.FC = () => {
  if (!document.createElement("canvas").getContext("webgl2")) throw new Error("WebGL2 is required");
  return null;
};

export const Root: React.FC = () => (
  <>
    <Composition id="GlProbe" component={GlProbe} durationInFrames={1} fps={FPS} width={16} height={16} />
    {config.formats.map((f) => (
      <Composition key={`Film-${f.id}`} id={`Film-${f.id}`} component={Film} durationInFrames={FILM.durationInFrames} fps={FPS} width={f.width} height={f.height} />
    ))}
    {config.formats.map((f) => (
      <Composition
        key={`FilmShot-${f.id}`}
        id={`FilmShot-${f.id}`}
        component={FilmShot}
        defaultProps={{ index: 0 }}
        calculateMetadata={({ props }) => ({ durationInFrames: FILM.shots[props.index]?.duration ?? 1 })}
        durationInFrames={1}
        fps={FPS}
        width={f.width}
        height={f.height}
      />
    ))}
    {SCENES.flatMap((scene) =>
      config.formats.map((f) => (
        <Composition
          key={`${scene.id}-${f.id}`}
          id={`${scene.id}-${f.id}`}
          component={scene.component}
          durationInFrames={Math.round(scene.seconds * FPS)}
          fps={FPS}
          width={f.width}
          height={f.height}
        />
      )),
    )}
  </>
);
