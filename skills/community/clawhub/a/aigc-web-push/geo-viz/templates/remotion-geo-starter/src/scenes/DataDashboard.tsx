import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { geoPath } from "d3-geo";
import config from "../../scenes.config.json";
import { useFonts, useJson } from "../lib/assets";
import { chinaAlbers, frameGeo, isDashLine, labelPoint, MAIN_FRAME, mainFrameClip, scsInset, type ChinaFC } from "../lib/china";
import { d3Winding } from "../lib/geo";
import { ramp, SampleWatermark, sourceLine, SourceNote, Title } from "../lib/ui";
import { FONT, alpha, mix, theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type Place = { name: string; coord: [number, number] };
type DashData = { region: string; hub: Place | null; targets: Place[] };
type Box = { x: number; y: number; w: number; h: number };
type S = ReturnType<typeof useScale>;

const PANEL_BG = alpha(mix(theme.bg, theme.accent2, 0.05), theme.light ? 0.85 : 0.72);
const PANEL_EDGE = alpha(theme.accent2, 0.35);
const DONUT = theme.series;

const format = (v: number, decimals = 0) =>
  new Intl.NumberFormat(config.locale, { minimumFractionDigits: decimals, maximumFractionDigits: decimals }).format(v);

/** A big-screen panel: translucent box, corner brackets, a titled header. */
const Panel: React.FC<{ box: Box; title?: string; s: S; t: number; children?: React.ReactNode }> = ({ box, title, s, t, children }) => {
  const k = 16 * s.u;
  const corner = (style: React.CSSProperties) => <div style={{ position: "absolute", width: k, height: k, borderColor: theme.accent2, borderStyle: "solid", borderWidth: 0, ...style }} />;
  return (
    <div style={{ position: "absolute", left: box.x, top: box.y, width: box.w, height: box.h, opacity: t, transform: `translateY(${(1 - t) * 24 * s.u}px)` }}>
      <div style={{ position: "absolute", inset: 0, background: PANEL_BG, border: `1px solid ${PANEL_EDGE}` }} />
      {corner({ left: -1, top: -1, borderLeftWidth: 3 * s.u, borderTopWidth: 3 * s.u })}
      {corner({ right: -1, top: -1, borderRightWidth: 3 * s.u, borderTopWidth: 3 * s.u })}
      {corner({ left: -1, bottom: -1, borderLeftWidth: 3 * s.u, borderBottomWidth: 3 * s.u })}
      {corner({ right: -1, bottom: -1, borderRightWidth: 3 * s.u, borderBottomWidth: 3 * s.u })}
      {title ? (
        <div style={{ position: "absolute", left: 22 * s.u, top: 16 * s.u, fontFamily: FONT, fontSize: s.labelSmall * 0.85, fontWeight: 700, color: theme.ink, display: "flex", alignItems: "center", gap: 10 * s.u }}>
          <div style={{ width: 5 * s.u, height: s.labelSmall * 0.85, background: theme.accent2 }} />
          {title}
        </div>
      ) : null}
      {children}
    </div>
  );
};

/** Data screen: a region map with fly lines from a hub, framed by KPI, ranking, share and trend panels. */
export const DataDashboard: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const s = useScale(width, height);
  const c = config.dashboard;
  const portrait = height > width;
  const national = String(c.region) === "100000";
  const units = useJson<ChinaFC>(`geo/china/${c.region}.json`);
  const data = useJson<DashData>("geo/dashboard/data.json");

  const L = useMemo(() => {
    const top = s.margin * 0.8 + s.title * 1.3 + s.subtitle * 1.6 + (c.sample && portrait ? s.labelSmall * 2 : 0) + 12 * s.u;
    const gap = 24 * s.u;
    const bottom = height - s.margin * 1.4;
    if (portrait) {
      const mapH = height * 0.34;
      const kpiY = top + mapH + gap;
      const kpiH = 160 * s.u;
      const rowY = kpiY + kpiH + gap;
      const rowH = 330 * s.u;
      const trendY = rowY + rowH + gap;
      const w = width - s.margin * 2;
      return {
        map: { x: s.margin, y: top, w, h: mapH },
        kpi: { x: s.margin, y: kpiY, w, h: kpiH },
        bars: { x: s.margin, y: rowY, w: (w - gap) / 2, h: rowH },
        donut: { x: s.margin + (w + gap) / 2, y: rowY, w: (w - gap) / 2, h: rowH },
        trend: { x: s.margin, y: trendY, w, h: bottom - trendY },
        kpiCols: 4,
      };
    }
    const side = 440 * s.u;
    const colH = bottom - top;
    return {
      map: { x: s.margin + side + gap, y: top - 20 * s.u, w: width - 2 * (s.margin + side + gap), h: colH + 20 * s.u },
      kpi: { x: s.margin, y: top, w: side, h: colH * 0.46 },
      donut: { x: s.margin, y: top + colH * 0.46 + gap, w: side, h: colH * 0.54 - gap },
      bars: { x: width - s.margin - side, y: top, w: side, h: colH * 0.52 },
      trend: { x: width - s.margin - side, y: top + colH * 0.52 + gap, w: side, h: colH * 0.48 - gap },
      kpiCols: 2,
    };
  }, [s, width, height, portrait, c.sample]);

  const model = useMemo(() => {
    if (!units || !data) return null;
    const features = units.features.map((f) => d3Winding(f));
    const dash = features.find(isDashLine);
    const regions = features.filter((f) => !isDashLine(f));
    const m = L.map;
    const extent: [[number, number], [number, number]] = [[m.x + 10 * s.u, m.y + 10 * s.u], [m.x + m.w - 10 * s.u, m.y + m.h - 10 * s.u]];
    const fitted = national ? frameGeo(...MAIN_FRAME) : ({ type: "FeatureCollection", features: regions } as never);
    const projection = (national ? chinaAlbers() : chinaAlbers().rotate([-labelPoint(regions[0])[0], 0])).fitExtent(extent, fitted);
    const path = geoPath(projection);
    const [[fx0], [fx1, fy1]] = path.bounds(fitted);
    const boxW = (fx1 - fx0) * 0.17;
    const box = { x: fx1 - boxW, y: fy1 - boxW * 1.45, w: boxW, h: boxW * 1.45 };
    const inset = national ? geoPath(scsInset(box, 4 * s.u, s.note * 1.2)) : null;
    const hub = data.hub ? projection(data.hub.coord)! : null;
    const lines = hub
      ? data.targets.map((t) => {
          const [x, y] = projection(t.coord)!;
          const dx = x - hub[0];
          const dy = y - hub[1];
          const len = Math.hypot(dx, dy);
          // Control point lifted perpendicular to the chord: every fly line arcs upwards.
          const nx = -dy / len, ny = dx / len;
          const sign = ny < 0 ? 1 : -1;
          const qx = (hub[0] + x) / 2 + nx * len * 0.28 * sign;
          const qy = (hub[1] + y) / 2 + ny * len * 0.28 * sign;
          return { t, x, y, qx, qy, len };
        })
      : [];
    return { path, regions, dash, box, inset, clip: national ? mainFrameClip(projection) : null, hub, lines };
  }, [units, data, L, s, national]);

  const bars = c.bars.items;
  const barMax = Math.max(...bars.map((b) => b.value));
  const donutTotal = c.donut.items.reduce((a, b) => a + b.value, 0);
  const sourceText = sourceLine(c.attribution, c.notice);
  useFonts([c.title, c.subtitle, sourceText, c.bars.title, c.bars.unit, c.trend.title, c.trend.unit, c.donut.title, c.donut.unit, T.southChinaSea, "0123456789.,%",
    ...c.kpis.flatMap((k) => [k.label, k.unit]), ...bars.map((b) => b.name), ...c.donut.items.map((d) => d.name), ...c.trend.labels,
    ...(data ? [data.hub?.name ?? "", ...data.targets.map((t) => t.name)] : [])]);
  if (!model || !data) return <AbsoluteFill style={{ background: theme.bg }} />;

  const panelIn = (i: number) => ramp(frame, 6 + i * 8, 30 + i * 8);
  const mapIn = ramp(frame, 10, 50);
  const lineStart = (i: number) => 60 + i * 10;
  const count = ramp(frame, 30, 120);
  const grow = ramp(frame, 60, 140);
  const sweep = ramp(frame, 70, 150);
  const draw = ramp(frame, 80, 170);

  const quad = (l: (typeof model.lines)[number], t: number, hub: [number, number]) => {
    const u = 1 - t;
    return [u * u * hub[0] + 2 * u * t * l.qx + t * t * l.x, u * u * hub[1] + 2 * u * t * l.qy + t * t * l.y];
  };

  const kpiBox = L.kpi;
  const kpiRows = Math.ceil(c.kpis.length / L.kpiCols);
  const kpiCellW = (kpiBox.w - 44 * s.u) / L.kpiCols;
  const kpiCellH = (kpiBox.h - 70 * s.u) / kpiRows;

  const tr = L.trend;
  const plot = { x: tr.x + 40 * s.u, y: tr.y + 70 * s.u, w: tr.w - 70 * s.u, h: tr.h - 120 * s.u };
  const tMax = Math.max(...c.trend.values) * 1.15;
  const tPts = c.trend.values.map((v, i) => [plot.x + (plot.w * i) / (c.trend.values.length - 1), plot.y + plot.h * (1 - v / tMax)]);
  const tPath = tPts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join("");

  const dn = L.donut;
  const dr = Math.min(dn.w * 0.26, (dn.h - 100 * s.u) / 2);
  const dcx = dn.x + 32 * s.u + dr;
  const dcy = dn.y + 76 * s.u + dr;
  let acc = 0;

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 55%, ${theme.bgGlow} 0%, ${theme.bg} 70%)` }}>
      {/* Faint grid: the "screen" texture. */}
      <svg width={width} height={height} style={{ position: "absolute", inset: 0, opacity: 0.35 }}>
        <defs>
          <pattern id="db-grid" width={48 * s.u} height={48 * s.u} patternUnits="userSpaceOnUse">
            <path d={`M ${48 * s.u} 0 L 0 0 0 ${48 * s.u}`} fill="none" stroke={alpha(theme.accent2, 0.12)} strokeWidth={1} />
          </pattern>
        </defs>
        <rect width={width} height={height} fill="url(#db-grid)" />
      </svg>

      <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
        <defs>
          {model.clip ? (
            <clipPath id="db-main">
              <path d={model.clip} />
            </clipPath>
          ) : null}
          <filter id="db-glow" x="-10%" y="-10%" width="120%" height="120%">
            <feGaussianBlur stdDeviation={6 * s.u} />
          </filter>
        </defs>
        <g clipPath={model.clip ? "url(#db-main)" : undefined} opacity={mapIn}>
          <g filter="url(#db-glow)" opacity={0.8}>
            {model.regions.map((f, i) => (
              <path key={`g${i}`} d={model.path(f) ?? ""} fill="none" stroke={theme.accent2} strokeWidth={4 * s.u} />
            ))}
          </g>
          {model.regions.map((f, i) => (
            <path key={`r${i}`} d={model.path(f) ?? ""} fill={mix(theme.land, theme.accent2, 0.15)} fillOpacity={0.85} stroke={theme.accent2} strokeOpacity={0.55} strokeWidth={0.9 * s.u} strokeLinejoin="round" />
          ))}
          {model.dash ? <path d={model.path(model.dash) ?? ""} fill={theme.accent2} fillOpacity={0.7} /> : null}
        </g>
        {model.inset ? (
          <g opacity={mapIn}>
            <rect x={model.box.x} y={model.box.y} width={model.box.w} height={model.box.h} fill={PANEL_BG} stroke={PANEL_EDGE} strokeWidth={1} />
            {model.regions.map((f, i) => (
              <path key={`i${i}`} d={model.inset!(f) ?? ""} fill={mix(theme.land, theme.accent2, 0.15)} stroke={theme.accent2} strokeOpacity={0.55} strokeWidth={0.5 * s.u} />
            ))}
            {model.dash ? <path d={model.inset(model.dash) ?? ""} fill={theme.accent2} stroke={theme.accent2} strokeWidth={0.6 * s.u} /> : null}
            <text x={model.box.x + model.box.w / 2} y={model.box.y + model.box.h - s.note * 0.4} textAnchor="middle" fill={theme.inkSoft} fontSize={s.note * 0.75} fontFamily={FONT}>
              {T.southChinaSea}
            </text>
          </g>
        ) : null}
        {model.hub
          ? model.lines.map((l, i) => {
              const p = ramp(frame, lineStart(i), lineStart(i) + 30);
              if (p <= 0) return null;
              const steps = 40;
              const upto = Math.round(steps * p);
              const pts = Array.from({ length: upto + 1 }, (_, k) => quad(l, k / steps, model.hub!));
              const d = pts.map((q, k) => `${k ? "L" : "M"}${q[0].toFixed(1)},${q[1].toFixed(1)}`).join("");
              const loop = ((frame - lineStart(i) - 30 + i * 7) % 45) / 45;
              const comet = p >= 1 ? quad(l, loop, model.hub!) : pts[pts.length - 1];
              const ping = p >= 1 ? ((frame - lineStart(i) - 30) % 40) / 40 : 0;
              return (
                <g key={`fl${i}`}>
                  <path d={d} fill="none" stroke={theme.accent} strokeWidth={2 * s.u} strokeOpacity={0.85} strokeLinecap="round" />
                  <circle cx={comet[0]} cy={comet[1]} r={4.5 * s.u} fill={theme.glint} style={{ filter: `drop-shadow(0 0 ${6 * s.u}px ${theme.accent})` }} />
                  {p >= 1 ? (
                    <>
                      <circle cx={l.x} cy={l.y} r={(4 + 16 * ping) * s.u} fill="none" stroke={theme.accent2} strokeWidth={2 * s.u} opacity={1 - ping} />
                      <circle cx={l.x} cy={l.y} r={4 * s.u} fill={theme.accent2} />
                    </>
                  ) : null}
                </g>
              );
            })
          : null}
        {model.hub ? <circle cx={model.hub[0]} cy={model.hub[1]} r={8 * s.u} fill={theme.accent} stroke={theme.glint} strokeWidth={2.5 * s.u} opacity={mapIn} /> : null}
      </svg>
      {model.lines.map((l, i) => (
        <div
          key={`ln${i}`}
          style={{
            position: "absolute",
            left: l.x,
            top: l.y + 8 * s.u,
            transform: "translateX(-50%)",
            fontFamily: FONT,
            fontSize: s.note,
            color: theme.ink,
            whiteSpace: "nowrap",
            opacity: ramp(frame, lineStart(i) + 26, lineStart(i) + 40),
            textShadow: `0 0 ${s.note * 0.3}px ${theme.halo}, 0 0 ${s.note * 0.6}px ${theme.halo}`,
          }}
        >
          {l.t.name}
        </div>
      ))}
      {model.hub && data.hub ? (
        <div style={{ position: "absolute", left: model.hub[0], top: model.hub[1] + 12 * s.u, transform: "translateX(-50%)", fontFamily: FONT, fontWeight: 700, fontSize: s.labelSmall, color: theme.ink, opacity: mapIn, textShadow: `0 0 ${s.note * 0.3}px ${theme.halo}, 0 0 ${s.note * 0.6}px ${theme.halo}` }}>
          {data.hub.name}
        </div>
      ) : null}

      <Panel box={kpiBox} s={s} t={panelIn(0)}>
        <div style={{ position: "absolute", left: 22 * s.u, top: 22 * s.u, right: 22 * s.u, bottom: 22 * s.u, display: "grid", gridTemplateColumns: `repeat(${L.kpiCols}, 1fr)`, gridAutoRows: kpiCellH, columnGap: 0 }}>
          {c.kpis.map((k, i) => {
            // The final number and its unit must fit one line of the cell.
            const digits = format(k.value, k.decimals ?? 0).length;
            const size = Math.min(58 * s.u, kpiCellH * 0.45, (kpiCellW - 26 * s.u - k.unit.length * s.note) / (digits * 0.62));
            return (
            <div key={i} style={{ fontFamily: FONT, padding: `${8 * s.u}px ${10 * s.u}px`, width: kpiCellW }}>
              <div style={{ fontSize: s.note, color: theme.inkSoft, whiteSpace: "nowrap" }}>{k.label}</div>
              <div style={{ fontSize: size, fontWeight: 700, color: i % 2 ? theme.accent : theme.accent2, fontVariantNumeric: "tabular-nums", lineHeight: 1.25, whiteSpace: "nowrap" }}>
                {format(k.value * count, k.decimals ?? 0)}
                <span style={{ fontSize: s.note, fontWeight: 400, color: theme.inkSoft, marginLeft: 6 * s.u }}>{k.unit}</span>
              </div>
            </div>
            );
          })}
        </div>
      </Panel>

      <Panel box={L.bars} title={`${c.bars.title}（${c.bars.unit}）`} s={s} t={panelIn(1)}>
        {bars.map((b, i) => {
          const rowH = (L.bars.h - 80 * s.u) / bars.length;
          const labelW = 110 * s.u;
          const valueW = 110 * s.u;
          const barW = (L.bars.w - 44 * s.u - labelW - valueW) * (b.value / barMax) * ramp(frame, 60 + i * 6, 120 + i * 6);
          return (
            <div key={i} style={{ position: "absolute", left: 22 * s.u, right: 22 * s.u, top: 66 * s.u + i * rowH, height: rowH, display: "flex", alignItems: "center", fontFamily: FONT, fontSize: s.note, color: theme.ink }}>
              <div style={{ width: labelW, whiteSpace: "nowrap" }}>{b.name}</div>
              <div style={{ height: Math.min(18 * s.u, rowH * 0.4), width: barW, background: `linear-gradient(90deg, ${alpha(theme.accent2, 0.25)}, ${theme.accent2})` }} />
              <div style={{ marginLeft: 12 * s.u, color: theme.accent2, fontVariantNumeric: "tabular-nums" }}>{format(b.value * grow)}</div>
            </div>
          );
        })}
      </Panel>

      <Panel box={dn} title={`${c.donut.title}（${c.donut.unit}）`} s={s} t={panelIn(2)}>
        <svg width={dn.w} height={dn.h} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
          {c.donut.items.map((it, i) => {
            const a0 = (acc / donutTotal) * Math.PI * 2 * sweep - Math.PI / 2;
            acc += it.value;
            const a1 = (acc / donutTotal) * Math.PI * 2 * sweep - Math.PI / 2;
            const ro = dr, ri = dr * 0.62;
            const x = (r: number, a: number) => dcx - dn.x + r * Math.cos(a);
            const y = (r: number, a: number) => dcy - dn.y + r * Math.sin(a);
            const large = a1 - a0 > Math.PI ? 1 : 0;
            if (a1 - a0 < 0.001) return null;
            return (
              <path
                key={i}
                d={`M${x(ro, a0)},${y(ro, a0)} A${ro},${ro} 0 ${large} 1 ${x(ro, a1)},${y(ro, a1)} L${x(ri, a1)},${y(ri, a1)} A${ri},${ri} 0 ${large} 0 ${x(ri, a0)},${y(ri, a0)} Z`}
                fill={DONUT[i % DONUT.length]}
                stroke={PANEL_BG}
                strokeWidth={2 * s.u}
              />
            );
          })}
        </svg>
        <div
          style={{
            position: "absolute",
            left: 32 * s.u + dr * 2 + 30 * s.u,
            right: 22 * s.u,
            top: dcy - dn.y - c.donut.items.length * s.note * 0.8,
            display: "grid",
            gridTemplateColumns: "1fr",
            rowGap: 10 * s.u,
            fontFamily: FONT,
            fontSize: s.note,
            color: theme.ink,
          }}
        >
          {c.donut.items.map((it, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 10 * s.u, opacity: ramp(frame, 90 + i * 8, 110 + i * 8) }}>
              <div style={{ width: 14 * s.u, height: 14 * s.u, background: DONUT[i % DONUT.length] }} />
              <span>{it.name}</span>
              <span style={{ marginLeft: "auto", color: theme.inkSoft, fontVariantNumeric: "tabular-nums" }}>{format(it.value)}</span>
            </div>
          ))}
        </div>
      </Panel>

      <Panel box={tr} title={`${c.trend.title}（${c.trend.unit}）`} s={s} t={panelIn(3)} />
      <svg width={width} height={height} style={{ position: "absolute", inset: 0, opacity: panelIn(3) }}>
        <defs>
          <linearGradient id="db-area" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={theme.accent2} stopOpacity={0.35} />
            <stop offset="100%" stopColor={theme.accent2} stopOpacity={0} />
          </linearGradient>
          <clipPath id="db-draw">
            <rect x={plot.x - 10} y={plot.y - 30 * s.u} width={(plot.w + 20) * draw} height={plot.h + 60 * s.u} />
          </clipPath>
        </defs>
        {[0, 0.5, 1].map((g) => (
          <line key={g} x1={plot.x} x2={plot.x + plot.w} y1={plot.y + plot.h * g} y2={plot.y + plot.h * g} stroke={PANEL_EDGE} strokeWidth={1} strokeDasharray="4 6" />
        ))}
        <g clipPath="url(#db-draw)">
          <path d={`${tPath}L${plot.x + plot.w},${plot.y + plot.h}L${plot.x},${plot.y + plot.h}Z`} fill="url(#db-area)" />
          <path d={tPath} fill="none" stroke={theme.accent2} strokeWidth={3 * s.u} strokeLinejoin="round" />
          {tPts.map((p, i) => (
            <g key={i}>
              <circle cx={p[0]} cy={p[1]} r={5 * s.u} fill={theme.ocean1} stroke={theme.accent2} strokeWidth={2.5 * s.u} />
              <text x={p[0]} y={p[1] - 14 * s.u} textAnchor={i === tPts.length - 1 ? "end" : i === 0 ? "start" : "middle"} fill={theme.ink} fontSize={s.note * 0.85} fontFamily={FONT}>
                {format(c.trend.values[i], c.trend.decimals ?? 0)}
              </text>
            </g>
          ))}
        </g>
        {c.trend.labels.map((lb, i) => (
          <text key={lb} x={tPts[i][0]} y={plot.y + plot.h + 30 * s.u} textAnchor="middle" fill={theme.inkSoft} fontSize={s.note * 0.85} fontFamily={FONT}>
            {lb}
          </text>
        ))}
      </svg>

      <Title title={c.title} subtitle={c.subtitle} frame={frame} s={s} />
      <SourceNote s={s} opacity={mapIn} text={sourceText} />
      {c.sample ? <SampleWatermark s={s} width={width} height={height} /> : null}
    </AbsoluteFill>
  );
};
