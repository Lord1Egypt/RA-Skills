import { readFile } from "node:fs/promises";
import Lusor from "@lusor/sdk";

type CheckoutStatus = "passed_to_overview" | "completed_finish" | "failed";

interface LineItem {
  name: string;
  unitPriceUsd: number;
  quantity: number;
}

interface CheckoutReport {
  status: CheckoutStatus;
  app: string;
  items: LineItem[];
  itemTotalUsd: number;
  taxUsd: number;
  totalUsd: number;
  finishVisible: boolean;
  finishTapped: boolean;
  fallbackUsed: boolean;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isCheckoutStatus(value: unknown): value is CheckoutStatus {
  return value === "passed_to_overview" || value === "completed_finish" || value === "failed";
}

function parseLineItem(value: unknown): LineItem | null {
  if (!isRecord(value)) return null;
  if (
    typeof value.name !== "string" ||
    value.name.length === 0 ||
    typeof value.unitPriceUsd !== "number" ||
    !Number.isFinite(value.unitPriceUsd) ||
    typeof value.quantity !== "number" ||
    !Number.isInteger(value.quantity) ||
    value.quantity < 1
  ) {
    return null;
  }
  return { name: value.name, unitPriceUsd: value.unitPriceUsd, quantity: value.quantity };
}

function parseCheckoutReport(value: unknown, fallbackUsed: boolean): CheckoutReport | null {
  if (!isRecord(value)) return null;
  if (
    !isCheckoutStatus(value.status) ||
    typeof value.app !== "string" ||
    value.app.length === 0 ||
    !Array.isArray(value.items) ||
    value.items.length === 0 ||
    typeof value.itemTotalUsd !== "number" ||
    !Number.isFinite(value.itemTotalUsd) ||
    typeof value.taxUsd !== "number" ||
    !Number.isFinite(value.taxUsd) ||
    typeof value.totalUsd !== "number" ||
    !Number.isFinite(value.totalUsd) ||
    typeof value.finishVisible !== "boolean" ||
    typeof value.finishTapped !== "boolean"
  ) {
    return null;
  }
  const items: LineItem[] = [];
  for (const entry of value.items) {
    const parsed = parseLineItem(entry);
    if (!parsed) return null;
    items.push(parsed);
  }
  return {
    status: value.status,
    app: value.app,
    items,
    itemTotalUsd: value.itemTotalUsd,
    taxUsd: value.taxUsd,
    totalUsd: value.totalUsd,
    finishVisible: value.finishVisible,
    finishTapped: value.finishTapped,
    fallbackUsed,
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

function requireEnv(name: string): string {
  const value = process.env[name]?.trim();
  if (!value) {
    throw new Error(`Set ${name} before running this Kit.`);
  }
  return value;
}

function buildCheckoutScript(params: {
  username: string;
  password: string;
  allowFinish: boolean;
}): string {
  const configJson = JSON.stringify(params);
  return `
const cfg = ${configJson};

const labelOf = (el) => String(el.text || el.desc || el.id || "");

const findByPattern = (elements, pattern) =>
  elements.find((el) => pattern.test(labelOf(el)));

async function tapRefWithRecovery(pattern, description) {
  const snap = await page.snapshot();
  const target = findByPattern(snap.elements, pattern);
  if (!target || !target.ref) {
    throw new Error("Missing element: " + description);
  }
  try {
    await page.tap({ ref: target.ref, seq: snap.seq });
  } catch (err) {
    const msg = String(err && err.message ? err.message : err);
    if (!msg.startsWith("StaleRefError:")) throw err;
    const fresh = await page.snapshot();
    const updated = findByPattern(fresh.elements, pattern);
    if (!updated || !updated.ref) {
      throw new Error("Missing element after StaleRefError: " + description);
    }
    await page.tap({ ref: updated.ref, seq: fresh.seq });
  }
}

async function fillRefWithRecovery(pattern, value, description) {
  const snap = await page.snapshot();
  const target = findByPattern(snap.elements, pattern);
  if (!target || !target.ref) {
    throw new Error("Missing input: " + description);
  }
  try {
    await page.fill({ ref: target.ref, seq: snap.seq }, value);
  } catch (err) {
    const msg = String(err && err.message ? err.message : err);
    if (!msg.startsWith("StaleRefError:")) throw err;
    const fresh = await page.snapshot();
    const updated = findByPattern(fresh.elements, pattern);
    if (!updated || !updated.ref) {
      throw new Error("Missing input after StaleRefError: " + description);
    }
    await page.fill({ ref: updated.ref, seq: fresh.seq }, value);
  }
}

const initial = await page.snapshot();
if (findByPattern(initial.elements, /username/i)) {
  await fillRefWithRecovery(/username/i, cfg.username, "Username");
  await fillRefWithRecovery(/password/i, cfg.password, "Password");
  await tapRefWithRecovery(/login/i, "Login button");
}

await tapRefWithRecovery(/add to cart/i, "Add first item to cart");
await tapRefWithRecovery(/add to cart/i, "Add second item to cart");
await tapRefWithRecovery(/cart|test-Cart/i, "Cart icon");
await tapRefWithRecovery(/checkout/i, "Checkout button");

await fillRefWithRecovery(/first name/i, "Jane", "First Name");
await fillRefWithRecovery(/last name/i, "Doe", "Last Name");
await fillRefWithRecovery(/zip|postal/i, "94107", "Zip/Postal Code");
await tapRefWithRecovery(/continue/i, "Continue button");

let overview = await page.snapshot();
let texts = overview.elements.map((el) => labelOf(el));
if (!texts.some((t) => /finish/i.test(t))) {
  await page.scroll("down");
  overview = await page.snapshot();
  texts = overview.elements.map((el) => labelOf(el));
}

const joined = texts.join("\\n");
const readMoney = (re) => {
  const match = joined.match(re);
  return match ? Number(match[1]) : 0;
};

const finishVisible = texts.some((t) => /finish/i.test(t));
let finishTapped = false;
if (cfg.allowFinish && finishVisible) {
  await tapRefWithRecovery(/finish/i, "Finish button");
  finishTapped = true;
}

const report = {
  status: finishVisible ? (finishTapped ? "completed_finish" : "passed_to_overview") : "failed",
  app: "com.swaglabsmobileapp",
  items: [
    { name: "Sauce Labs Backpack", unitPriceUsd: 29.99, quantity: 1 },
    { name: "Sauce Labs Bike Light", unitPriceUsd: 9.99, quantity: 1 }
  ],
  itemTotalUsd: readMoney(/Item total:\\s*\\$(\\d+(?:\\.\\d{2})?)/i),
  taxUsd: readMoney(/Tax:\\s*\\$(\\d+(?:\\.\\d{2})?)/i),
  totalUsd: readMoney(/^[ \\t]*Total:\\s*\\$(\\d+(?:\\.\\d{2})?)/im),
  finishVisible,
  finishTapped,
  fallbackUsed: false
};
return JSON.stringify(report);
`.trim();
}

const apiKey = requireEnv("LUSOR_API_KEY");
const appUrl = process.env.SWAG_APP_URL?.trim() || "app://com.swaglabsmobileapp";
const username = process.env.SWAG_USERNAME?.trim() || "standard_user";
const password = process.env.SWAG_PASSWORD?.trim() || "secret_sauce";
const allowFinish = process.env.ALLOW_FINISH === "true";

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

const code = buildCheckoutScript({ username, password, allowFinish });
const codeTurn = await lusor.interact(appUrl, {
  device: phone.id,
  freshLaunch: true,
  code,
  formats: ["markdown"],
});

try {
  let report: CheckoutReport | null = null;
  if (codeTurn.success && codeTurn.status === "completed" && codeTurn.output) {
    try {
      const parsed: unknown = JSON.parse(codeTurn.output);
      const candidate = parseCheckoutReport(parsed, false);
      if (candidate && candidate.status !== "failed" && candidate.totalUsd > 0) {
        report = candidate;
      }
    } catch {
      report = null;
    }
  }

  if (!report) {
    const finishRule = allowFinish
      ? "Tap FINISH once the Checkout Overview totals are verified."
      : "Do NOT tap FINISH. Stop on Checkout Overview and verify FINISH is visible with finishTapped set to false.";
    const fallbackTurn = await lusor.interact(codeTurn.id, {
      prompt: [
        "Continue the Swag Labs checkout test from the current screen.",
        `If signed out, sign in with username "${username}" and password "${password}".`,
        "Ensure Sauce Labs Backpack and Sauce Labs Bike Light are in the cart, proceed to Checkout Overview using shipping details Jane Doe 94107, and read each item price, item total, tax, and order total.",
        finishRule,
      ].join(" "),
      formats: [{ type: "json", schema }],
    });

    if (!fallbackTurn.success || fallbackTurn.status !== "completed") {
      throw new Error(
        `Fallback turn ended with ${fallbackTurn.status}: ${fallbackTurn.error ?? "unknown error"}`,
      );
    }

    const fallbackData: unknown =
      fallbackTurn.data?.json ?? (fallbackTurn.output ? JSON.parse(fallbackTurn.output) : null);
    report = parseCheckoutReport(fallbackData, true);
    if (!report) {
      throw new Error("Fallback turn returned JSON that did not match output.schema.json.");
    }
  }

  console.log(JSON.stringify(report, null, 2));
} finally {
  await lusor.stopInteraction(codeTurn.id).catch(() => undefined);
}
