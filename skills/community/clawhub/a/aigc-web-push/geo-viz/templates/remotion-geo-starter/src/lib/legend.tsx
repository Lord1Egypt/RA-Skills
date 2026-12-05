import React from "react";
import { interpolate } from "remotion";
import { rangeText } from "./classify";
import { FONT, theme } from "../theme";
import { T } from "./i18n";

type S = { u: number; labelSmall: number };

/** Class legend, highest class on top; each swatch fades in with its class. */
export const ClassLegend: React.FC<{
  x: number;
  y: number;
  s: S;
  unit: string;
  colors: string[];
  breaks: number[];
  locale: string;
  noData: boolean;
  classIn: (i: number) => number;
}> = ({ x, y, s, unit, colors, breaks, locale, noData, classIn }) => {
  const sw = 30 * s.u;
  const row = (color: string, text: string, opacity: number, soft = false, key: React.Key) => (
    <div key={key} style={{ display: "flex", alignItems: "center", height: sw * 1.5, opacity }}>
      <div style={{ width: sw * 1.4, height: sw, background: color, borderRadius: 4 * s.u, marginRight: 14 * s.u }} />
      <div style={{ fontSize: s.labelSmall, color: soft ? theme.inkSoft : theme.ink }}>{text}</div>
    </div>
  );
  return (
    <div style={{ position: "absolute", left: x, top: y, fontFamily: FONT, color: theme.ink }}>
      <div style={{ fontSize: s.labelSmall, color: theme.inkSoft, marginBottom: 10 * s.u, opacity: classIn(0) }}>{unit}</div>
      {colors.map((c, i) => ({ c, i })).reverse().map(({ c, i }) => row(c, rangeText(i, breaks, locale), classIn(i), false, i))}
      {noData ? row(theme.noData, T.noData, classIn(0), true, "nd") : null}
    </div>
  );
};

/** Top-N list with bars proportional to the value; numbers count up as each row appears. */
export const RankList: React.FC<{
  x: number;
  y: number;
  w: number;
  s: S;
  title: string;
  rows: { name: string; value: number; color: string }[];
  max: number;
  rowIn: (i: number) => number;
  format: (v: number) => string;
}> = ({ x, y, w, s, title, rows, max, rowIn, format }) => (
  <div style={{ position: "absolute", left: x, top: y, width: w, fontFamily: FONT, color: theme.ink }}>
    <div style={{ fontSize: s.labelSmall, color: theme.inkSoft, marginBottom: 10 * s.u, opacity: rowIn(0) }}>{title}</div>
    {rows.map((r, i) => {
      const p = rowIn(i);
      return (
        <div key={i} style={{ height: 58 * s.u, opacity: p }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: s.labelSmall, whiteSpace: "nowrap" }}>
            <span style={{ fontWeight: 700 }}>
              {i + 1}　{r.name}
            </span>
            <span style={{ color: theme.inkSoft }}>{format(interpolate(p, [0, 1], [0, r.value]))}</span>
          </div>
          <div style={{ height: 6 * s.u, marginTop: 6 * s.u, width: `${(r.value / max) * 100 * p}%`, background: r.color, borderRadius: 3 * s.u }} />
        </div>
      );
    })}
  </div>
);
