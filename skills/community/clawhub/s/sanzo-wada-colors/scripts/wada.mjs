export const WHITE = "#F8F3E8";
export const BLACK = "#2C2726";
export const TEXT = 4.5;
export const LARGE = 3;
export const FAR = 10;
export const SITE = "https://www.wada1933.com";
export const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

const PLACES = {
  "two-color": ["left", "right"],
  "three-color": ["left", "middle", "right"],
  "four-color": ["top", "left", "right", "bottom"],
};

const RGB_TO_XYZ = [
  [0.4360747, 0.3850649, 0.1430804],
  [0.2225045, 0.7168786, 0.0606169],
  [0.0139322, 0.0971045, 0.7141733],
];
const D50 = [0.96422, 1, 0.82521];
const DEGREE = Math.PI / 180;

const decode = level => (level <= 0.04045 ? level / 12.92 : ((level + 0.055) / 1.055) ** 2.4);
const linear = hex => [1, 3, 5].map(at => decode(parseInt(hex.slice(at, at + 2), 16) / 255));

export function readHex(text) {
  const digits = String(text).trim().replace(/^#/, "");
  if (/^[0-9a-f]{6}$/i.test(digits)) return `#${digits.toUpperCase()}`;
  if (/^[0-9a-f]{3}$/i.test(digits)) return `#${[...digits].map(d => d + d).join("").toUpperCase()}`;
  return null;
}

export function toLab(hex) {
  const rgb = linear(hex);
  const [x, y, z] = RGB_TO_XYZ.map((row, i) => row.reduce((sum, k, j) => sum + k * rgb[j], 0) / D50[i])
    .map(t => (t > 216 / 24389 ? Math.cbrt(t) : ((24389 / 27) * t + 16) / 116));
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}

export function toOklch(hex) {
  const [r, g, b] = linear(hex);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  const across = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s;
  const down = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s;
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, Math.hypot(across, down), (Math.atan2(down, across) / DEGREE + 360) % 360];
}

export function deltaE([l1, a1, b1], [l2, a2, b2]) {
  const middle = (Math.hypot(a1, b1) + Math.hypot(a2, b2)) / 2;
  const stretch = 1.5 - 0.5 * Math.sqrt(middle ** 7 / (middle ** 7 + 25 ** 7));
  const [p1, p2] = [a1 * stretch, a2 * stretch];
  const [c1, c2] = [Math.hypot(p1, b1), Math.hypot(p2, b2)];
  const [h1, h2] = [(Math.atan2(b1, p1) / DEGREE + 360) % 360, (Math.atan2(b2, p2) / DEGREE + 360) % 360];
  const colorless = c1 * c2 === 0;
  let turn = colorless ? 0 : h2 - h1;
  if (turn > 180) turn -= 360;
  if (turn < -180) turn += 360;
  const light = (l1 + l2) / 2;
  const chroma = (c1 + c2) / 2;
  let hue = h1 + h2;
  if (!colorless) hue = Math.abs(h1 - h2) <= 180 ? hue / 2 : hue < 360 ? hue / 2 + 180 : hue / 2 - 180;
  const t = 1 - 0.17 * Math.cos((hue - 30) * DEGREE) + 0.24 * Math.cos(2 * hue * DEGREE) + 0.32 * Math.cos((3 * hue + 6) * DEGREE) - 0.2 * Math.cos((4 * hue - 63) * DEGREE);
  const dl = (l2 - l1) / (1 + (0.015 * (light - 50) ** 2) / Math.sqrt(20 + (light - 50) ** 2));
  const dc = (c2 - c1) / (1 + 0.045 * chroma);
  const dh = (2 * Math.sqrt(c1 * c2) * Math.sin((turn / 2) * DEGREE)) / (1 + 0.015 * chroma * t);
  const twist = -2 * Math.sqrt(chroma ** 7 / (chroma ** 7 + 25 ** 7)) * Math.sin(60 * Math.exp(-(((hue - 275) / 25) ** 2)) * DEGREE);
  return Math.sqrt(dl ** 2 + dc ** 2 + dh ** 2 + twist * dc * dh);
}

export function contrast(first, second) {
  const luminance = hex => linear(hex).reduce((sum, value, i) => sum + value * [0.2126, 0.7152, 0.0722][i], 0);
  const [dark, light] = [luminance(first), luminance(second)].sort((a, b) => a - b);
  return (light + 0.05) / (dark + 0.05);
}

