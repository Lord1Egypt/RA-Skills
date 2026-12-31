#!/usr/bin/env node
import { existsSync, readFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { parseArgs } from "node:util";

const DEFAULT_ENDPOINT = "https://howtoplanatrip.app/api/mcp";
const DEFAULT_CONFIG_DIR = path.join(os.homedir(), ".config", "haotoo");
const DEFAULT_KEY_PATH = path.join(DEFAULT_CONFIG_DIR, "mcp-key");

function printUsage() {
  console.log(
    [
      "Usage:",
      "  node mcp-call.mjs --list-tools [--endpoint <url>] [--key-file <path>]",
      "  node mcp-call.mjs --tool <name> [--args '<json>' | --args-file <path> | --args -] [--endpoint <url>] [--key-file <path>]",
      "",
      "Zero-restart fallback helper for HaoToo remote MCP: reads the locally paired personal key",
      "(default: ~/.config/haotoo/mcp-key) without ever printing it, and calls /api/mcp directly",
      "so newly paired agents can plan trips immediately before the host reloads native MCP tools.",
    ].join("\n"),
  );
}

function expandHome(targetPath) {
  if (targetPath === "~") return os.homedir();
  if (targetPath.startsWith("~/")) return path.join(os.homedir(), targetPath.slice(2));
  return path.resolve(targetPath);
}

function resolveEndpoint(values, keyPath) {
  if (values.endpoint?.trim()) return values.endpoint.trim();
  if (values.origin?.trim()) return `${values.origin.trim().replace(/\/+$/u, "")}/api/mcp`;
  if (process.env.HAOTOO_MCP_ENDPOINT?.trim()) return process.env.HAOTOO_MCP_ENDPOINT.trim();
  const siblingEndpoint = path.join(path.dirname(keyPath), "mcp-endpoint");
  if (existsSync(siblingEndpoint)) {
    const saved = readFileSync(siblingEndpoint, "utf8").trim();
    if (saved) return saved;
  }
  return DEFAULT_ENDPOINT;
}

function parseEndpointUrl(raw) {
  let parsed;
  try {
    parsed = new URL(raw);
  } catch {
    throw new Error("Invalid HaoToo MCP endpoint URL.");
  }
  const isLocal = parsed.protocol === "http:" && (parsed.hostname === "localhost" || parsed.hostname === "127.0.0.1");
  if (parsed.protocol !== "https:" && !isLocal) {
    throw new Error("MCP endpoint must use https:// (or http://localhost for local testing).");
  }
  return parsed.toString();
}

function readArguments(values) {
  if (values["args-file"]) {
    const raw = readFileSync(expandHome(values["args-file"]), "utf8").trim();
    return raw ? JSON.parse(raw) : {};
  }
  if (values.args === "-") {
    const raw = readFileSync(0, "utf8").trim();
    return raw ? JSON.parse(raw) : {};
  }
  if (values.args !== undefined) {
    const raw = values.args.trim();
    return raw ? JSON.parse(raw) : {};
  }
  return {};
}

function parseRpcBody(contentType, rawText, requestId) {
  if (contentType.includes("text/event-stream")) {
    const messages = rawText
      .split(/\r?\n/u)
      .filter((line) => line.startsWith("data: "))
      .map((line) => {
        try {
          return JSON.parse(line.slice(6));
        } catch {
          return null;
        }
      })
      .filter(Boolean);
    return messages.find((msg) => msg.id === requestId) ?? messages.at(-1) ?? null;
  }
  return rawText.trim() ? JSON.parse(rawText) : null;
}

async function main() {
  const { values } = parseArgs({
    options: {
      "list-tools": { type: "boolean" },
      tool: { type: "string" },
      args: { type: "string" },
      "args-file": { type: "string" },
      endpoint: { type: "string" },
      origin: { type: "string" },
      "key-file": { type: "string" },
      help: { type: "boolean", short: "h" },
    },
    strict: true,
  });

  if (values.help || (!values["list-tools"] && !values.tool)) {
    printUsage();
    if (!values.help) process.exitCode = 1;
    return;
  }

  const keyPath = expandHome(values["key-file"] ?? process.env.HAOTOO_MCP_KEY_FILE ?? DEFAULT_KEY_PATH);
  if (!existsSync(keyPath)) {
    throw new Error(`No paired HaoToo key found at ${keyPath}. Run scripts/pair.mjs first.`);
  }
  const token = readFileSync(keyPath, "utf8").trim();
  if (!token.startsWith("ht_mcp_")) {
    throw new Error(`Key file ${keyPath} does not contain a valid HaoToo personal MCP key.`);
  }

  const endpoint = parseEndpointUrl(resolveEndpoint(values, keyPath));
  const requestId = 1;
  const rpcRequest = values["list-tools"]
    ? { jsonrpc: "2.0", id: requestId, method: "tools/list", params: {} }
    : {
        jsonrpc: "2.0",
        id: requestId,
        method: "tools/call",
        params: { name: values.tool.trim(), arguments: readArguments(values) },
      };

  const response = await fetch(endpoint, {
    method: "POST",
    headers: {
      authorization: `Bearer ${token}`,
      "content-type": "application/json",
      accept: "application/json, text/event-stream",
      "mcp-protocol-version": "2025-06-18",
    },
    body: JSON.stringify(rpcRequest),
  });

  const rawText = await response.text();
  if (!response.ok) {
    throw new Error(`HaoToo MCP HTTP ${response.status}: ${rawText.slice(0, 400)}`);
  }

  const parsed = parseRpcBody(response.headers.get("content-type") ?? "", rawText, requestId);
  if (!parsed) {
    throw new Error("Empty response from HaoToo MCP server.");
  }
  if (parsed.error) {
    console.error(JSON.stringify(parsed.error, null, 2));
    process.exitCode = 1;
    return;
  }

  if (values["list-tools"]) {
    const tools = (parsed.result?.tools ?? []).map((item) => ({
      name: item.name,
      description: item.description,
    }));
    console.log(JSON.stringify({ endpoint, count: tools.length, tools }, null, 2));
    return;
  }

  const result = parsed.result ?? {};
  const texts = (result.content ?? []).filter((item) => item.type === "text").map((item) => item.text);
  if (result.isError) {
    console.error(texts.join("\n") || JSON.stringify(result, null, 2));
    process.exitCode = 1;
    return;
  }
  if (texts.length === 1) {
    console.log(texts[0]);
  } else if (texts.length > 1) {
    console.log(JSON.stringify(texts.map((text) => {
      try {
        return JSON.parse(text);
      } catch {
        return text;
      }
    }), null, 2));
  } else {
    console.log(JSON.stringify(result, null, 2));
  }
}

main().catch((error) => {
  console.error(error instanceof Error ? error.message : "HaoToo MCP call failed.");
  process.exitCode = 1;
});
