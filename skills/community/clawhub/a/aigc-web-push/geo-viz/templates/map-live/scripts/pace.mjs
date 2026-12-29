/** 节奏规则：与 references/map-live.md 一致。 */

export const PACE_SEC_PER_KM = {
  slow: 25,
  normal: 12,
  fast: 5,
};

export const MIN_DURATION_SEC = 60;
export const MAX_SEC_PER_KM_WARN = 40;
export const MIN_SHOT_SEC = 3;
export const ALLOWED_SHOT_MODES = ["overview", "approach", "street3d", "wide"];
export const ALLOWED_SKINS = [
  "plane",
  "satellite",
  "satellite3d",
  "building3d",
  "street",
];

/** 主题名 → 高德官方样式；成片配色尽量与片主题一致 */
export const THEME_MAP_STYLES = {
  light: "amap://styles/normal",
  normal: "amap://styles/normal",
  fresh: "amap://styles/fresh",
  whitesmoke: "amap://styles/whitesmoke",
  grey: "amap://styles/grey",
  dark: "amap://styles/dark",
  darkblue: "amap://styles/darkblue",
  blue: "amap://styles/blue",
  macaron: "amap://styles/macaron",
  wine: "amap://styles/wine",
};

/** north=上北下南；follow=沿路线转向；auto=全景/拉开北朝上，贴地段才转 */
export const ALLOWED_HEADING_MODES = ["north", "follow", "auto"];

/** 路径规划方式（对应 JS：Driving / Walking / Riding） */
export const ALLOWED_TRAVEL_MODES = ["driving", "walking", "riding"];

export const DEFAULT_SHOTS = [
  { mode: "overview", weight: 0.2, skin: "plane" },
  { mode: "approach", weight: 0.25, skin: "satellite" },
  { mode: "street3d", weight: 0.4, skin: "street" },
  { mode: "wide", weight: 0.15, skin: "satellite3d" },
];

export function resolveMapStyle(brief) {
  if (brief.mapStyle && String(brief.mapStyle).trim()) {
    return String(brief.mapStyle).trim();
  }
  const theme = String(brief.theme || brief.mapTheme || "normal").toLowerCase();
  return THEME_MAP_STYLES[theme] || THEME_MAP_STYLES.normal;
}

export function resolveHeadingMode(brief) {
  const m = String(brief.headingMode || "auto").toLowerCase();
  return ALLOWED_HEADING_MODES.includes(m) ? m : "auto";
}

export function resolveTravelMode(brief) {
  const m = String(brief.travelMode || brief.mode || "driving").toLowerCase();
  return ALLOWED_TRAVEL_MODES.includes(m) ? m : "driving";
}

export function normalizeStops(stops) {
  if (!Array.isArray(stops) || !stops.length) return [];
  return stops
    .map((s, i) => {
      if (!s || typeof s !== "object") return null;
      const name = String(s.name || s.title || `途经${i + 1}`).trim();
      const address = String(s.address || s.from || "").trim();
      let lngLat = null;
      if (Array.isArray(s.lngLat) && s.lngLat.length === 2) {
        lngLat = [Number(s.lngLat[0]), Number(s.lngLat[1])];
      } else if (Array.isArray(s.location) && s.location.length === 2) {
        lngLat = [Number(s.location[0]), Number(s.location[1])];
      }
      if (lngLat && (Number.isNaN(lngLat[0]) || Number.isNaN(lngLat[1]))) lngLat = null;
      if (!name && !address && !lngLat) return null;
      return { name: name || address || `途经${i + 1}`, address, lngLat };
    })
    .filter(Boolean);
}

export function resolveDurationSec(brief, distanceKm) {
  const km = Math.max(0, Number(distanceKm) || 0);
  const paceName = brief.pace || "normal";
  const pace = PACE_SEC_PER_KM[paceName] ? paceName : null;
  const secPerKm = pace ? PACE_SEC_PER_KM[pace] : PACE_SEC_PER_KM.normal;
  const floor = Math.max(MIN_DURATION_SEC, Math.round(km * secPerKm));
  if (brief.durationSec != null && brief.durationSec !== "") {
    return {
      durationSec: Number(brief.durationSec),
      pace: pace || "normal",
      paceValid: !!pace,
      secPerKm,
      floor,
      explicit: true,
    };
  }
  return {
    durationSec: floor,
    pace: pace || "normal",
    paceValid: pace != null || brief.pace == null || brief.pace === "",
    secPerKm,
    floor,
    explicit: false,
  };
}

