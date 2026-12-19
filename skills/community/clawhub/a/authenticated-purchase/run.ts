import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";
import { stdin, stdout } from "node:process";
import { createInterface } from "node:readline/promises";
import Lusor, { Lusor as LusorApi } from "@lusor/sdk";

type PurchaseStatus = "completed" | "cancelled_by_human" | "failed";

interface PurchaseReceipt {
  status: PurchaseStatus;
  item: string;
  itemPriceUsd: number;
  taxUsd: number;
  totalUsd: number;
  approvalGatePassed: boolean;
  secretExposedToModel: false;
  recording: string;
}

interface HitlPrompt {
  correlationId: string;
  question: string;
}

type ParsedHitlQuestion =
  | { kind: "ordinary" }
  | { kind: "checkout_unverified"; reason: string }
  | { kind: "checkout_verified"; totalUsd: number };

const CHECKOUT_APPROVAL_RE =
  /\b(?:CHECKOUT_APPROVAL|ORDER_TOTAL_USD\s*=|place\s+(?:your\s+|the\s+)?order|approve\s+(?:this\s+|the\s+)?(?:order|purchase|checkout)|confirm\s+(?:this\s+|the\s+)?(?:order|purchase|checkout)|complete\s+(?:this\s+|the\s+)?(?:order|purchase|checkout)|proceed\s+with\s+(?:this\s+|the\s+)?(?:order|purchase|checkout)|final\s+checkout|order\s+approval|checkout\s+approval|ready\s+to\s+(?:order|purchase|buy))\b/i;

const CHECKOUT_MARKER_RE = /\bCHECKOUT_APPROVAL\b/;

const USD_AMOUNT_RE = /^(?:(?:US)?\$\s*)?((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)(?:\s*USD)?$/i;

const ORDER_TOTAL_TOKEN_RE = /\bORDER_TOTAL_USD\s*=\s*((?:[^\s,;|)]|,(?=\d))*)/gi;

const CLAUSE_SPLIT_RE =
  /[\r\n;|]+|(?:,\s*|(?<=\S)\.\s+)(?=(?:[-*•]\s+)?(?:\*{1,2})?[A-Za-z][A-Za-z0-9 _-]*?(?:\*{1,2})?\s*(?:\([^)\n;:=]{1,80}\)\s*)?[:=])/;

