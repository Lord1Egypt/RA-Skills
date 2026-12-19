import { readFile } from "node:fs/promises";
import Lusor from "@lusor/sdk";

type PriceDisplayMode = "total_stay" | "per_night";

interface StayOption {
  rank: number;
  name: string;
  displayedTotalUsd: number;
  nightlyUsd: number;
  priceDisplayMode: PriceDisplayMode;
  rating: number | null;
  reviewCount: number | null;
  guestFavorite: boolean;
}

interface AirbnbStayReport {
  destination: string;
  nights: number;
  guests: number;
  maxNightlyUsd: number;
  currency: string;
  stays: StayOption[];
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function isPriceDisplayMode(value: unknown): value is PriceDisplayMode {
  return value === "total_stay" || value === "per_night";
}

function parseStayOption(value: unknown): StayOption | null {
  if (!isRecord(value)) return null;
  const rating = value.rating === null || isFiniteNumber(value.rating) ? value.rating : undefined;
  const reviewCount =
    value.reviewCount === null || (typeof value.reviewCount === "number" && Number.isInteger(value.reviewCount))
      ? value.reviewCount
      : undefined;

  if (
    typeof value.rank !== "number" ||
    !Number.isInteger(value.rank) ||
    value.rank < 1 ||
    typeof value.name !== "string" ||
    value.name.length === 0 ||
    !isFiniteNumber(value.displayedTotalUsd) ||
    value.displayedTotalUsd < 0 ||
    !isFiniteNumber(value.nightlyUsd) ||
    value.nightlyUsd < 0 ||
    !isPriceDisplayMode(value.priceDisplayMode) ||
    rating === undefined ||
    reviewCount === undefined ||
    typeof value.guestFavorite !== "boolean"
  ) {
    return null;
  }

  return {
    rank: value.rank,
    name: value.name,
    displayedTotalUsd: value.displayedTotalUsd,
    nightlyUsd: value.nightlyUsd,
    priceDisplayMode: value.priceDisplayMode,
    rating,
    reviewCount,
    guestFavorite: value.guestFavorite,
  };
}

function parseStayReport(value: unknown): AirbnbStayReport | null {
  if (!isRecord(value)) return null;
  if (
    typeof value.destination !== "string" ||
    value.destination.length === 0 ||
    typeof value.nights !== "number" ||
    !Number.isInteger(value.nights) ||
    value.nights < 1 ||
    typeof value.guests !== "number" ||
    !Number.isInteger(value.guests) ||
    value.guests < 1 ||
    !isFiniteNumber(value.maxNightlyUsd) ||
    value.maxNightlyUsd <= 0 ||
    typeof value.currency !== "string" ||
    value.currency.length !== 3 ||
    !Array.isArray(value.stays) ||
    value.stays.length === 0
  ) {
    return null;
  }

  const stays: StayOption[] = [];
  for (const entry of value.stays) {
    const parsed = parseStayOption(entry);
    if (!parsed) return null;
    stays.push(parsed);
  }

  return {
    destination: value.destination,
    nights: value.nights,
    guests: value.guests,
    maxNightlyUsd: value.maxNightlyUsd,
    currency: value.currency,
    stays,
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

function parsePositiveNumber(raw: string | undefined, fallback: number, name: string): number {
  if (!raw || raw.trim().length === 0) return fallback;
  const parsed = Number(raw);
  if (!Number.isFinite(parsed) || parsed <= 0) {
    throw new Error(`${name} must be a positive number.`);
  }
  return parsed;
}

const MS_PER_DAY = 86_400_000;
const MAX_ISO_UTC_MS = Date.UTC(9999, 11, 31);
const ISO_DATE_RE = /^(\d{4})-(\d{2})-(\d{2})$/;

interface ParsedIsoDate {
  iso: string;
  utcMs: number;
}

type StayDates =
  | { kind: "flexible"; nights: number; dateInstruction: string }
  | { kind: "exact"; checkIn: string; checkOut: string; nights: number; dateInstruction: string };

function parseIsoDate(raw: string, name: string): ParsedIsoDate {
  const match = ISO_DATE_RE.exec(raw);
  if (!match || !match[1] || !match[2] || !match[3]) {
    throw new Error(`${name} must be in YYYY-MM-DD format.`);
  }
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const utcMs = Date.UTC(year, month - 1, day);
  const date = new Date(utcMs);
  if (
    date.getUTCFullYear() !== year ||
    date.getUTCMonth() !== month - 1 ||
    date.getUTCDate() !== day
  ) {
    throw new Error(`${name} is not a valid calendar date: ${raw}.`);
  }
  return { iso: raw, utcMs };
}

function formatUtcDate(utcMs: number): string {
  const date = new Date(utcMs);
  const yyyy = String(date.getUTCFullYear()).padStart(4, "0");
  const mm = String(date.getUTCMonth() + 1).padStart(2, "0");
  const dd = String(date.getUTCDate()).padStart(2, "0");
  return `${yyyy}-${mm}-${dd}`;
}

function formatNightLabel(nights: number): string {
  return nights === 1 ? "1 night" : `${nights} nights`;
}

function resolveStayDates(params: {
  checkInRaw: string | undefined;
  checkOutRaw: string | undefined;
  nightsRaw: string | undefined;
  defaultNights: number;
}): StayDates {
  const checkIn = params.checkInRaw?.trim() || undefined;
  const checkOut = params.checkOutRaw?.trim() || undefined;

  if (!checkIn) {
    if (checkOut) {
      throw new Error("CHECK_OUT requires CHECK_IN.");
    }
    const nights = parsePositiveInt(params.nightsRaw, params.defaultNights, "NIGHTS");
    return {
      kind: "flexible",
      nights,
      dateInstruction: `Pick a ${nights}-night stay in the next available month.`,
    };
  }

  const parsedCheckIn = parseIsoDate(checkIn, "CHECK_IN");

  if (!checkOut) {
    const nights = parsePositiveInt(params.nightsRaw, params.defaultNights, "NIGHTS");
    const derivedUtcMs = parsedCheckIn.utcMs + nights * MS_PER_DAY;
    if (!Number.isFinite(derivedUtcMs) || derivedUtcMs > MAX_ISO_UTC_MS) {
      throw new Error(
        `Derived CHECK_OUT from CHECK_IN (${parsedCheckIn.iso}) + NIGHTS (${nights}) exceeds 9999-12-31.`,
      );
    }
    const derivedCheckOut = parseIsoDate(formatUtcDate(derivedUtcMs), "CHECK_OUT").iso;
    return {
      kind: "exact",
      checkIn: parsedCheckIn.iso,
      checkOut: derivedCheckOut,
      nights,
      dateInstruction: `Use exact dates ${parsedCheckIn.iso} to ${derivedCheckOut} (${formatNightLabel(nights)}).`,
    };
  }

  const parsedCheckOut = parseIsoDate(checkOut, "CHECK_OUT");
  const dayDiff = Math.round((parsedCheckOut.utcMs - parsedCheckIn.utcMs) / MS_PER_DAY);
  if (dayDiff <= 0) {
    throw new Error("CHECK_OUT must be after CHECK_IN.");
  }

  if (params.nightsRaw && params.nightsRaw.trim().length > 0) {
    const explicitNights = parsePositiveInt(params.nightsRaw, params.defaultNights, "NIGHTS");
    if (explicitNights !== dayDiff) {
      throw new Error(
        `NIGHTS (${explicitNights}) does not match CHECK_IN to CHECK_OUT (${formatNightLabel(dayDiff)}).`,
      );
    }
  }

  return {
    kind: "exact",
    checkIn: parsedCheckIn.iso,
    checkOut: parsedCheckOut.iso,
    nights: dayDiff,
    dateInstruction: `Use exact dates ${parsedCheckIn.iso} to ${parsedCheckOut.iso} (${formatNightLabel(dayDiff)}).`,
  };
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

const destination = process.env.DESTINATION?.trim() || "Alfama, Lisbon";
const { nights, dateInstruction } = resolveStayDates({
  checkInRaw: process.env.CHECK_IN,
  checkOutRaw: process.env.CHECK_OUT,
  nightsRaw: process.env.NIGHTS,
  defaultNights: 3,
});
const guests = parsePositiveInt(process.env.GUESTS, 2, "GUESTS");
const maxNightlyUsd = parsePositiveNumber(process.env.MAX_NIGHTLY_USD, 120, "MAX_NIGHTLY_USD");
const maxResults = parsePositiveInt(process.env.MAX_RESULTS, 5, "MAX_RESULTS");
const maxCredits = parsePositiveInt(process.env.MAX_CREDITS, 300, "MAX_CREDITS");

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
    `Open Airbnb and search for "${destination}" for ${guests} adults.`,
    dateInstruction,
    `Open Filters, set the maximum nightly price to $${maxNightlyUsd} USD, verify the filter fields before applying, and tap Show places.`,
    `Collect the top ${maxResults} stays ranked by rating and value.`,
    `Check whether each card displays the multi-night total ("total_stay") or a per-night price ("per_night"), and record both displayedTotalUsd (total for all ${nights} nights) and nightlyUsd (per-night price) accurately.`,
    "Record each stay's exact title, rating, review count, and whether it carries the Guest favorite badge.",
    "Read-only task: never tap Reserve, start a booking, save to a wishlist, or message a host.",
  ].join(" "),
});

if (task.status !== "completed") {
  throw new Error(`Agent ended with ${task.status}${task.error ? `: ${task.error}` : ""}`);
}

const report = parseStayReport(task.data);
if (!report) {
  throw new Error("Agent returned data that did not match output.schema.json.");
}

console.log(JSON.stringify(report, null, 2));
