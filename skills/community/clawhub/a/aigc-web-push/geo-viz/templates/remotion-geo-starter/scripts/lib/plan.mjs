// Fixed-plate camera planning (Web Mercator, 512 px tiles, pitch handled by MapLibre itself).
// A plan is consumed by the Remotion scene: the live map is rendered once at plateZoom on a
// plate larger than the viewport, then moved per frame with CSS translate + scale (scale <= 1).

export const TILE_SIZE = 512;
export const MAX_PLATE = 4096;

const clampLat = (lat) => Math.max(-85.0511, Math.min(85.0511, lat));

export const project = ([lng, lat], z) => {
  const size = TILE_SIZE * 2 ** z;
  const s = Math.sin((clampLat(lat) * Math.PI) / 180);
  return {
    x: ((lng + 180) / 360) * size,
    y: (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * size,
  };
};

export const unproject = ({ x, y }, z) => {
  const size = TILE_SIZE * 2 ** z;
  const lng = (x / size) * 360 - 180;
  const n = Math.PI - (2 * Math.PI * y) / size;
  const lat = (180 / Math.PI) * Math.atan(0.5 * (Math.exp(n) - Math.exp(-n)));
  return [lng, lat];
};

export const bboxOf = (coords) => {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  for (const [x, y] of coords) {
    w = Math.min(w, x); s = Math.min(s, y); e = Math.max(e, x); n = Math.max(n, y);
  }
  return [w, s, e, n];
};

export const fitZoom = ([w, s, e, n], width, height, padding) => {
  const a = project([w, n], 0);
  const b = project([e, s], 0);
  const zx = Math.log2((width - 2 * padding) / Math.max(b.x - a.x, 1e-9));
  const zy = Math.log2((height - 2 * padding) / Math.max(b.y - a.y, 1e-9));
  return Math.min(zx, zy);
};

const plateSize = (width, height) => {
  const factor = Math.min(2, MAX_PLATE / width, MAX_PLATE / height);
  return { factor, plateWidth: Math.round(width * factor), plateHeight: Math.round(height * factor) };
};

const toPlate = (lngLat, zoom, plateCenter, plateZoom, plateWidth, plateHeight) => {
  const p = project(lngLat, plateZoom);
  const c = project(plateCenter, plateZoom);
  return { x: p.x - c.x + plateWidth / 2, y: p.y - c.y + plateHeight / 2, scale: 2 ** (zoom - plateZoom) };
};

export const assertCovered = (plan) => {
  const { width, height, plateWidth, plateHeight, keyframes } = plan;
  for (const k of keyframes) {
    if (k.scale > 1 + 1e-6) throw new Error(`plan: keyframe scale ${k.scale.toFixed(3)} > 1 would upscale the plate (blurry)`);
    const hw = width / 2 / k.scale;
    const hh = height / 2 / k.scale;
    if (k.x - hw < -0.5 || k.y - hh < -0.5 || k.x + hw > plateWidth + 0.5 || k.y + hh > plateHeight + 0.5) {
      throw new Error(
        `plan: keyframe ${JSON.stringify(k)} exposes the plate edge. Reduce the zoom range or split the shot into two plates.`,
      );
    }
  }
};

const plateBBox = (plan) => {
  const c = project(plan.plateCenter, plan.plateZoom);
  const nw = unproject({ x: c.x - plan.plateWidth / 2, y: c.y - plan.plateHeight / 2 }, plan.plateZoom);
  const se = unproject({ x: c.x + plan.plateWidth / 2, y: c.y + plan.plateHeight / 2 }, plan.plateZoom);
  return [nw[0], se[1], se[0], nw[1]];
};

/**
 * Route shot: start framed on the whole route, end pushed in on `focus`.
 * The end zoom is capped so that the start frame still fits inside the plate.
 */
export const planRoute = ({ width, height, routeCoords, focus, endZoom = null, padding }) => {
  const pad = padding ?? Math.round(Math.min(width, height) * 0.14);
  const { factor, plateWidth, plateHeight } = plateSize(width, height);
  const bbox = bboxOf(routeCoords);
  const startZoom = fitZoom(bbox, width, height, pad);
  const maxPush = Math.log2(factor) * 0.92;
  const wantEnd = endZoom ?? startZoom + maxPush;
  const plateZoom = Math.min(wantEnd, startZoom + maxPush);
  const a = project([bbox[0], bbox[3]], plateZoom);
  const b = project([bbox[2], bbox[1]], plateZoom);
  const startCenter = unproject({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, plateZoom);

  // Plate centre: middle of the union of both viewport rectangles, so the push stays inside.
  const sc = project(startCenter, plateZoom);
  const fc = project(focus, plateZoom);
  const startHalf = { w: width / 2 / 2 ** (startZoom - plateZoom), h: height / 2 / 2 ** (startZoom - plateZoom) };
  const endHalf = { w: width / 2, h: height / 2 };
  const minX = Math.min(sc.x - startHalf.w, fc.x - endHalf.w);
  const maxX = Math.max(sc.x + startHalf.w, fc.x + endHalf.w);
  const minY = Math.min(sc.y - startHalf.h, fc.y - endHalf.h);
  const maxY = Math.max(sc.y + startHalf.h, fc.y + endHalf.h);
  const slackX = plateWidth / 2 - startHalf.w;
  const slackY = plateHeight / 2 - startHalf.h;
  const pcx = Math.min(Math.max((minX + maxX) / 2, sc.x - slackX), sc.x + slackX);
  const pcy = Math.min(Math.max((minY + maxY) / 2, sc.y - slackY), sc.y + slackY);
  const plateCenter = unproject({ x: pcx, y: pcy }, plateZoom);

  // If the focus is too far from the route centre, slide the end camera toward it only as far as the plate allows.
  let endCenter = focus;
  const clampEnd = () => {
    const c = project(plateCenter, plateZoom);
    const p = project(endCenter, plateZoom);
    const x = Math.min(Math.max(p.x, c.x - plateWidth / 2 + endHalf.w), c.x + plateWidth / 2 - endHalf.w);
    const y = Math.min(Math.max(p.y, c.y - plateHeight / 2 + endHalf.h), c.y + plateHeight / 2 - endHalf.h);
    endCenter = unproject({ x, y }, plateZoom);
  };
  clampEnd();

  const plan = {
    kind: "route",
    width, height, plateWidth, plateHeight, plateZoom, plateCenter, pitch: 0, bearing: 0,
    keyframes: [
      toPlate(startCenter, startZoom, plateCenter, plateZoom, plateWidth, plateHeight),
      toPlate(endCenter, plateZoom, plateCenter, plateZoom, plateWidth, plateHeight),
    ],
  };
  assertCovered(plan);
  return { ...plan, bbox: plateBBox(plan) };
};

/** Terrain shot: pitched plate rendered once, gentle push-in by `pushZoom`. */
export const planTerrain = ({ width, height, center, zoom, pitch, bearing, pushZoom }) => {
  const { factor, plateWidth, plateHeight } = plateSize(width, height);
  const push = Math.min(pushZoom, Math.log2(factor) * 0.92);
  const plan = {
    kind: "terrain",
    width, height, plateWidth, plateHeight, plateZoom: zoom, plateCenter: center, pitch, bearing,
    keyframes: [
      { x: plateWidth / 2, y: plateHeight / 2, scale: 2 ** -push },
      { x: plateWidth / 2, y: plateHeight / 2, scale: 1 },
    ],
  };
  assertCovered(plan);
  return { ...plan, bbox: plateBBox(plan) };
};

export const tilesForBBox = ([w, s, e, n], z) => {
  const n2 = 2 ** z;
  const tx = (lng) => Math.floor(((lng + 180) / 360) * n2);
  const ty = (lat) => {
    const r = (clampLat(lat) * Math.PI) / 180;
    return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n2);
  };
  const out = [];
  const x0 = Math.max(0, tx(w)), x1 = Math.min(n2 - 1, tx(e));
  const y0 = Math.max(0, ty(n)), y1 = Math.min(n2 - 1, ty(s));
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) out.push({ z, x, y });
  return out;
};

export const growBBox = ([w, s, e, n], k) => {
  const cx = (w + e) / 2, cy = (s + n) / 2;
  const hw = ((e - w) / 2) * k, hh = ((n - s) / 2) * k;
  return [cx - hw, Math.max(-85, cy - hh), cx + hw, Math.min(85, cy + hh)];
};

export const unionBBox = (boxes) => [
  Math.min(...boxes.map((b) => b[0])),
  Math.min(...boxes.map((b) => b[1])),
  Math.max(...boxes.map((b) => b[2])),
  Math.max(...boxes.map((b) => b[3])),
];

/** Chaikin corner cutting: straight-then-corner control points become a continuous curve (endpoints kept). */
export const chaikin = (pts, passes = 3) => {
  let p = pts;
  for (let k = 0; k < passes; k++) {
    const out = [p[0]];
    for (let i = 0; i < p.length - 1; i++) {
      const [a, b] = [p[i], p[i + 1]];
      out.push([0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]], [0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]]);
    }
    out.push(p[p.length - 1]);
    p = out;
  }
  return p;
};