const FINAL_TOTAL_LABEL_RE =
  /(?:^|[\s([\-*•,;:|./])(?:\*{1,2})?(?:(?:order|grand|final|estimated)\s+total|(?<!\bitem[s]?\s*-?\s*)(?<!\bsub\s*-?\s*)total)(?:\*{1,2})?(?:\s*\([^)\n;:=]{1,80}\))?\s*[:=]/gi;

const NON_USD_CURRENCY_RE =
  /(?!\$)\p{Sc}|\b(?:EUR|GBP|CAD|AUD|JPY|CNY|RMB|CHF|INR|MXN|BRL|KRW|NZD|SGD|HKD|ZAR|PLN|CZK|SEK|NOK|DKK|AED|SAR|TWD|THB|VND|PHP|IDR|MYR)(?=\b|\d)/iu;

const UNVERIFIED_TOTAL_PLACEHOLDER_RE = /\b(?:tbd|tbc|n\/a|unknown|pending|unavailable)\b|~/i;

const FINAL_TOTAL_VALUE_TOKEN_RE =
  /(?<![\w])(?:[A-Za-z]{1,3}\$|[+-]\s*\$\s*|\$\s*[+-]?|[+-])?(?:\d+(?:,+\d+)*(?:\.+\d+)*|\.+\d+)(?:[A-Za-z+%]+)?/g;

function parseUsdAmount(raw: string): number | null {
  const cleaned = raw.trim().replace(/[.!?]$/, "");
  const match = USD_AMOUNT_RE.exec(cleaned);
  if (!match || !match[1]) return null;
  const parsed = Number(match[1].replaceAll(",", ""));
  return Number.isFinite(parsed) && parsed >= 0 && Number.isSafeInteger(Math.round(parsed * 100))
    ? parsed
    : null;
}

function parseFinalTotalFieldValue(valueText: string): { ok: true; cents: number; amount: number } | { ok: false; reason: string } {
  if (NON_USD_CURRENCY_RE.test(valueText)) {
    return {
      ok: false,
      reason: "final order total line contained a non-USD currency",
    };
  }

  if (UNVERIFIED_TOTAL_PLACEHOLDER_RE.test(valueText)) {
    return {
      ok: false,
      reason: "final order total line contained an unverified placeholder amount",
    };
  }

  const tokens = Array.from(valueText.matchAll(FINAL_TOTAL_VALUE_TOKEN_RE), (match) => match[0]);
  if (tokens.length === 0) {
    return {
      ok: false,
      reason: "final order total line did not contain a verifiable USD amount",
    };
  }

  const fieldCents = new Map<number, number>();
  for (const token of tokens) {
    const parsed = parseUsdAmount(token);
    if (parsed === null) {
      return {
        ok: false,
        reason: "final order total line contained a malformed USD amount",
      };
    }
    fieldCents.set(Math.round(parsed * 100), parsed);
  }

  if (fieldCents.size !== 1) {
    return {
      ok: false,
      reason: "final order total line contained multiple distinct amounts",
    };
  }

  const first = fieldCents.entries().next();
  if (first.done) {
    return {
      ok: false,
      reason: "final order total line did not contain a verifiable USD amount",
    };
  }

  return { ok: true, cents: first.value[0], amount: first.value[1] };
}

function parseCheckoutApprovalPrompt(question: string): ParsedHitlQuestion {
  if (!CHECKOUT_APPROVAL_RE.test(question)) {
    return { kind: "ordinary" };
  }

  const orderTotalMatches = Array.from(question.matchAll(ORDER_TOTAL_TOKEN_RE));
  if (!CHECKOUT_MARKER_RE.test(question) || orderTotalMatches.length === 0) {
    return {
      kind: "checkout_unverified",
      reason: "checkout approval prompt must include CHECKOUT_APPROVAL and ORDER_TOTAL_USD=<amount>",
    };
  }

  const parsedCents = new Map<number, number>();

  for (const match of orderTotalMatches) {
    const rawValue = match[1] ?? "";
    const parsed = parseUsdAmount(rawValue);
    if (parsed === null) {
      return {
        kind: "checkout_unverified",
        reason: "malformed ORDER_TOTAL_USD value in checkout approval prompt",
      };
    }
    parsedCents.set(Math.round(parsed * 100), parsed);
  }

  for (const clause of question.split(CLAUSE_SPLIT_RE)) {
    const labelMatches = Array.from(clause.matchAll(FINAL_TOTAL_LABEL_RE));
    for (let i = 0; i < labelMatches.length; i += 1) {
      const current = labelMatches[i];
      if (!current || current.index === undefined) continue;
      const valueStart = current.index + current[0].length;
      const next = labelMatches[i + 1];
      const valueEnd = next?.index ?? clause.length;
      const fieldResult = parseFinalTotalFieldValue(clause.slice(valueStart, valueEnd));
      if (!fieldResult.ok) {
        return {
          kind: "checkout_unverified",
          reason: fieldResult.reason,
        };
      }
      parsedCents.set(fieldResult.cents, fieldResult.amount);
    }
  }

  if (parsedCents.size !== 1) {
    return {
      kind: "checkout_unverified",
      reason:
        parsedCents.size === 0
          ? "checkout approval prompt did not include a verifiable final order total"
          : "checkout approval prompt listed conflicting order totals",
    };
  }

  const [totalUsd] = parsedCents.values();
  if (totalUsd === undefined) {
    return {
      kind: "checkout_unverified",
      reason: "checkout approval prompt did not include a verifiable final order total",
    };
  }

  return { kind: "checkout_verified", totalUsd };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function isPurchaseStatus(value: unknown): value is PurchaseStatus {
  return value === "completed" || value === "cancelled_by_human" || value === "failed";
}

function parseHitlPrompt(events: LusorApi.SessionEvent[]): HitlPrompt | null {
  for (let i = events.length - 1; i >= 0; i -= 1) {
    const event = events[i];
    if (!event || event.type !== "hitl_requested" || !isRecord(event.data)) continue;
    const correlationId = event.data.correlation_id;
    const question = event.data.question;
    if (typeof correlationId === "string" && correlationId.length > 0) {
      return {
        correlationId,
        question: typeof question === "string" && question.length > 0
          ? question
          : JSON.stringify(event.data),
      };
    }
  }
  return null;
}

function parsePurchaseReceipt(
  value: unknown,
  approvalGatePassed: boolean,
  recordingFallback: string,
): PurchaseReceipt | null {
  if (!isRecord(value)) return null;
  if (
    !isPurchaseStatus(value.status) ||
    typeof value.item !== "string" ||
    value.item.length === 0 ||
    !isFiniteNumber(value.itemPriceUsd) ||
    value.itemPriceUsd < 0 ||
    !isFiniteNumber(value.taxUsd) ||
    value.taxUsd < 0 ||
    !isFiniteNumber(value.totalUsd) ||
    value.totalUsd < 0
  ) {
    return null;
  }

  const recording =
    typeof value.recording === "string" && value.recording.length > 0
      ? value.recording
      : recordingFallback;

  return {
    status: value.status,
    item: value.item,
    itemPriceUsd: value.itemPriceUsd,
    taxUsd: value.taxUsd,
    totalUsd: value.totalUsd,
    approvalGatePassed,
    secretExposedToModel: false,
    recording,
  };
}

function parsePositiveNumber(raw: string | undefined, fallback: number, name: string): number {
  if (!raw || raw.trim().length === 0) return fallback;
  const parsed = Number(raw);
  if (!Number.isFinite(parsed) || parsed <= 0) {
    throw new Error(`${name} must be a positive number.`);
  }
  return parsed;
}

function parseSecretRefs(raw: string | undefined): string[] {
  const source = raw?.trim() || "amazon.email,amazon.password";
  const refs = source
    .split(",")
    .map((entry) => entry.trim())
    .filter((entry) => entry.length > 0);
  if (refs.length === 0) {
    throw new Error("VAULT_SECRETS must list at least one <slug>.<field> reference.");
  }
  for (const ref of refs) {
    if (!/^[a-z0-9_-]+\.[a-z0-9_-]+$/i.test(ref)) {
      throw new Error(`Invalid Vault secret reference "${ref}". Expected <slug>.<field>.`);
    }
  }
  return refs;
}

async function loadOutputSchema(): Promise<Record<string, unknown>> {
  const raw = await readFile(new URL("./output.schema.json", import.meta.url), "utf8");
  const parsed: unknown = JSON.parse(raw);
  if (!isRecord(parsed)) {
    throw new Error("output.schema.json must contain a JSON object.");
  }
  return parsed;
}

async function askHumanClarification(question: string): Promise<string> {
  const rl = createInterface({ input: stdin, output: stdout });
  try {
    console.error("\nHuman input required before checkout:");
    console.error(question);
    const answer = await rl.question('Enter response (or type "cancel" to abort): ');
    return answer.trim();
  } finally {
    rl.close();
  }
}

async function askCheckoutApproval(params: {
  question: string;
  totalUsd: number;
  maxTotalUsd: number;
}): Promise<boolean> {
  const rl = createInterface({ input: stdin, output: stdout });
  try {
    console.error("\nHuman approval required before placing order:");
    console.error(
      `Verified final total: $${params.totalUsd.toFixed(2)} USD (MAX_TOTAL_USD cap: $${params.maxTotalUsd.toFixed(2)} USD)`,
    );
    console.error(params.question);
    const answer = await rl.question('Type "approve" to place the order (anything else cancels): ');
    return answer.trim().toLowerCase() === "approve";
  } finally {
    rl.close();
  }
}

async function resolveRecordingRef(session: ReturnType<Lusor["session"]>): Promise<string> {
  for (let attempt = 0; attempt < 10; attempt += 1) {
    const rec = await session.recording();
    if (rec.recording_status !== "pending") {
      const firstSegment = rec.data?.segments[0];
      if (firstSegment && typeof firstSegment.url === "string" && firstSegment.url.length > 0) {
        return firstSegment.url;
      }
      return "recording.mp4";
    }
    await new Promise((resolve) => setTimeout(resolve, 3000));
  }
  return "recording.mp4";
}

const apiKey = process.env.LUSOR_API_KEY?.trim();
if (!apiKey) {
  throw new Error("Set LUSOR_API_KEY to an API key from the Lusor app.");
}

const itemQuery = process.env.PURCHASE_ITEM?.trim() || "FNTCASE Magnetic Clear Case for iPhone 18 Pro";
const maxTotalUsd = parsePositiveNumber(process.env.MAX_TOTAL_USD, 15, "MAX_TOTAL_USD");
const secrets = parseSecretRefs(process.env.VAULT_SECRETS);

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

const created = await phone.sessions.create({
  "Idempotency-Key": randomUUID(),
  prompt: [
    `Open the Amazon shopping app and find "${itemQuery}".`,
    "If sign-in is required, use the attached workspace Vault secrets without echoing credentials.",
    `Add the matching item to cart and proceed to the final checkout screen. Verify the order total including tax does not exceed $${maxTotalUsd.toFixed(2)} USD.`,
    'Before tapping Place your order, pause and ask the human for explicit approval. Start that final checkout approval question with "CHECKOUT_APPROVAL" and include "ORDER_TOTAL_USD=<amount>" (for example ORDER_TOTAL_USD=8.68) plus the exact item name, item price, tax, and order total.',
    "Only tap Place your order if the human approves the final checkout prompt. If declined or over budget, cancel checkout and report status cancelled_by_human.",
  ].join(" "),
  schema,
  secrets,
  recording: true,
});

const session = lusor.session(created.id);
const answeredCorrelations = new Set<string>();
let approvalGatePassed = false;

const terminalStatuses = new Set<LusorApi.SessionStatusV2>([
  "completed",
  "complete",
  "failed",
  "cancelled",
]);

for (;;) {
  const current = await session.status();
  if (terminalStatuses.has(current.status)) {
    break;
  }

  if (current.status === "awaiting_human") {
    const { data: events } = await session.events();
    const hitl = parseHitlPrompt(events);
    if (hitl && !answeredCorrelations.has(hitl.correlationId)) {
      const parsed = parseCheckoutApprovalPrompt(hitl.question);
      let response: string;

      switch (parsed.kind) {
        case "ordinary": {
          const humanInput = await askHumanClarification(hitl.question);
          if (humanInput.length === 0 || humanInput.toLowerCase() === "cancel") {
            approvalGatePassed = false;
            response =
              "Cancelled by human. Do not place any order; cancel checkout and return status cancelled_by_human.";
          } else {
            response =
              `Note: This is NOT order approval. Do not place any order until you reach the final checkout screen and pause with CHECKOUT_APPROVAL and ORDER_TOTAL_USD=<amount> for explicit human approval. Human response: ${humanInput}`;
          }
          break;
        }
        case "checkout_unverified": {
          approvalGatePassed = false;
          console.error(
            `\nAutomatically declined checkout approval: ${parsed.reason} (cap: $${maxTotalUsd.toFixed(2)} USD).`,
          );
          response =
            `Declined. Final checkout total could not be verified within the $${maxTotalUsd.toFixed(2)} USD spending cap (${parsed.reason}). Do not place the order; cancel checkout and return status cancelled_by_human.`;
          break;
        }
        case "checkout_verified": {
          if (parsed.totalUsd > maxTotalUsd) {
            approvalGatePassed = false;
            console.error(
              `\nAutomatically declined checkout approval: reported total $${parsed.totalUsd.toFixed(2)} USD exceeds MAX_TOTAL_USD ($${maxTotalUsd.toFixed(2)} USD).`,
            );
            response =
              `Declined. Reported final checkout total $${parsed.totalUsd.toFixed(2)} USD exceeds the $${maxTotalUsd.toFixed(2)} USD spending cap. Do not place the order; cancel checkout and return status cancelled_by_human.`;
          } else {
            const approved = await askCheckoutApproval({
              question: hitl.question,
              totalUsd: parsed.totalUsd,
              maxTotalUsd,
            });
            approvalGatePassed = approved;
            response = approved
              ? `Approved. Verified final total $${parsed.totalUsd.toFixed(2)} USD is within the $${maxTotalUsd.toFixed(2)} USD cap. Place the order now and return the receipt JSON.`
              : "Declined. Do not place the order; cancel checkout and return status cancelled_by_human.";
          }
          break;
        }
        default: {
          const _exhaustive: never = parsed;
          void _exhaustive;
          throw new Error("Unhandled HITL prompt kind.");
        }
      }

      answeredCorrelations.add(hitl.correlationId);
      await session.answer({
        correlation_id: hitl.correlationId,
        response,
      });
    }
  }

  await new Promise((resolve) => setTimeout(resolve, 3000));
}

const finalSession = await session.get();
if (finalSession.status !== "completed" && finalSession.status !== "complete") {
  throw new Error(
    `Session ended with ${finalSession.status}${finalSession.error ? `: ${finalSession.error}` : ""}`,
  );
}

const recording = await resolveRecordingRef(session);
const receipt = parsePurchaseReceipt(finalSession.output, approvalGatePassed, recording);
if (!receipt) {
  throw new Error("Session returned output that did not match output.schema.json.");
}
if (receipt.status === "completed") {
  if (!approvalGatePassed) {
    throw new Error("Order reported completed without passing the verified human approval gate.");
  }
  if (receipt.totalUsd > maxTotalUsd) {
    throw new Error(
      `Order reported completed with total $${receipt.totalUsd.toFixed(2)} USD exceeding MAX_TOTAL_USD ($${maxTotalUsd.toFixed(2)} USD).`,
    );
  }
}

console.log(JSON.stringify(receipt, null, 2));
