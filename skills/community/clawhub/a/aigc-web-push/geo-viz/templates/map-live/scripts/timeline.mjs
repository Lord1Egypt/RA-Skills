/** 关键帧时间轴：交片唯一相机模型。路线漫游只是生成 timeline 的一种方式。 */

import { ALLOWED_SKINS, MIN_DURATION_SEC, normalizeSkin } from "./pace.mjs";

/**
 * @typedef {{ t: number, cam: { center: number[], zoom: number, pitch?: number, rotation?: number }, skin?: string, holdSec?: number }} TimelineKey
 */

export function normalizeTimeline(raw) {
  if (!Array.isArray(raw) || raw.length < 2) return null;
  const keys = [];
  for (const k of raw) {
    if (!k || typeof k !== "object") continue;
    const t = Number(k.t);
    const cam = k.cam || {};
    const center = Array.isArray(cam.center)
      ? [Number(cam.center[0]), Number(cam.center[1])]
      : Array.isArray(k.center)
        ? [Number(k.center[0]), Number(k.center[1])]
        : null;
    const zoom = Number(cam.zoom != null ? cam.zoom : k.zoom);
    if (!(t >= 0) || !center || Number.isNaN(center[0]) || Number.isNaN(center[1]) || !(zoom > 0)) {
      continue;
    }
    const pitch = Number(cam.pitch != null ? cam.pitch : k.pitch) || 0;
    const rotation = Number(cam.rotation != null ? cam.rotation : k.rotation) || 0;
    const skin = k.skin ? normalizeSkin(k.skin, "plane") : undefined;
    const holdSec = Number(k.holdSec) > 0 ? Number(k.holdSec) : 0;
    keys.push({
      t,
      cam: { center, zoom, pitch, rotation },
      skin,
      holdSec,
    });
  }
  keys.sort((a, b) => a.t - b.t);
  if (keys.length < 2) return null;

  // holdSec → 在到达后插入同机位关键帧，形成段内匀速到达 + 定住
  const out = [];
  for (const k of keys) {
    out.push({ t: k.t, cam: k.cam, skin: k.skin });
    if (k.holdSec > 0) {
      out.push({
        t: k.t + k.holdSec,
        cam: { ...k.cam, center: k.cam.center.slice() },
        skin: k.skin,
      });
    }
  }
  out.sort((a, b) => a.t - b.t);
  // 去重极近重复 t
  const dedup = [];
  for (const k of out) {
    const prev = dedup[dedup.length - 1];
    if (prev && Math.abs(prev.t - k.t) < 1e-4) {
      dedup[dedup.length - 1] = k;
    } else {
      dedup.push(k);
    }
  }
  return dedup.length >= 2 ? dedup : null;
}

export function timelineDurationSec(timeline, briefDuration) {
  if (!timeline || !timeline.length) {
    return briefDuration != null ? Number(briefDuration) : MIN_DURATION_SEC;
  }
  const last = timeline[timeline.length - 1].t;
  if (briefDuration != null && Number(briefDuration) > last) return Number(briefDuration);
  return Math.max(MIN_DURATION_SEC, last);
}

export function validateTimelineBrief(brief) {
  const errors = [];
  const warnings = [];
  const timeline = normalizeTimeline(brief.timeline);
  if (!timeline) {
    errors.push("timeline 至少 2 个有效关键帧（含 t、cam.center、cam.zoom）");
    return { errors, warnings, timeline: null, durationSec: null };
  }
  for (const k of timeline) {
    if (k.skin && !ALLOWED_SKINS.includes(k.skin)) {
      errors.push(`未知 timeline.skin: ${k.skin}`);
    }
  }
  const durationSec = timelineDurationSec(timeline, brief.durationSec);
  if (!(durationSec >= MIN_DURATION_SEC)) {
    errors.push(`timeline 时长 ${durationSec}s 低于最短 ${MIN_DURATION_SEC}s`);
  }
  // 相邻关键帧间隔过短警告（交片仍合法）
  for (let i = 1; i < timeline.length; i++) {
    const dt = timeline[i].t - timeline[i - 1].t;
    if (dt > 0 && dt < 0.5) {
      warnings.push(`timeline 关键帧间隔过短：t=${timeline[i - 1].t}→${timeline[i].t}（${dt.toFixed(2)}s）`);
    }
  }
  return { errors, warnings, timeline, durationSec };
}
