// Film timing, shared by src/Root.tsx, the Film composition and the scripts, so every consumer agrees on
// when each shot starts. A transition overlaps the end of one shot with the start of the next.

export const FPS = 30;

/** Transition into a shot → what the viewer sees. */
export const TRANSITIONS = {
  cut: "硬切",
  fade: "叠化",
  dip: "经暗场过渡",
  flash: "闪白",
  "push-left": "向左推移",
  "push-right": "向右推移",
  "push-up": "向上推移",
  "zoom-in": "推进穿越",
  "zoom-out": "拉远穿越",
  wipe: "斜向划变",
  iris: "圆形展开",
};

/**
 * Shader transitions (HyperFrames' @hyperframes/shader-transitions) → what the viewer sees, and the transition the
 * Remotion Film plays instead. The HyperFrames export renders the shader.
 */
export const SHADERS = {
  "whip-pan": { label: "甩镜（快速横摇模糊）", fallback: "push-left" },
  "cinematic-zoom": { label: "径向模糊推进", fallback: "zoom-in" },
  "gravitational-lens": { label: "引力透镜扭曲", fallback: "zoom-in" },
  "swirl-vortex": { label: "漩涡卷入", fallback: "zoom-in" },
  "sdf-iris": { label: "光圈展开", fallback: "iris" },
  "light-leak": { label: "漏光", fallback: "flash" },
  "flash-through-white": { label: "穿过白光", fallback: "flash" },
  "ridged-burn": { label: "湍流烧穿", fallback: "dip" },
  "domain-warp": { label: "分形噪声溶解", fallback: "fade" },
  "cross-warp-morph": { label: "交叉扭曲变形", fallback: "fade" },
  "ripple-waves": { label: "同心水波", fallback: "fade" },
  "thermal-distortion": { label: "热浪扭曲", fallback: "fade" },
  "chromatic-split": { label: "色散分离", fallback: "fade" },
  glitch: { label: "数字故障", fallback: "fade" },
};

const DEFAULT_TRANSITION = { type: "fade", seconds: 0.8 };
const CARD_FIELDS = ["title", "subtitle", "note", "seconds", "center", "visual", "image"];
/** Card backdrop: clean (default), image (local public/ path), or globe (Blue Marble). */
const CARD_VISUALS = ["clean", "image", "globe"];

/**
 * The scenes.config.json sections a scene reads: its "data" sections plus "config" (sections it reads without fetching).
 * @param {{data: string[], config?: string[]}} scene
 * @param {Record<string, any>} cfg
 * @returns {string[]}
 */
export function sceneSections(scene, cfg) {
  return [...scene.data, ...(scene.config ?? [])].map((k) => Object.keys(cfg).find((c) => c.toLowerCase() === k)).filter(Boolean);
}

/**
 * scene-list.json with each scene's final length. A scene with "secondsFrom": "<section>" takes `seconds` from that
 * section of scenes.config.json when it is set (a flight's length has to fit its route), else its own default.
 * A scene with "sourceFrom": "<section>" takes its source from that section's basemap and its scale from its
 * `scale` or camera. `sample` is true when a section it reads holds example numbers. Everything that needs a scene's length, source or scale reads it through here.
 * @template {{id: string, seconds: number, data: string[], config?: string[], secondsFrom?: string, sourceFrom?: string}} S
 * @param {S[]} sceneList
 * @param {Record<string, any>} cfg
 * @returns {(S & {sample: boolean})[]}
 */
export function resolveScenes(sceneList, cfg) {
  return sceneList.map((s) => {
    const sample = sceneSections(s, cfg).some((k) => cfg[k].sample === true);
    const v = s.secondsFrom ? cfg[s.secondsFrom]?.seconds : undefined;
    if (v !== undefined && (typeof v !== "number" || v < 4 || v > 60)) throw new Error(`scenes.config.json "${s.secondsFrom}.seconds": between 4 and 60 (${s.id} lasts this long)`);
    const c = s.sourceFrom ? cfg[s.sourceFrom] : undefined;
    return { ...s, sample, ...(v !== undefined ? { seconds: v } : {}), ...(c ? { source: ["imagery", "terrain"].includes(c.basemap) ? "imagery" : "map", scale: c.scale ?? cameraScale(c) ?? s.scale } : {}) };
  });
}

