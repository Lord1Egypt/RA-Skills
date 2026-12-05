import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { MapLabel, OnImagery, ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

const ink = theme.imagery;

type SatMeta = {
  bbox: [number, number, number, number];
  size: number;
  frames: { label: string; file: string; date: string; platform: string; kind: string; resolutionM: number }[];
  labels: { name: string; note?: string; coord: [number, number]; anchor?: "right" | "left" | "top" | "bottom" }[];
};

const R = 6378137;
const merc = ([lng, lat]: [number, number]) => [(lng * Math.PI * R) / 180, R * Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360))];
const PLATFORM: Record<string, string> = {
  "landsat-4": "Landsat 4", "landsat-5": "Landsat 5", "landsat-7": "Landsat 7", "landsat-8": "Landsat 8", "landsat-9": "Landsat 9",
  "sentinel-2a": "Sentinel-2A", "sentinel-2b": "Sentinel-2B", "sentinel-2c": "Sentinel-2C",
};

/** Nice scale-bar length (1/2/5 × 10^n m) close to `target` metres. */
const niceMetres = (target: number) => {
  const p = 10 ** Math.floor(Math.log10(target));
  return [1, 2, 5, 10].map((k) => k * p).reduce((a, b) => (Math.abs(b - target) < Math.abs(a - target) ? b : a));
};

