/** 清晰度 / 路线→时间轴烘焙参数 / 风格：与 references/map-live.md 一致。 */

import { normalizeTimeline, timelineDurationSec } from "./timeline.mjs";

export const ALLOWED_SMOOTH = ["cinematic", "soft", "normal", "crisp"];

/**
 * 仅用于「路线 → 关键帧」烘焙（edge 镜间过渡、pathSmooth、lookAhead）。
 * 交片与预览均走同一时间轴的线性 lerp。
 */
export const SMOOTH_PRESETS = {
  cinematic: {
    label: "极致最稳（顶档）",
    edge: 0.34,
    pathSmooth: 3,
    lookAhead: 0.02,
  },
  soft: {
    label: "更柔",
    edge: 0.22,
    pathSmooth: 1,
    lookAhead: 0.015,
  },
  normal: {
    label: "标准",
    edge: 0.16,
    pathSmooth: 0,
    lookAhead: 0.01,
  },
  crisp: {
    label: "更利落",
    edge: 0.09,
    pathSmooth: 0,
    lookAhead: 0.008,
  },
};

/** wrap 对齐建议；录制默认固定视口（见 record.mjs 的 W/H） */
export const CLARITY_DEFAULT = {
  width: 1920,
  height: 1080,
  minBitrateMbps: 12,
  recQuery: "clean=1",
};

export function resolveSmooth(brief) {
  const name = String(brief.smooth || "cinematic").toLowerCase();
  const key = ALLOWED_SMOOTH.includes(name) ? name : "cinematic";
  return { name: key, ...SMOOTH_PRESETS[key] };
}

export function resolveClarity(brief) {
  const w = Number(brief.recWidth) > 0 ? Math.round(Number(brief.recWidth)) : CLARITY_DEFAULT.width;
  const h = Number(brief.recHeight) > 0 ? Math.round(Number(brief.recHeight)) : CLARITY_DEFAULT.height;
  return {
    width: w,
    height: h,
    minBitrateMbps: CLARITY_DEFAULT.minBitrateMbps,
    recQuery: CLARITY_DEFAULT.recQuery,
  };
}

/**
 * 质量自检：风格链路、分镜/关键帧时长、wrap 画幅提示。
 * @returns {{ errors: string[], warnings: string[], report: object }}
 */