/** Scale range of a configured camera (keyframes with a zoom, or framing an outline); null when the data decides it. */
function cameraScale(c) {
  const of = typeof c.outline === "string" ? c.outline : c.outline?.of;
  const lv = (c.camera ?? []).map((k) => {
    if (typeof k.zoom === "number") return k.zoom < 2.5 ? 1 : k.zoom < 5.5 ? 2 : k.zoom < 8.5 ? 3 : k.zoom < 12.5 ? 4 : 5;
    if (k.fit === "outline" && of) return of === "world" ? 1 : of === "china" || of === "100000" ? 2 : 3;
    return null;
  });
  if (!lv.length || lv.includes(null)) return null;
  return [SCALES[Math.min(...lv)], SCALES[Math.max(...lv)]];
}

/**
 * @param {{ transition?: string | {type?: string, seconds?: number}, fadeOut?: number, audio?: string | {file: string, volume?: number}, credits?: "end" | "shots",
 *   shots: ({scene: string, transition?: string | {type: string, seconds?: number}, title?: string, subtitle?: string, titles?: boolean}
 *          | {card: {title: string, subtitle?: string, note?: string, seconds?: number, visual?: "clean" | "image" | "globe", image?: string, center?: [number, number]}, transition?: string | {type: string, seconds?: number}})[] }} film
 * @param {{id: string, seconds: number}[]} sceneList
 */