export const cut = value => Math.floor(value * 100) / 100;
export const ratio = value => `${cut(value).toFixed(2)}:1`;

export function table(text) {
  const rows = text.trim().split("\n").map(line => {
    const cells = [];
    for (const [, quoted, plain] of line.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)) cells.push(quoted === undefined ? plain : quoted.replaceAll('""', '"'));
    return cells;
  });
  const header = rows.shift();
  return rows.map(cells => Object.fromEntries(header.map((name, i) => [name, cells[i]])));
}

export function library(colorsCsv, combinationsCsv) {
  const colors = table(colorsCsv).map(c => ({ ...c, lab: toLab(c.hex), lch: toOklch(c.hex) }));
  const byId = new Map(colors.map(c => [c.id, c]));
  const combinations = table(combinationsCsv).map(row => {
    const shares = row.shares ? row.shares.split(" ").map(Number) : null;
    const type = row.id.replace(/-\d.*$/, "");
    const places = PLACES[type];
    return {
      id: row.id,
      type,
      number: row.modern_number ? Number(row.modern_number) : null,
      month: row.month ? Number(row.month) : null,
      colors: row.colors.split(" ").map((id, i) => ({ ...byId.get(id), place: places ? places[i] : shares ? (i ? `band ${i}` : "field") : null, share: shares ? shares[i] : null })),
    };
  });
  combinations.forEach(c => (c.character = character(c)));
  const ordered = Object.fromEntries(Object.keys(MOODS).map(mood => [mood, combinations.map(c => MOODS[mood](c.character)).sort((a, b) => a - b)]));
  combinations.forEach(c => (c.moods = Object.fromEntries(Object.entries(MOODS).map(([mood, score]) => [mood, ordered[mood].filter(v => v < score(c.character)).length / (combinations.length - 1)]))));
  return { colors, byId, combinations };
}

function character(combination) {
  const weights = combination.colors.map(c => c.share ?? 100 / combination.colors.length);
  const total = weights.reduce((sum, w) => sum + w, 0);
  const weighted = value => combination.colors.reduce((sum, c, i) => sum + (value(c.lch) * weights[i]) / total, 0);
  const lights = combination.colors.map(c => c.lch[0]);
  const hues = new Set(combination.colors.filter(c => c.lch[1] > 0.05).map(c => Math.floor(((c.lch[2] + 15) % 360) / 45)));
  return {
    light: weighted(([l]) => l),
    chroma: weighted(([, c]) => c),
    vivid: Math.max(...combination.colors.map(c => c.lch[1])),
    range: Math.max(...lights) - Math.min(...lights),
    warmth: weighted(([, c, h]) => c * Math.cos((h - 60) * DEGREE)),
    earth: weighted(([l, c, h]) => (h > 35 && h < 130 && c > 0.02 && c < 0.125 && l < 0.88 ? 1 : 0)),
    hues: hues.size,
  };
}

export const FAMILIES = ["red", "pink", "orange", "yellow", "brown", "olive", "green", "teal", "blue", "purple", "black", "gray", "white"];

export function portion(combination, family) {
  const weight = c => c.share ?? 100 / combination.colors.length;
  return combination.colors.filter(c => c.family === family).reduce((sum, c) => sum + weight(c), 0);
}

export const MOODS = {
  calm: c => -c.chroma - 0.5 * c.vivid - 0.1 * c.range,
  bold: c => c.chroma + 0.5 * c.vivid + 0.25 * c.range,
  light: c => c.light,
  dark: c => -c.light,
  warm: c => c.warmth,
  cool: c => -c.warmth,
  earthy: c => c.earth - 0.5 * c.chroma,
  playful: c => 0.1 * c.hues + c.chroma + 0.2 * c.light,
};

export function nearest(hex, colors, count = 3) {
  const lab = toLab(hex);
  return colors.map(c => ({ color: c, distance: deltaE(lab, c.lab) })).sort((a, b) => a.distance - b.distance).slice(0, count);
}

const STRONG = 0.8;

export const strongest = combination => Object.keys(MOODS).filter(mood => combination.moods[mood] >= STRONG);

export function closeness(distance) {
  if (distance < 2.5) return "looks the same";
  if (distance < 5) return "very close";
  if (distance < FAR) return "close, with a visible difference";
  if (distance < 16) return "only the same family";
  return "not close";
}

