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
const CARD_FIELDS = ["title", "subtitle", "note", "seconds", "center"];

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
 *          | {card: {title: string, subtitle?: string, note?: string, seconds?: number, center?: [number, number]}, transition?: string | {type: string, seconds?: number}})[] }} film
 * @param {{id: string, seconds: number}[]} sceneList
 */
export function filmTimeline(film, sceneList) {
  const unknown = Object.keys(film).filter((k) => !["transition", "fadeOut", "audio", "credits", "shots", "waive"].includes(k));
  if (unknown.length) throw new Error(`film.json: unknown field ${unknown.map((k) => `"${k}"`).join(", ")}. Allowed: transition fadeOut audio credits shots waive`);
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
      const c = shot.card.center;
      if (c !== undefined && !(Array.isArray(c) && c.length === 2 && Math.abs(c[0]) <= 180 && Math.abs(c[1]) <= 90)) {
        throw new Error(`${where}.card.center: [lng, lat], the point the globe faces (WGS-84)`);
      }
    } else if (!(shot.scene in seconds)) {
      throw new Error(`${where}: unknown scene "${shot.scene}". Use a card or one of: ${Object.keys(seconds).join(" ")}`);
    }
    if (!shot.card) {
      if (!(shot.task in TASKS)) throw new Error(`${where}: "task" — what this shot tells, one of: ${Object.entries(TASKS).map(([k, v]) => `${k} (${v})`).join(", ")}`);
      if (typeof shot.beat !== "string" || shot.beat.trim().length < 4) throw new Error(`${where}: "beat" — the part of the story this shot carries, in a sentence (e.g. the narration it plays under)`);
    }
    const fields = shot.card ? ["card", "transition"] : ["scene", "task", "beat", "transition", "title", "subtitle", "titles"];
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
  return {
    shots,
    credits,
    waive: film.waive ?? {},
    durationInFrames: end,
    fadeOut: Math.min(fadeOut, Math.floor(shots[shots.length - 1].duration / 3)),
    audio: filmAudio(film.audio),
    audioFadeOut: Math.round(AUDIO_FADE_OUT * FPS),
  };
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
  journey: "With 3+ scenes, show at least two scale levels and establish the place first: the first scene starts at (or one level below) the film's coarsest scale. One or two scenes skip this.",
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
      issues.push({ rule: "realism", detail: `no imagery/3-D shot among ${scenes.map((s) => s.id).join(", ")}; add SpaceZoom, TerrainFlyover, SatelliteCompare, CityMassing… (or keep to 1–2 non-looks shots)` });
    }
  }
  if (scenes.length >= 3) {
    const levels = new Set(scenes.flatMap((s) => SCALES.slice(lv(s.scale[0]), lv(s.scale[1]) + 1)));
    const coarsest = Math.min(...scenes.map((s) => lv(s.scale[0])));
    if (levels.size < 2) issues.push({ rule: "journey", detail: `every scene is at the "${[...levels][0]}" scale` });
    else if (lv(scenes[0].scale[0]) > coarsest + 1) {
      issues.push({ rule: "journey", detail: `the first scene ${scenes[0].id} starts at "${scenes[0].scale[0]}", the film reaches "${SCALES[coarsest]}"; open wider (SpaceZoom, ChinaLocator, a globe…)` });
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
 * The sources of every shot, for the closing card when "credits" is "end": the "attribution" and "notice" of the
 * sections the film's scenes read, split at "；" and without repeats.
 */
export function filmCredits(timeline, sceneList, cfg) {
  const meta = Object.fromEntries(sceneList.map((s) => [s.id, s]));
  const parts = timeline.shots
    .filter((s) => !s.shot.card)
    .flatMap((s) => sceneSections(meta[s.shot.scene], cfg))
    .flatMap((k) => [cfg[k].attribution, cfg[k].notice])
    .flatMap((t) => (typeof t === "string" ? t.split(/[；;]/) : []))
    .map((t) => t.trim())
    .filter(Boolean);
  return [...new Set(parts)];
}

/** Files ({ "text" }) with sources only known after fetching, e.g. which satellites the imagery came from. */
export function filmCreditFiles(timeline, sceneList) {
  const meta = Object.fromEntries(sceneList.map((s) => [s.id, s]));
  return [...new Set(timeline.shots.filter((s) => !s.shot.card).map((s) => meta[s.shot.scene].credit).filter(Boolean))];
}

/** Throw when the film plan breaks a rule it has not waived. */
export function assertFilmPlan(timeline, sceneList) {
  const issues = filmPlanIssues(timeline, sceneList);
  if (!issues.length) return;
  const lines = issues.map((x) => `  ✗ ${x.rule}: ${x.detail}\n    rule: ${PLAN_RULES[x.rule]}`);
  throw new Error(`film.json breaks ${issues.length} plan rule(s):\n${lines.join("\n")}\nFix the shot list, or, if this film really should not follow a rule, add "waive": { "<rule>": "<reason>" } to film.json.`);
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
