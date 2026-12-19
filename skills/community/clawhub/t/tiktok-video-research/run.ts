import { readFile } from "node:fs/promises";
import Lusor from "@lusor/sdk";

interface VideoSummary {
  creatorDisplayName: string;
  caption: string;
  likes: number;
  comments: number;
  bookmarks: number;
  shares: number;
  sponsored: boolean;
  takeaways: string[];
}

interface TikTokResearchReport {
  topic: string;
  videosAnalyzed: number;
  videos: VideoSummary[];
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isNonNegativeInt(value: unknown): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0;
}

function parseVideoSummary(value: unknown): VideoSummary | null {
  if (!isRecord(value)) return null;
  if (
    typeof value.creatorDisplayName !== "string" ||
    value.creatorDisplayName.length === 0 ||
    typeof value.caption !== "string" ||
    value.caption.length === 0 ||
    !isNonNegativeInt(value.likes) ||
    !isNonNegativeInt(value.comments) ||
    !isNonNegativeInt(value.bookmarks) ||
    !isNonNegativeInt(value.shares) ||
    typeof value.sponsored !== "boolean" ||
    !Array.isArray(value.takeaways) ||
    value.takeaways.length === 0
  ) {
    return null;
  }

  const takeaways: string[] = [];
  for (const item of value.takeaways) {
    if (typeof item !== "string" || item.length === 0) return null;
    takeaways.push(item);
  }

  return {
    creatorDisplayName: value.creatorDisplayName,
    caption: value.caption,
    likes: value.likes,
    comments: value.comments,
    bookmarks: value.bookmarks,
    shares: value.shares,
    sponsored: value.sponsored,
    takeaways,
  };
}

function parseResearchReport(value: unknown): TikTokResearchReport | null {
  if (!isRecord(value)) return null;
  if (
    typeof value.topic !== "string" ||
    value.topic.length === 0 ||
    typeof value.videosAnalyzed !== "number" ||
    !Number.isInteger(value.videosAnalyzed) ||
    value.videosAnalyzed < 1 ||
    !Array.isArray(value.videos) ||
    value.videos.length === 0
  ) {
    return null;
  }

  const videos: VideoSummary[] = [];
  for (const entry of value.videos) {
    const parsed = parseVideoSummary(entry);
    if (!parsed) return null;
    videos.push(parsed);
  }

  return {
    topic: value.topic,
    videosAnalyzed: value.videosAnalyzed,
    videos,
  };
}

function parsePositiveInt(raw: string | undefined, fallback: number, name: string): number {
  if (!raw || raw.trim().length === 0) return fallback;
  const parsed = Number(raw);
  if (!Number.isInteger(parsed) || parsed <= 0) {
    throw new Error(`${name} must be a positive integer.`);
  }
  return parsed;
}

async function loadOutputSchema(): Promise<Record<string, unknown>> {
  const raw = await readFile(new URL("./output.schema.json", import.meta.url), "utf8");
  const parsed: unknown = JSON.parse(raw);
  if (!isRecord(parsed)) {
    throw new Error("output.schema.json must contain a JSON object.");
  }
  return parsed;
}

const apiKey = process.env.LUSOR_API_KEY?.trim();
if (!apiKey) {
  throw new Error("Set LUSOR_API_KEY to an API key from the Lusor app.");
}

const topic = process.env.TOPIC?.trim() || "startup marketing";
const videoLimit = parsePositiveInt(process.env.VIDEO_LIMIT, 5, "VIDEO_LIMIT");
const maxCredits = parsePositiveInt(process.env.MAX_CREDITS, 350, "MAX_CREDITS");

const lusor = new Lusor({ apiKey });
const schema = await loadOutputSchema();

const phones = await lusor.devices.list();
const deviceId = process.env.LUSOR_DEVICE_ID?.trim();
const phone = deviceId ? phones.find((p) => p.id === deviceId) : phones.find((p) => p.connected);
if (!phone) {
  throw new Error(
    deviceId
      ? `Phone ${deviceId} not found in this workspace.`
      : "No connected phone found. Connect one in the Lusor app under Phones.",
  );
}

const task = await lusor.agent({
  device: phone.id,
  maxCredits,
  schema,
  prompt: [
    `Open TikTok, dismiss any optional sign-in sheet, and search for "${topic}".`,
    `Open the Videos tab and watch up to ${videoLimit} relevant organic videos, skipping Sponsored ads, LIVE cards, and Shop cards.`,
    "For each video, read the creator's display name (do not fabricate an @handle), caption, numeric like/comment/bookmark/share counts, sponsored boolean, and 4 concise takeaways from the spoken and on-screen content.",
    "Read-only task: never like, double tap, comment, bookmark, follow, or open a product link.",
  ].join(" "),
});

if (task.status !== "completed") {
  throw new Error(`Agent ended with ${task.status}${task.error ? `: ${task.error}` : ""}`);
}

const report = parseResearchReport(task.data);
if (!report) {
  throw new Error("Agent returned data that did not match output.schema.json.");
}

console.log(JSON.stringify(report, null, 2));
