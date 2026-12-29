import React, { useEffect, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, useCurrentFrame, useVideoConfig } from "remotion";
import type { StyleSpecification } from "maplibre-gl";
import type { Feature, LineString } from "geojson";
import config from "../../scenes.config.json";
import { publicUrl, useFonts, useJson } from "../lib/assets";
import { createPlateMap, platePose, type Plan } from "../lib/maplibre";
import { MapLabel, ramp, SourceNote, Title } from "../lib/ui";
import { theme, useScale } from "../theme";
import { T } from "../lib/i18n";

type Pt = { x: number; y: number };
type Route = Feature<LineString, { distance_m: number }>;
const fmt = new Intl.NumberFormat(config.locale, { maximumFractionDigits: 0 });

/** Cut a projected polyline at `t` of its pixel length (pixel length ∝ ground length within one plate). */
const slice = (pts: Pt[], cum: number[], t: number) => {
  const target = cum[cum.length - 1] * t;
  let i = 1;
  while (i < pts.length && cum[i] < target) i++;
  if (i >= pts.length) return { pts, head: pts[pts.length - 1] };
  const k = (target - cum[i - 1]) / Math.max(cum[i] - cum[i - 1], 1e-9);
  const head = { x: pts[i - 1].x + (pts[i].x - pts[i - 1].x) * k, y: pts[i - 1].y + (pts[i].y - pts[i - 1].y) * k };
  return { pts: [...pts.slice(0, i), head], head };
};