export function normalizeSkin(skin, fallback = "plane") {
  return ALLOWED_SKINS.includes(skin) ? skin : fallback;
}

export function normalizeShots(shots) {
  const list =
    Array.isArray(shots) && shots.length
      ? shots.map((s) => ({
          mode: s.mode,
          weight: Number(s.weight),
          skin: s.skin,
        }))
      : DEFAULT_SHOTS.map((s) => ({ ...s }));
  const sum = list.reduce((a, s) => a + (s.weight > 0 ? s.weight : 0), 0);
  if (!(sum > 0)) {
    return DEFAULT_SHOTS.map((s) => ({ ...s }));
  }
  return list.map((s) => ({
    mode: s.mode,
    weight: (s.weight > 0 ? s.weight : 0) / sum,
    skin: normalizeSkin(s.skin, "plane"),
  }));
}

/**
 * @returns {{ errors: string[], warnings: string[], shots: object[], resolved: object|null, km: number|null, timelineMode?: boolean }}
 */
export function validateBrief(brief, distanceKm) {
  const errors = [];
  const warnings = [];

  if (!brief || typeof brief !== "object") {
    return { errors: ["brief 无效"], warnings, shots: [], stops: [], resolved: null, km: null };
  }

  // 关键帧时间轴模式：不要求 from/to；路线模式仍要起终点
  const timelineMode =
    Array.isArray(brief.timeline) && brief.timeline.length >= 2;
  if (!timelineMode) {
    if (!String(brief.from || "").trim()) errors.push("brief 需要 from（或改用 timeline 关键帧）");
    if (!String(brief.to || "").trim()) errors.push("brief 需要 to（或改用 timeline 关键帧）");
  }

  if (brief.pace != null && brief.pace !== "" && !PACE_SEC_PER_KM[brief.pace]) {
    errors.push(`未知 pace: ${brief.pace}（slow|normal|fast）`);
  }
  if (brief.pace === "fast" && !brief.preview) {
    errors.push('pace 为 fast 时必须 "preview": true');
  }

  if (brief.mapMode != null && brief.mapMode !== "" && !ALLOWED_SKINS.includes(brief.mapMode)) {
    errors.push(`未知 mapMode: ${brief.mapMode}（${ALLOWED_SKINS.join("|")}）`);
  }
  if (brief.theme != null && brief.theme !== "") {
    const th = String(brief.theme).toLowerCase();
    if (!THEME_MAP_STYLES[th] && !(brief.mapStyle && String(brief.mapStyle).trim())) {
      errors.push(
        `未知 theme: ${brief.theme}（${Object.keys(THEME_MAP_STYLES).join("|")}），或改用 mapStyle`
      );
    }
  }
  if (brief.headingMode != null && brief.headingMode !== "") {
    const hm = String(brief.headingMode).toLowerCase();
    if (!ALLOWED_HEADING_MODES.includes(hm)) {
      errors.push(`未知 headingMode: ${brief.headingMode}（north|follow|auto）`);
    }
  }
  if (brief.travelMode != null && brief.travelMode !== "") {
    const tm = String(brief.travelMode).toLowerCase();
    if (!ALLOWED_TRAVEL_MODES.includes(tm)) {
      errors.push(`未知 travelMode: ${brief.travelMode}（driving|walking|riding）`);
    }
  }
  if (brief.mode != null && brief.mode !== "" && brief.travelMode == null) {
    const tm = String(brief.mode).toLowerCase();
    if (!ALLOWED_TRAVEL_MODES.includes(tm)) {
      errors.push(`未知 mode: ${brief.mode}（请用 travelMode: driving|walking|riding）`);
    }
  }
  if (brief.traffic != null && typeof brief.traffic !== "boolean") {
    errors.push('traffic 须为 boolean（是否叠加路况层）');
  }
  if (brief.roadNet != null && typeof brief.roadNet !== "boolean") {
    errors.push('roadNet 须为 boolean（卫星图上是否叠加高德路网注记）');
  }
  if (brief.poi != null && typeof brief.poi !== "boolean") {
    errors.push('poi 须为 boolean（矢量底图上是否显示 POI）');
  }
  const stops = normalizeStops(brief.stops);
  if (Array.isArray(brief.stops) && brief.stops.length && !stops.length) {
    warnings.push("stops 未能解析出有效标注，已忽略");
  }

  // 时间轴模式：shots 可选（路线配方）；无 shots 时不要塞默认四段去报错
  const shots = timelineMode
    ? Array.isArray(brief.shots) && brief.shots.length
      ? normalizeShots(brief.shots)
      : []
    : normalizeShots(brief.shots);
  for (const s of shots) {
    if (!ALLOWED_SHOT_MODES.includes(s.mode)) {
      errors.push(`未知 shots.mode: ${s.mode}`);
    }
    if (!(s.weight > 0)) errors.push(`shots.mode=${s.mode} 权重无效`);
    if (s.skin && !ALLOWED_SKINS.includes(s.skin)) {
      errors.push(`未知 shots.skin: ${s.skin}`);
    }
  }

  if (timelineMode) {
    // 详细关键帧校验在 timeline.mjs；此处只放行 from/to
    if (brief.durationSec != null) {
      const d = Number(brief.durationSec);
      if (!(d >= MIN_DURATION_SEC)) {
        errors.push(`durationSec=${d} 低于最短 ${MIN_DURATION_SEC} 秒`);
      }
    }
    return {
      errors,
      warnings,
      shots,
      stops,
      resolved: brief.durationSec != null
        ? {
            durationSec: Number(brief.durationSec),
            pace: brief.pace || "normal",
            paceValid: true,
            secPerKm: PACE_SEC_PER_KM[brief.pace] || PACE_SEC_PER_KM.normal,
            floor: MIN_DURATION_SEC,
            explicit: true,
          }
        : null,
      km: null,
      timelineMode: true,
    };
  }

  const km =
    distanceKm != null && distanceKm !== ""
      ? Number(distanceKm)
      : brief.distanceKm != null
        ? Number(brief.distanceKm)
        : brief._meta?.distanceKm != null
          ? Number(brief._meta.distanceKm)
          : null;

  let resolved = null;
  if (km == null || Number.isNaN(km) || km < 0) {
    warnings.push("未提供 distanceKm；有里程后按秒/公里复核节奏");
    if (brief.durationSec != null) {
      const d = Number(brief.durationSec);
      if (!(d >= MIN_DURATION_SEC)) {
        errors.push(`durationSec=${d} 低于最短 ${MIN_DURATION_SEC} 秒`);
      }
      for (const s of shots) {
        if (d * s.weight < MIN_SHOT_SEC) {
          errors.push(`镜头 ${s.mode} 约 ${(d * s.weight).toFixed(1)}s，须 ≥ ${MIN_SHOT_SEC}s`);
        }
      }
    }
    return { errors, warnings, shots, stops, resolved: null, km: null, timelineMode: false };
  }

  resolved = resolveDurationSec(brief, km);
  if (resolved.explicit && resolved.durationSec < resolved.floor) {
    errors.push(
      `durationSec=${resolved.durationSec} 偏快：${km.toFixed(2)} km × ${resolved.secPerKm}s/km，至少 ${resolved.floor}s`
    );
  }
  if (!resolved.explicit && resolved.durationSec < MIN_DURATION_SEC) {
    errors.push(`推算时长 ${resolved.durationSec}s 低于 ${MIN_DURATION_SEC}s`);
  }
  if (resolved.durationSec > km * MAX_SEC_PER_KM_WARN) {
    warnings.push(
      `durationSec=${resolved.durationSec} 相对 ${km.toFixed(2)} km 可能过慢（>${MAX_SEC_PER_KM_WARN}s/km）`
    );
  }
  for (const s of shots) {
    const seg = resolved.durationSec * s.weight;
    if (seg < MIN_SHOT_SEC) {
      errors.push(`镜头 ${s.mode} 约 ${seg.toFixed(1)}s，须 ≥ ${MIN_SHOT_SEC}s`);
    }
  }

  return { errors, warnings, shots, stops, resolved, km, timelineMode: false };
}
