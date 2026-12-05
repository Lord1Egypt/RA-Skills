import React, { useLayoutEffect, useMemo, useRef } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { geoEqualEarth, geoMercator, geoPath, type GeoProjection } from "d3-geo";
import { hexbin as d3hexbin } from "d3-hexbin";
import { contourDensity } from "d3-contour";
import { interpolateRgb } from "d3-interpolate";
import type { FeatureCollection } from "geojson";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { breaksFor, classColors, classOf, PALETTES } from "../lib/classify";
import { chinaAlbers, frameGeo, isDashLine, MAIN_FRAME, mainFrameClip, scsInset, type ChinaFC } from "../lib/china";
import { d3Winding } from "../lib/geo";
import { ClassLegend } from "../lib/legend";
import { MapLabel, ramp, SampleWatermark, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type Pt = [number, number, number, number | null];
type DensityCfg = {
  title: string; subtitle: string; basemap: string; mode: string; bbox: number[] | null;
  hexRadius: number; bandwidth: number; classes: number; method: string; palette: string; unit: string; valueScale: number;
  lines: { name: string; coords: [number, number][]; sides?: [string, string] }[];
  callouts: { name: string; coord: [number, number] }[];
  countLabel?: string; sumLabel?: string | null; notice?: string; attribution: string; sample?: boolean;
};

const fmt = new Intl.NumberFormat(config.locale, { maximumFractionDigits: 0 });
const fmt1 = new Intl.NumberFormat(config.locale, { maximumFractionDigits: 1 });
/** Deterministic 0..1 per index, so reveal order is stable from render to render. */
const hash = (i: number) => {
  let x = (i + 1) * 2654435761;
  x ^= x >>> 15;
  return ((x * 2246822519) >>> 0) / 4294967296;
};

export const PointDensity: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.density as unknown as DensityCfg;
  const portrait = height > width;
  const china = c.basemap === "china";
  const pts = useJson<{ note: string; points: Pt[] }>("geo/density/points.json");
  const cn = useJson<ChinaFC>(china ? "geo/china/100000.json" : null);
  const world = useJson<{ land: FeatureCollection; borders: FeatureCollection }>(china ? null : "geo/density/basemap.json");
  const canvas = useRef<HTMLCanvasElement>(null);

  const model = useMemo(() => {
    if (!pts || (china ? !cn : !world)) return null;
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6 + (c.sample && portrait ? s.labelSmall * 2 : 0) + 10 * s.u;
    const panelW = portrait ? 0 : 420 * s.u;
    const panelH = 330 * s.u;
    const floor = height - s.margin * 2;
    const extent: [[number, number], [number, number]] = [[s.margin, top], [width - s.margin - panelW, portrait ? floor - panelH : floor]];
    const bbox = c.bbox ?? [-180, -85, 180, 85];
    let projection: GeoProjection;
    let fitted: object;
    if (china) {
      fitted = frameGeo(...MAIN_FRAME);
      projection = chinaAlbers().fitExtent(extent, fitted as never);
    } else {
      fitted = c.bbox ? frameGeo(bbox[0], bbox[1], bbox[2], bbox[3]) : { type: "Sphere" };
      projection = (bbox[2] - bbox[0] > 90 ? geoEqualEarth() : geoMercator()).fitExtent(extent, fitted as never);
    }
    if (portrait) {
      const [[, y0], [, y1]] = geoPath(projection).bounds(fitted as never);
      const blockTop = top + Math.max(0, (floor - top - (y1 - y0) - 40 * s.u - panelH) / 2);
      const [tx, ty] = projection.translate();
      projection.translate([tx, ty + blockTop - y0]);
    }
    const path = geoPath(projection);
    const [[fx0, fy0], [fx1, fy1]] = path.bounds(fitted as never);

    const features = china ? cn!.features.map((f) => d3Winding(f)) : [];
    const dash = features.find(isDashLine);
    const provinces = features.filter((f) => !isDashLine(f));
    const boxW = (fx1 - fx0) * 0.2;
    const box = { x: fx1 - boxW, y: fy1 - boxW * 1.45, w: boxW, h: boxW * 1.45 };
    const inset = china ? geoPath(scsInset(box, 5 * s.u, s.note * 1.4)) : null;
    const land = world ? world.land.features.map((f) => d3Winding(f)) : [];

    // Points on screen; for China only those inside the main frame (the inset carries no data).
    const inFrame = ([x, y]: Pt) => !china || (x >= MAIN_FRAME[0] && x <= MAIN_FRAME[2] && y >= MAIN_FRAME[1] && y <= MAIN_FRAME[3]);
    const proj = pts.points
      .filter(inFrame)
      .map((p, i) => {
        const xy = projection([p[0], p[1]]);
        return xy ? { x: xy[0], y: xy[1], w: p[2], t: p[3], i, lng: p[0], lat: p[1] } : null;
      })
      .filter((p): p is NonNullable<typeof p> => p !== null && p.x >= fx0 && p.x <= fx1 && p.y >= fy0 && p.y <= fy1);
    const total = proj.reduce((a, p) => a + p.w, 0);

    const colors = classColors(c.palette, c.classes);
    let hexes: { x: number; y: number; v: number; k: number }[] = [];
    let breaks: number[] = [];
    const r = c.hexRadius * s.u;
    const hb = d3hexbin<(typeof proj)[number]>().x((p) => p.x).y((p) => p.y).radius(r).extent([[fx0, fy0], [fx1, fy1]]);
    if (c.mode === "hex") {
      const bins = hb(proj).map((b) => ({ x: b.x, y: b.y, v: b.reduce((a, p) => a + p.w, 0) * c.valueScale }));
      breaks = breaksFor(bins.map((b) => b.v), c.classes, c.method, []);
      hexes = bins.map((b) => ({ ...b, k: classOf(b.v, breaks) }));
    }
    let contours: { d: string; color: string; k: number }[] = [];
    if (c.mode === "heat") {
      const levels = c.classes * 3;
      const cs = contourDensity<(typeof proj)[number]>().x((p) => p.x).y((p) => p.y).weight((p) => p.w)
        .size([Math.ceil(width), Math.ceil(height)]).cellSize(2).bandwidth(c.bandwidth * s.u).thresholds(levels)(proj);
      const pal = PALETTES[c.palette] ?? PALETTES.YlOrRd;
      contours = cs.map((g, k) => ({ d: geoPath()(g) ?? "", color: pal(0.15 + (0.85 * k) / Math.max(1, cs.length - 1)), k: Math.floor((k / cs.length) * c.classes) }));
    }

    // Weight share on each side of a dividing line (e.g. the Hu line): sign of the cross product.
    const splits = c.lines.filter((l) => l.sides && l.coords.length === 2).map((l) => {
      const [[ax, ay], [bx, by]] = l.coords;
      let left = 0;
      for (const p of proj) if ((bx - ax) * (p.lat - ay) - (by - ay) * (p.lng - ax) > 0) left += p.w;
      return { name: l.name, sides: l.sides!, left: left / total };
    });
    const ts = proj.map((p) => p.t).filter((t): t is number => t !== null);
    const time = ts.length ? [Math.min(...ts), Math.max(...ts)] : null;
    const wMin = Math.min(...proj.map((p) => p.w)), wMax = Math.max(...proj.map((p) => p.w));

    const panel = portrait
      ? { x: s.margin, y: fy1 + 40 * s.u, w: width - s.margin * 2 }
      : { x: width - s.margin - panelW + 40 * s.u, y: top + 40 * s.u, w: panelW - 40 * s.u };
    return {
      path, projection, provinces, dash, inset, box, land, proj, total, hexes, breaks, colors, hb, r, contours, splits, time, wMin, wMax, panel,
      clip: china ? mainFrameClip(projection) : null,
    };
  }, [pts, cn, world, china, c, s, width, height, portrait]);

  // Dots are drawn on a canvas: tens of thousands of SVG circles would stall the browser.
  const dotsT = model?.time ? model.time[0] + (model.time[1] - model.time[0]) * ramp(frame, 40, durationInFrames - 70, (t) => t) : null;
  useLayoutEffect(() => {
    const cv = canvas.current;
    if (!cv || !model || c.mode !== "dots") return;
    const ctx = cv.getContext("2d")!;
    ctx.clearRect(0, 0, width, height);
    ctx.globalCompositeOperation = "lighter";
    const pal = PALETTES[c.palette] ?? PALETTES.YlOrRd;
    const span = model.time ? model.time[1] - model.time[0] : 0;
    for (const p of model.proj) {
      let o: number, flash = 0;
      if (model.time && p.t !== null) {
        if (p.t > dotsT!) continue;
        const age = (dotsT! - p.t) / (span || 1);
        flash = Math.max(0, 1 - age / 0.03);
        o = 0.55 + 0.45 * flash;
      } else {
        o = ramp(frame, 30 + hash(p.i) * 90, 45 + hash(p.i) * 90);
        if (o <= 0) continue;
      }
      const q = Math.sqrt((p.w - model.wMin) / (model.wMax - model.wMin || 1));
      const rad = (1.6 + 7 * q) * s.u * (1 + flash * 1.5);
      ctx.fillStyle = pal(0.35 + 0.6 * q);
      ctx.globalAlpha = o * 0.75;
      ctx.beginPath();
      ctx.arc(p.x, p.y, rad, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }, [model, frame, dotsT, c.mode, c.palette, width, height, s.u]);

  const methodText = c.mode === "hex" ? T.classed(T.method[c.method] ?? c.method) : c.mode === "heat" ? T.kde : "";
  const sourceText = sourceLine(c.attribution, methodText, c.notice);
  useFonts([c.title, c.subtitle, c.unit, sourceText, c.countLabel ?? "", c.sumLabel ?? "", T.southChinaSea, T.low, T.high, T.relDensity, T.points, T.month(new Date(0)), "0123456789.,–<≥%",
    ...c.lines.flatMap((l) => [l.name, ...(l.sides ?? [])]), ...c.callouts.map((l) => l.name)]);
  if (!model) return <AbsoluteFill style={{ background: theme.bg }} />;

  const baseIn = ramp(frame, 0, 24);
  const clsStart = (i: number) => 30 + i * 18;
  const classIn = (i: number) => ramp(frame, clsStart(i), clsStart(i) + 22);
  const lineStart = c.mode === "dots" && model.time ? durationInFrames - 120 : clsStart(c.classes - 1) + 40;
  const lineIn = ramp(frame, lineStart, lineStart + 40);
  // With a time axis the running count is part of the story from the start.
  const statIn = c.mode === "dots" && model.time ? baseIn : ramp(frame, lineStart + 30, lineStart + 55);
  const P = model.panel;
  const unitScale = (v: number) => v * c.valueScale;

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 45% 45%, ${theme.bgGlow} 0%, ${theme.bg} 75%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        <defs>
          {model.clip ? (
            <clipPath id="pdMain">
              <path d={model.clip} />
            </clipPath>
          ) : null}
          <clipPath id="pdLand">
            {china
              ? model.provinces.map((f) => <path key={String(f.properties.adcode)} d={model.path(f) ?? ""} />)
              : model.land.map((f, i) => <path key={i} d={model.path(f) ?? ""} />)}
          </clipPath>
        </defs>
        <g clipPath={model.clip ? "url(#pdMain)" : undefined} opacity={baseIn}>
          {china
            ? model.provinces.map((f) => (
                <path key={String(f.properties.adcode)} d={model.path(f) ?? ""} fill={theme.land} stroke={theme.landEdge} strokeWidth={0.9 * s.u} />
              ))
            : model.land.map((f, i) => <path key={i} d={model.path(f) ?? ""} fill={theme.land} />)}
          {world ? world.borders.features.map((f, i) => <path key={`b${i}`} d={model.path(f) ?? ""} fill="none" stroke={theme.landEdge} strokeWidth={0.8 * s.u} />) : null}
          {model.dash ? <path d={model.path(model.dash) ?? ""} fill={theme.inkSoft} /> : null}
        </g>

        {c.mode === "hex" ? (
          <g clipPath={model.clip ? "url(#pdMain)" : undefined}>
            {model.hexes.map((h, i) => {
              const t = classIn(h.k);
              return t > 0 ? (
                <path key={i} d={model.hb.hexagon(model.r * 0.94 * (0.4 + 0.6 * t))} transform={`translate(${h.x},${h.y})`} fill={interpolateRgb(theme.land, model.colors[h.k])(t)} />
              ) : null;
            })}
          </g>
        ) : null}

        {c.mode === "heat" ? (
          <g clipPath="url(#pdLand)">
            {model.contours.map((g, i) => (
              <path key={i} d={g.d} fill={g.color} fillOpacity={0.18 + (0.62 * i) / model.contours.length} opacity={classIn(g.k)} />
            ))}
          </g>
        ) : null}

        {model.inset ? (
          <g opacity={baseIn}>
            <rect x={model.box.x} y={model.box.y} width={model.box.w} height={model.box.h} fill={theme.bg} stroke={theme.inkSoft} strokeWidth={1 * s.u} />
            {model.provinces.map((f) => (
              <path key={`i${f.properties.adcode}`} d={model.inset!(f) ?? ""} fill={theme.land} stroke={theme.landEdge} strokeWidth={0.5 * s.u} />
            ))}
            {model.dash ? <path d={model.inset(model.dash) ?? ""} fill={theme.inkSoft} stroke={theme.inkSoft} strokeWidth={0.8 * s.u} /> : null}
            <text x={model.box.x + model.box.w / 2} y={model.box.y + model.box.h - s.note * 0.45} textAnchor="middle" fill={theme.inkSoft} fontSize={s.note * 0.85} fontFamily={FONT}>
              {T.southChinaSea}
            </text>
          </g>
        ) : null}

        {c.lines.map((l) => {
          const d = model.path({ type: "LineString", coordinates: l.coords }) ?? "";
          return (
            <path key={l.name} d={d} fill="none" stroke={theme.ink} strokeWidth={3 * s.u} strokeDasharray={`${14 * s.u} ${9 * s.u}`} opacity={lineIn} clipPath={model.clip ? "url(#pdMain)" : undefined} />
          );
        })}
      </svg>
      {c.mode === "dots" ? <canvas ref={canvas} width={width} height={height} style={{ position: "absolute", left: 0, top: 0 }} /> : null}

      {c.lines.map((l) => {
        const [x, y] = model.projection(l.coords[0]) ?? [0, 0];
        return <MapLabel key={l.name} x={x} y={y} text={l.name} size={s.labelSmall} opacity={lineIn} frameWidth={width} anchor="left" color={theme.ink} />;
      })}
      {c.callouts.map((l) => {
        const [x, y] = model.projection(l.coord) ?? [0, 0];
        return <MapLabel key={l.name} x={x} y={y} text={l.name} size={s.labelSmall} opacity={statIn} frameWidth={width} color={theme.ink} />;
      })}

      {/* Panel: legend, then counts / sums / split shares. */}
      <div style={{ position: "absolute", left: portrait && c.mode === "hex" ? P.x + P.w * 0.48 : P.x, top: P.y, width: portrait && c.mode === "hex" ? P.w * 0.52 : P.w, fontFamily: FONT, color: theme.ink }}>
        {c.mode === "heat" ? (
          <div style={{ opacity: baseIn }}>
            <div style={{ fontSize: s.note, color: theme.inkSoft, marginBottom: 8 * s.u }}>{T.relDensity}</div>
            <div style={{ height: 18 * s.u, width: 300 * s.u, background: `linear-gradient(90deg, ${[0.15, 0.4, 0.6, 0.8, 1].map((t) => (PALETTES[c.palette] ?? PALETTES.YlOrRd)(t)).join(",")})` }} />
            <div style={{ display: "flex", justifyContent: "space-between", width: 300 * s.u, fontSize: s.note, color: theme.inkSoft, marginTop: 4 * s.u }}>
              <span>{T.low}</span>
              <span>{T.high}</span>
            </div>
          </div>
        ) : null}
        {c.mode === "dots" && model.time && dotsT !== null ? (
          <div style={{ fontSize: s.title * 0.9, fontWeight: 700, opacity: baseIn, fontVariantNumeric: "tabular-nums" }}>
            {T.month(new Date(dotsT))}
          </div>
        ) : null}
        <div style={{ marginTop: (c.mode === "hex" ? 0 : 36) * s.u, opacity: statIn }}>
          <div style={{ fontSize: s.label, fontWeight: 700 }}>
            {fmt.format(c.mode === "dots" && model.time ? model.proj.filter((p) => p.t !== null && p.t <= dotsT!).length : model.proj.length)}
            <span style={{ fontSize: s.labelSmall, fontWeight: 400, color: theme.inkSoft }}> {c.countLabel ?? T.points}</span>
          </div>
          {c.sumLabel ? (
            <div style={{ fontSize: s.labelSmall, color: theme.inkSoft, marginTop: 6 * s.u }}>
              {c.sumLabel} {fmt.format(unitScale(model.total))} {c.unit}
            </div>
          ) : null}
          {model.splits.map((sp) => (
            <div key={sp.name} style={{ marginTop: 22 * s.u }}>
              <div style={{ fontSize: s.labelSmall, color: theme.inkSoft }}>{sp.name}</div>
              <div style={{ display: "flex", height: 26 * s.u, marginTop: 8 * s.u, width: Math.min(P.w, 360 * s.u), borderRadius: 4 * s.u, overflow: "hidden" }}>
                <div style={{ width: `${sp.left * 100 * statIn}%`, background: theme.accent }} />
                <div style={{ flex: 1, background: theme.landEdge }} />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", width: Math.min(P.w, 360 * s.u), fontSize: s.labelSmall, marginTop: 6 * s.u }}>
                <span>{sp.sides[0]} <b>{fmt1.format(sp.left * 100)}%</b></span>
                <span style={{ color: theme.inkSoft }}>{sp.sides[1]} {fmt1.format((1 - sp.left) * 100)}%</span>
              </div>
            </div>
          ))}
        </div>
      </div>
      {c.mode === "hex" ? (
        <ClassLegend x={P.x} y={P.y + (portrait ? 0 : (model.splits.length ? 330 : 190) * s.u)} s={s} unit={c.unit} colors={model.colors} breaks={model.breaks} locale={config.locale} noData={false} classIn={classIn} />
      ) : null}

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={baseIn} text={sourceText} />
      {c.sample ? <SampleWatermark s={s} width={width} height={height} /> : null}
    </AbsoluteFill>
  );
};