export function assessQuality(brief, ctx = {}) {
  const errors = [];
  const warnings = [];
  const smooth = resolveSmooth(brief);
  const clarity = resolveClarity(brief);
  const durationSec = ctx.durationSec != null ? Number(ctx.durationSec) : Number(brief.durationSec) || null;
  const shots = ctx.shots || brief.shots || [];
  const theme = brief.theme || brief.mapTheme || "normal";
  const mapStyle = ctx.mapStyle || brief.mapStyle || "";
  const headingMode = brief.headingMode || "auto";
  const travelMode = brief.travelMode || brief.mode || "driving";
  const timeline =
    ctx.timeline ||
    (Array.isArray(brief.timeline) && brief.timeline.length >= 2
      ? normalizeTimeline(brief.timeline)
      : null);
  const timelineMode = !!(timeline && timeline.length >= 2);

  if (brief.smooth != null && brief.smooth !== "" && !ALLOWED_SMOOTH.includes(String(brief.smooth).toLowerCase())) {
    errors.push(`未知 smooth: ${brief.smooth}（cinematic|soft|normal|crisp）`);
  }
  if (brief.recWidth != null && !(Number(brief.recWidth) >= 640)) {
    errors.push(`recWidth=${brief.recWidth} 无效（≥640）`);
  }
  if (brief.recHeight != null && !(Number(brief.recHeight) >= 360)) {
    errors.push(`recHeight=${brief.recHeight} 无效（≥360）`);
  }
  if (brief.recWidth || brief.recHeight) {
    if (clarity.width * clarity.height < 1280 * 720) {
      errors.push(`wrap 建议画幅 ${clarity.width}×${clarity.height} 低于 720p`);
    } else if (clarity.width * clarity.height < 1920 * 1080) {
      warnings.push(`wrap 建议画幅 ${clarity.width}×${clarity.height} 低于常见 1080p`);
    }
  }

  const skinSeq = [];
  const edge = Number(smooth.edge) || 0.12;
  const minShotComfort = smooth.name === "cinematic" ? 6 : smooth.name === "soft" ? 5 : 4;
  const minStableSec = smooth.name === "cinematic" ? 2.2 : 1.5;

  if (timelineMode) {
    const dur = durationSec != null ? durationSec : timelineDurationSec(timeline, brief.durationSec);
    for (let i = 0; i < timeline.length; i++) {
      const k = timeline[i];
      const nextT = i < timeline.length - 1 ? timeline[i + 1].t : dur;
      const sec = Math.max(0, nextT - k.t);
      skinSeq.push({
        mode: `t${k.t}`,
        skin: k.skin || "plane",
        sec: Number(sec.toFixed(1)),
      });
    }
    if (dur < 60) {
      errors.push(`timeline 总时长 ${dur}s 低于最短 60s`);
    }
    // 间隔过短已由 timeline.mjs 警告；此处只查皮肤硬切
    for (let i = 1; i < timeline.length; i++) {
      const dt = timeline[i].t - timeline[i - 1].t;
      const a = timeline[i - 1];
      const b = timeline[i];
      const prevSkin = a.skin || "plane";
      const curSkin = b.skin || "plane";
      if (prevSkin !== curSkin && dt < 3) {
        warnings.push(
          `皮肤 ${prevSkin}→${curSkin} 且间隔仅 ${dt.toFixed(1)}s，切换易显硬；加长 holdSec 或拉大 t`
        );
      }
    }
    if (smooth.name === "cinematic" && timeline.length >= 2 && dur < timeline.length * 2) {
      warnings.push(
        `smooth=cinematic 且关键帧较密（${timeline.length} keys / ${dur}s）；smooth 只影响路线烘焙 edge，显式 timeline 可忽略`
      );
    }
  } else if (Array.isArray(shots) && shots.length && durationSec != null && durationSec > 0) {
    for (let i = 0; i < shots.length; i++) {
      const s = shots[i];
      const sec = durationSec * (Number(s.weight) || 0);
      const stable = sec * Math.max(0.05, 1 - 2 * edge);
      skinSeq.push({ mode: s.mode, skin: s.skin || "plane", sec: Number(sec.toFixed(1)) });
      if (sec < 3) {
        errors.push(
          `镜头 ${s.mode}/${s.skin || "?"} 约 ${sec.toFixed(1)}s < 3s；加长 durationSec、调大 weight，或减少 shots`
        );
      } else if (sec < minShotComfort) {
        warnings.push(
          `镜头 ${s.mode}/${s.skin || "?"} 约 ${sec.toFixed(1)}s，相对 smooth=${smooth.name} 偏紧（建议单镜 ≥${minShotComfort}s）`
        );
      }
      if (stable < minStableSec && sec >= 3) {
        warnings.push(
          `镜头 ${s.mode} 稳定段仅 ~${stable.toFixed(1)}s（edge=${edge}），易显忙乱；可加长本段或改 soft/normal`
        );
      }
      if (i > 0) {
        const prev = shots[i - 1];
        const prevSkin = prev.skin || "plane";
        const curSkin = s.skin || "plane";
        const jump =
          (prevSkin.includes("satellite") !== curSkin.includes("satellite") ||
            !!String(prevSkin).includes("street") !== !!String(curSkin).includes("street") ||
            (prevSkin === "plane" && curSkin !== "plane")) &&
          sec < 5;
        if (jump && (smooth.name === "crisp" || smooth.name === "cinematic")) {
          warnings.push(
            `皮肤 ${prevSkin}→${curSkin} 且本段仅 ${sec.toFixed(1)}s + smooth=${smooth.name}，切换易显硬；加长权重或减少皮肤跳变`
          );
        }
      }
    }
    if (smooth.name === "cinematic" && durationSec < shots.length * 5.5) {
      warnings.push(
        `smooth=cinematic 但总时长 ${durationSec}s、${shots.length} 镜，偏赶（建议 ≥${Math.ceil(shots.length * 5.5)}s 或减镜）；时长仍以用户/pace 为准`
      );
    }
  }

  if (
    !timelineMode &&
    smooth.name === "crisp" &&
    (brief.pace === "fast" || (ctx.secPerKm != null && ctx.secPerKm <= 5))
  ) {
    warnings.push("smooth=crisp 且节奏很快，路线烘焙易显硬；可改 soft/cinematic");
  }

  const report = {
    mode: timelineMode ? "timeline" : "route",
    theme,
    mapStyle,
    headingMode,
    travelMode,
    traffic: !!brief.traffic,
    keys: timelineMode ? timeline.length : undefined,
    smooth: {
      name: smooth.name,
      label: smooth.label,
      edge: smooth.edge,
      pathSmooth: smooth.pathSmooth,
      lookAhead: smooth.lookAhead,
      note: timelineMode
        ? "显式 timeline：smooth 不参与交片插值"
        : "路线模式：smooth 仅影响烘焙 edge/pathSmooth/lookAhead",
    },
    clarity: {
      width: clarity.width,
      height: clarity.height,
      recQuery: clarity.recQuery,
      minBitrateMbps: clarity.minBitrateMbps,
      openUrl: `http://127.0.0.1:8765/?${clarity.recQuery}`,
      note: "record 默认读本 clarity 为视口；W/H 可覆盖；亦供 wrap 对齐",
    },
    skinSeq,
    selfCheck: [
      "npm run check（本报告无 errors）",
      `预览 ${`http://127.0.0.1:8765/?${clarity.recQuery}`}；交片：npm run serve + npm run record`,
      timelineMode
        ? "timeline 关键帧自写 center/zoom/时长/hold；路线只是可选生成源"
        : "按本片叙事选 skin，勿照抄默认四段；切换无闪黑",
      "预览与交片同一时间轴 / applyAt；交片经 __renderAt 另加瓦片 settle",
      "交片抽帧：zoom 跟时间轴、无冻跳",
      headingMode === "north" || headingMode === "auto"
        ? "全景段确认上北下南"
        : "follow 模式确认观众能辨方位",
      `录制视口默认读 clarity ${clarity.width}×${clarity.height}（可用 W/H 覆盖）；QA：baseRender=w、zoomMismatch=0`,
      ...(skinSeq.some((s) => s.skin === "satellite" || s.skin === "satellite3d")
        ? ["卫星段按代表帧调色；底片混有矢量/楼块段时 wrap grade 用 applyToSkins 或手工时间段"]
        : []),
      "map-live-wrap 与底片 ffprobe 对齐后再渲染",
    ],
  };

  return { errors, warnings, report, smooth, clarity };
}

export function printQualityReport(report, { warnings = [] } = {}) {
  console.log("--- quality ---");
  console.log(
    `mode=${report.mode || "?"}` +
      (report.keys != null ? ` keys=${report.keys}` : "") +
      ` theme=${report.theme} mapStyle=${report.mapStyle} heading=${report.headingMode} travel=${report.travelMode} traffic=${report.traffic}`
  );
  console.log(
    `smooth=${report.smooth.name}(${report.smooth.label}) edge=${report.smooth.edge}` +
      (report.smooth.pathSmooth != null ? ` pathSmooth=${report.smooth.pathSmooth}` : "") +
      (report.smooth.note ? ` · ${report.smooth.note}` : "")
  );
  console.log(
    `clarity wrapHint ${report.clarity.width}×${report.clarity.height} open ${report.clarity.openUrl} (${report.clarity.note})`
  );
  if (report.skinSeq?.length) {
    console.log(
      report.mode === "timeline" ? "timeline" : "shots",
      report.skinSeq.map((s) => `${s.mode}/${s.skin}@${s.sec}s`).join(" → ")
    );
  }
  for (const w of warnings) console.warn("quality warn:", w);
  console.log("self-check:");
  for (const line of report.selfCheck) console.log("  [ ]", line);
}
