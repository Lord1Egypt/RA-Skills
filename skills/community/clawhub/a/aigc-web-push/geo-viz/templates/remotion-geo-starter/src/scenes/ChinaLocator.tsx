import React, { useMemo } from "react";
import { AbsoluteFill, Easing, useCurrentFrame, useVideoConfig } from "remotion";
import { geoConicEqualArea, geoPath, type GeoProjection } from "d3-geo";
import { interpolateZoom } from "d3-interpolate";
import type { Feature, FeatureCollection, MultiPolygon, Polygon } from "geojson";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { d3Winding } from "../lib/geo";
import { ramp, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type Props = { adcode: number | string; name: string; centroid?: [number, number]; center?: [number, number] };
type FC = FeatureCollection<Polygon | MultiPolygon, Props>;

/** Albers for China: standard parallels 25°N / 47°N, central meridian 105°E. */
const chinaAlbers = () => geoConicEqualArea().rotate([-105, 0]).parallels([25, 47]);
/** Outline of the main map frame (mainland + Hainan); the South China Sea islands go into the inset. */
const ring = (w: number, s: number, e: number, n: number) => {
  const pts: [number, number][] = [];
  for (let i = 0; i <= 20; i++) pts.push([w + ((e - w) * i) / 20, n], [w + ((e - w) * i) / 20, s]);
  for (let i = 0; i <= 20; i++) pts.push([w, s + ((n - s) * i) / 20], [e, s + ((n - s) * i) / 20]);
  return { type: "MultiPoint", coordinates: pts } as const;
};

export const ChinaLocator: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.china;
  const portrait = height > width;
  const nation = useJson<FC>("geo/china/100000.json");
  const province = useJson<FC>(`geo/china/${c.province}.json`);

  const model = useMemo(() => {
    if (!nation || !province) return null;
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6 + 20 * s.u;
    const bottom = height - s.margin * 1.4;
    const boxW = (portrait ? 0.3 : 0.15) * width;
    const boxH = boxW * 1.45;
    const frameGeo = ring(73.5, 17.5, 135.1, 53.6) as never;
    const projection = chinaAlbers().fitExtent([[s.margin, top], [width - s.margin, portrait ? bottom - boxH - 20 * s.u : bottom]], frameGeo);
    let mapBottom = bottom;
    let box = { x: width - s.margin - boxW, y: bottom - boxH, w: boxW, h: boxH };
    if (portrait) {
      // Portrait: map and inset stacked as one block, centred vertically.
      const [[, my0], [, my1]] = geoPath(projection).bounds(frameGeo);
      const blockTop = top + Math.max(0, (bottom - top - (my1 - my0) - 20 * s.u - boxH) / 2);
      const [px, py] = projection.translate();
      projection.translate([px, py + blockTop - my0]);
      mapBottom = blockTop + (my1 - my0);
      box = { ...box, y: mapBottom + 20 * s.u };
    }
    const path = geoPath(projection);
    const features = nation.features.map((f) => d3Winding(f));
    const dash = features.find((f) => String(f.properties.adcode).endsWith("_JD"));
    const provinces = features.filter((f) => f !== dash);
    const target = provinces.find((f) => String(f.properties.adcode) === String(c.province));
    if (!target) throw new Error(`china.province ${c.province} not found in DataV 100000`);
    const cities = province.features.map((f) => d3Winding(f));
    // Zoom target: the province's box with room for labels.
    const [[x0, y0], [x1, y1]] = path.bounds(target);
    const areaW = width - 2 * s.margin;
    const areaH = bottom - top;
    // Screen anchor of the zoom: the national map's centre at the start, the full frame's centre at the end.
    const cy = (top + mapBottom) / 2;
    const cyEnd = (top + bottom) / 2;
    const fitW = Math.max(x1 - x0, ((y1 - y0) * areaW) / areaH) * 1.25;
    const from: [number, number, number] = [width / 2, cy, width];
    const to: [number, number, number] = [(x0 + x1) / 2, (y0 + y1) / 2, fitW * (width / areaW)];
    // Main-map clip: geographic frame 73.5–135.1°E, 17.5–53.6°N; south of it only the inset shows the islands.
    const frameRing: [number, number][] = [];
    for (let i = 0; i <= 40; i++) frameRing.push([73.5 + (61.6 * i) / 40, 53.6]);
    for (let i = 0; i <= 40; i++) frameRing.push([135.1 - (61.6 * i) / 40, 17.5]);
    frameRing.push(frameRing[0]);
    const clip = path(d3Winding({ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [frameRing] } } as Feature<Polygon>)) ?? "";
    // Inset: same projection family refitted to the South China Sea inside a box in the lower right.
    const inset: GeoProjection = chinaAlbers()
      .fitExtent([[box.x + 6 * s.u, box.y + 6 * s.u], [box.x + box.w - 6 * s.u, box.y + box.h - 26 * s.u]], ring(106.5, 3, 123.5, 24.5) as never)
      .clipExtent([[box.x, box.y], [box.x + box.w, box.y + box.h]]);
    // Prefecture labels at the final zoom: drop "市", then greedily skip any that would overlap
    // (the featured city always keeps its label).
    const kEnd = width / to[2];
    const atEnd = (p: [number, number]) => {
      const [x, y] = projection(p)!;
      return { x: (x - to[0]) * kEnd + width / 2, y: (y - to[1]) * kEnd + cyEnd };
    };
    const sizeOf = (featured: boolean) => (featured ? s.label * 1.15 : s.labelSmall * 0.85);
    const order = [...cities].sort((a, b) => Number(String(b.properties.adcode) === String(c.city)) - Number(String(a.properties.adcode) === String(c.city)));
    const boxes: { x0: number; x1: number; y0: number; y1: number }[] = [];
    const labels = new Map<string, string>();
    for (const f of order) {
      const featured = String(f.properties.adcode) === String(c.city);
      const text = f.properties.name.replace(/市$/, "");
      const p = atEnd(f.properties.centroid ?? f.properties.center!);
      const w = text.length * sizeOf(featured) * 1.05;
      const h = sizeOf(featured) * 1.3;
      const b = { x0: p.x - w / 2, x1: p.x + w / 2, y0: p.y - h / 2, y1: p.y + h / 2 };
      if (!featured && boxes.some((o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0)) continue;
      boxes.push(b);
      labels.set(String(f.properties.adcode), text);
    }
    return { projection, path, provinces, dash, target, cities, from, to, cy, cyEnd, box, inset: geoPath(inset), labels, clip };
  }, [nation, province, s, width, height, portrait, c.province]);

  const provinceName = nation?.features.find((f) => String(f.properties.adcode) === String(c.province))?.properties.name ?? "";
  useFonts([c.title, c.subtitle, c.notice, c.attribution, T.southChinaSea, provinceName, ...(province?.features.map((f) => f.properties.name) ?? [])]);

  if (!model) return <AbsoluteFill style={{ background: theme.bg }} />;

  const nationIn = ramp(frame, 0, 30);
  const hi = ramp(frame, 30, 70);
  const zoomStart = 90;
  const zoomEnd = Math.min(durationInFrames - 120, 200);
  const z = ramp(frame, zoomStart, zoomEnd, Easing.inOut(Easing.cubic));
  const [vx, vy, vw] = interpolateZoom(model.from, model.to)(z);
  const k = width / vw;
  const tx = width / 2 - vx * k;
  const ty = model.cy + (model.cyEnd - model.cy) * z - vy * k;
  const insetIn = nationIn * (1 - ramp(frame, zoomStart, zoomStart + 25));
  const citiesIn = ramp(frame, zoomEnd - 30, zoomEnd + 10);
  const labelsIn = (i: number) => ramp(frame, zoomEnd + i * 3, zoomEnd + i * 3 + 15);
  const cityHi = ramp(frame, zoomEnd + 50, zoomEnd + 80);
  const toScreen = (p: [number, number]) => {
    const [x, y] = model.projection(p)!;
    return { x: x * k + tx, y: y * k + ty };
  };
  const centroidOf = (f: Feature<Polygon | MultiPolygon, Props>) => f.properties.centroid ?? f.properties.center!;
  const provLabel = toScreen(centroidOf(model.target));

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 45%, ${theme.bgGlow} 0%, ${theme.bg} 75%)` }}>
      <svg width={width} height={height} style={{ position: "absolute" }}>
        <defs>
          <clipPath id="chinaMainFrame">
            <path d={model.clip} />
          </clipPath>
        </defs>
        <g transform={`translate(${tx},${ty}) scale(${k})`} opacity={nationIn} clipPath="url(#chinaMainFrame)">
          {model.provinces.map((f) => {
            const isTarget = f === model.target;
            return (
              <path
                key={String(f.properties.adcode)}
                d={model.path(f) ?? ""}
                fill={isTarget ? theme.accent : theme.land}
                // The province hands its colour over to the prefectures once they appear.
                fillOpacity={isTarget ? (0.25 + 0.6 * hi) * (1 - citiesIn) : 1 - 0.35 * z}
                stroke={theme.landEdge}
                strokeWidth={1 * s.u}
                vectorEffect="non-scaling-stroke"
              />
            );
          })}
          {model.dash ? <path d={model.path(model.dash) ?? ""} fill={theme.inkSoft} /> : null}
          <g opacity={citiesIn}>
            {model.cities.map((f) => {
              const isCity = String(f.properties.adcode) === String(c.city);
              return (
                <path
                  key={String(f.properties.adcode)}
                  d={model.path(f) ?? ""}
                  fill={isCity ? theme.accent : theme.landEdge}
                  fillOpacity={isCity ? 0.35 + 0.6 * cityHi : 0.9}
                  stroke={theme.ink}
                  strokeOpacity={0.55}
                  strokeWidth={1.2 * s.u}
                  vectorEffect="non-scaling-stroke"
                />
              );
            })}
          </g>
          <path
            d={model.path(model.target) ?? ""}
            fill="none"
            stroke={theme.ink}
            strokeWidth={2.5 * s.u * hi}
            vectorEffect="non-scaling-stroke"
          />
        </g>

        {/* South China Sea inset, required whenever the whole country is shown. */}
        <g opacity={insetIn}>
          <rect x={model.box.x} y={model.box.y} width={model.box.w} height={model.box.h} fill={theme.bg} stroke={theme.inkSoft} strokeWidth={1.2 * s.u} />
          {model.provinces.map((f) => (
            <path key={`i${f.properties.adcode}`} d={model.inset(f) ?? ""} fill={theme.land} stroke={theme.landEdge} strokeWidth={0.6 * s.u} />
          ))}
          {model.dash ? <path d={model.inset(model.dash) ?? ""} fill={theme.inkSoft} /> : null}
          <text x={model.box.x + model.box.w / 2} y={model.box.y + model.box.h - 8 * s.u} textAnchor="middle" fill={theme.inkSoft} fontSize={s.note} fontFamily={FONT}>
            {T.southChinaSea}
          </text>
        </g>
      </svg>

      <div
        style={{
          position: "absolute",
          left: provLabel.x,
          top: provLabel.y,
          transform: "translate(-50%, -50%)",
          fontFamily: FONT,
          fontWeight: 700,
          fontSize: s.label * (1 - 0.3 * z),
          color: theme.ink,
          textShadow: `0 0 ${s.label * 0.3}px ${theme.halo}`,
          opacity: hi * (1 - citiesIn),
          whiteSpace: "nowrap",
        }}
      >
        {provinceName}
      </div>
      {model.cities.map((f, i) => {
        const text = model.labels.get(String(f.properties.adcode));
        if (!text) return null;
        const p = toScreen(centroidOf(f));
        const isCity = String(f.properties.adcode) === String(c.city);
        return (
          <div
            key={String(f.properties.adcode)}
            style={{
              position: "absolute",
              left: p.x,
              top: p.y,
              transform: "translate(-50%, -50%)",
              fontFamily: FONT,
              fontWeight: isCity ? 700 : 400,
              fontSize: isCity ? s.label * (1 + 0.15 * cityHi) : s.labelSmall * 0.85,
              color: theme.ink,
              textShadow: `0 0 ${s.labelSmall * 0.25}px ${theme.halo}, 0 0 ${s.labelSmall * 0.5}px ${theme.halo}`,
              opacity: labelsIn(i),
              whiteSpace: "nowrap",
            }}
          >
            {text}
          </div>
        );
      })}

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={nationIn} text={sourceLine(c.attribution, c.notice)} />
    </AbsoluteFill>
  );
};
