import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { geoPath } from "d3-geo";
import { interpolateRgb } from "d3-interpolate";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { breaksFor, classColors, classOf } from "../lib/classify";
import { chinaAlbers, frameGeo, isDashLine, labelPoint, MAIN_FRAME, mainFrameClip, scsInset, shortName, type ChinaFC } from "../lib/china";
import { d3Winding } from "../lib/geo";
import { ClassLegend, RankList } from "../lib/legend";
import { ramp, SampleWatermark, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type ChinaData = { region: string; values: Record<string, number>; missing: string[] };

const fmt = new Intl.NumberFormat(config.locale, { maximumFractionDigits: 1 });

export const ChinaChoropleth: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.chinaData;
  const portrait = height > width;
  const national = String(c.region) === "100000";
  const units = useJson<ChinaFC>(`geo/china/${c.region}.json`);
  const data = useJson<ChinaData>("geo/china/data.json");

  const model = useMemo(() => {
    if (!units || !data) return null;
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6 + (c.sample && portrait ? s.labelSmall * 2 : 0) + 10 * s.u;
    const panelW = portrait ? 0 : 420 * s.u;
    const panelH = (c.classes + 2) * 46 * s.u;
    // Room for a two-line source note at the bottom.
    const floor = height - s.margin * 2;
    const extent: [[number, number], [number, number]] = [[s.margin, top], [width - s.margin - panelW, portrait ? height * 0.68 : floor]];
    const features = units.features.map((f) => d3Winding(f));
    const dash = features.find(isDashLine);
    const regions = features.filter((f) => !isDashLine(f));
    const projection = national
      ? chinaAlbers().fitExtent(extent, frameGeo(...MAIN_FRAME))
      : chinaAlbers().rotate([-(labelPoint(regions[0])[0]), 0]).fitExtent(extent, { type: "FeatureCollection", features: regions } as never);
    const fitted = national ? frameGeo(...MAIN_FRAME) : ({ type: "FeatureCollection", features: regions } as never);
    if (portrait) {
      // Portrait: map and panel as one block, centred between the title and the source note.
      const [[, y0], [, y1]] = geoPath(projection).bounds(fitted);
      const blockTop = top + Math.max(0, (floor - top - (y1 - y0) - 50 * s.u - panelH) / 2);
      const [tx, ty] = projection.translate();
      projection.translate([tx, ty + blockTop - y0]);
    }
    const path = geoPath(projection);
    const [[fx0], [fx1, fy1]] = path.bounds(fitted);
    const mapBottom = fy1;
    // The inset sits in the empty sea at the lower right of the main frame, as on printed national maps.
    const boxW = (fx1 - fx0) * 0.2;
    const box = { x: fx1 - boxW, y: fy1 - boxW * 1.45, w: boxW, h: boxW * 1.45 };
    const inset = national ? geoPath(scsInset(box, 5 * s.u, s.note * 1.4)) : null;

    const values = regions.map((f) => data.values[String(f.properties.adcode)]).filter((v): v is number => v !== undefined);
    const breaks = breaksFor(values, c.classes, c.method, c.breaks);
    const colors = classColors(c.palette, c.classes);
    const items = regions.map((f) => {
      const v = data.values[String(f.properties.adcode)];
      return { f, v, k: v === undefined ? -1 : classOf(v, breaks), name: shortName(f.properties.name) };
    });
    const ranked = items.filter((i) => i.v !== undefined).sort((a, b) => b.v! - a.v!);
    const top5 = ranked.slice(0, c.highlightTop);
    // Greedy label placement: on the unit if free, otherwise beside it with a leader (Beijing/Tianjin, Shanghai/Jiangsu…).
    const placed: { x0: number; x1: number; y0: number; y1: number }[] = [];
    const labels = top5.map((it) => {
      const [ax, ay] = projection(labelPoint(it.f))!;
      const w = it.name.length * s.labelSmall * 1.05 + 8 * s.u;
      const h = s.labelSmall * 1.3;
      const gap = 18 * s.u;
      const tries = [[0, 0], [w / 2 + gap, 0], [-(w / 2 + gap), 0], [0, -(h + gap)], [0, h + gap], [w / 2 + gap, -(h + gap)], [w / 2 + gap, h + gap]];
      for (const [dx, dy] of tries) {
        const b = { x0: ax + dx - w / 2, x1: ax + dx + w / 2, y0: ay + dy - h / 2, y1: ay + dy + h / 2 };
        if (!placed.some((o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0)) {
          placed.push(b);
          return { ax, ay, x: ax + dx, y: ay + dy, w, h, moved: dx !== 0 || dy !== 0 };
        }
      }
      return { ax, ay, x: ax, y: ay, w, h, moved: false };
    });
    const panel = portrait
      ? { legend: { x: s.margin, y: mapBottom + 40 * s.u }, rank: { x: width / 2, y: mapBottom + 40 * s.u, w: width / 2 - s.margin } }
      : { legend: { x: width - s.margin - panelW + 40 * s.u, y: top + 30 * s.u }, rank: { x: width - s.margin - panelW + 40 * s.u, y: top + 30 * s.u + (c.classes + 2) * 46 * s.u + 40 * s.u, w: panelW - 40 * s.u } };
    return { path, projection, dash, items, breaks, colors, top5, labels, max: ranked[0].v!, box, inset, clip: national ? mainFrameClip(projection) : null, panel };
  }, [units, data, s, width, height, portrait, national, c]);

  const sourceText = sourceLine(c.attribution, data?.missing.length && T.missing(data.missing.join(T.list)), T.classed(T.method[c.method] ?? c.method), c.notice);
  useFonts([c.title, c.subtitle, c.unit, c.rankTitle, sourceText, T.noData, T.southChinaSea, "0123456789.,–<≥", ...(model?.items.map((i) => i.name) ?? [])]);

  if (!model) return <AbsoluteFill style={{ background: theme.bg }} />;

  const k = c.classes;
  const baseIn = ramp(frame, 0, 24);
  const clsStart = (i: number) => 30 + i * 18;
  const classIn = (i: number) => ramp(frame, clsStart(i), clsStart(i) + 22);
  const hiStart = clsStart(k - 1) + 40;
  const rowIn = (i: number) => ramp(frame, hiStart + i * 10, hiStart + i * 10 + 24);

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 45% 45%, ${theme.bgGlow} 0%, ${theme.bg} 75%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        {model.clip ? (
          <defs>
            <clipPath id="cnMain">
              <path d={model.clip} />
            </clipPath>
          </defs>
        ) : null}
        <g clipPath={model.clip ? "url(#cnMain)" : undefined} opacity={baseIn}>
          {model.items.map((it) => {
            const t = it.k === -1 ? classIn(0) : classIn(it.k);
            const target = it.k === -1 ? theme.noData : model.colors[it.k];
            return (
              <path
                key={String(it.f.properties.adcode)}
                d={model.path(it.f) ?? ""}
                fill={interpolateRgb(theme.land, target)(t)}
                stroke={theme.bg}
                strokeWidth={0.9 * s.u}
                strokeLinejoin="round"
              />
            );
          })}
          {model.top5.map((it, i) => (
            <path key={`hi${i}`} d={model.path(it.f) ?? ""} fill="none" stroke={theme.ink} strokeWidth={2.4 * s.u} opacity={rowIn(i)} strokeLinejoin="round" />
          ))}
          {model.dash ? <path d={model.path(model.dash) ?? ""} fill={theme.inkSoft} /> : null}
        </g>
        {model.inset ? (
          <g opacity={baseIn}>
            <rect x={model.box.x} y={model.box.y} width={model.box.w} height={model.box.h} fill={theme.bg} stroke={theme.inkSoft} strokeWidth={1 * s.u} />
            {model.items.map((it) => (
              <path
                key={`i${it.f.properties.adcode}`}
                d={model.inset!(it.f) ?? ""}
                fill={it.k === -1 ? theme.noData : interpolateRgb(theme.land, model.colors[it.k])(classIn(it.k))}
                stroke={theme.bg}
                strokeWidth={0.5 * s.u}
              />
            ))}
            {model.dash ? <path d={model.inset(model.dash) ?? ""} fill={theme.inkSoft} stroke={theme.inkSoft} strokeWidth={0.8 * s.u} /> : null}
            <text x={model.box.x + model.box.w / 2} y={model.box.y + model.box.h - s.note * 0.45} textAnchor="middle" fill={theme.inkSoft} fontSize={s.note * 0.85} fontFamily={FONT}>
              {T.southChinaSea}
            </text>
          </g>
        ) : null}
        {model.labels.map((l, i) =>
          l.moved ? (
            <g key={`ld${i}`} opacity={rowIn(i)}>
              <circle cx={l.ax} cy={l.ay} r={3.5 * s.u} fill={theme.ink} />
              <line
                x1={l.ax}
                y1={l.ay}
                x2={l.x - Math.sign(l.x - l.ax) * (l.w / 2)}
                y2={l.x !== l.ax ? l.y : l.y - Math.sign(l.y - l.ay) * (l.h / 2)}
                stroke={theme.ink}
                strokeWidth={1.4 * s.u}
              />
            </g>
          ) : null,
        )}
      </svg>

      {/* Names on the map for the top units only: a national map with 34 labels is unreadable. */}
      {model.top5.map((it, i) => {
        const { x, y } = model.labels[i];
        return (
          <div
            key={`lb${i}`}
            style={{
              position: "absolute",
              left: x,
              top: y,
              transform: `translate(-50%, -50%) scale(${0.85 + 0.15 * rowIn(i)})`,
              fontFamily: FONT,
              fontWeight: 700,
              fontSize: s.labelSmall,
              color: theme.ink,
              textShadow: `0 0 ${s.labelSmall * 0.25}px ${theme.halo}, 0 0 ${s.labelSmall * 0.5}px ${theme.halo}`,
              opacity: rowIn(i),
              whiteSpace: "nowrap",
              textAlign: "center",
              lineHeight: 1.1,
            }}
          >
            {it.name}
          </div>
        );
      })}

      <ClassLegend
        x={model.panel.legend.x}
        y={model.panel.legend.y}
        s={s}
        unit={c.unit}
        colors={model.colors}
        breaks={model.breaks}
        locale={config.locale}
        noData={model.items.some((i) => i.k === -1)}
        classIn={classIn}
      />
      <RankList
        x={model.panel.rank.x}
        y={model.panel.rank.y}
        w={model.panel.rank.w}
        s={s}
        title={c.rankTitle}
        rows={model.top5.map((it) => ({ name: it.name, value: it.v!, color: model.colors[it.k] }))}
        max={model.max}
        rowIn={rowIn}
        format={(v) => fmt.format(v)}
      />

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={baseIn} text={sourceText} />
      {c.sample ? <SampleWatermark s={s} width={width} height={height} /> : null}
    </AbsoluteFill>
  );
};
