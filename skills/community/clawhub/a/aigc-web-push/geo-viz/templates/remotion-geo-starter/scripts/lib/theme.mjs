// Film palette: one preset (picked to suit the topic) plus optional colour overrides, shared by every shot,
// the title cards, the HyperFrames export and the data scripts.

/** @typedef {{ bg: string, ink: string, accent: string, accent2: string, highlight: string, land: string, landEdge: string, ocean0: string, ocean1: string, water: string, noData: string, series: string[] }} Palette */

/** @type {Record<string, Palette>} */
export const PRESETS = {
  // Deep navy, warm orange + cyan. Technology, global networks, logistics, the default.
  midnight: {
    bg: "#0d1b2a", ink: "#f4f1ea", accent: "#ff7a3d", accent2: "#46c8ff", highlight: "#f2c14e",
    land: "#22364d", landEdge: "#2f4a66", ocean0: "#14304d", ocean1: "#081523", water: "#6cc4ff", noData: "#3a4656",
    series: ["#ff7a3d", "#5fb3ff", "#f2c14e", "#7bd88f", "#c792ea", "#4fd1c5"],
  },
  // Neutral charcoal, red + pale blue. News, politics, conflict, disasters.
  charcoal: {
    bg: "#151515", ink: "#f2f2f2", accent: "#e63946", accent2: "#8ecae6", highlight: "#ffd166",
    land: "#2b2b2b", landEdge: "#404040", ocean0: "#1e1e1e", ocean1: "#0b0b0b", water: "#7fb8e0", noData: "#474747",
    series: ["#e63946", "#8ecae6", "#ffd166", "#90be6d", "#b5a1e6", "#f4a261"],
  },
  // Dark green, amber + mint. Environment, ecology, agriculture, rivers, climate.
  forest: {
    bg: "#0f1f19", ink: "#eef3ea", accent: "#f2b134", accent2: "#5fd3a5", highlight: "#f7d774",
    land: "#1f3a2e", landEdge: "#2c4f3f", ocean0: "#123344", ocean1: "#08202b", water: "#6cc4ff", noData: "#3b4a44",
    series: ["#f2b134", "#5fd3a5", "#e9724c", "#7fb8e6", "#c3a6e0", "#d9e37a"],
  },
  // Dark violet, pink + sky blue. Culture, tourism, consumer brands, entertainment.
  dusk: {
    bg: "#1a1330", ink: "#f5f0fa", accent: "#ff6b9a", accent2: "#6fd6ff", highlight: "#ffd36e",
    land: "#2e2550", landEdge: "#43386b", ocean0: "#221a40", ocean1: "#110c22", water: "#7fd0ff", noData: "#45405a",
    series: ["#ff6b9a", "#6fd6ff", "#ffd36e", "#8be08b", "#c39bff", "#ff9f5a"],
  },
  // Warm paper, dark ink, vermilion + blue. Reports, explainers, education, print-like editorial.
  paper: {
    bg: "#f4efe6", ink: "#1d232b", accent: "#d9480f", accent2: "#1971c2", highlight: "#f59f00",
    land: "#e2dacb", landEdge: "#c2b6a2", ocean0: "#dfe8ec", ocean1: "#c9d7de", water: "#2f7fc1", noData: "#d2cbbf",
    series: ["#d9480f", "#1971c2", "#e8a400", "#2f9e44", "#7048e8", "#0c8599"],
  },
};

export const DEFAULT_PRESET = "midnight";
const COLOR_KEYS = ["bg", "ink", "accent", "accent2", "highlight", "land", "landEdge", "ocean0", "ocean1", "water", "noData"];
const HEX = /^#[0-9a-f]{6}$/i;

const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const hex = (c) => `#${c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("")}`;
/** Blend a toward b by t (0 = a, 1 = b). */
export const mix = (a, b, t) => hex(rgb(a).map((v, i) => v + (rgb(b)[i] - v) * t));
export const alpha = (color, a) => `rgba(${rgb(color).join(",")},${a})`;
const luminance = (color) => {
  const [r, g, b] = rgb(color).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};

/** Text over photos, satellite imagery and renders: always light ink on a dark halo, whatever the film palette. */
const IMAGERY = { ink: "#f4f1ea", inkSoft: alpha("#f4f1ea", 0.72), inkFaint: alpha("#f4f1ea", 0.45), halo: "rgba(8,16,26,0.85)" };

/**
 * Resolve `scenes.config.json` → `theme` into the full palette.
 * @param {{ preset?: string, colors?: Partial<Palette> } | undefined} cfg
 */
export const resolveTheme = (cfg = {}) => {
  const where = "scenes.config.json theme";
  for (const k of Object.keys(cfg)) if (k !== "preset" && k !== "colors") throw new Error(`${where}: unknown field "${k}" (preset, colors)`);
  const name = cfg.preset ?? DEFAULT_PRESET;
  const base = PRESETS[name];
  if (!base) throw new Error(`${where}.preset: "${name}" is not one of ${Object.keys(PRESETS).join(", ")}`);
  const over = cfg.colors ?? {};
  for (const [k, v] of Object.entries(over)) {
    if (k === "series") {
      if (!Array.isArray(v) || v.length < 3 || !v.every((c) => HEX.test(c))) throw new Error(`${where}.colors.series: at least 3 colours as "#rrggbb"`);
    } else if (!COLOR_KEYS.includes(k)) {
      throw new Error(`${where}.colors: unknown colour "${k}" (${[...COLOR_KEYS, "series"].join(", ")})`);
    } else if (typeof v !== "string" || !HEX.test(v)) {
      throw new Error(`${where}.colors.${k}: "#rrggbb", got ${JSON.stringify(v)}`);
    }
  }
  const p = { ...base, ...over };
  const light = luminance(p.bg) > 0.4;
  if (Math.abs(luminance(p.bg) - luminance(p.ink)) < 0.35) throw new Error(`${where}: ink ${p.ink} is too close to bg ${p.bg} to read`);
  return {
    preset: name,
    light,
    ...p,
    inkSoft: alpha(p.ink, 0.72),
    inkFaint: alpha(p.ink, 0.45),
    /** Centre and edge of the radial background behind map shots. */
    bgGlow: light ? mix(p.bg, "#ffffff", 0.55) : mix(p.bg, p.accent2, 0.07),
    bgDeep: light ? mix(p.bg, p.ink, 0.07) : mix(p.bg, "#000000", 0.55),
    /** Soft outline behind text and labels so they read over any map colour. */
    halo: light ? alpha(mix(p.bg, "#ffffff", 0.3), 0.9) : alpha(mix(p.bg, "#000000", 0.4), 0.85),
    /** Small bright marks: comet heads, marker rings, station dots. */
    glint: light ? p.ink : "#ffffff",
    /** Accents for small marks (dots, thin lines): paler on dark grounds, as they are on light ones. */
    accentTint: light ? p.accent : mix(p.accent, "#ffffff", 0.6),
    accent2Tint: light ? mix(p.accent2, p.ink, 0.35) : mix(p.accent2, "#ffffff", 0.55),
    imagery: IMAGERY,
  };
};