export const SatelliteCompare: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.satellite;
  const meta = useJson<SatMeta>("geo/sat/meta.json");
  const credit = useJson<{ text: string }>("geo/sat/credit.json");
  useFonts([c.title, c.subtitle, ...c.labels.flatMap((l) => [l.name, (l as { note?: string }).note ?? ""]), ...(meta?.frames.map((f) => f.label) ?? []), credit?.text ?? "", T.imagery(""), T.km("0123456789"), T.m("0123456789")]);
  if (!meta || !credit) return <AbsoluteFill style={{ background: theme.bg }} />;

  const n = meta.frames.length;
  // Hold the first date, then one wipe per later date, then hold the last.
  const intro = 45, outro = 50;
  const seg = (durationInFrames - intro - outro) / Math.max(1, n - 1);
  const wipeLen = Math.min(75, seg * 0.7);
  const wipes = meta.frames.slice(1).map((_, i) => ramp(frame, intro + i * seg, intro + i * seg + wipeLen));
  const done = wipes.filter((p) => p >= 1).length;
  const active = wipes.findIndex((p) => p > 0 && p < 1);
  const shown = active === -1 ? done : active;

  // Square image covering the frame, pushed in around the focus point.
  const B = Math.max(width, height);
  const k = 1 + (c.pushIn - 1) * ramp(frame, 0, durationInFrames, (t) => t);
  const [mx0, my0] = merc([meta.bbox[0], meta.bbox[1]]);
  const [mx1, my1] = merc([meta.bbox[2], meta.bbox[3]]);
  const toImg = (lngLat: [number, number]) => {
    const [x, y] = merc(lngLat);
    return [(x - mx0) / (mx1 - mx0), (my1 - y) / (my1 - my0)];
  };
  const focus = toImg(((c as { focus?: [number, number] }).focus ?? c.center) as [number, number]);
  const ox = width / 2 - B / 2, oy = height / 2 - B / 2;
  const fs = [ox + focus[0] * B, oy + focus[1] * B];
  const toScreen = ([u, v]: number[]) => [fs[0] + (ox + u * B - fs[0]) * k, fs[1] + (oy + v * B - fs[1]) * k];
  const [left, top] = toScreen([0, 0]);
  const imgStyle: React.CSSProperties = { position: "absolute", left, top, width: B * k, height: B * k };

  const layer = (i: number, clip?: string) => (
    <Img key={i} src={staticFile(`geo/sat/${meta.frames[i].file}`)} style={{ ...imgStyle, clipPath: clip }} />
  );

  // Divider: right → left, earlier date on the left, later date on the right.
  const p = active === -1 ? 0 : wipes[active];
  const divX = width * (1 - p);
  const tlTop = s.margin * 0.8 + s.title * 1.45 + s.subtitle * 1.8 + 44 * s.u;
  const badgeFont = s.label * 1.15;
  // Badges sit in a band above the source note; map labels keep out of it.
  const badgeTop = height - s.margin * 0.6 - s.note * (height > width ? 6.4 : 5.2) - badgeFont * 2;
  // Badges ride beside the divider and fade out where there is no room for them.
  const badge = (text: string, x: number, align: "left" | "right", o0: number) => {
    const w = text.length * badgeFont * 0.62 + 32 * s.u;
    const gap = 18 * s.u;
    const bx = align === "left" ? x - gap - w : x + gap;
    const room = align === "left" ? bx - s.margin * 0.5 : width - s.margin * 0.5 - (bx + w);
    const o = o0 * Math.min(1, Math.max(0, room / (60 * s.u)));
    return (
    <div
      style={{
        position: "absolute", top: badgeTop, left: bx, width: w, textAlign: "center", boxSizing: "border-box",
        fontFamily: FONT, fontWeight: 700, fontSize: badgeFont, color: ink.ink, padding: `${6 * s.u}px ${16 * s.u}px`,
        background: ink.halo, borderRadius: 8 * s.u, opacity: o,
      }}
    >
      {text}
    </div>
    );
  };

  const labelIn = ramp(frame, 30, 55);
  const mPerPx = ((c.sizeKm * 1000) / B) / k;
  const barM = niceMetres(width * 0.16 * mPerPx);
  const barPx = barM / mPerPx;
  const used = meta.frames.map((f) => T.dated(PLATFORM[f.platform] ?? f.platform, f.date)).join(T.list);
  const tlW = Math.min(width - s.margin * 2 - 20 * s.u, 220 * s.u * (n - 1));
  // Labels keep out of the title + timeline block (top left), the top edge and the badge band.
  const headRight = s.margin + Math.max(c.title.length * s.title, c.subtitle.length * s.subtitle * 1.05, tlW + 20 * s.u) + 20 * s.u;
  const free = (x: number, y: number) =>
    x > s.margin && x < width - s.margin && y < badgeTop - 30 * s.u && y > (x < headRight ? tlTop + 90 * s.u : s.margin * 1.4);

  return (
    <OnImagery>
      <AbsoluteFill style={{ background: theme.bg, overflow: "hidden" }}>
        {layer(shown)}
        {active !== -1 ? layer(active + 1, `inset(0 0 0 ${(1 - p) * 100}%)`) : null}
        <AbsoluteFill style={{ background: `linear-gradient(180deg, ${ink.halo} 0%, transparent 26%, transparent 70%, ${ink.halo} 100%)` }} />

        {meta.labels.map((l) => {
          const [x, y] = toScreen(toImg(l.coord));
          if (!free(x, y)) return null;
          return <MapLabel key={l.name} x={x} y={y} text={l.name} note={l.note} size={s.label} opacity={labelIn} frameWidth={width} color={ink.ink} anchor={l.anchor} />;
        })}

        {active !== -1 ? (
          <>
            <div style={{ position: "absolute", left: divX - 2 * s.u, top: 0, width: 4 * s.u, height, background: ink.ink, boxShadow: `0 0 ${14 * s.u}px ${ink.halo}` }} />
            {badge(meta.frames[active].label, divX, "left", ramp(p, 0, 0.08, (t) => t))}
            {badge(meta.frames[active + 1].label, divX, "right", ramp(p, 0, 0.08, (t) => t))}
          </>
        ) : null}

        {/* Timeline of dates: the current one lit. */}
        <div style={{ position: "absolute", left: s.margin + 10 * s.u, top: tlTop, width: tlW, height: 4 * s.u, background: ink.inkFaint, opacity: ramp(frame, 10, 30) }}>
          <div style={{ height: "100%", width: `${((done + (active === -1 ? 0 : p)) / Math.max(1, n - 1)) * 100}%`, background: theme.accent }} />
          {meta.frames.map((f, i) => {
            const lit = i <= done || (active !== -1 && i === active + 1 && p > 0.5);
            return (
              <div key={f.label} style={{ position: "absolute", left: `${(i / Math.max(1, n - 1)) * 100}%`, top: 0, transform: "translate(-50%, -50%)", textAlign: "center" }}>
                <div style={{ width: 18 * s.u, height: 18 * s.u, margin: "0 auto", borderRadius: "50%", background: lit ? theme.accent : theme.bg, border: `${3 * s.u}px solid ${lit ? theme.accent : ink.inkSoft}`, marginTop: 2 * s.u }} />
                <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: s.labelSmall, color: lit ? ink.ink : ink.inkSoft, marginTop: 8 * s.u, textShadow: `0 0 ${8 * s.u}px ${ink.halo}` }}>{f.label}</div>
              </div>
            );
          })}
        </div>

        {/* Scale bar (shrinks as the camera pushes in). */}
        <div style={{ position: "absolute", right: s.margin, bottom: s.margin * 0.6 + s.note * 2.2, textAlign: "right", fontFamily: FONT, fontSize: s.note, color: ink.ink, textShadow: `0 0 ${6 * s.u}px ${ink.halo}` }}>
          <div>{barM >= 1000 ? T.km(String(barM / 1000)) : T.m(String(barM))}</div>
          <div style={{ width: barPx, height: 6 * s.u, marginLeft: "auto", marginTop: 4 * s.u, borderLeft: `${2 * s.u}px solid ${ink.ink}`, borderRight: `${2 * s.u}px solid ${ink.ink}`, borderBottom: `${2 * s.u}px solid ${ink.ink}` }} />
        </div>

        <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
        <SourceNote text={sourceLine(T.imagery(used), credit.text, c.attribution)} s={s} />
      </AbsoluteFill>
    </OnImagery>
  );
};
