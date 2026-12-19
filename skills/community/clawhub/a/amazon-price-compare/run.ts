import { readFile } from "node:fs/promises";
import Lusor from "@lusor/sdk";

interface SellerOffer {
  condition: string;
  seller: string;
  price: number;
  shipping: string;
}

interface AmazonPriceReport {
  query: string;
  productTitle: string;
  currency: string;
  buyBoxPrice: number;
  listPrice: number | null;
  rating: number | null;
  reviewCount: number | null;
  exitCountry: string | null;
  offers: SellerOffer[];
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function parseOffer(value: unknown): SellerOffer | null {
  if (!isRecord(value)) return null;
  if (
    typeof value.condition !== "string" ||
    value.condition.length === 0 ||
    typeof value.seller !== "string" ||
    value.seller.length === 0 ||
    !isFiniteNumber(value.price) ||
    value.price < 0 ||
    typeof value.shipping !== "string" ||
    value.shipping.length === 0
  ) {
    return null;
  }
  return {
    condition: value.condition,
    seller: value.seller,
    price: value.price,
    shipping: value.shipping,
  };
}

function parsePriceReport(value: unknown, exitCountry: string | null): AmazonPriceReport | null {
  if (!isRecord(value)) return null;
  const listPrice = value.listPrice === null || isFiniteNumber(value.listPrice) ? value.listPrice : undefined;
  const rating = value.rating === null || isFiniteNumber(value.rating) ? value.rating : undefined;
  const reviewCount =
    value.reviewCount === null || (typeof value.reviewCount === "number" && Number.isInteger(value.reviewCount))
      ? value.reviewCount
      : undefined;

  if (
    typeof value.query !== "string" ||
    value.query.length === 0 ||
    typeof value.productTitle !== "string" ||
    value.productTitle.length === 0 ||
    typeof value.currency !== "string" ||
    value.currency.length !== 3 ||
    !isFiniteNumber(value.buyBoxPrice) ||
    value.buyBoxPrice < 0 ||
    listPrice === undefined ||
    rating === undefined ||
    reviewCount === undefined ||
    !Array.isArray(value.offers) ||
    value.offers.length === 0
  ) {
    return null;
  }

  const offers: SellerOffer[] = [];
  for (const entry of value.offers) {
    const parsed = parseOffer(entry);
    if (!parsed) return null;
    offers.push(parsed);
  }

  return {
    query: value.query,
    productTitle: value.productTitle,
    currency: value.currency,
    buyBoxPrice: value.buyBoxPrice,
    listPrice,
    rating,
    reviewCount,
    exitCountry: typeof value.exitCountry === "string" ? value.exitCountry : exitCountry,
    offers,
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

function parseExitCountry(raw: string | undefined): string | null {
  if (!raw || raw.trim().length === 0) return null;
  const normalized = raw.trim().toLowerCase();
  if (!/^[a-z]{2}$/.test(normalized)) {
    throw new Error("LUSOR_EXIT_COUNTRY must be a 2-letter ISO 3166-1 alpha-2 country code (for example us or gb).");
  }
  return normalized;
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

const query = process.env.PRODUCT_QUERY?.trim() || "Sony WH-1000XM5";
const exitCountry = parseExitCountry(process.env.LUSOR_EXIT_COUNTRY);
const maxCredits = parsePositiveInt(process.env.MAX_CREDITS, 250, "MAX_CREDITS");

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

if (exitCountry) {
  await lusor.device(phone.id).setInternetLocation({ country: exitCountry });
}

const task = await lusor.agent({
  device: phone.id,
  maxCredits,
  schema,
  prompt: [
    `Open the Amazon shopping app and search for "${query}".`,
    "Open the primary matching product page (skip Sponsored ads).",
    "Read the exact product title, currency code, Buy Box price, list price if shown, star rating, and total rating count.",
    "Open the New and Used offers list and capture up to the top 4 offers sorted from lowest price upward with condition, seller name, price, and shipping label.",
    "Read-only task: never add anything to the cart, tap Buy Now, or place an order.",
  ].join(" "),
});

if (task.status !== "completed") {
  throw new Error(`Agent ended with ${task.status}${task.error ? `: ${task.error}` : ""}`);
}

const report = parsePriceReport(task.data, exitCountry);
if (!report) {
  throw new Error("Agent returned data that did not match output.schema.json.");
}

console.log(JSON.stringify(report, null, 2));
