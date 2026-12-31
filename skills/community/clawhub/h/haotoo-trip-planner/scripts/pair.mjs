#!/usr/bin/env node
import { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { createInterface } from "node:readline/promises";
import { parseArgs } from "node:util";

const DEFAULT_ORIGIN = "https://howtoplanatrip.app";
const DEFAULT_CONFIG_DIR = path.join(os.homedir(), ".config", "haotoo");
const DEFAULT_KEY_PATH = path.join(DEFAULT_CONFIG_DIR, "mcp-key");
const DEFAULT_ENDPOINT_PATH = path.join(DEFAULT_CONFIG_DIR, "mcp-endpoint");

function printUsage() {
  console.log(
    [
      "Usage: node pair.mjs [--client <name>] [--origin <url>] [--out <key-file>] [--write-mcp-json <config.json>] [--server-name <name>] [--stdin]",
      "",
      "Reads a 10-minute single-use HaoToo pairing code from an interactive terminal prompt or stdin",
      "(keeping the code out of shell argv and chat history), exchanges it for a revocable personal",
      "MCP key, writes the secret directly to a 0600 local file (default: ~/.config/haotoo/mcp-key),",
      "records the paired endpoint in ~/.config/haotoo/mcp-endpoint for zero-restart mcp-call.mjs,",
      "and never prints the permanent key to stdout or stderr.",
    ].join("\n"),
  );
}

function resolveOrigin(raw) {
  const candidate = (raw || DEFAULT_ORIGIN).trim().replace(/\/+$/u, "");
  let parsed;
  try {
    parsed = new URL(candidate);
  } catch {
    throw new Error("Invalid --origin URL.");
  }
  const isLocal = parsed.protocol === "http:" && (parsed.hostname === "localhost" || parsed.hostname === "127.0.0.1");
  if (parsed.protocol !== "https:" && !isLocal) {
    throw new Error("--origin must use https:// (or http://localhost for local testing).");
  }
  return parsed.origin;
}

function expandHome(targetPath) {
  if (targetPath === "~") return os.homedir();
  if (targetPath.startsWith("~/")) return path.join(os.homedir(), targetPath.slice(2));
  return path.resolve(targetPath);
}

function writeSecretFile(filePath, content) {
  const dir = path.dirname(filePath);
  mkdirSync(dir, { recursive: true, mode: 0o700 });
  try {
    chmodSync(dir, 0o700);
  } catch {
    /* Best-effort on platforms without POSIX chmod. */
  }
  writeFileSync(filePath, content, { encoding: "utf8", mode: 0o600 });
  try {
    chmodSync(filePath, 0o600);
  } catch {
    /* Best-effort on platforms without POSIX chmod. */
  }
}

async function readPairingCode(values) {
  const direct = (values.code ?? process.env.HAOTOO_PAIRING_CODE ?? "").trim();
  if (direct) return direct;

  if (values.stdin || !process.stdin.isTTY) {
    const piped = readFileSync(0, "utf8").trim();
    if (piped) {
      const match = piped.match(/\b(ht_pair_[A-Za-z0-9_-]+)\b/u);
      return match ? match[1] : piped;
    }
    if (values.stdin) return "";
  }

  if (process.stdin.isTTY) {
    const rl = createInterface({ input: process.stdin, output: process.stderr });
    try {
      const answer = (await rl.question("Enter one-time HaoToo pairing code (ht_pair_...): ")).trim();
      const match = answer.match(/\b(ht_pair_[A-Za-z0-9_-]+)\b/u);
      return match ? match[1] : answer;
    } finally {
      rl.close();
    }
  }
  return "";
}

function mergeMcpJson(configPath, endpoint, token, requestedServerName) {
  const resolved = expandHome(configPath);
  let doc = {};
  if (existsSync(resolved)) {
    const raw = readFileSync(resolved, "utf8").trim();
    if (raw) {
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        throw new Error(`Existing JSON file ${resolved} is not an object.`);
      }
      doc = parsed;
    }
  }
  const servers =
    doc.mcpServers && typeof doc.mcpServers === "object" && !Array.isArray(doc.mcpServers) ? { ...doc.mcpServers } : {};
  const existingMatch = Object.entries(servers).find(
    ([, entry]) => entry && typeof entry === "object" && (entry.url === endpoint || entry.serverUrl === endpoint),
  )?.[0];
  const serverName = requestedServerName?.trim() || existingMatch || "haotoo";
  const existing = servers[serverName] && typeof servers[serverName] === "object" ? servers[serverName] : {};
  const urlKey = "serverUrl" in existing && !("url" in existing) ? "serverUrl" : "url";
  servers[serverName] = {
    ...existing,
    ...(urlKey === "url" && !("type" in existing) ? { type: "http" } : {}),
    [urlKey]: endpoint,
    headers: {
      ...(existing.headers && typeof existing.headers === "object" ? existing.headers : {}),
      Authorization: `Bearer ${token}`,
    },
  };
  writeSecretFile(resolved, `${JSON.stringify({ ...doc, mcpServers: servers }, null, 2)}\n`);
  return { path: resolved, serverName };
}

