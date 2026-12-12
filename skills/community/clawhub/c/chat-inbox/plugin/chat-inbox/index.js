import { appendFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { homedir } from "node:os";
import { definePluginEntry } from "openclaw/plugin-sdk/plugin-entry";

// Appends every inbound message to a durable JSONL inbox before the model runs.
// Fail-open: capture errors are logged and never block message delivery.
const OUT_ROOT = process.env.INBOX_CAPTURE_ROOT || join(homedir(), ".openclaw", "state", "inbox-capture");
const MAX_SEEN = 5000;
const seen = new Set();

function localDay(d = new Date()) {
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function remember(id) {
  if (seen.has(id)) return false;
  seen.add(id);
  if (seen.size > MAX_SEEN) seen.delete(seen.values().next().value);
  return true;
}

export default definePluginEntry({
  id: "chat-inbox",
  name: "Chat Inbox Capture",
  description: "Append every inbound message from any channel to a durable JSONL inbox before the model runs.",
  register(api) {
    api.on("message_received", (event, ctx) => {
      try {
        const channel = ctx?.channelId || "unknown";
        const content = typeof event?.content === "string" ? event.content : "";
        if (!content.trim()) return;
        const id = String(event?.messageId || `${event?.timestamp || ""}|${event?.senderId || ""}|${content.slice(0, 64)}`);
        if (!remember(id)) return;
        const ts = new Date(event?.timestamp || Date.now());
        const row = {
          ts: ts.toISOString(),
          channel,
          accountId: ctx?.accountId ?? null,
          conversationId: ctx?.conversationId ?? null,
          sessionKey: ctx?.sessionKey ?? null,
          senderId: event?.senderId ?? null,
          from: event?.from ?? null,
          messageId: event?.messageId ?? null,
          threadId: event?.threadId ?? null,
          content,
        };
        const dir = join(OUT_ROOT, channel);
        mkdirSync(dir, { recursive: true });
        appendFileSync(join(dir, `raw-${localDay(ts)}.jsonl`), JSON.stringify(row) + "\n", "utf8");
      } catch (err) {
        try { api.logger?.warn?.(`[chat-inbox] capture failed: ${err?.message || err}`); } catch {}
      }
    }, { eligibleTriggers: ["user"] });
  },
});