export function filmTimeline(film, sceneList) {
  const unknown = Object.keys(film).filter((k) => !["transition", "fadeOut", "audio", "sfx", "credits", "shots", "waive"].includes(k));
  if (unknown.length) throw new Error(`film.json: unknown field ${unknown.map((k) => `"${k}"`).join(", ")}. Allowed: transition fadeOut audio sfx credits shots waive`);
  const credits = film.credits ?? "end";
  if (!["end", "shots"].includes(credits)) throw new Error(`film.json "credits": "end" (sources on the closing card) or "shots" (a source line under every shot)`);
  for (const [k, v] of Object.entries(film.waive ?? {})) {
    if (!(k in PLAN_RULES)) throw new Error(`film.json "waive": unknown rule "${k}". Rules: ${Object.keys(PLAN_RULES).join(" ")}`);
    if (typeof v !== "string" || v.trim().length < 4) throw new Error(`film.json "waive.${k}": write the reason this film breaks the rule`);
  }
  const seconds = Object.fromEntries(sceneList.map((s) => [s.id, s.seconds]));
  const asTransition = (t, where) => {
    const o = typeof t === "string" ? { type: t } : t ?? {};
    if (o.seconds !== undefined && !(typeof o.seconds === "number" && o.seconds >= 0 && o.seconds <= 5)) throw new Error(`${where}.seconds: 0–5`);
    return o;
  };
  const base = { ...DEFAULT_TRANSITION, ...asTransition(film.transition, "film.json transition") };
  if (film.fadeOut !== undefined && !(typeof film.fadeOut === "number" && film.fadeOut >= 0)) throw new Error(`film.json "fadeOut": seconds, 0 or more`);
  if (!Array.isArray(film.shots) || film.shots.length === 0) throw new Error("film.json: \"shots\" is empty");
  const shots = [];
  let end = 0;
  film.shots.forEach((shot, i) => {
    const where = `film.json shots[${i}]`;
    if (shot.card) {
      if (!shot.card.title) throw new Error(`${where}: a card needs "title"`);
      const extra = Object.keys(shot.card).filter((k) => !CARD_FIELDS.includes(k));
      if (extra.length) throw new Error(`${where}.card: unknown field ${extra.map((k) => `"${k}"`).join(", ")}. Allowed: ${CARD_FIELDS.join(" ")}`);
      const cs = shot.card.seconds;
      if (cs !== undefined && !(typeof cs === "number" && cs >= 1 && cs <= 20)) throw new Error(`${where}.card.seconds: 1–20`);
      const visual = shot.card.visual ?? "clean";
      if (shot.card.visual !== undefined && !CARD_VISUALS.includes(shot.card.visual)) {
        throw new Error(`${where}.card.visual: one of ${CARD_VISUALS.join(" ")} (default clean)`);
      }
      if (visual === "image") {
        if (typeof shot.card.image !== "string" || !shot.card.image.trim()) {
          throw new Error(`${where}.card.image: required when visual is "image" (path under public/, e.g. geo/…)`);
        }
      } else if (shot.card.image !== undefined) {
        throw new Error(`${where}.card.image: only with "visual": "image"`);
      }
      const c = shot.card.center;
      if (c !== undefined) {
        if (visual !== "globe") throw new Error(`${where}.card.center: only with "visual": "globe"`);
        if (!(Array.isArray(c) && c.length === 2 && Math.abs(c[0]) <= 180 && Math.abs(c[1]) <= 90)) {
          throw new Error(`${where}.card.center: [lng, lat] the globe faces at mid-card (WGS-84)`);
        }
      }
    } else if (!(shot.scene in seconds)) {
      throw new Error(`${where}: unknown scene "${shot.scene}". Use a card or one of: ${Object.keys(seconds).join(" ")}`);
    }
    if (!shot.card) {
      if (!(shot.task in TASKS)) throw new Error(`${where}: "task" — what this shot tells, one of: ${Object.entries(TASKS).map(([k, v]) => `${k} (${v})`).join(", ")}`);
      if (typeof shot.beat !== "string" || shot.beat.trim().length < 4) throw new Error(`${where}: "beat" — the part of the story this shot carries, in a sentence (e.g. the narration it plays under)`);
    }
    const fields = shot.card ? ["card", "transition", "sfx"] : ["scene", "task", "beat", "transition", "title", "subtitle", "titles", "sfx"];
    const extra = Object.keys(shot).filter((k) => !fields.includes(k));
    if (extra.length) {
      throw new Error(`${where}: unknown field ${extra.map((k) => `"${k}"`).join(", ")}. Allowed: ${fields.join(" ")}. A scene's length is its "seconds" in src/scene-list.json (a flight's: "seconds" in its config section).`);
    }
    const duration = Math.round((shot.card ? shot.card.seconds ?? 4 : seconds[shot.scene]) * FPS);
    const own = asTransition(shot.transition, `${where}.transition`);
    const name = i === 0 ? "cut" : own.type ?? base.type;
    if (!(name in TRANSITIONS) && !(name in SHADERS)) {
      throw new Error(`${where}: unknown transition "${name}". Use one of: ${Object.keys(TRANSITIONS).join(" ")}, or a shader: ${Object.keys(SHADERS).join(" ")}`);
    }
    const prev = shots[i - 1];
    const wanted = name === "cut" ? 0 : Math.round((own.seconds ?? base.seconds) * FPS);
    // A transition never eats more than a third of either shot, so no shot is ever entering and leaving at once.
    const frames = prev ? Math.min(wanted, Math.floor(duration / 3), Math.floor(prev.duration / 3)) : 0;
    const from = end - frames;
    // `type` is what Remotion plays; `shader`, when set, is what HyperFrames plays instead.
    const transition = name in SHADERS ? { type: SHADERS[name].fallback, frames, ...(frames ? { shader: name } : {}) } : { type: name, frames };
    shots.push({ index: i, shot, from, duration, transition });
    end = from + duration;
  });
  if (credits === "end" && !shots[shots.length - 1].shot.card) {
    throw new Error(`film.json: the sources go on the closing card ("credits": "end"), so the last shot must be a card. Add one, or set "credits": "shots" to keep a source line under every shot.`);
  }
  const fadeOut = Math.round((film.fadeOut ?? 1) * FPS);
  const sfx = [];
  collectSfx(film.sfx, 0, 'film.json "sfx"', true, sfx);
  for (const s of shots) collectSfx(s.shot.sfx, s.from / FPS, `film.json shots[${s.index}].sfx`, false, sfx);
  const filmSeconds = end / FPS;
  for (const e of sfx) {
    if (e.at >= filmSeconds) throw new Error(`film.json "sfx": ${e.file} at ${e.at}s starts after the film ends (${filmSeconds.toFixed(1)}s). Action points must land inside the film.`);
  }
  sfx.sort((a, b) => a.at - b.at);
  return {
    shots,
    credits,
    waive: film.waive ?? {},
    durationInFrames: end,
    fadeOut: Math.min(fadeOut, Math.floor(shots[shots.length - 1].duration / 3)),
    audio: filmAudio(film.audio),
    sfx,
    audioFadeOut: Math.round(AUDIO_FADE_OUT * FPS),
  };
}

