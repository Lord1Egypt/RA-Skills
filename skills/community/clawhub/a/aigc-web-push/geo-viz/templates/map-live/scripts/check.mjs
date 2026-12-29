#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { resolveMapStyle, validateBrief } from "./pace.mjs";
import { assessQuality, printQualityReport } from "./quality.mjs";
import { timelineDurationSec, validateTimelineBrief } from "./timeline.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const briefPath = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.join(root, "brief.json");
const fallbackBrief = path.join(root, "brief.example.json");

const file = fs.existsSync(briefPath) ? briefPath : fallbackBrief;
if (!fs.existsSync(file)) {
  console.error("check failed: 找不到 brief", briefPath);
  process.exit(1);
}

const brief = JSON.parse(fs.readFileSync(file, "utf8"));
const kmArg = process.argv[3] != null ? Number(process.argv[3]) : null;
const { errors, warnings, shots, resolved, km, timelineMode } = validateBrief(
  brief,
  kmArg != null && !Number.isNaN(kmArg) ? kmArg : undefined
);

let preparedTimeline = null;
let durationSec = resolved?.durationSec ?? (brief.durationSec != null ? Number(brief.durationSec) : null);

if (timelineMode || (Array.isArray(brief.timeline) && brief.timeline.length >= 2)) {
  const tv = validateTimelineBrief(brief);
  for (const e of tv.errors) errors.push(e);
  for (const w of tv.warnings) warnings.push(w);
  preparedTimeline = tv.timeline;
  if (tv.durationSec != null) durationSec = tv.durationSec;
  else if (preparedTimeline) durationSec = timelineDurationSec(preparedTimeline, durationSec);
}

const mapStyle = resolveMapStyle(brief);
const quality = assessQuality(brief, {
  shots,
  durationSec,
  mapStyle,
  secPerKm: resolved?.secPerKm,
  timeline: preparedTimeline,
});

const allErrors = [...errors, ...quality.errors];
const allWarnings = [...warnings, ...quality.warnings];

for (const w of allWarnings) console.warn("check warn:", w);
if (allErrors.length) {
  for (const e of allErrors) console.error("check failed:", e);
  process.exit(1);
}

if (preparedTimeline) {
  console.log(
    "check ok timeline",
    `keys=${preparedTimeline.length} durationSec=${durationSec}`
  );
} else if (resolved && km != null) {
  console.log(
    "check ok",
    `${km.toFixed(2)}km → ${resolved.durationSec}s (${resolved.pace}${resolved.explicit ? ", explicit" : ""})`
  );
} else {
  console.log("check ok (structural)", path.relative(process.cwd(), file));
}

printQualityReport(quality.report, { warnings: quality.warnings });
