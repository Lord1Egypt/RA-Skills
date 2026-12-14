import { parseArgs } from "node:util";
import { setTimeout as delay } from "node:timers/promises";

export function options(strings, flags, help) {
  const argv = process.argv.slice(2);
  if (!argv.length || argv.includes("--help") || argv.includes("-h")) {
    console.log(help);
    return;
  }
  return parseArgs({
    args: argv,
    options: Object.fromEntries([
      ...strings.map((name) => [name, { type: "string" }]),
      ...flags.map((name) => [name, { type: "boolean" }]),
    ]),
  }).values;
}

export function integer(value, field, min, max) {
  const n = Number(value);
  if (!/^\d+$/.test(String(value)) || !Number.isSafeInteger(n) || n < min || n > max)
    throw Error(field + " must be a whole number between " + min + " and " + max);
  return n;
}

async function request(path, body) {
  const key = process.env.PIXMIND_API_KEY;
  if (!key) throw Error("Configure PIXMIND_API_KEY in the external host");
  const base = (process.env.PIXMIND_API_BASE || "https://aihub-admin.aimix.pro").replace(
    /\/+$/,
    "",
  );
  const res = await fetch(base + "/api-platform/v1/" + path, {
    method: body ? "POST" : "GET",
    redirect: "error",
    signal: AbortSignal.timeout(120000),
    headers: { Authorization: "Bearer " + key, "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const result = await res.json().catch(() => null);
  if (!res.ok || result?.code !== 1000 || !result.data) {
    const detail = String(result?.message || "Invalid API response").replaceAll(key, "[redacted]");
    throw Error("Pixmind " + (result?.code || res.status) + ": " + detail);
  }
  return result;
}

export async function generate(args, body) {
  if (args.models) {
    if (Object.keys(args).length !== 1) throw Error("Use --models by itself");
    console.log(JSON.stringify(await request("models")));
    return;
  }
  if (!body.prompt?.trim() || [...body.prompt].length > 20000)
    throw Error("Provide a prompt of 1–20000 characters");
  if (!body.model.trim()) throw Error("A model ID is required");
  if (args.image !== undefined) {
    const url = new URL(args.image);
    if (!["https:", "http:"].includes(url.protocol) || url.username || url.password)
      throw Error("Provide a public HTTP(S) reference image");
  }
  const expected = (args.image ? "img2" : "text2") + (body.type === "image" ? "img" : "video");
  if (args.type !== undefined && args.type !== expected)
    throw Error("--type conflicts with the reference image. Expected " + expected);
  body.generateType = expected;
  if (!args.yes) {
    const { prompt, image, imageUrl, ...settings } = body;
    console.log(
      JSON.stringify({
        requiresConfirmation: true,
        settings,
        hasReference: Boolean(image || imageUrl),
        message: "Review settings and cost, then add --yes to submit once.",
      }),
    );
    return;
  }
  const result = await request("generations", body);
  if (!result.data.taskId) throw Error("No task ID. Check task history before retrying.");
  console.log(JSON.stringify(result));
}

export async function status() {
  const args = options(
    ["task-id", "interval", "timeout"],
    ["poll"],
    "node task-status.js --task-id <numeric ID> [--poll] [--interval <ms>] [--timeout <seconds>]",
  );
  if (!args) return;
  const id = args["task-id"];
  if (!/^\d+$/.test(id || "")) throw Error("A numeric --task-id is required");
  const interval = integer(args.interval ?? 3000, "interval", 1000, 300000);
  const deadline = Date.now() + 1000 * integer(args.timeout ?? 1800, "timeout", 1, 86400);
  while (Date.now() < deadline) {
    const result = await request("tasks/" + id);
    const state = String(result.data.status || "").toLowerCase();
    if (!state) throw Error("No status returned for task " + id);
    if (["failed", "error", "cancelled", "canceled", "expired"].includes(state)) {
      console.error(JSON.stringify(result));
      process.exitCode = 1;
      return;
    }
    if (!args.poll || ["ready", "success", "completed"].includes(state)) {
      console.log(JSON.stringify(result));
      return;
    }
    console.error("Task " + id + " " + state);
    await delay(Math.min(interval, Math.max(0, deadline - Date.now())));
  }
  throw Error("Polling timed out. Resume with --task-id " + id);
}

export function onError(error) {
  console.error(error.message);
  process.exitCode = 1;
}
