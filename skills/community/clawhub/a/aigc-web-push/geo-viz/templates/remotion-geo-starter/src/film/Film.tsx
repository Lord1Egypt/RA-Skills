import React, { CSSProperties } from "react";
import { AbsoluteFill, Easing, Html5Audio, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import film from "../../film.json";
import sceneList from "../scene-list.json";
import config from "../../scenes.config.json";
import { filmCreditFiles, filmCredits, filmTimeline, resolveScenes } from "../../scripts/lib/film.mjs";
import { T } from "../lib/i18n";
import { sceneComponent } from "../scenes/registry";
import { theme } from "../theme";
import { ShotContext } from "./shot";
import { TitleCard } from "./TitleCard";

const SCENES = resolveScenes(sceneList, config);
export const FILM = filmTimeline(film as never, SCENES);
type Shot = (typeof FILM.shots)[number];
/** Closing-card sources when "credits" is "end"; add Blue Marble only if a card uses visual "globe". */
const CREDIT_LINES = filmCredits(FILM, SCENES, config);
const usesGlobeCard = FILM.shots.some((s) => "card" in s.shot && s.shot.card && (s.shot.card.visual ?? "clean") === "globe");
const CREDITS =
  FILM.credits === "end"
    ? {
        lines:
          usesGlobeCard && !CREDIT_LINES.some((l) => /Blue Marble|地球影像|Earth imagery/i.test(l))
            ? [...CREDIT_LINES, T.earthImagery]
            : CREDIT_LINES,
        files: filmCreditFiles(FILM, SCENES),
      }
    : null;

const ease = Easing.inOut(Easing.cubic);
const clamp01 = (v: number) => Math.min(1, Math.max(0, v));

/** Style of a shot while it enters (`dir` = "in") or leaves ("out") through `type`, at eased progress p. */
const transitionStyle = (type: string, p: number, dir: "in" | "out", w: number, h: number): CSSProperties => {
  const q = dir === "in" ? 1 - p : p;
  switch (type) {
    case "fade":
      return dir === "in" ? { opacity: p } : {};
    case "dip":
      return { opacity: dir === "in" ? clamp01(p * 2 - 1) : 1 - clamp01(p * 2) };
    case "flash":
      return dir === "in" ? { opacity: p >= 0.5 ? 1 : 0 } : {};
    case "push-left":
      return { transform: `translateX(${dir === "in" ? q * w : -q * w}px)` };
    case "push-right":
      return { transform: `translateX(${dir === "in" ? -q * w : q * w}px)` };
    case "push-up":
      return { transform: `translateY(${dir === "in" ? q * h : -q * h}px)` };
    case "zoom-in":
      return dir === "in" ? { opacity: p, transform: `scale(${0.7 + 0.3 * p})` } : { opacity: 1 - p, transform: `scale(${1 + 0.6 * p})` };
    case "zoom-out":
      return dir === "in" ? { opacity: p, transform: `scale(${1.4 - 0.4 * p})` } : { opacity: 1 - p, transform: `scale(${1 - 0.3 * p})` };
    case "wipe": {
      if (dir === "out") return {};
      const x = p * 130;
      return { clipPath: `polygon(0 0, ${x}% 0, ${x - 30}% 100%, 0 100%)` };
    }
    case "iris":
      return dir === "in" ? { clipPath: `circle(${p * 72}% at 50% 50%)` } : {};
    default:
      return {};
  }
};

const ShotBody: React.FC<{ s: Shot }> = ({ s }) => {
  const { shot } = s;
  if ("card" in shot && shot.card) {
    return (
      <ShotContext.Provider value={{ credits: FILM.credits }}>
        <TitleCard {...shot.card} credits={s.index === FILM.shots.length - 1 ? CREDITS : null} />
      </ShotContext.Provider>
    );
  }
  const Scene = sceneComponent((shot as { scene: string }).scene);
  const { title, subtitle, titles } = shot as { title?: string; subtitle?: string; titles?: boolean };
  return (
    <ShotContext.Provider value={{ title, subtitle, titles, enter: s.transition.frames, credits: FILM.credits }}>
      <Scene />
    </ShotContext.Provider>
  );
};

/** One shot of film.json on its own, with its title overrides and no transitions (baked for HyperFrames). */
export const FilmShot: React.FC<{ index: number }> = ({ index }) => {
  const s = FILM.shots[index];
  if (!s) throw new Error(`film.json has no shot ${index} (0–${FILM.shots.length - 1})`);
  return (
    <AbsoluteFill style={{ background: theme.bg }}>
      <ShotBody s={s} />
    </AbsoluteFill>
  );
};

const filmVolume = (f: number) =>
  (FILM.audio?.volume ?? 1) *
  interpolate(f, [FILM.durationInFrames - FILM.audioFadeOut, FILM.durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

/** All shots of film.json in one composition: each scene keeps its own timing; transitions overlap neighbours. */
export const Film: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const progress = (s: Shot | undefined) => (s && s.transition.frames ? ease(clamp01((frame - s.from) / s.transition.frames)) : null);

  let flash = 0;
  const layers = FILM.shots.map((s, i) => {
    const next = FILM.shots[i + 1];
    const pin = progress(s);
    const pout = progress(next);
    const style: CSSProperties = {
      ...(pin !== null && pin < 1 ? transitionStyle(s.transition.type, pin, "in", width, height) : {}),
      ...(pout !== null && pout > 0 ? transitionStyle(next.transition.type, pout, "out", width, height) : {}),
    };
    if (s.transition.type === "flash" && pin !== null && pin > 0 && pin < 1) flash = Math.max(flash, 1 - Math.abs(pin * 2 - 1));
    return (
      <Sequence key={i} from={s.from} durationInFrames={s.duration} style={style} name={"card" in s.shot ? "card" : (s.shot as { scene: string }).scene}>
        <ShotBody s={s} />
      </Sequence>
    );
  });

  const fade =
    FILM.fadeOut > 1
      ? interpolate(frame, [FILM.durationInFrames - FILM.fadeOut, FILM.durationInFrames - 1], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
      : 0;
  return (
    <AbsoluteFill style={{ background: theme.bg, overflow: "hidden" }}>
      {layers}
      {FILM.audio ? <Html5Audio src={staticFile(FILM.audio.file)} volume={filmVolume} /> : null}
      {flash > 0 ? <AbsoluteFill style={{ background: "#fff", opacity: flash ** 1.5 }} /> : null}
      {fade > 0 ? <AbsoluteFill style={{ background: "#000", opacity: fade }} /> : null}
    </AbsoluteFill>
  );
};