async function main() {
  const { values } = parseArgs({
    options: {
      code: { type: "string" },
      stdin: { type: "boolean" },
      origin: { type: "string" },
      client: { type: "string" },
      out: { type: "string" },
      "write-mcp-json": { type: "string" },
      "server-name": { type: "string" },
      help: { type: "boolean", short: "h" },
    },
    strict: true,
  });

  if (values.help) {
    printUsage();
    return;
  }

  const code = await readPairingCode(values);
  if (!code || !code.startsWith("ht_pair_")) {
    throw new Error("A valid one-time HaoToo pairing code (ht_pair_...) is required via interactive prompt or stdin.");
  }

  const origin = resolveOrigin(values.origin ?? process.env.HAOTOO_ORIGIN);
  const clientName = values.client?.trim().slice(0, 80) || undefined;
  const keyPath = expandHome(values.out ?? DEFAULT_KEY_PATH);
  const endpointPath = path.join(path.dirname(keyPath), "mcp-endpoint");

  const response = await fetch(`${origin}/api/v1/mcp/pair/exchange`, {
    method: "POST",
    headers: {
      "content-type": "application/json",
      accept: "application/json",
    },
    body: JSON.stringify(clientName ? { code, clientName } : { code }),
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok || !payload?.data?.token || !payload?.data?.endpoint || !payload?.data?.key) {
    const message =
      (typeof payload?.error?.message === "string" && payload.error.message) ||
      `Pairing exchange failed with HTTP ${response.status}. Generate a fresh pairing code in HaoToo Connect AI.`;
    throw new Error(message);
  }

  const { token, endpoint, key } = payload.data;
  if (typeof token !== "string" || !token.startsWith("ht_mcp_")) {
    throw new Error("Unexpected pairing response from HaoToo.");
  }

  writeSecretFile(keyPath, `${token}\n`);
  writeSecretFile(endpointPath || DEFAULT_ENDPOINT_PATH, `${endpoint}\n`);

  let configUpdated = null;
  let serverName = null;
  if (values["write-mcp-json"]) {
    const merged = mergeMcpJson(values["write-mcp-json"], endpoint, token, values["server-name"]);
    configUpdated = merged.path;
    serverName = merged.serverName;
  }

  // Never print the permanent token to stdout or stderr.
  console.log(
    JSON.stringify(
      {
        ok: true,
        endpoint,
        keyId: key.id,
        name: key.name,
        last4: key.last4,
        lastClientName: key.lastClientName ?? clientName ?? null,
        keyPath,
        endpointPath,
        configUpdated,
        serverName,
        zeroRestartHelper: "scripts/mcp-call.mjs",
      },
      null,
      2,
    ),
  );
}

main().catch((error) => {
  console.error(error instanceof Error ? error.message : "HaoToo pairing failed.");
  process.exitCode = 1;
});
