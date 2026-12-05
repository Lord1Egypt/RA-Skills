import React, { useEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, useCurrentFrame, useVideoConfig } from "remotion";
import type { ExpressionSpecification, Map, StyleSpecification } from "maplibre-gl";
import { geoPath } from "d3-geo";
import * as turf from "@turf/turf";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { breaksFor, classColors, classOf } from "../lib/classify";
import { isDashLine, labelPoint, MAIN_FRAME, scsInset, shortName, type ChinaFC } from "../lib/china";
import { d3Winding } from "../lib/geo";
import { ClassLegend, RankList } from "../lib/legend";
import { createPlateMap, platePose, projectAbove, type Plan } from "../lib/maplibre";
import { ramp, SampleWatermark, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type ChinaData = { region: string; values: Record<string, number>; missing: string[] };
type ExtrudePlan = Plan & { offset: { x: number; y: number } };

const fmt = new Intl.NumberFormat(config.locale, { maximumFractionDigits: 1 });
const heightAt = (g: number): ExpressionSpecification => ["*", ["get", "h"], g];

/**
 * Prism map: each unit is extruded in proportion to its value and coloured by class.
 * One pitched plate; per frame only the extrusion height changes (no camera motion, no shimmer).
 */
export const ChinaExtrude: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.chinaData;
  const portrait = height > width;
  const national = String(c.region) === "100000";
  const plan = useJson<ExtrudePlan>(`geo/plans/chinaextrude-${width}x${height}.json`);
  const units = useJson<ChinaFC>(`geo/china/${c.region}.json`);
  const data = useJson<ChinaData>("geo/china/data.json");
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<Map | null>(null);
  const [anchors, setAnchors] = useState<{ ground: { x: number; y: number }; top: { x: number; y: number } }[] | null>(null);
  const [handle] = useState(() => delayRender("Rendering extruded map plate"));
  const lastG = useRef<number | null>(null);

  const model = useMemo(() => {
    if (!units || !data) return null;
    const regions = units.features.filter((f) => !isDashLine(f));
    const dash = units.features.find(isDashLine);
    const values = regions.map((f) => data.values[String(f.properties.adcode)]).filter((v): v is number => v !== undefined);
    const breaks = breaksFor(values, c.classes, c.method, c.breaks);
    const colors = classColors(c.palette, c.classes);
    const max = Math.max(...values);
    // Tallest prism = heightRatio × the region's extent, so a province looks like the national map does.
    const [w, so, e, n] = turf.bbox({ type: "FeatureCollection", features: regions } as never);
    const extentM = turf.distance([w, (so + n) / 2], [e, (so + n) / 2], { units: "meters" });
    const maxH = extentM * c.extrude.heightRatio;
    const items = regions.map((f) => {
      const v = data.values[String(f.properties.adcode)];
      const k = v === undefined ? -1 : classOf(v, breaks);
      return { f, v, k, name: shortName(f.properties.name), h: v === undefined ? 0 : (v / max) * maxH };
    });
    const top = items.filter((i) => i.v !== undefined).sort((a, b) => b.v! - a.v!).slice(0, c.highlightTop);
    // The main map stops at the national frame; the South China Sea islands are shown in the inset only
    // (extruded, the small islands would become a field of needles).
    const clip = (f: (typeof regions)[number]) => (national ? turf.bboxClip(f as never, MAIN_FRAME) : f);
    // Only a unit's larger parts are extruded; small islands stay flat on the base layer.
    const mainParts = (f: (typeof regions)[number]) => {
      const parts = turf.flatten(clip(f) as never).features.filter((p) => p.geometry.coordinates.length);
      const big = Math.max(...parts.map((p) => turf.area(p)));
      const kept = parts.filter((p) => turf.area(p) >= big * 0.02).map((p) => p.geometry.coordinates);
      return { type: "Feature", properties: {}, geometry: { type: "MultiPolygon", coordinates: kept } };
    };
    const props = (it: (typeof items)[number]) => ({ h: it.h, color: it.k === -1 ? theme.noData : colors[it.k], nodata: it.k === -1 });
    const fc = { type: "FeatureCollection", features: items.map((it) => ({ ...clip(it.f), properties: props(it) })) };
    const prisms = { type: "FeatureCollection", features: items.filter((it) => it.k !== -1).map((it) => ({ ...mainParts(it.f), properties: props(it) })) };
    const dashMain = dash && national ? turf.bboxClip(dash as never, MAIN_FRAME) : dash;
    return { items, top, fc, prisms, dash, dashMain, breaks, colors, max };
  }, [units, data, c, national]);

  const style = useMemo<StyleSpecification | null>(() => {
    if (!model) return null;
    return {
      version: 8,
      sources: {
        units: { type: "geojson", data: model.fc as never },
        prisms: { type: "geojson", data: model.prisms as never },
        dash: { type: "geojson", data: (model.dashMain ?? { type: "FeatureCollection", features: [] }) as never },
      },
      layers: [
        { id: "bg", type: "background", paint: { "background-color": theme.bg } },
        { id: "base", type: "fill", source: "units", paint: { "fill-color": ["get", "color"], "fill-opacity": 0.35 } },
        { id: "edge", type: "line", source: "units", paint: { "line-color": theme.ink, "line-opacity": 0.35, "line-width": 0.8 } },
        { id: "dash", type: "fill", source: "dash", paint: { "fill-color": theme.inkSoft } },
        {
          id: "prism",
          type: "fill-extrusion",
          source: "prisms",
          paint: {
            "fill-extrusion-color": ["get", "color"],
            "fill-extrusion-height": heightAt(0.001),
            "fill-extrusion-base": 0,
            "fill-extrusion-opacity": 0.92,
            "fill-extrusion-vertical-gradient": true,
          },
        },
      ],
      light: { anchor: "viewport", color: "#ffffff", intensity: 0.4, position: [1.3, 210, 40] },
    };
  }, [model]);

  useEffect(() => {
    if (!plan || !style || !model || !container.current) return;
    createPlateMap(container.current, style, plan)
      .then((m) => {
        setAnchors(model.top.map((it) => ({ ground: m.project(labelPoint(it.f)), top: projectAbove(m, labelPoint(it.f), it.h) })));
        setMap(m);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [plan, style, model, handle]);

  const grow = ramp(frame, 30, Math.round(durationInFrames * 0.5), Easing.out(Easing.cubic));
  const g = Math.max(0.001, grow);
  useEffect(() => {
    if (!map || lastG.current === g) return;
    lastG.current = g;
    const h = delayRender(`Extrusion frame ${frame}`);
    map.setPaintProperty("prism", "fill-extrusion-height", heightAt(g));
    map.once("idle", () => continueRender(h));
    map.triggerRepaint();
  }, [map, g, frame]);

  const sourceText = sourceLine(c.attribution, data?.missing.length && T.missing(data.missing.join(T.list)), T.heightClassed(T.method[c.method] ?? c.method), c.notice);
  useFonts([c.title, c.subtitle, c.unit, c.rankTitle, sourceText, T.noData, T.southChinaSea, "0123456789.,–<≥", ...(model?.items.map((i) => i.name) ?? [])]);

  const fadeIn = ramp(frame, 0, 20);
  const push = ramp(frame, 0, durationInFrames - 1, Easing.inOut(Easing.sin));
  const pose = plan ? platePose(plan, push) : null;
  const classIn = (i: number) => ramp(frame, 30 + i * 12, 50 + i * 12);
  const rowStart = Math.round(durationInFrames * 0.5);
  const rowIn = (i: number) => ramp(frame, rowStart + i * 10, rowStart + i * 10 + 24);
  const panel = portrait
    ? { legend: { x: s.margin, y: height * 0.64 }, rank: { x: width / 2, y: height * 0.64, w: width / 2 - s.margin } }
    : { legend: { x: width - 440 * s.u, y: 200 * s.u }, rank: { x: width - 440 * s.u, y: 200 * s.u + (c.classes + 2) * 46 * s.u + 30 * s.u, w: 370 * s.u } };
  // South China Sea inset (flat), required whenever the whole country is shown.
  const box = portrait
    ? { x: width - s.margin - 190 * s.u, y: height * 0.64 - 290 * s.u, w: 190 * s.u, h: 270 * s.u }
    : { x: width - 720 * s.u, y: height - 430 * s.u, w: 190 * s.u, h: 270 * s.u };
  const inset = useMemo(() => (national ? geoPath(scsInset(box, 5 * s.u, s.note * 1.4)) : null), [national, box.x, box.y, box.w, box.h, s]); // eslint-disable-line react-hooks/exhaustive-deps

  // Labels stand above the prism tops; a label that would overlap an earlier one moves up/sideways on a longer leader.
  const labels: { name: string; note: string; ax: number; ay: number; x: number; y: number; h: number }[] = [];
  if (anchors && model && pose && plan) {
    const boxes: { x0: number; x1: number; y0: number; y1: number }[] = [];
    model.top.forEach((it, i) => {
      const a = anchors[i];
      const q = pose.toScreen({ x: a.ground.x + (a.top.x - a.ground.x) * grow, y: a.ground.y + (a.top.y - a.ground.y) * grow });
      const ax = q.x + plan.offset.x;
      const ay = q.y + plan.offset.y;
      const note = `${fmt.format(it.v!)} ${c.unit}`;
      const w = Math.max(it.name.length * s.labelSmall, note.length * s.note * 0.6) + 10 * s.u;
      const h = s.labelSmall * 1.2 + s.note * 1.2;
      const lift = 30 * s.u;
      const tries = [[0, 0], [w * 0.6, 0], [-w * 0.6, 0], [0, -h], [w * 0.6, -h], [-w * 0.6, -h], [0, -2 * h]];
      for (const [dx, dy] of tries) {
        const x = ax + dx;
        const y = ay - lift - h + dy;
        const b = { x0: x - w / 2, x1: x + w / 2, y0: y, y1: y + h };
        if (!boxes.some((o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0)) {
          boxes.push(b);
          labels.push({ name: it.name, note, ax, ay, x, y, h });
          return;
        }
      }
      labels.push({ name: it.name, note, ax, ay, x: ax, y: ay - lift - h, h });
    });
  }

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 45% 45%, ${theme.bgGlow} 0%, ${theme.bg} 75%)`, overflow: "hidden" }}>
      {plan ? (
        <div style={{ position: "absolute", inset: 0, transform: `translate(${plan.offset.x}px, ${plan.offset.y}px)` }}>
          <div
            ref={container}
            style={{ position: "absolute", width: plan.plateWidth, height: plan.plateHeight, transformOrigin: "0 0", transform: pose?.transform, opacity: fadeIn }}
          />
        </div>
      ) : null}
      {labels.map((l, i) => (
        <React.Fragment key={l.name}>
          <svg width={width} height={height} style={{ position: "absolute", opacity: rowIn(i) }}>
            <circle cx={l.ax} cy={l.ay} r={3.5 * s.u} fill={theme.ink} />
            <line x1={l.ax} y1={l.ay} x2={l.x} y2={l.y + l.h} stroke={theme.ink} strokeWidth={1.4 * s.u} />
          </svg>
          <div
            style={{
              position: "absolute",
              left: l.x,
              top: l.y,
              transform: "translate(-50%, 0)",
              fontFamily: FONT,
              color: theme.ink,
              textAlign: "center",
              lineHeight: 1.15,
              textShadow: `0 0 ${s.labelSmall * 0.25}px ${theme.halo}, 0 0 ${s.labelSmall * 0.5}px ${theme.halo}`,
              opacity: rowIn(i),
              whiteSpace: "nowrap",
            }}
          >
            <div style={{ fontSize: s.labelSmall, fontWeight: 700 }}>{l.name}</div>
            <div style={{ fontSize: s.note, color: theme.inkSoft }}>{l.note}</div>
          </div>
        </React.Fragment>
      ))}
      {inset && model ? (
        <svg width={width} height={height} style={{ position: "absolute", opacity: fadeIn }}>
          <rect x={box.x} y={box.y} width={box.w} height={box.h} fill={theme.bg} stroke={theme.inkSoft} strokeWidth={1 * s.u} />
          {model.items.map((it) => (
            <path key={String(it.f.properties.adcode)} d={inset(d3Winding(it.f)) ?? ""} fill={it.k === -1 ? theme.noData : model.colors[it.k]} stroke={theme.bg} strokeWidth={0.5 * s.u} />
          ))}
          {model.dash ? <path d={inset(d3Winding(model.dash)) ?? ""} fill={theme.inkSoft} stroke={theme.inkSoft} strokeWidth={0.8 * s.u} /> : null}
          <text x={box.x + box.w / 2} y={box.y + box.h - s.note * 0.45} textAnchor="middle" fill={theme.inkSoft} fontSize={s.note * 0.85} fontFamily={FONT}>
            {T.southChinaSea}
          </text>
        </svg>
      ) : null}
      {model ? (
        <>
          <ClassLegend x={panel.legend.x} y={panel.legend.y} s={s} unit={c.unit} colors={model.colors} breaks={model.breaks} locale={config.locale} noData={model.items.some((i) => i.k === -1)} classIn={classIn} />
          <RankList
            x={panel.rank.x}
            y={panel.rank.y}
            w={panel.rank.w}
            s={s}
            title={c.rankTitle}
            rows={model.top.map((it) => ({ name: it.name, value: it.v!, color: model.colors[it.k] }))}
            max={model.max}
            rowIn={rowIn}
            format={(v) => fmt.format(v)}
          />
        </>
      ) : null}
      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={fadeIn} text={sourceText} />
      {c.sample ? <SampleWatermark s={s} width={width} height={height} /> : null}
    </AbsoluteFill>
  );
};