export function place(combination, hex) {
  const [{ color: stand, distance }] = nearest(hex, combination.colors, 1);
  return { ...combination, stand, distance, colors: combination.colors.map(c => (c.id === stand.id ? { ...c, brand: hex } : c)) };
}

export function readable(combination, ratio = TEXT) {
  const own = combination.colors.map(c => ({ name: c.brand ? "your color" : c.english, hex: c.brand ?? c.hex, added: false, yours: Boolean(c.brand) }));
  const extra = [["White", WHITE], ["Black", BLACK]].filter(([, hex]) => own.every(c => c.hex !== hex)).map(([name, hex]) => ({ name, hex, added: true, yours: false }));
  const all = [...own, ...extra];
  const pairs = [];
  all.forEach((a, i) => all.slice(i + 1).forEach(b => {
    const value = contrast(a.hex, b.hex);
    if (value >= ratio && !(a.added && b.added)) pairs.push({ colors: [a, b], ratio: value, added: a.added || b.added, yours: a.yours || b.yours });
  }));
  return pairs.sort((a, b) => a.added - b.added || b.yours - a.yours || b.ratio - a.ratio);
}

export const readsAlone = combination => readable(combination).some(pair => !pair.added);

const CHOICES = 6;

export function closest(combinations, hex) {
  const placed = combinations.map(c => place(c, hex)).sort((a, b) => a.distance - b.distance);
  if (!placed.length) return placed;
  const reach = Math.max(placed[0].distance + 3, 8, placed[Math.min(CHOICES, placed.length) - 1].distance);
  return placed.filter(c => c.distance <= reach);
}

export function grounds(combination) {
  const pairs = readable(combination, LARGE);
  return combination.colors.map(color => {
    const ground = color.brand ?? color.hex;
    const on = pairs.filter(p => p.colors.some(k => !k.added && k.hex === ground)).map(p => ({ ...p.colors.find(k => k.hex !== ground), ratio: p.ratio }));
    return { color, text: on.filter(k => k.ratio >= TEXT), large: on.filter(k => k.ratio < TEXT) };
  });
}

function shuffled(items, seed) {
  let state = seed >>> 0 || 1;
  const next = () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const list = [...items];
  for (let i = list.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [list[i], list[j]] = [list[j], list[i]];
  }
  return list;
}

export function pick(book, { near = null, has = [], family = null, count = null, month = null, moods = [], text = false, limit = 8, seed = 1 } = {}) {
  let found = book.combinations.filter(c =>
    (!count || c.colors.length === count) &&
    (!month || c.month === month) &&
    has.every(id => c.colors.some(color => color.id === id)) &&
    (!family || portion(c, family) > 0));
  if (near) found = closest(found, near);
  if (text) found = found.filter(readsAlone);
  const mood = c => (moods.length ? Math.min(...moods.map(name => c.moods[name])) : 0);
  if (near) {
    if (moods.length) found.sort((a, b) => mood(b) - mood(a) || a.distance - b.distance);
    return { total: found.length, results: found.slice(0, limit), closest: nearest(near, book.colors), ranked: true };
  }
  if (moods.length) {
    const best = [...found].sort((a, b) => mood(b) - mood(a));
    const fitting = best.filter(c => mood(c) >= STRONG);
    if (fitting.length < limit) return { total: best.length, results: best.slice(0, limit), closest: null, ranked: true };
    found = fitting;
  }
  return { total: found.length, results: (found.length > limit ? shuffled(found, seed) : found).slice(0, limit), closest: null, ranked: false };
}

export function css(combination) {
  const lines = combination.colors.map(c => (c.brand ? `  --brand: ${c.brand};` : `  --${c.id}: ${c.hex};`));
  return `:root {\n${lines.join("\n")}\n}`;
}

export function label(combination) {
  const number = combination.id.match(/\d+/)[0];
  if (combination.month) return `Card ${number}, ${MONTHS[combination.month - 1]}`;
  if (combination.id.startsWith("plate")) return `Composition plate ${number}`;
  const edition = combination.id.endsWith("-first") ? " of the first edition" : "";
  return `${combination.type[0].toUpperCase()}${combination.type.slice(1)} ${number}${edition}`;
}

export const link = combination => `${SITE}/combinations/${combination.id}`;