/**
 * Sound effects at action points. Film level: [{ file, at, volume? }] with `at` in seconds from the film start (required).
 * Shot level: same, but `at` is relative to the shot's own start and defaults to 0. Compiled here to absolute seconds.
 * The film renders muted and every track is mixed in afterwards, so <Audio> inside scenes never reaches the output:
 * sfx must be declared here, not in components.
 */
function collectSfx(list, base, where, filmLevel, out) {
  if (list === undefined || list === null) return;
  if (!Array.isArray(list)) throw new Error(`${where}: write an array of { "file": "audio/sfx/<name>.wav", "at": <seconds>, "volume": 0.5 }`);
  list.forEach((e, j) => {
    const w = `${where}[${j}]`;
    if (!e || typeof e !== "object" || Array.isArray(e)) throw new Error(`${w}: write { "file": "audio/sfx/<name>.wav", "at": <seconds> }`);
    const extra = Object.keys(e).filter((k) => !["file", "at", "volume"].includes(k));
    if (extra.length) throw new Error(`${w}: unknown field ${extra.map((k) => `"${k}"`).join(", ")}. Allowed: file at volume`);
    if (typeof e.file !== "string" || !e.file.trim()) throw new Error(`${w}.file: a file in public/, e.g. "audio/sfx/whoosh.wav"`);
    const at = e.at ?? (filmLevel ? null : 0);
    if (at === null) throw new Error(`${w}.at: seconds from the film start (required at film level)`);
    if (typeof at !== "number" || !(at >= 0)) throw new Error(`${w}.at: seconds, 0 or more`);
    const volume = e.volume ?? 0.5;
    if (typeof volume !== "number" || volume <= 0 || volume > 1) throw new Error(`${w}.volume: between 0 and 1; the library peaks at -3 dB, so keep it low enough to sit under the narration (design-video.md §7.4)`);
    out.push({ file: e.file.replace(/^\/?(public\/)?/, ""), at: base + at, volume });
  });
}

/** Scales a shot can show, coarse → fine; src/scene-list.json gives each scene its range as [coarsest, finest]. */
export const SCALES = ["space", "globe", "country", "region", "city", "site"];
/** Where a scene's picture comes from, best first: imagery/3-D from real data, real basemaps and data, schematic drawing. */
export const SOURCES = ["imagery", "map", "schematic"];

/** What a shot can tell; each scene in scene-list.json lists the ones it tells in "tells", each film shot names one as "task". */
export const TASKS = {
  where: "where it is: locate the place",
  looks: "what it looks like: the real place",
  spread: "how it is spread out or grew across the map",
  change: "how it changed over time",
  numbers: "how much: figures and comparisons",
  links: "how it connects to other places",
  route: "a route, course or track",
};

/** Every scene in scene-list.json declares its source, scale range and tasks; a new scene that forgets is caught here. */
export function checkSceneList(sceneList) {
  for (const s of sceneList) {
    const where = `src/scene-list.json "${s.id}"`;
    if (s.config !== undefined && !(Array.isArray(s.config) && s.config.every((x) => typeof x === "string"))) throw new Error(`${where}: "config" lists the config sections it reads without fetching`);
    if (s.credit !== undefined && typeof s.credit !== "string") throw new Error(`${where}: "credit" is a JSON file in public/ with { "text" } written by its fetch`);
    if (!Array.isArray(s.tells) || !s.tells.length || !s.tells.every((x) => x in TASKS)) throw new Error(`${where}: "tells" must list what it can tell, from ${Object.keys(TASKS).join(" ")}`);
    if (!SOURCES.includes(s.source)) throw new Error(`${where}: "source" must be one of ${SOURCES.join(" ")}`);
    const ok = Array.isArray(s.scale) && s.scale.length === 2 && s.scale.every((x) => SCALES.includes(x)) && SCALES.indexOf(s.scale[0]) <= SCALES.indexOf(s.scale[1]);
    if (!ok) throw new Error(`${where}: "scale" must be [coarsest, finest] from ${SCALES.join(" ")}`);
  }
}

