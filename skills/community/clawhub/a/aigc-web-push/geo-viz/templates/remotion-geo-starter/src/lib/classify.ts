import { quantileSorted } from "d3-array";
import * as chroma from "d3-scale-chromatic";
import { ckmeans } from "simple-statistics";

export const PALETTES: Record<string, (t: number) => string> = {
  YlGnBu: chroma.interpolateYlGnBu,
  Viridis: chroma.interpolateViridis,
  Magma: chroma.interpolateMagma,
  Blues: chroma.interpolateBlues,
  OrRd: chroma.interpolateOrRd,
  PuBuGn: chroma.interpolatePuBuGn,
  YlOrRd: chroma.interpolateYlOrRd,
};

/** Two significant figures, so the legend shows the exact numbers used for classing. */
const nice = (x: number) => {
  if (x === 0) return 0;
  const p = 10 ** (Math.floor(Math.log10(Math.abs(x))) - 1);
  return Math.round(x / p) * p;
};

const rawBreaks = (values: number[], k: number, method: string, manual: number[]): number[] => {
  const sorted = [...values].sort((a, b) => a - b);
  if (method === "threshold") {
    if (manual.length !== k - 1) throw new Error(`breaks needs ${k - 1} values for ${k} classes`);
    return manual;
  }
  if (method === "jenks") return ckmeans(sorted, k).slice(1).map((c) => c[0]);
  if (method === "equal") {
    const [lo, hi] = [sorted[0], sorted[sorted.length - 1]];
    return Array.from({ length: k - 1 }, (_, i) => lo + ((hi - lo) * (i + 1)) / k);
  }
  return Array.from({ length: k - 1 }, (_, i) => quantileSorted(sorted, (i + 1) / k)!);
};

/** Class breaks (k − 1 values); automatic methods are rounded to two significant figures when that keeps them distinct. */
export const breaksFor = (values: number[], k: number, method: string, manual: number[]): number[] => {
  const raw = rawBreaks(values, k, method, manual);
  if (method === "threshold") return raw;
  const rounded = raw.map(nice);
  return rounded.every((b, i) => i === 0 || b > rounded[i - 1]) ? rounded : raw;
};

/** Dark background: low classes sit close to the background, high classes are brightest. */
export const classColors = (palette: string, k: number) => {
  const ramp = PALETTES[palette] ?? chroma.interpolateYlGnBu;
  return Array.from({ length: k }, (_, i) => ramp(0.95 - (0.75 * i) / (k - 1)));
};

export const classOf = (v: number, breaks: number[]) => {
  let i = 0;
  while (i < breaks.length && v >= breaks[i]) i++;
  return i;
};

/** Legend text for class i: lower bound inclusive, and adjacent classes never share a number. */
export const rangeText = (i: number, breaks: number[], locale: string) => {
  const k = breaks.length + 1;
  const integer = breaks.every((b) => Number.isInteger(b));
  const f = new Intl.NumberFormat(locale, { maximumFractionDigits: integer ? 0 : 1 });
  const lo = i === 0 ? null : breaks[i - 1];
  const up = i === k - 1 ? null : breaks[i];
  if (lo === null) return `< ${f.format(up!)}`;
  if (up === null) return `≥ ${f.format(lo)}`;
  return Number.isInteger(up) && up >= 10 ? `${f.format(lo)}–${f.format(up - 1)}` : `${f.format(lo)}–<${f.format(up)}`;
};
