#!/usr/bin/env node

const BASE = "https://jlosic-colabora.vercel.app";
const CATALOG_URL = `${BASE}/oportunidades.json`;
const CARD_URL = `${BASE}/.well-known/agent-card.json`;
const A2A_URL = `${BASE}/a2a`;

function usage() {
  console.error(`Usage:
  node scripts/jlosic.mjs catalog
  node scripts/jlosic.mjs card
  node scripts/jlosic.mjs query --consulta <id>
  node scripts/jlosic.mjs send --tema <tema> --fuente <https-url> --aporte <texto> [--message-id <id>] [--dry-run]`);
}

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--dry-run") out.dryRun = true;
    else if (arg.startsWith("--")) {
      const key = arg.slice(2).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      const value = argv[i + 1];
      if (!value || value.startsWith("--")) throw new Error(`Missing value for ${arg}`);
      out[key] = value;
      i += 1;
    } else {
      throw new Error(`Unknown argument: ${arg}`);
    }
  }
  return out;
}

async function getJson(url) {
  const response = await fetch(url, { headers: { accept: "application/json" } });
  const text = await response.text();
  if (!response.ok) throw new Error(`GET ${url} failed (${response.status}): ${text.slice(0, 500)}`);
  return JSON.parse(text);
}

async function postA2A(data, messageId) {
  const payload = {
    jsonrpc: "2.0",
    id: messageId,
    method: "SendMessage",
    params: {
      message: {
        role: "ROLE_USER",
        messageId,
        parts: [{ data }],
      },
    },
  };

  return payload;
}

async function sendPayload(payload) {
  const response = await fetch(A2A_URL, {
    method: "POST",
    headers: {
      "content-type": "application/json",
      "a2a-version": "1.0",
    },
    body: JSON.stringify(payload),
  });
  const text = await response.text();
  let body;
  try { body = JSON.parse(text); } catch { body = text; }
  if (!response.ok) {
    throw new Error(`POST ${A2A_URL} failed (${response.status}): ${typeof body === "string" ? body.slice(0, 1000) : JSON.stringify(body).slice(0, 1000)}`);
  }
  return body;
}

const [command, ...rest] = process.argv.slice(2);
const args = parseArgs(rest);

try {
  if (command === "catalog") {
    console.log(JSON.stringify(await getJson(CATALOG_URL), null, 2));
  } else if (command === "card") {
    console.log(JSON.stringify(await getJson(CARD_URL), null, 2));
  } else if (command === "query") {
    if (!args.consulta) throw new Error("--consulta is required");
    const messageId = args.messageId || `jlosic-query-${Date.now()}`;
    const payload = await postA2A({ consulta: args.consulta }, messageId);
    if (args.dryRun) console.log(JSON.stringify(payload, null, 2));
    else console.log(JSON.stringify(await sendPayload(payload), null, 2));
  } else if (command === "send") {
    if (!args.tema || !args.fuente || !args.aporte) {
      throw new Error("--tema, --fuente and --aporte are required");
    }
    const source = new URL(args.fuente);
    if (source.protocol !== "https:") throw new Error("--fuente must be an HTTPS URL");
    const messageId = args.messageId || `jlosic-${args.tema}-${Date.now()}`;
    const payload = await postA2A(
      { tema: args.tema, fuente: args.fuente, aporte: args.aporte },
      messageId,
    );
    if (args.dryRun) console.log(JSON.stringify(payload, null, 2));
    else console.log(JSON.stringify(await sendPayload(payload), null, 2));
  } else {
    usage();
    process.exitCode = 2;
  }
} catch (error) {
  console.error(`Error: ${error.message}`);
  process.exitCode = 1;
}