/** Film-level rules (design-video.md §3.3, §4.1). A film may break one only by giving the reason in film.json "waive". */
export const PLAN_RULES = {
  realism: "With 3+ scenes, or any shot whose task is \"looks\", a film that reaches region/city/site needs at least one imagery/3-D shot (source \"imagery\"). One or two data/location/network shots alone do not.",
  journey: "With 3+ scenes, show at least two scale levels. Opening follows the film's home scale. One or two scenes skip this.",
  variety: "No scene twice in a row, and no 3 scenes in a row with the same source and the same scale range.",
  sample: "No shot shows example numbers (a config section with \"sample\": true): a finished film uses real data.",
  story: "Each shot's scene can tell its task (scene-list.json \"tells\"): the shot list follows the story, not a template.",
};

/** Rules the film breaks and has not waived: [{ rule, detail }]. */
export function filmPlanIssues(timeline, sceneList) {
  checkSceneList(sceneList);
  const meta = Object.fromEntries(sceneList.map((s) => [s.id, s]));
  const scenes = timeline.shots.filter((s) => !s.shot.card).map((s) => meta[s.shot.scene]);
  const lv = (x) => SCALES.indexOf(x);
  const issues = [];
  const sampled = [...new Set(scenes.filter((s) => s.sample).map((s) => s.id))];
  if (sampled.length) issues.push({ rule: "sample", detail: `${sampled.join(", ")} still show example numbers; put the real figures in their config sections and remove "sample": true` });
  for (const { index, shot } of timeline.shots) {
    if (shot.card || meta[shot.scene].tells.includes(shot.task)) continue;
    const can = sceneList.filter((s) => s.tells.includes(shot.task)).map((s) => s.id);
    issues.push({ rule: "story", detail: `shots[${index}] "${shot.beat}": ${shot.scene} tells ${meta[shot.scene].tells.join("/")}, not ${shot.task}; scenes that tell ${shot.task}: ${can.join(", ")}` });
  }
  {
    const looks = timeline.shots.some((s) => !s.shot.card && s.shot.task === "looks");
    const finest = scenes.length ? Math.max(...scenes.map((s) => lv(s.scale[1]))) : -1;
    if ((scenes.length >= 3 || looks) && finest >= lv("region") && !scenes.some((s) => s.source === "imagery")) {
      issues.push({ rule: "realism", detail: `no imagery/3-D shot among ${scenes.map((s) => s.id).join(", ")}; add an imagery scene that fits the story (CityMassing, SatelliteCompare, Landmark, TerrainFlyover, SpaceZoom…) or keep to 1–2 non-looks shots` });
    }
  }
  if (scenes.length >= 3) {
    const levels = new Set(scenes.flatMap((s) => SCALES.slice(lv(s.scale[0]), lv(s.scale[1]) + 1)));
    if (levels.size < 2) {
      issues.push({
        rule: "journey",
        detail: `every scene is at the "${[...levels][0]}" scale; vary scale (city↔site, country↔city…) or waive journey if the film stays at one scale on purpose`,
      });
    }
  }
  scenes.forEach((s, i) => {
    if (i > 0 && scenes[i - 1].id === s.id) issues.push({ rule: "variety", detail: `${s.id} twice in a row` });
    const run = scenes.slice(Math.max(0, i - 2), i + 1);
    if (run.length === 3 && run.every((r) => r.source === s.source && r.scale.join() === s.scale.join())) {
      issues.push({ rule: "variety", detail: `${run.map((r) => r.id).join(" → ")} are all ${s.source} at ${s.scale.join("–")}` });
    }
  });
  return issues.filter((x) => !(x.rule in timeline.waive));
}