export const RouteMap: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const s = useScale(width, height);
  const r = config.route;
  const plan = useJson<Plan>(`geo/plans/route-${width}x${height}.json`);
  const baseStyle = useJson<StyleSpecification>("geo/basemap/route.style.json");
  const route = useJson<Route>("geo/routes/route.geojson");
  /** from, to, then labels; converted to WGS-84 by fetch-data. */
  const places = useJson<{ name: string; coord: [number, number] }[]>("geo/routes/places.json");
  /** 取数写入：有高德算路时含「路径 © 高德」 */
  const credit = useJson<{ attribution?: string }>("geo/routes/credit.json", { optional: true });
  const container = useRef<HTMLDivElement>(null);
  const [handle] = useState(() => delayRender("Rendering map plate"));
  const [proj, setProj] = useState<{ route: Pt[]; cum: number[]; labels: Pt[]; away: number[] } | null>(null);
  useFonts([r.title, r.subtitle, ...[r.from, r.to, ...(r.labels || [])].map((p) => p.name), T.km("·0123456789,")]);

  useEffect(() => {
    if (!plan || !baseStyle || !route || !places || !container.current) return;
    const tiles = `${publicUrl("geo/basemap/tiles")}/{z}/{x}/{y}.pbf`;
    const style = JSON.parse(
      JSON.stringify(baseStyle).replaceAll("__LOCAL__/{z}/{x}/{y}.pbf", tiles).replaceAll("__SPRITE__", publicUrl("geo/basemap/sprite")),
    ) as StyleSpecification;
    createPlateMap(container.current, style, plan)
      .then((map) => {
        const toPt = (c: number[]) => {
          const p = map.project([c[0], c[1]]);
          return { x: p.x, y: p.y };
        };
        const pts = route.geometry.coordinates.map(toPt);
        const cum = [0];
        for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y));
        const labels = places.map((p) => toPt(p.coord));
        // Horizontal direction pointing away from the nearby route (+1 right, -1 left, 0 route is vertical).
        const away = labels.map((l) => {
          let vx = 0, vy = 0;
          for (const q of pts) {
            const d = Math.hypot(q.x - l.x, q.y - l.y);
            if (d > 1 && d < 200) { vx += (q.x - l.x) / d; vy += (q.y - l.y) / d; }
          }
          return Math.abs(vx) > Math.abs(vy) * 0.5 ? -Math.sign(vx) : 0;
        });
        setProj({ route: pts, cum, labels, away });
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
    // The plate is rendered once; do not add map.remove() cleanup (it breaks Remotion's render lifecycle).
  }, [plan, baseStyle, route, handle, places]);

  // Timeline: route grows on the overview → camera pushes in on the destination → hold.
  const fadeIn = ramp(frame, 0, 20);
  const grow = ramp(frame, 30, 165);
  const push = ramp(frame, 165, 250);
  const pose = plan ? platePose(plan, push) : null;
  const cut = proj ? slice(proj.route, proj.cum, grow) : null;
  const d = cut ? cut.pts.map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join("") : "";
  const km = (route?.properties.distance_m ?? 0) / 1000;

  // A label appears when the growing route reaches it (destination at the end).
  const labelOpacity = (i: number) => {
    if (i === 0) return ramp(frame, 15, 35);
    if (i === 1) return ramp(frame, 150, 170);
    if (!proj || !cut) return 0;
    const p = proj.labels[i];
    let nearest = 0;
    proj.route.forEach((q, j) => {
      const best = proj.route[nearest];
      if (Math.hypot(q.x - p.x, q.y - p.y) < Math.hypot(best.x - p.x, best.y - p.y)) nearest = j;
    });
    const at = Math.min(0.9, proj.cum[nearest] / proj.cum[proj.cum.length - 1]);
    return ramp(grow, at - 0.02, at + 0.08, (x) => x);
  };

  return (
    <AbsoluteFill style={{ background: theme.bg, overflow: "hidden" }}>
      {plan ? (
        <div
          style={{
            position: "absolute",
            width: plan.plateWidth,
            height: plan.plateHeight,
            transformOrigin: "0 0",
            transform: pose?.transform,
            opacity: fadeIn,
          }}
        >
          <div ref={container} style={{ position: "absolute", inset: 0 }} />
          <svg width={plan.plateWidth} height={plan.plateHeight} style={{ position: "absolute", inset: 0 }}>
            <path d={d} fill="none" stroke={theme.bg} strokeWidth={14 * s.u / (pose?.scale ?? 1)} strokeLinejoin="round" strokeLinecap="round" />
            <path d={d} fill="none" stroke={theme.accent} strokeWidth={7 * s.u / (pose?.scale ?? 1)} strokeLinejoin="round" strokeLinecap="round" />
          </svg>
        </div>
      ) : null}

      <AbsoluteFill
        style={{ background: `linear-gradient(180deg, ${theme.halo} 0%, transparent 28%, transparent 80%, ${theme.halo} 100%)` }}
      />

      {proj && pose && cut && grow > 0 && grow < 1 ? (
        <div
          style={{
            position: "absolute",
            left: pose.toScreen(cut.head).x - 9 * s.u,
            top: pose.toScreen(cut.head).y - 9 * s.u,
            width: 18 * s.u,
            height: 18 * s.u,
            borderRadius: "50%",
            background: theme.ink,
            boxShadow: `0 0 ${16 * s.u}px ${theme.accent}`,
          }}
        />
      ) : null}
      {proj && places && pose
        ? places.map((p, i) => {
            const q = pose.toScreen(proj.labels[i]);
            const edge = Math.min(q.x, width - q.x, q.y, height - q.y);
            const inFrame = Math.max(0, Math.min(1, (edge - s.margin) / s.margin));
            return (
              <MapLabel
                key={p.name}
                x={q.x}
                y={q.y}
                text={p.name}
                size={i < 2 ? s.label : s.labelSmall}
                opacity={labelOpacity(i) * inFrame}
                color={i < 2 ? theme.accent : theme.ink}
                anchor={proj.away[i] < 0 || (proj.away[i] === 0 && q.x > width * 0.62) ? "left" : "right"}
              />
            );
          })
        : null}

      <Title title={r.title} subtitle={`${r.subtitle} · ${T.km(fmt.format(km * grow))}`} frame={frame} s={s} />
      <SourceNote s={s} opacity={fadeIn} text={credit?.attribution || r.attribution} />
    </AbsoluteFill>
  );
};