/**
 * Attribution fragments that are on-shot caveats (not publisher sources). When credits is "end",
 * SourceNote (src/lib/ui.tsx) imports this and keeps matching parts on the map shot;
 * filmCredits excludes them from the closing card.
 */
export const ON_SHOT_ATTRIBUTION =
  /示意图|非标准地图|schematic|not an official|体量示意|非真实立面|示意航线|非实际航班|直线距离|示例数据|仅演示版式/i;

/**
 * The sources of every shot, for the closing card when "credits" is "end": attributions of the sections the
 * film's scenes read, split at "；", de-duplicated, then merged into a few short category lines so the closing
 * card does not bury the title under a wall of text. Cartography `notice` and on-shot caveats stay on the
 * map shot via SourceNote, not on the end card.
 */
export function filmCredits(timeline, sceneList, cfg) {
  const meta = Object.fromEntries(sceneList.map((s) => [s.id, s]));
  const parts = [
    ...new Set(
      timeline.shots
        .filter((s) => !s.shot.card)
        .flatMap((s) => sceneSections(meta[s.shot.scene], cfg))
        .flatMap((k) => [cfg[k].attribution])
        .flatMap((t) => (typeof t === "string" ? t.split(/[；;]/) : []))
        .map((t) => t.trim())
        .filter((t) => t && !ON_SHOT_ATTRIBUTION.test(t)),
    ),
  ];
  const buckets = { imagery: [], terrain: [], boundary: [], data: [] };
  for (const p of parts) {
    if (/Sentinel|Landsat|Blue Marble|GIBS|EOX|影像|NASA|USGS|卫星/i.test(p)) buckets.imagery.push(p);
    else if (/Mapterhorn|地形|DEM|Blender|高程/i.test(p)) buckets.terrain.push(p);
    else if (/DataV|GeoAtlas|边界|标准地图/i.test(p)) buckets.boundary.push(p);
    else buckets.data.push(p);
  }
  const uniqShort = (items) => {
    const out = [];
    for (const t of items) {
      const clean = t.replace(/^(影像|地形|边界|数据)[：:]\s*/, "");
      if (!clean || out.some((x) => x.includes(clean) || clean.includes(x))) continue;
      out.push(clean);
    }
    return out;
  };
  const line = (label, items) => {
    const u = uniqShort(items);
    return u.length ? `${label}${u.join("、")}` : null;
  };
  const lines = [
    line("影像：", buckets.imagery),
    line("地形：", buckets.terrain),
    line("边界：", buckets.boundary),
    line("数据：", buckets.data),
  ].filter(Boolean);
  return lines.length ? lines : parts;
}

/** Files ({ "text" }) with sources only known after fetching, e.g. which satellites the imagery came from. */
export function filmCreditFiles(timeline, sceneList) {
  const meta = Object.fromEntries(sceneList.map((s) => [s.id, s]));
  return [...new Set(timeline.shots.filter((s) => !s.shot.card).map((s) => meta[s.shot.scene].credit).filter(Boolean))];
}

/**
 * Whether a config section will fetch DataV admin boundaries (must keep 示意图，非标准地图 on screen).
 * Mirrors scripts/fetch-data.mjs — decide from real fetch flags, not from attribution text
 * (stale "DataV" in attribution when chinaProvinces is false must not force a false notice).
 * @param {string} key
 * @param {Record<string, any>} sec
 */
export function sectionNeedsSchematicNotice(key, sec) {
  if (!sec || typeof sec !== "object") return false;
  const k = key.toLowerCase();
  if (["china", "chinadata", "cityplan", "dashboard"].includes(k)) return true;
  if (k === "density" && sec.basemap === "china") return true;
  if (k === "rings" && (sec.basemap === "china" || sec.highlight)) return true;
  if (k === "track" && sec.chinaProvinces) return true;
  if (k === "space" && sec.outline) return true; // space.outline is a 6-digit adcode → datav
  const of = typeof sec.outline === "string" ? sec.outline : sec.outline?.of;
  // layers: "china" / "100000" / any other 6-digit adcode → datav; "world" → Natural Earth only
  if (k === "layers" && of && of !== "world") return true;
  return false;
}

/**
 * Closing-card credits and on-shot schematic notices. Not waiveable via plan "waive".
 * @returns {string[]}
 */
export function filmDeliveryIssues(timeline, sceneList, cfg) {
  const issues = [];
  const meta = Object.fromEntries(sceneList.map((s) => [s.id, s]));
  if (timeline.credits === "end") {
    const lines = filmCredits(timeline, sceneList, cfg);
    if (!lines.length) {
      issues.push('closing card has no "数据与影像来源" lines; every finished film needs sources on the last card (or set "credits": "shots")');
    }
    if (lines.length > 4) {
      issues.push(`closing card would show ${lines.length} credit lines; filmCredits must keep ≤ 4 short category lines`);
    }
    for (const L of lines) {
      if (L.length > 180) issues.push(`credit line too long (${L.length} chars, max 180): "${L.slice(0, 48)}…"`);
    }
    const files = filmCreditFiles(timeline, sceneList);
    if (lines.length + files.length > 6) {
      issues.push(`closing card has ${lines.length} lines + ${files.length} fetch credit files; merge sources so the block stays within the bottom band`);
    }
  }
  for (const { index, shot } of timeline.shots) {
    if (shot.card) continue;
    const scene = meta[shot.scene];
    if (!scene) continue;
    for (const k of sceneSections(scene, cfg)) {
      const sec = cfg[k];
      if (!sectionNeedsSchematicNotice(k, sec)) continue;
      if (!/示意图|非标准地图|schematic|not an official/i.test(String(sec.notice ?? ""))) {
        issues.push(`shots[${index}] ${shot.scene}: scenes.config.json "${k}.notice" must keep "示意图，非标准地图" (DataV boundaries), or replace with a standard map`);
      }
    }
  }
  return issues;
}

/** Throw when the film plan breaks a rule it has not waived. */
export function assertFilmPlan(timeline, sceneList, cfg) {
  const issues = filmPlanIssues(timeline, sceneList);
  if (issues.length) {
    const lines = issues.map((x) => `  ✗ ${x.rule}: ${x.detail}\n    rule: ${PLAN_RULES[x.rule]}`);
    throw new Error(`film.json breaks ${issues.length} plan rule(s):\n${lines.join("\n")}\nFix the shot list, or, if this film really should not follow a rule, add "waive": { "<rule>": "<reason>" } to film.json.`);
  }
  if (cfg) {
    const delivery = filmDeliveryIssues(timeline, sceneList, cfg);
    if (delivery.length) {
      throw new Error(`film delivery checks failed (${delivery.length}):\n${delivery.map((d) => `  ✗ ${d}`).join("\n")}`);
    }
  }
}

/** The sound fades over the film's last 1.5 s so it never stops on a cut. */
const AUDIO_FADE_OUT = 1.5;

/** `audio`: the film's finished sound track (music, or music mixed with narration) in public/, as a path or { file, volume }. */
function filmAudio(audio) {
  if (audio === undefined || audio === null) return null;
  const a = typeof audio === "string" ? { file: audio } : audio;
  const extra = Object.keys(a).filter((k) => !["file", "volume"].includes(k));
  if (typeof a.file !== "string" || !a.file || extra.length) {
    throw new Error(`film.json "audio": write "audio/<file>" (a file in public/) or { "file": "audio/<file>", "volume": 1 }`);
  }
  const volume = a.volume ?? 1;
  if (typeof volume !== "number" || volume <= 0 || volume > 1) throw new Error(`film.json "audio.volume": between 0 and 1 (1 = as mixed)`);
  return { file: a.file.replace(/^\/?(public\/)?/, ""), volume };
}

/** Frames worth looking at before a full render: the middle of every shot and the middle of every transition. */
export function filmCheckFrames(timeline) {
  const frames = [];
  for (const s of timeline.shots) {
    if (s.transition.frames) frames.push(s.from + Math.round(s.transition.frames / 2));
    frames.push(s.from + Math.round(s.duration * 0.6));
  }
  return frames;
}
